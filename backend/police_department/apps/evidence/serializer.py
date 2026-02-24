from rest_framework import serializers
from .models import (
    Testimony, Biological, Vehicle,
    Identification, OtherEvidence, EvidenceType
)
from apps.accounts.serializer import UserSerializer
from apps.accounts.models import User
from apps.cases.models import Case


class BaseEvidenceSerializer(serializers.ModelSerializer):
    """Base serializer for evidence with common fields."""
    recorded_by = UserSerializer(read_only=True)


    class Meta:
        abstract = True
        fields = [
            'id', 'case_serial', 'title', 'description', 'evidence_type',
            'recorded_by', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'recorded_by', 'created_at', 'updated_at', 'evidence_type']

    def validate_case_serial(self, value):
        """Validate case_serial exists."""
        if not Case.objects.filter(case_serial=value).exists():
            raise serializers.ValidationError("Case with this serial number does not exist.")
        return value

    def create(self, validated_data):
        case_serial = validated_data.pop('case_serial', None)
        if case_serial:
            validated_data['case'] = Case.objects.get(case_serial=case_serial)
        return super().create(validated_data)


class TestimonySerializer(BaseEvidenceSerializer):
    """Serializer for Testimony evidence submission."""
    witness = UserSerializer(read_only=True)
    witness_id = serializers.PrimaryKeyRelatedField(
        source='witness',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True
    )

    class Meta(BaseEvidenceSerializer.Meta):
        model = Testimony
        fields = BaseEvidenceSerializer.Meta.fields + [
            'witness', 'witness_id', 'transcript', 'media_files'
        ]


class BiologicalSerializer(BaseEvidenceSerializer):
    """Serializer for Biological evidence submission."""
    database_match = UserSerializer(read_only=True)
    coroner = UserSerializer(read_only=True)
    database_match_id = serializers.PrimaryKeyRelatedField(
        source='database_match',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True
    )
    coroner_id = serializers.PrimaryKeyRelatedField(
        source='coroner',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True
    )

    class Meta(BaseEvidenceSerializer.Meta):
        model = Biological
        fields = BaseEvidenceSerializer.Meta.fields + [
            'sample_type', 'images', 'dna_result',
            'database_match', 'database_match_id',
            'coroner', 'coroner_id'
        ]


class VehicleSerializer(BaseEvidenceSerializer):
    """Serializer for Vehicle evidence submission."""
    class Meta(BaseEvidenceSerializer.Meta):
        model = Vehicle
        fields = BaseEvidenceSerializer.Meta.fields + [
            'number', 'is_license', 'model', 'color', 'images'
        ]


class IdentificationSerializer(BaseEvidenceSerializer):
    """Serializer for Identification evidence submission."""
    owner = UserSerializer(read_only=True)
    owner_id = serializers.PrimaryKeyRelatedField(
        source='owner',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True
    )

    class Meta(BaseEvidenceSerializer.Meta):
        model = Identification
        fields = BaseEvidenceSerializer.Meta.fields + [
            'owner', 'owner_id', 'document_type', 'key_values'
        ]


class OtherEvidenceSerializer(BaseEvidenceSerializer):
    """Serializer for Other evidence submission."""
    class Meta(BaseEvidenceSerializer.Meta):
        model = OtherEvidence
        fields = BaseEvidenceSerializer.Meta.fields + ['files']


class EvidenceTypeSerializer(serializers.Serializer):
    """Serializer for listing evidence types."""
    value = serializers.CharField()
    label = serializers.CharField()
