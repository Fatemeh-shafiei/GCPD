from rest_framework import serializers
from .models import Interrogation
from django.contrib.auth import get_user_model

User = get_user_model()


class InterrogationSuspectDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    main_role_name = serializers.CharField(source="main_role.name", read_only=True)
    groups = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "phone",
            "national_id",
            "first_name",
            "last_name",
            "full_name",
            "main_role",
            "main_role_name",
            "groups",
            "is_active",
            "is_staff",
            "created_at",
            "updated_at",
        ]


class InterrogationSerializer(serializers.ModelSerializer):
    suspect_username = serializers.CharField(source='suspect.username', read_only=True)
    case_title = serializers.CharField(source='case.title', read_only=True)
    
    class Meta:
        model = Interrogation
        fields = [
            'id', 'suspect', 'suspect_username', 'case', 'case_title',
            'date_time', 'location', 'notes',
            'status', 'captain_note', 'chief_note',
            'detective_score', 'sergeant_score',
        ]
        read_only_fields = ['id']


class InterrogationDetailSerializer(InterrogationSerializer):
    suspect_data = InterrogationSuspectDetailSerializer(source="suspect", read_only=True)

    class Meta(InterrogationSerializer.Meta):
        fields = InterrogationSerializer.Meta.fields + ["suspect_data"]


class InterrogationScoreSerializer(serializers.Serializer):
    """Serializer for submitting a single interrogation score."""
    score = serializers.IntegerField(
        required=True,
        min_value=1,
        max_value=10,
        help_text="Interrogation score (1-10). Saved to detective_score or sergeant_score based on the caller's authorized group."
    )


class InterrogationCaptainApprovalSerializer(serializers.Serializer):
    """Serializer for captain/chief approval of an interrogation."""
    approve = serializers.BooleanField(
        required=True,
        help_text="Set to true to approve the interrogation."
    )
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Optional approval note recorded for the current approver (captain/chief)."
    )

    def validate_approve(self, value):
        if value is not True:
            raise serializers.ValidationError("approve must be true.")
        return value
