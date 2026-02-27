from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.trials.models import Trial
from apps.trials.permissions import CanViewOwnTrials, CanViewTrialCaseDossier
from apps.trials.serializers import TrialCaseDossierSerializer, TrialSummarySerializer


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
