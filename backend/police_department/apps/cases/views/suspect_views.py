from django.core.exceptions import ValidationError

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

from apps.cases.models import Suspect, BaseCase
from apps.cases.permissions import IsPoliceUser, IsDetective, CanArrestSuspect
from apps.cases.serializers.suspect_serializers import (
    SuspectListSerializer,
    SuspectDetailSerializer,
    SuspectCreateSerializer,
    SuspectUpdateSerializer,
    SuspectWantedSerializer,
    SuspectArrestSerializer,
)
from apps.cases.views.case_views import CaseResolutionMixin


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List intense wanted suspects",
        description="Return public suspects whose status is `intense_wanted`, ordered by wanted score.",
    ),
)
class IntenseWantedSuspectListView(generics.ListAPIView):
    """
    Public list of intensely wanted suspects.

    Shows suspects with status = INTENSE_WANTED, ordered by their
    wanted_score (which reflects max(days_wanted) * max(crime_level)).
    Reward amount is derived from wanted_score in the model.
    """

    permission_classes = [permissions.AllowAny]
    serializer_class = SuspectWantedSerializer

    def get_queryset(self):
        """
        Return suspects with INTENSE_WANTED status ordered by wanted_score.
        """
        return (
            Suspect.objects.filter(status=Suspect.Status.INTENSE_WANTED)
            .select_related("user", "case")
            .order_by("-wanted_score", "-created_at")
        )


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List suspects",
        description="Return suspects visible to police users with optional filtering by case, status, and minimum wanted score.",
    ),
)
class SuspectListView(generics.ListAPIView):
    """
    List all suspects for police users with optional filters.

    Filters:
    - case_id: filter by associated case
    - status: filter by suspect status
    - min_score: filter by minimum wanted_score
    """

    permission_classes = [permissions.IsAuthenticated, IsPoliceUser]
    serializer_class = SuspectListSerializer

    def get_queryset(self):
        """
        Build filtered queryset based on query parameters.
        """
        qs = Suspect.objects.all().select_related("user", "case")

        case_id = self.request.query_params.get("case_id")
        status_param = self.request.query_params.get("status")
        min_score = self.request.query_params.get("min_score")

        if case_id:
            qs = qs.filter(case_id=case_id)

        if status_param:
            qs = qs.filter(status=status_param)

        if min_score is not None:
            try:
                min_score_val = int(min_score)
                qs = qs.filter(wanted_score__gte=min_score_val)
            except (TypeError, ValueError):
                # Ignore invalid min_score; serializer/validation is not needed here
                pass

        return qs.order_by("-wanted_score", "-created_at")


@extend_schema_view(
    list=extend_schema(
        tags=["cases"],
        summary="List case suspects",
        description="Return suspects linked to the specified case for authorized police users.",
    ),
)
class CaseSuspectListView(CaseResolutionMixin, generics.ListAPIView):
    """
    List suspects for a specific case.

    Only accessible to police users.
    """

    permission_classes = [permissions.IsAuthenticated, IsPoliceUser]
    serializer_class = SuspectListSerializer
    lookup_field = "case_id"

    def get_case(self) -> BaseCase:
        """
        Resolve the underlying case using the mixin.
        """
        return self.get_concrete_case_object()

    def get_queryset(self):
        """
        Return suspects attached to the resolved case.
        """
        case = self.get_case()
        return case.suspects.select_related("user", "case").order_by("-created_at")


@extend_schema_view(
    retrieve=extend_schema(
        tags=["cases"],
        summary="Get suspect details",
        description="Retrieve the full details of a single suspect record.",
    ),
)
class SuspectDetailView(generics.RetrieveAPIView):
    """
    Retrieve detailed information about a single suspect.

    Only accessible to police users.
    """

    permission_classes = [permissions.IsAuthenticated, IsPoliceUser]
    serializer_class = SuspectDetailSerializer
    queryset = Suspect.objects.select_related("user", "case")


