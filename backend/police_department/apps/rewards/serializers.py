from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError

from apps.cases.models import BaseCase, Suspect

from .models import Report, Reward


class RewardIssuedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reward
        fields = [
            "id",
            "amount",
            "reward_code",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class RewardOwnedSerializer(serializers.ModelSerializer):
    report_id = serializers.IntegerField(source="report.id", read_only=True)
    report_status = serializers.CharField(source="report.status", read_only=True)
    case_id = serializers.IntegerField(source="report.case.id", read_only=True)
    suspect_id = serializers.IntegerField(source="report.suspect.id", read_only=True)

    class Meta:
        model = Reward
        fields = [
            "id",
            "report_id",
            "report_status",
            "case_id",
            "suspect_id",
            "amount",
            "reward_code",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class RewardReportListSerializer(serializers.ModelSerializer):
    informant_id = serializers.IntegerField(source="informant.id", read_only=True)
    suspect_id = serializers.IntegerField(source="suspect.id", read_only=True)
    case_id = serializers.IntegerField(source="case.id", read_only=True)
    can_review_as_officer = serializers.SerializerMethodField()
    can_review_as_investigator = serializers.SerializerMethodField()
    issued_reward = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            "id",
            "informant_id",
            "suspect_id",
            "case_id",
            "status",
            "can_review_as_officer",
            "can_review_as_investigator",
            "issued_reward",
            "description",
            "officer_review_note",
            "investigator_review_note",
            "info",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def _has_perm(self, user, perm: str) -> bool:
        role = getattr(user, "main_role", None)
        return bool(user and user.is_authenticated and role and role.has_perm(perm))

    def get_can_review_as_officer(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        return bool(
            user
            and obj.informant_id != user.id
            and obj.status == Report.Status.PENDING_OFFICER_REVIEW
            and (
                self._has_perm(user, "rewards.review_reward_report_officer")
                or self._has_perm(user, "rewards.view_reward_report_queue")
            )
            and obj.case_id
            and obj.case
            and obj.case.police_officer_id == user.id
        )

    def get_can_review_as_investigator(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        return bool(
            user
            and obj.informant_id != user.id
            and obj.status == Report.Status.PENDING_INVESTIGATOR_REVIEW
            and self._has_perm(user, "rewards.review_reward_report_investigator")
            and obj.case_id
            and obj.case
            and obj.case.detective_id == user.id
        )

    def get_issued_reward(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        try:
            reward = obj.reward
        except Reward.DoesNotExist:
            reward = None
        if not reward or not user or not user.is_authenticated:
            return None
        if obj.informant_id != user.id:
            return None
        return RewardIssuedSerializer(reward).data


class RewardReportCreateSerializer(serializers.ModelSerializer):
    suspect_id = serializers.IntegerField(required=False)
    case_id = serializers.IntegerField(required=False)

    class Meta:
        model = Report
        fields = [
            "id",
            "suspect_id",
            "case_id",
            "description",
            "info",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        suspect_id = attrs.get("suspect_id")
        case_id = attrs.get("case_id")
        description = (attrs.get("description") or "").strip()
        info = attrs.get("info") or {}

        if not suspect_id and not case_id:
            raise serializers.ValidationError("At least one of suspect_id or case_id must be provided.")

        if not description and not info:
            raise serializers.ValidationError("Provide at least one of description or info.")

        suspect = None
        case = None

        if suspect_id is not None:
            suspect = Suspect.objects.select_related("case").filter(pk=suspect_id).first()
            if not suspect:
                raise serializers.ValidationError(
                    {"suspect_id": "No suspect found for the provided suspect ID."}
                )

        if case_id is not None:
            case = BaseCase.objects.filter(pk=case_id).first()
            if not case:
                raise serializers.ValidationError(
                    {"case_id": "No case found for the provided case ID."}
                )

        if suspect and case and suspect.case_id != case.id:
            raise serializers.ValidationError(
                {"case_id": "Case must match the selected suspect's case."}
            )

        return attrs

    def create(self, validated_data):
        suspect_id = validated_data.pop("suspect_id", None)
        case_id = validated_data.pop("case_id", None)

        report = Report(
            informant=self.context["request"].user,
            suspect_id=suspect_id,
            case_id=case_id,
            **validated_data,
        )
        try:
            report.full_clean()
        except DjangoValidationError as exc:
            detail = getattr(exc, "message_dict", None) or getattr(
                exc, "messages", None
            ) or str(exc)
            raise serializers.ValidationError(detail)
        report.save()
        return report


class RewardReportReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["approve", "reject"])
    note = serializers.CharField(required=False, allow_blank=True)
    reward_amount = serializers.IntegerField(required=False, min_value=1)


class RewardValidateSerializer(serializers.Serializer):
    national_id = serializers.CharField(min_length=10, max_length=10)
    reward_code = serializers.CharField(min_length=4, max_length=32)

    def validate(self, attrs):
        national_id = attrs["national_id"].strip()
        if not national_id.isdigit():
            raise serializers.ValidationError({"national_id": "national_id must be numeric."})

        reward = (
            Reward.objects.select_related("report", "report__informant")
            .filter(reward_code=attrs["reward_code"].strip())
            .first()
        )
        if not reward:
            attrs["reward"] = None
            return attrs

        if not reward.is_active:
            attrs["reward"] = reward
            attrs["is_valid"] = False
            return attrs

        is_valid = reward.informant_national_id_snapshot == national_id
        attrs["reward"] = reward
        attrs["is_valid"] = is_valid
        return attrs
