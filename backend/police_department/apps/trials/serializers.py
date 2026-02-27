from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from apps.accounts.serializer import UserPublicSerializer
from apps.cases.models import ComplaintCase, CrimeSceneCase, Suspect
from apps.cases.serializers.case_serializers import (
    ComplaintCaseDetailSerializer,
    CrimeSceneCaseDetailSerializer,
)
from apps.evidence.serializers import EvidenceDetailSerializer
from apps.interrogations.models import Interrogation
from apps.trials.models import Trial, TrialDecision


def get_case_detail_data(case, context):
    """
    Return the concrete case serializer payload (complaint/crime-scene).
    Falls back to base-case minimal fields when subtype is missing.
    """
    concrete_case = getattr(case, "complaintcase", None) or getattr(case, "crimescenecase", None)
    if isinstance(concrete_case, ComplaintCase):
        return ComplaintCaseDetailSerializer(concrete_case, context=context).data
    if isinstance(concrete_case, CrimeSceneCase):
        return CrimeSceneCaseDetailSerializer(concrete_case, context=context).data
    return {
        "id": case.id,
        "title": case.title,
        "description": case.description,
        "status": case.status,
        "case_type": case.case_type,
        "location": case.location,
        "occurred_at": case.occurred_at,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "status_history": case.status_history,
        "notes": case.notes,
    }


class TrialSummarySerializer(serializers.ModelSerializer):
    judge = UserPublicSerializer(read_only=True)

    class Meta:
        model = Trial
        fields = [
            "id",
            "case_id",
            "judge",
            "courtroom",
            "scheduled_at",
            "started_at",
            "ended_at",
            "summary",
            "status",
            "created_at",
            "updated_at",
        ]


class SuspectDossierSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)
    reward_amount = serializers.IntegerField(read_only=True)

    class Meta:
        model = Suspect
        fields = [
            "id",
            "case_id",
            "user",
            "status",
            "status_history",
            "arrest_date",
            "crime_level",
            "wanted_score",
            "reward_amount",
            "notes",
            "photo",
            "created_at",
            "updated_at",
        ]


class InterrogationFlowSerializer(serializers.ModelSerializer):
    suspect_data = UserPublicSerializer(source="suspect", read_only=True)
    review_outcome = serializers.SerializerMethodField()

    class Meta:
        model = Interrogation
        fields = [
            "id",
            "case_id",
            "suspect",
            "suspect_data",
            "date_time",
            "location",
            "notes",
            "status",
            "detective_score",
            "sergeant_score",
            "captain_note",
            "chief_note",
            "review_outcome",
        ]

    def get_review_outcome(self, obj):
        if obj.status == Interrogation.Status.APPROVED:
            return "approved"
        if obj.status == Interrogation.Status.COMPLETED:
            return "rejected"
        return "pending"


class TrialDecisionFlowSerializer(serializers.ModelSerializer):
    suspect = SuspectDossierSerializer(read_only=True)
    decided_by = UserPublicSerializer(read_only=True)

    class Meta:
        model = TrialDecision
        fields = [
            "id",
            "trial_id",
            "suspect",
            "verdict",
            "title",
            "description",
            "decided_by",
            "decided_at",
            "created_at",
            "updated_at",
        ]


class TrialResultUpsertSerializer(serializers.Serializer):
    """
    Judge payload for recording one suspect result in a trial.

    This endpoint is one-decision-per-request.
    """

    suspect_id = serializers.IntegerField(required=True)
    verdict = serializers.ChoiceField(choices=TrialDecision.Verdict.choices, required=True)
    title = serializers.CharField(required=True, max_length=200)
    description = serializers.CharField(required=True, allow_blank=False)

    def validate(self, attrs):
        trial = self.context["trial"]

        if trial.status in [Trial.Status.CANCELLED, Trial.Status.COMPLETED]:
            raise serializers.ValidationError(
                "Cannot record a trial result when trial is cancelled or completed."
            )

        suspect_id = attrs["suspect_id"]
        suspect = trial.case.suspects.filter(pk=suspect_id).select_related("user").first()
        if not suspect:
            raise serializers.ValidationError({"suspect_id": "Suspect does not belong to this trial's case."})

        attrs["suspect"] = suspect
        return attrs

class TrialFlowSummarySerializer(serializers.Serializer):
    case_status_history = serializers.ListField(child=serializers.JSONField())
    suspect_status_histories = serializers.ListField(child=serializers.DictField())
    interrogation_reviews = InterrogationFlowSerializer(many=True)
    trial_decisions = TrialDecisionFlowSerializer(many=True)


class TrialCaseDossierSerializer(serializers.Serializer):
    """
    Aggregated trial dossier payload for judges.

    Includes:
    - full case details
    - all suspects and status histories
    - all evidence records
    - all interrogations with captain/chief approval notes
    - trial and trial decisions
    - flow-focused summary blocks for approvals/rejections and status transitions
    """

    trial = serializers.SerializerMethodField()
    case = serializers.SerializerMethodField()
    suspects = serializers.SerializerMethodField()
    evidence = serializers.SerializerMethodField()
    interrogations = serializers.SerializerMethodField()
    flows = serializers.SerializerMethodField()

    @extend_schema_field(TrialSummarySerializer)
    def get_trial(self, trial):
        return TrialSummarySerializer(trial, context=self.context).data

    @extend_schema_field(serializers.DictField())
    def get_case(self, trial):
        return get_case_detail_data(trial.case, self.context)

    @extend_schema_field(SuspectDossierSerializer(many=True))
    def get_suspects(self, trial):
        suspects = trial.case.suspects.select_related("user").order_by("id")
        return SuspectDossierSerializer(suspects, many=True, context=self.context).data

    @extend_schema_field(EvidenceDetailSerializer(many=True))
    def get_evidence(self, trial):
        evidence_qs = (
            trial.case.evidence_set.select_related(
                "biological",
                "testimony",
                "vehicle",
                "identification",
                "otherevidence",
            )
            .prefetch_related("attachments")
            .order_by("-created_at")
        )
        return EvidenceDetailSerializer(evidence_qs, many=True, context=self.context).data

    @extend_schema_field(InterrogationFlowSerializer(many=True))
    def get_interrogations(self, trial):
        interrogations = (
            trial.case.interrogations.select_related("suspect")
            .order_by("date_time", "id")
        )
        return InterrogationFlowSerializer(interrogations, many=True, context=self.context).data

    @extend_schema_field(TrialFlowSummarySerializer)
    def get_flows(self, trial):
        suspects = trial.case.suspects.select_related("user").order_by("id")
        interrogations = (
            trial.case.interrogations.select_related("suspect")
            .order_by("date_time", "id")
        )
        decisions = trial.decisions.select_related("suspect__user", "decided_by").order_by("created_at")

        return {
            "case_status_history": trial.case.status_history,
            "suspect_status_histories": [
                {
                    "suspect_id": suspect.id,
                    "suspect_user_id": suspect.user_id,
                    "suspect_username": suspect.user.username if suspect.user else None,
                    "history": suspect.status_history,
                }
                for suspect in suspects
            ],
            "interrogation_reviews": InterrogationFlowSerializer(
                interrogations,
                many=True,
                context=self.context,
            ).data,
            "trial_decisions": TrialDecisionFlowSerializer(
                decisions,
                many=True,
                context=self.context,
            ).data,
        }