@extend_schema_view(
    create=extend_schema(
        tags=["cases"],
        summary="Create case suspect",
        description="Add a new suspect to the specified case. Only the assigned detective may create suspects.",
    ),
)
class CaseSuspectCreateView(CaseResolutionMixin, generics.CreateAPIView):
    """
    Add a new suspect to a specific case.

    Only the detective assigned to the case can add suspects.
    """

    permission_classes = [permissions.IsAuthenticated, IsDetective]
    serializer_class = SuspectCreateSerializer
    lookup_field = "case_id"

    def get_case(self) -> BaseCase:
        """
        Resolve the underlying case using the mixin.
        """
        return self.get_concrete_case_object()

    def get_serializer_context(self):
        """
        Provide case_id in serializer context.
        """
        context = super().get_serializer_context()
        context["case_id"] = self.kwargs.get("case_id")
        return context

    def perform_create(self, serializer):
        """
        Enforce that only the case detective can add suspects.
        """
        case = self.get_case()
        user = self.request.user

        if case.detective_id != user.id:
            raise PermissionDenied(
                "Only the detective assigned to this case can add suspects."
            )

        try:
            serializer.save()
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            raise PermissionDenied(detail)


@extend_schema(
    tags=["cases"],
    summary="Update suspect",
    description="Patch a suspect record to edit details or acquit the suspect when allowed by workflow rules.",
)
class SuspectUpdateView(generics.UpdateAPIView):
    """
    Update suspect information or acquit a suspect.

    Only the detective assigned to the related case can update or acquit.
    Serializer enforces rules for acquittal (status change and reason).
    """

    permission_classes = [permissions.IsAuthenticated, IsDetective]
    serializer_class = SuspectUpdateSerializer
    queryset = Suspect.objects.select_related("user", "case")

    def get_object(self):
        """
        Retrieve suspect and enforce ownership by case detective.
        """
        obj = super().get_object()
        user = self.request.user

        if not obj.case or obj.case.detective_id != user.id:
            raise PermissionDenied(
                "Only the detective assigned to this case can modify this suspect."
            )

        return obj

    def patch(self, request, *args, **kwargs):
        """
        Handle partial updates with proper ValidationError handling.
        """
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        try:
            self.perform_update(serializer)
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["cases"],
    summary="Arrest suspect",
    description="Record the arrest of a wanted suspect by the police or patrol officer assigned to the case.",
)
class SuspectArrestView(generics.UpdateAPIView):
    """
    Arrest a suspect by police officer or patrol officer.
    
    Only allows arresting suspects in WANTED or INTENSE_WANTED status.
    The officer must be assigned to the case.
    """
    permission_classes = [permissions.IsAuthenticated, CanArrestSuspect]
    serializer_class = SuspectArrestSerializer
    queryset = Suspect.objects.select_related("user", "case")

    def get_object(self):
        """
        Retrieve suspect and verify officer is assigned to the case.
        """
        obj = super().get_object()
        user = self.request.user

        # Check if user is police officer or patrol officer assigned to this case
        is_police_officer = (
            user.main_role.has_perm('cases.can_be_police_officer') and
            obj.case.police_officer_id == user.id
        )
        is_patrol_officer = (
            user.main_role.has_perm('cases.can_be_patrol_officer') and
            obj.case.patrol_officer_id == user.id
        )

        if not (is_police_officer or is_patrol_officer):
            raise PermissionDenied(
                "Only police officer or patrol officer assigned to this case can arrest the suspect."
            )

        return obj

    def update(self, request, *args, **kwargs):
        """
        Handle suspect arrest with proper error handling.
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)

        try:
            updated_instance = serializer.update(instance, serializer.validated_data)
        except ValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        response_serializer = SuspectDetailSerializer(updated_instance)
        return Response(response_serializer.data, status=status.HTTP_200_OK)
