# complaints/serializers.py
from rest_framework import serializers
from django.utils import timezone
from .models import Complaint
from apps.accounts.models import User
from django.db import transaction
from .services import get_random_cadet, get_random_officer
from drf_spectacular.utils import extend_schema_field

class ComplaintSerializer(serializers.ModelSerializer):
    # accept a list of national_ids to look up complainants
    complainant_national_ids = serializers.ListField(
        child=serializers.CharField(),
        write_only=True,
        required=False,
        default=list,
    )
    # Read-only display: submitter and assignees as username strings
    submitter = serializers.StringRelatedField(read_only=True)
    # List of complainants (read-only)
    complainants = serializers.StringRelatedField(many=True, read_only=True)
    # Rejection notes for display to complainant
    rejection_notes = serializers.SerializerMethodField()
    # Status display for user-friendly status indication
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = Complaint
        fields = [
            "id", "submitter", "text", "location", "status",
            "occurred_at", "complainant_national_ids", "complainants", "rejection_count",
            "rejection_notes", "status_display", "created_at",
        ]
        read_only_fields = [
            "id", "submitter", "status", "rejection_count", "rejection_notes", "status_display",
            "created_at", "complainants",
        ]

    @extend_schema_field(serializers.CharField(allow_blank=True))
    def get_rejection_notes(self, obj):
        """Return rejection notes for the complainant to see when resubmitting."""
        return obj.rejection_notes or ""

    @extend_schema_field(serializers.CharField())
    def get_status_display(self, obj):
        """
        Return a user-friendly status display indicating the complaint state.
        Shows whether complaint is pending, under review, returned, approved, etc.
        """
        status = obj.status
        
        # Map internal status codes to user-friendly messages
        status_map = {
            Complaint.Status.PENDING: "pending_review",
            Complaint.Status.UNDER_CADET_REVIEW: "under_review",
            Complaint.Status.RETURNED_TO_COMPLAINANT: "returned",
            Complaint.Status.UNDER_OFFICER_REVIEW: "under_review",
            Complaint.Status.CASE_CREATED: "approved",
            Complaint.Status.CLOSED: "closed",
            Complaint.Status.DISCARDED: "rejected",
        }
        
        return status_map.get(status, status)

    def validate_occurred_at(self, value):
        if value > timezone.now():
            raise serializers.ValidationError("occurred_at cannot be in the future.")
        return value

    def validate_text(self, value):
        if not value.strip():
            raise serializers.ValidationError("Complaint description cannot be empty.")
        return value

    def validate_complainant_national_ids(self, ids):
        if ids is None:
            return []
        ids = [x.strip() for x in ids]
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("Duplicate national IDs in list.")
        if any(len(x) != 10 or not x.isdigit() for x in ids):
            raise serializers.ValidationError("Each national ID must be exactly 10 digits.")
        return ids

    @transaction.atomic
    def create(self, validated_data):
        national_ids = validated_data.pop("complainant_national_ids", [])

        request = self.context.get("request")
        if request is None or request.user.is_anonymous:
            raise serializers.ValidationError("Authentication required.")

        submitter = request.user

        # Resolve complainants from national_ids first
        complainant_users = []
        if national_ids:
            users = list(User.objects.filter(national_id__in=national_ids))
            found = {u.national_id for u in users}
            missing = [nid for nid in national_ids if nid not in found]
            if missing:
                raise serializers.ValidationError(
                    {"complainant_national_ids": f"Unknown national IDs: {missing}"}
                )
            complainant_users = users

        # Build exclusion list: submitter + all complainants
        exclude_users = [submitter] + complainant_users

        # Get random cadet and officer, excluding submitter and complainants
        assigned_cadet = get_random_cadet(exclude_users=exclude_users)
        assigned_officer = get_random_officer(exclude_users=exclude_users)

        # Validate that cadet and officer were found
        errors = {}
        if assigned_cadet is None:
            errors["assigned_cadet"] = "No available cadets found to handle this complaint. Please contact support."
        if assigned_officer is None:
            errors["assigned_officer"] = "No available officers found to handle this complaint. Please contact support."

        if errors:
            raise serializers.ValidationError(errors)

        # Create complaint with all assignments
        complaint = Complaint.objects.create(
            submitter=submitter,
            assigned_cadet=assigned_cadet,
            assigned_officer=assigned_officer,
            **validated_data
        )

        # Set complainants
        if complainant_users:
            complaint.complainants.set(complainant_users)

        return complaint


class ComplaintCadetReviewSerializer(serializers.Serializer):
    """Serializer for cadet review actions."""
    action = serializers.ChoiceField(choices=["approve", "return"])
    rejection_note = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        action = attrs.get("action")
        rejection_note = attrs.get("rejection_note")

        if action == "return" and not rejection_note:
            raise serializers.ValidationError(
                {"rejection_note": "Rejection note is required when returning complaint."}
            )
        return attrs


class ComplaintOfficerReviewSerializer(serializers.Serializer):
    """Serializer for officer review actions."""
    action = serializers.ChoiceField(choices=["approve", "return"])
    rejection_note = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        action = attrs.get("action")
        rejection_note = attrs.get("rejection_note")

        if action == "return" and not rejection_note:
            raise serializers.ValidationError(
                {"rejection_note": "Rejection note is required when returning complaint."}
            )
        return attrs


class ComplaintResubmissionSerializer(serializers.ModelSerializer):
    """Serializer for complainant to resubmit/fix complaint after return."""
    rejection_notes = serializers.SerializerMethodField()

    class Meta:
        model = Complaint
        fields = ["text", "location", "occurred_at", "rejection_notes"]
        read_only_fields = ["rejection_notes"]

    def get_rejection_notes(self, obj):
        """Return rejection notes for the complainant to see when resubmitting."""
        return obj.rejection_notes

    def validate_occurred_at(self, value):
        if value > timezone.now():
            raise serializers.ValidationError("occurred_at cannot be in the future.")
        return value

    def validate_text(self, value):
        if not value.strip():
            raise serializers.ValidationError("Complaint description cannot be empty.")
        return value