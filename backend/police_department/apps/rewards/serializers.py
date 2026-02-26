from rest_framework import serializers

from .models import Report, Reward


class RewardReportListSerializer(serializers.ModelSerializer):
    informant_id = serializers.IntegerField(source="informant.id", read_only=True)
    suspect_id = serializers.IntegerField(source="suspect.id", read_only=True)
    case_id = serializers.IntegerField(source="case.id", read_only=True)

    class Meta:
        model = Report
        fields = [
            "id",
            "informant_id",
            "suspect_id",
            "case_id",
            "status",
            "description",
            "officer_review_note",
            "investigator_review_note",
            "info",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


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
        report.full_clean()
        report.save()
        return report


class RewardReportReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["approve", "reject"])
    note = serializers.CharField(required=False, allow_blank=True)
    amount = serializers.IntegerField(required=False, min_value=0)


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
