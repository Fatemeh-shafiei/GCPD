from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework import status
from .serializers import (
    InterrogationSerializer,
    InterrogationDetailSerializer,
    InterrogationScoreSerializer,
    InterrogationCaptainApprovalSerializer,
)
from .models import Interrogation
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import GenericAPIView
from drf_spectacular.utils import extend_schema, extend_schema_view
from .permissions import (
    InterrogationReadPermission,
    InterrogationScorePermission,
    InterrogationApprovalPermission,
)
# Create your views here.


@extend_schema_view(
    list=extend_schema(
        summary="List interrogations",
        description=(
            "Returns interrogations visible to the current user based on role and workflow phase. "
            "Detective/Sergeant see their assigned case interrogations. "
            "Captain sees assigned-case interrogations in captain/chief review phases. "
            "Chief sees interrogations after captain phase is completed. "
            "Users with interrogation review permission can see all interrogations."
        ),
        responses=InterrogationSerializer,
    ),
    retrieve=extend_schema(
        summary="Retrieve interrogation details",
        description=(
            "Returns full interrogation details including nested `suspect_data` for authorized users. "
            "Visibility follows the same role/status rules as the list endpoint."
        ),
        responses=InterrogationDetailSerializer,
    ),
)
class InterrogationViewSet(viewsets.ModelViewSet):
    """
    Read-only interrogation endpoints.

    - Detectives can list/retrieve interrogations for cases assigned to them.
    - Sergeants can list/retrieve interrogations for cases assigned to them.
    - Captains can list/retrieve their case interrogations during/after captain review.
    - Chiefs can list/retrieve interrogations after captain phase is completed.
    - Users with interrogation review permission can access all interrogations.
    - Captains approve via `PATCH /api/interrogations/{id}/` with optional note.
    """
    permission_classes = [IsAuthenticated, InterrogationReadPermission]
    serializer_class = InterrogationSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_permissions(self):
        """Use captain-approval permissions for PATCH on interrogation detail."""
        if self.action == "partial_update":
            return [IsAuthenticated(), InterrogationApprovalPermission()]
        return [permission() for permission in self.permission_classes]

    def get_serializer_class(self):
        """Use detailed serializer for detail/approval responses."""
        if self.action == "retrieve":
            return InterrogationDetailSerializer
        if self.action == "partial_update":
            return InterrogationCaptainApprovalSerializer
        return InterrogationSerializer
    
    def get_queryset(self):
        """Return only interrogations visible to the current user."""
        user = self.request.user
        base_qs = Interrogation.objects.select_related('case', 'suspect')
        if getattr(user, "main_role", None) and user.main_role.has_perm('interrogations.review_interrogation'):
            return base_qs
        visibility_q = (
            Q(case__detective=user, case__detective__groups__name="Detective")
            | Q(case__sergeant=user, case__sergeant__groups__name="Sergeant")
            | Q(
                case__captain=user,
                case__captain__groups__name="Captain",
                status__in=[
                    Interrogation.Status.CAPTAIN_REVIEW,
                    Interrogation.Status.CHIEF_REVIEW,
                    Interrogation.Status.APPROVED,
                ],
            )
        )
        # For captain/chief PATCH approval, let object lookup succeed and let permission class
        # return 403 when status is not captain_review.
        if self.action == "partial_update":
            visibility_q |= Q(case__captain=user, case__captain__groups__name="Captain")
            if user.groups.filter(name="Chief").exists():
                visibility_q |= Q(pk__isnull=False)
        if user.groups.filter(name="Chief").exists():
            visibility_q |= Q(
                status__in=[Interrogation.Status.CHIEF_REVIEW, Interrogation.Status.APPROVED]
            )
        return base_qs.filter(visibility_q).distinct()

    @extend_schema(
        summary="Captain/Chief decision (PATCH interrogation)",
        request=InterrogationCaptainApprovalSerializer,
        responses=InterrogationDetailSerializer,
        description=(
            "Captain/chief decision is handled on the interrogation resource itself. "
            "Only the assigned case captain (Captain group) can call this endpoint, "
            "and only when interrogation status is `captain_review` (chief uses `chief_review`). "
            "Payload must include `approve` (true/false) and may include an optional `note`. "
            "No other interrogation fields are accepted. "
            "Status transitions and suspect-state synchronization are performed by signals."
        ),
    )
    def partial_update(self, request, *args, **kwargs):
        """
        Captain/Chief approval on the interrogation resource.

        PATCH payload supports:
        - `approve` (required, true for approval / false for rejection)
        - `note` (optional): saved into `captain_note` or `chief_note` based on turn.
        Decision is only allowed when it is the caller's turn (captain_review/chief_review).
        """
        interrogation = self.get_object()
        unexpected_fields = set(request.data.keys()) - {"approve", "note"}
        if unexpected_fields:
            return Response(
                {
                    "detail": "Captain can only approve interrogation and optionally submit note.",
                    "invalid_fields": sorted(unexpected_fields),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = InterrogationCaptainApprovalSerializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)

        user = request.user
        is_captain_turn = bool(
            user.groups.filter(name="Captain").exists()
            and interrogation.case_id
            and interrogation.case.captain_id == user.id
            and interrogation.status == Interrogation.Status.CAPTAIN_REVIEW
        )
        is_chief_turn = bool(
            user.groups.filter(name="Chief").exists()
            and interrogation.status == Interrogation.Status.CHIEF_REVIEW
        )

        decision = serializer.validated_data["approve"]
        if is_captain_turn:
            if decision:
                interrogation._captain_approval_submitted = True
            else:
                interrogation._captain_rejection_submitted = True
        elif is_chief_turn:
            if decision:
                interrogation._chief_approval_submitted = True
            else:
                interrogation._chief_rejection_submitted = True

        if "note" in serializer.validated_data:
            if is_captain_turn:
                interrogation.captain_note = serializer.validated_data["note"]
                interrogation.save(update_fields=["captain_note"])
            elif is_chief_turn:
                interrogation.chief_note = serializer.validated_data["note"]
                interrogation.save(update_fields=["chief_note"])
            else:
                interrogation.save()
        else:
            interrogation.save()

        interrogation.refresh_from_db()

        output = InterrogationDetailSerializer(interrogation, context=self.get_serializer_context())
        return Response(output.data, status=status.HTTP_200_OK)


class InterrogationScoreAPIView(GenericAPIView):
    """
    Submit interrogation scores.

    - Assigned detective can submit `detective_score`.
    - Assigned sergeant can submit `sergeant_score`.
    - No approval/approval-role behavior is handled here.
    """
    permission_classes = [IsAuthenticated, InterrogationScorePermission]
    serializer_class = InterrogationScoreSerializer

    @extend_schema(
        summary="Submit interrogation score",
        description=(
            "Submit a single score for an interrogation. "
            "Assigned detective stores the value in `detective_score`; "
            "assigned sergeant stores it in `sergeant_score`. "
            "Payload is `{ \"score\": <1-10> }`. "
            "When both scores exist, a signal moves status to `captain_review`."
        ),
        request=InterrogationScoreSerializer,
        responses=InterrogationSerializer,
    )
    def post(self, request, pk):
        """Score a single interrogation using one `score` field mapped by authorized group/role."""
        interrogation = get_object_or_404(Interrogation.objects.select_related('case'), pk=pk)
        self.check_object_permissions(request, interrogation)
        user = request.user

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        score = serializer.validated_data["score"]

        case = interrogation.case
        is_detective = bool(case and case.detective_id == user.id and user.groups.filter(name="Detective").exists())
        is_sergeant = bool(case and case.sergeant_id == user.id and user.groups.filter(name="Sergeant").exists())

        if is_detective and is_sergeant:
            return Response(
                {'detail': 'User has ambiguous scoring role for this interrogation'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if is_detective:
            interrogation.detective_score = score
            interrogation.save(update_fields=["detective_score"])
        elif is_sergeant:
            interrogation.sergeant_score = score
            interrogation.save(update_fields=["sergeant_score"])
        else:
            return Response(
                {'detail': 'You do not have permission to score this interrogation'},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            InterrogationSerializer(interrogation, context={'request': request}).data,
            status=status.HTTP_200_OK
        )
