from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.trials.models import Trial
from apps.trials.permissions import (
    CanDecideTrialResult,
    CanViewOwnTrials,
    CanViewTrialCaseDossier,
)
from apps.trials.serializers import (
    TrialCaseDossierSerializer,
    TrialDecisionFlowSerializer,
    TrialResultUpsertSerializer,
    TrialSummarySerializer,
)


@extend_schema(
    tags=["trials"],
    summary="List My Trials",
    description="Return trials assigned to the authenticated judge.",
    responses={200: TrialSummarySerializer(many=True)},
)
class JudgeTrialListView(generics.ListAPIView):
    """
    GET /api/trials/my/

    Return trials assigned to the authenticated judge.
    """

    serializer_class = TrialSummarySerializer
    permission_classes = [IsAuthenticated, CanViewOwnTrials]

    def get_queryset(self):
        return (
            Trial.objects.filter(judge_id=self.request.user.id)
            .select_related("judge")
            .order_by("-created_at")
        )


class TrialCaseDossierView(APIView):
    """
    GET /api/trials/cases/{case_id}/dossier/

    Judge-facing full case dossier for the trial case, including:
    - complete case details
    - all suspects and their flow histories
    - all evidence attached to the case
    - all interrogations with captain/chief approval or rejection notes
    - trial details and trial decisions

    Access:
    - caller must have `trials.view_trial_dossier`
    - caller must be the assigned judge of this trial
    """

    permission_classes = [IsAuthenticated, CanViewTrialCaseDossier]

    @extend_schema(
        tags=["trials"],
        summary="Get Trial Case Dossier",
        description=(
            "Judge-facing full case dossier for one trial case, including case details, "
            "suspects, evidence, interrogations, and trial flow history."
        ),
        responses={200: TrialCaseDossierSerializer},
    )
    def get(self, request, case_id):
        trial = get_object_or_404(
            Trial.objects.select_related(
                "case",
                "case__detective",
                "case__sergeant",
                "case__captain",
                "case__police_officer",
                "case__patrol_officer",
                "case__crimescenecase__reporting_officer",
                "case__complaintcase__complaint",
                "judge",
            ),
            case_id=case_id,
        )
        self.check_object_permissions(request, trial)

        serializer = TrialCaseDossierSerializer(trial, context={"request": request})
        return Response(serializer.data)


class TrialResultDecisionView(APIView):
    """
    POST /api/trials/{trial_id}/result/

    Judge submits verdict for one suspect in the trial's case.
    Payload fields: suspect_id, verdict, title, description.

    State transitions handled:
    - trial `scheduled` -> `in_progress` when first decision is recorded
    - suspect -> `convicted` or `trial_acquitted` from verdict
    - trial auto -> `completed` when all suspects have final trial outcomes
    - case auto -> `trial_held` when trial starts, then `closed` when trial is completed
    """

    permission_classes = [IsAuthenticated, CanDecideTrialResult]

    @extend_schema(
        tags=["trials"],
        summary="Submit Trial Result",
        description=(
            "Record/update one suspect verdict for a trial with title/description. "
            "Automatically applies suspect/trial/case state transitions."
        ),
        request=TrialResultUpsertSerializer,
        responses={200: TrialDecisionFlowSerializer, 201: TrialDecisionFlowSerializer},
    )
    def post(self, request, trial_id):
        trial = get_object_or_404(Trial.objects.select_related("case", "judge"), pk=trial_id)
        self.check_object_permissions(request, trial)

        serializer = TrialResultUpsertSerializer(
            data=request.data,
            context={"trial": trial, "request": request},
        )
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        if trial.status == Trial.Status.SCHEDULED:
            trial.mark_in_progress()
            trial.refresh_from_db(fields=["status", "started_at"])

        decision, created = trial.decisions.update_or_create(
            suspect=validated["suspect"],
            defaults={
                "verdict": validated["verdict"],
                "title": validated["title"],
                "description": validated["description"],
                "decided_by": request.user,
            },
        )

        # Pull fresh trial state after TrialDecision save hooks.
        trial.refresh_from_db(fields=["status", "ended_at", "updated_at"])
        decision.refresh_from_db()

        output = TrialDecisionFlowSerializer(decision, context={"request": request})
        return Response(
            output.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
