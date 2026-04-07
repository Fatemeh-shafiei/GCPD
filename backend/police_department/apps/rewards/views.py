from django.db.models import Q
from rest_framework import status
from rest_framework import permissions
from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveAPIView
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, extend_schema_view
from apps.accounts.permissions import HasPerm

from .models import Report, Reward
from .serializers import (
    RewardOwnedSerializer,
    RewardReportCreateSerializer,
    RewardReportListSerializer,
    RewardReportReviewSerializer,
    RewardValidateSerializer,
)


def _has_perm(user, perm):
    role = getattr(user, "main_role", None)
    return bool(role and role.has_perm(perm))


class CanListOrCreateRewardReports(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        role = getattr(user, "main_role", None)
        if not role:
            return False

        if request.method == "POST":
            return role.has_perm("rewards.submit_reward_report")

        if request.method == "GET":
            return (
                role.has_perm("rewards.view_own_reward_report")
                or role.has_perm("rewards.view_reward_report_queue")
                or role.has_perm("rewards.review_reward_report_officer")
                or role.has_perm("rewards.review_reward_report_investigator")
            )

        return False


@extend_schema_view(
    list=extend_schema(
        tags=["rewards"],
        summary="List reward reports",
        description="Return reward reports visible to the authenticated user based on authorship, officer review, or investigator review responsibilities.",
    ),
    create=extend_schema(
        tags=["rewards"],
        summary="Create reward report",
        description="Submit a new reward report as an informant for a suspect and case.",
    ),
)
class RewardReportCreateView(ListCreateAPIView):
    """
    Endpoint: POST/GET /api/rewards/reports/

    POST:
    - Create a new reward report as the authenticated informant.
    - Requires rewards.submit_reward_report.

    GET:
    - Return reports visible to current user based on role/assignment:
      * informant -> own reports
      * case police officer -> pending officer reviews for own cases
      * case detective -> pending investigator reviews for own cases
    """
    permission_classes = [permissions.IsAuthenticated, CanListOrCreateRewardReports]

    def get_serializer_class(self):
        if self.request.method == "GET":
            return RewardReportListSerializer
        return RewardReportCreateSerializer

    def get_queryset(self):
        user = self.request.user

        filters = Q(pk__in=[])

        if _has_perm(user, "rewards.view_own_reward_report"):
            filters |= Q(informant=user)

        if _has_perm(user, "rewards.review_reward_report_officer") or _has_perm(user, "rewards.view_reward_report_queue"):
            filters |= Q(
                status=Report.Status.PENDING_OFFICER_REVIEW,
                case__police_officer=user,
            ) & ~Q(informant=user)

        if _has_perm(user, "rewards.review_reward_report_investigator"):
            filters |= Q(
                status=Report.Status.PENDING_INVESTIGATOR_REVIEW,
                case__detective=user,
            ) & ~Q(informant=user)

        return Report.objects.filter(filters).select_related(
            "informant", "suspect", "case", "reward"
        ).distinct().order_by("-created_at")


@extend_schema_view(
    retrieve=extend_schema(
        tags=["rewards"],
        summary="Get reward report details",
        description="Retrieve a single reward report if the caller is the informant or an authorized reviewer for the report's case.",
    ),
)
class RewardReportDetailView(RetrieveAPIView):
    """
    Endpoint: GET /api/rewards/reports/{id}/

    Retrieve one report if user is authorized:
    - report informant
    - case police officer
    - case detective
    """
    serializer_class = RewardReportListSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Report.objects.select_related("informant", "suspect", "case", "reward").all()

    def get_object(self):
        obj = super().get_object()
        user = self.request.user

        if _has_perm(user, "rewards.view_own_reward_report") and obj.informant_id == user.id:
            return obj

        if (
            (_has_perm(user, "rewards.review_reward_report_officer") or _has_perm(user, "rewards.view_reward_report_queue"))
            and obj.case
            and obj.case.police_officer_id == user.id
        ):
            return obj

        if _has_perm(user, "rewards.review_reward_report_investigator") and obj.case and obj.case.detective_id == user.id:
            return obj

        self.permission_denied(self.request, message="You do not have access to this report.")


class RewardReportReviewView(APIView):
    """
    Endpoint: POST /api/rewards/reports/{id}/review/

    Single review endpoint for both stages:
    - Officer stage (pending_officer_review):
      only case.police_officer can approve and forward to investigator review.
    - Detective stage (pending_investigator_review):
      only case.detective can approve/reject.
      approve -> creates Reward code record using suspect.reward_amount.
    """
    permission_classes = [permissions.IsAuthenticated, HasPerm("rewards.review_reward_report")]
    serializer_class = RewardReportReviewSerializer

    @extend_schema(
        tags=["rewards"],
        summary="Review reward report",
        description=(
            "Review a reward report in its current stage. Officers can forward pending officer reviews, "
            "and detectives can approve or reject pending investigator reviews."
        ),
        request=RewardReportReviewSerializer,
    )
    def post(self, request, pk):
        report = Report.objects.select_related("case", "suspect", "informant").filter(pk=pk).first()
        if not report:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]
        note = serializer.validated_data.get("note", "")
        manual_reward_amount = serializer.validated_data.get("reward_amount")
        user = request.user

        if report.status == Report.Status.PENDING_OFFICER_REVIEW:
            if not _has_perm(user, "rewards.review_reward_report_officer"):
                return Response({"detail": "Officer review permission required."}, status=status.HTTP_403_FORBIDDEN)
            if not report.case or report.case.police_officer_id != user.id:
                return Response({"detail": "Only case police officer can review this report."}, status=status.HTTP_403_FORBIDDEN)
            if report.informant_id == user.id:
                return Response({"detail": "You cannot review your own reward report."}, status=status.HTTP_403_FORBIDDEN)
            if action != "approve":
                return Response({"detail": "Officer stage only supports approve."}, status=status.HTTP_400_BAD_REQUEST)

            report.officer_review_note = note
            report.transition_to(Report.Status.PENDING_INVESTIGATOR_REVIEW)
            report.save(update_fields=["officer_review_note", "updated_at"])
            return Response(
                {"id": report.id, "status": report.status, "message": "Report forwarded to investigator review."},
                status=status.HTTP_200_OK,
            )

        if report.status == Report.Status.PENDING_INVESTIGATOR_REVIEW:
            if not _has_perm(user, "rewards.review_reward_report_investigator"):
                return Response({"detail": "Investigator review permission required."}, status=status.HTTP_403_FORBIDDEN)
            if not report.case or report.case.detective_id != user.id:
                return Response({"detail": "Only case detective can review this report."}, status=status.HTTP_403_FORBIDDEN)
            if report.informant_id == user.id:
                return Response({"detail": "You cannot review your own reward report."}, status=status.HTTP_403_FORBIDDEN)

            report.investigator_review_note = note
            if action == "reject":
                report.transition_to(Report.Status.REJECTED)
                report.save(update_fields=["investigator_review_note", "updated_at"])
                return Response(
                    {"id": report.id, "status": report.status, "message": "Report rejected."},
                    status=status.HTTP_200_OK,
                )

            if report.suspect:
                reward_amount = report.suspect.reward_amount
            else:
                if manual_reward_amount is None:
                    return Response(
                        {
                            "detail": "Detective must provide reward_amount when approving a case-only reward report."
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                reward_amount = manual_reward_amount

            report.transition_to(Report.Status.APPROVED)
            report.save(update_fields=["investigator_review_note", "updated_at"])

            Reward.objects.get_or_create(
                report=report,
                defaults={"amount": reward_amount},
            )
            return Response(
                {"id": report.id, "status": report.status, "message": "Report approved and reward code issued."},
                status=status.HTTP_200_OK,
            )

        return Response({"detail": "Report is already in a final/non-reviewable status."}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    list=extend_schema(
        tags=["rewards"],
        summary="List my issued rewards",
        description="Return payment codes and reward amounts issued to the authenticated informant.",
    ),
)
class MyRewardListView(ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RewardOwnedSerializer

    def get_queryset(self):
        user = self.request.user
        return Reward.objects.filter(report__informant=user).select_related(
            "report", "report__case", "report__suspect"
        ).order_by("-created_at")


class RewardValidationCreateView(APIView):
    """
    Endpoint: POST /api/rewards/reward-validations/

    Validate reward code by {national_id, reward_code}.
    - Requires rewards.lookup_reward_by_code.
    - Returns valid/invalid response (no payment flow).
    - On success, updates validation audit fields on Reward.
    """
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RewardValidateSerializer

    @extend_schema(
        tags=["rewards"],
        summary="Validate reward code",
        description="Validate a reward code against an informant national ID and return the matched reward details when valid.",
        request=RewardValidateSerializer,
    )
    def post(self, request):
        if not _has_perm(request.user, "rewards.lookup_reward_by_code"):
            return Response({"detail": "lookup_reward_by_code permission required."}, status=status.HTTP_403_FORBIDDEN)

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        reward = serializer.validated_data.get("reward")
        is_valid = serializer.validated_data.get("is_valid", False)

        if not reward:
            return Response({"valid": False, "message": "Invalid code."}, status=status.HTTP_200_OK)

        if not reward.is_active:
            return Response({"valid": False, "message": "Code is inactive."}, status=status.HTTP_200_OK)

        if not is_valid:
            return Response({"valid": False, "message": "National ID does not match code."}, status=status.HTTP_200_OK)

        reward.register_validation()
        return Response(
            {
                "valid": True,
                "message": "Code is valid.",
                "reward_id": reward.id,
                "report_id": reward.report_id,
                "amount": reward.amount,
                "informant": {
                    "id": reward.report.informant_id,
                    "name": reward.informant_name_snapshot,
                    "national_id": reward.informant_national_id_snapshot,
                },
            },
            status=status.HTTP_200_OK,
        )
