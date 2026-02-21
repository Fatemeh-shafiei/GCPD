from rest_framework import serializers
from .models import Complaint
from apps.accounts.models import User


class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = ["complainant_national_id", "text", "location", "occurred_at"]
    
    def validate_complainant_national_ids(self, ids):
        # optional: ensure uniqueness + format
        ids = [x.strip() for x in ids]
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("Duplicate national_id in list.")
        if any(len(x) != 10 or not x.isdigit() for x in ids):
            raise serializers.ValidationError("Each national_id must be exactly 10 digits.")
        return ids
    
    def create(self, validated_data):
        complainant_ids = validated_data.pop("complainants")

        users = list(User.objects.filter(national_id__in=complainant_ids))
        found = {u.national_id for u in users}
        missing = [nid for nid in complainant_ids if nid not in found]
        if missing:
            raise serializers.ValidationError(
                {"complainants": f"Unknown national_id(s): {missing}"}
            )

        complaint = Complaint.objects.create(**validated_data)
        complaint.complainants.set(users)
        return complaint