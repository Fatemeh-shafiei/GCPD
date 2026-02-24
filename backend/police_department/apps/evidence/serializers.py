from django.db.models import Q
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    Evidence,
    EvidenceType,
    Biological,
    Testimony,
    Vehicle,
    Identification,
    OtherEvidence,
)
from apps.cases.models import BaseCase
from apps.cases.utils import get_cases_visible_to_user, is_case_visible_to_user
from drf_spectacular.utils import extend_schema_field



# -----------------------
# Read serializer (detail)
# -----------------------
class EvidenceDetailSerializer(serializers.ModelSerializer):
    details = serializers.SerializerMethodField()

    class Meta:
        model = Evidence
        fields = [
            "id",
            "case_id",
            "title",
            "description",
            "evidence_type",
            "recorded_by",
            "created_at",
            "updated_at",
            "details",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.DictField())
    def get_details(self, obj):
           # With multi-table inheritance, obj might already be a child instance
        # but often you query Evidence and need downcasting:
        # simplest: try attribute access via reverse one-to-one-like relation names
        # NOTE: these names depend on Django's inheritance; a child has parent ptr,
        # but parent doesn't get "biological" attr by default. So we detect using hasattr and query.

        # If you pass child objects (Biological/Testimony/...), isinstance checks work:
        if isinstance(obj, Biological):
            return {
                "sample_type": obj.sample_type,
                "images": obj.images,
                "dna_result": obj.dna_result,
                "database_match": obj.database_match_id,
                "coroner": obj.coroner_id,
            }

        if isinstance(obj, Testimony):
            return {
                "witness": obj.witness_id,
                "transcript": obj.transcript,
                "media_files": obj.media_files,
            }

        if isinstance(obj, Vehicle):
            return {
                "number": obj.number,
                "is_license": obj.is_license,
                "model": obj.model,
                "color": obj.color,
                "images": obj.images,
            }

        if isinstance(obj, Identification):
            return {
                "owner": obj.owner_id,
                "document_type": obj.document_type,
                "key_values": obj.key_values,
            }

        if isinstance(obj, OtherEvidence):
            return {"files": obj.files}

        # If obj is a base Evidence instance, try to downcast by evidence_type:
        # (this uses one extra query; optimize in view with select_related if needed)
        et = getattr(obj, "evidence_type", None)

        if et == EvidenceType.BIOLOGICAL:
            child = Biological.objects.filter(pk=obj.pk).first()
            if child:
                return {
                    "sample_type": child.sample_type,
                    "images": child.images,
                    "dna_result": child.dna_result,
                    "database_match": child.database_match_id,
                    "coroner": child.coroner_id,
                }

        if et == EvidenceType.TESTIMONY:
            child = Testimony.objects.filter(pk=obj.pk).first()
            if child:
                return {
                    "witness": child.witness_id,
                    "transcript": child.transcript,
                    "media_files": child.media_files,
                }

        if et == EvidenceType.VEHICLE:
            child = Vehicle.objects.filter(pk=obj.pk).first()
            if child:
                return {
                    "number": child.number,
                    "is_license": child.is_license,
                    "model": child.model,
                    "color": child.color,
                    "images": child.images,
                }

        if et == EvidenceType.IDENTIFICATION:
            child = Identification.objects.filter(pk=obj.pk).first()
            if child:
                return {
                    "owner": child.owner_id,
                    "document_type": child.document_type,
                    "key_values": child.key_values,
                }

        if et == EvidenceType.OTHER:
            child = OtherEvidence.objects.filter(pk=obj.pk).first()
            if child:
                return {"files": child.files}

        return {}


# ------------------------
# Write serializer (create)
# ------------------------
class EvidenceCreateSerializer(serializers.Serializer):
    evidence_type = serializers.ChoiceField(choices=EvidenceType.choices)

    # common
    case = serializers.PrimaryKeyRelatedField(queryset=BaseCase.objects.all(), required=True)
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)

    # biological
    sample_type = serializers.ChoiceField(choices=Biological.SampleType.choices, required=False)
    images = serializers.ListField(child=serializers.CharField(), required=False, default=list)

    # testimony
    witness_id = serializers.PrimaryKeyRelatedField(
        source="witness",
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    transcript = serializers.CharField(required=False, allow_blank=True)
    media_files = serializers.ListField(child=serializers.CharField(), required=False, default=list)

    # vehicle
    number = serializers.CharField(required=False, allow_blank=False)
    is_license = serializers.BooleanField(required=False, default=True)
    model = serializers.CharField(required=False, allow_blank=True)
    color = serializers.CharField(required=False, allow_blank=True)
    vehicle_images = serializers.ListField(child=serializers.CharField(), required=False, default=list)

    # identification
    owner_id = serializers.PrimaryKeyRelatedField(
        source="owner",
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    document_type = serializers.ChoiceField(choices=Identification.DocumentType.choices, required=False)
    key_values = serializers.DictField(required=False, default=dict)

    # other
    files = serializers.ListField(child=serializers.CharField(), required=False, default=list)

    COMMON_FIELDS = {"evidence_type", "case", "title", "description"}
    TYPE_FIELDS = {
        EvidenceType.BIOLOGICAL: {"sample_type", "images"},
        EvidenceType.TESTIMONY: {"witness_id", "transcript", "media_files"},
        EvidenceType.VEHICLE: {"number", "is_license", "model", "color", "vehicle_images"},
        EvidenceType.IDENTIFICATION: {"owner_id", "document_type", "key_values"},
        EvidenceType.OTHER: {"files"},
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return

        u = request.user
        # If authority: allow any case
        if u.has_perm("evidence.authority_view_evidence"):
            self.fields["case"].queryset = BaseCase.objects.all()
            return

        # Otherwise restrict to cases the user is related to
        self.fields["case"].queryset = BaseCase.objects.filter(
            Q(captain=u) |
            Q(sergeant=u) |
            Q(detective=u) |
            Q(police_officer=u) |
            Q(patrol_officer=u) |
            Q(complainants=u)
        ).distinct()

    def validate(self, attrs):
        request = self.context["request"]
        et = attrs.get("evidence_type")

        # 1) Reject extra fields not allowed for this evidence_type (strict)
        incoming = set(request.data.keys())
        allowed = self.COMMON_FIELDS | self.TYPE_FIELDS.get(et, set())
        extras = incoming - allowed
        if extras:
            raise serializers.ValidationError({
                "non_field_errors": [f"Not allowed for {et}: {', '.join(sorted(extras))}"]
            })

        # 2) Required base
        if not attrs.get("title", "").strip():
            raise serializers.ValidationError({"title": "title is required."})

        # 3) Type-specific required fields
        if et == EvidenceType.BIOLOGICAL:
            if not attrs.get("sample_type"):
                raise serializers.ValidationError({"sample_type": "sample_type is required for biological evidence."})
            # optional: require at least one image
            if len(attrs.get("images") or []) < 1:
                raise serializers.ValidationError({"images": "At least one image is required for biological evidence."})

        elif et == EvidenceType.TESTIMONY:
            # choose your strictness:
            # require at least transcript or witness or media
            if not attrs.get("witness") and not (attrs.get("transcript") or "").strip() and len(attrs.get("media_files") or []) == 0:
                raise serializers.ValidationError({
                    "non_field_errors": ["Provide at least one of witness_id, transcript, or media_files for testimony."]
                })

        elif et == EvidenceType.VEHICLE:
            if not (attrs.get("number") or "").strip():
                raise serializers.ValidationError({"number": "number is required for vehicle evidence."})

        elif et == EvidenceType.IDENTIFICATION:
            if not attrs.get("document_type"):
                raise serializers.ValidationError({"document_type": "document_type is required for identification evidence."})

        elif et == EvidenceType.OTHER:
            if len(attrs.get("files") or []) < 1:
                raise serializers.ValidationError({"files": "At least one file is required for other evidence."})

        else:
            raise serializers.ValidationError({"evidence_type": "Unsupported evidence_type."})

        # 4) Optional: restrict who can set witness/owner
        # (remove these if you don't need them)
        if et == EvidenceType.TESTIMONY and attrs.get("witness") is not None:
            if not request.user.has_perm("evidence.set_witness"):
                raise serializers.ValidationError({"witness_id": "You don't have permission to set witness_id."})

        if et == EvidenceType.IDENTIFICATION and attrs.get("owner") is not None:
            if not request.user.has_perm("evidence.set_owner"):
                raise serializers.ValidationError({"owner_id": "You don't have permission to set owner_id."})

        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user

        et = validated_data.pop("evidence_type")

        case = validated_data.pop("case")

        title = validated_data.pop("title")
        description = validated_data.pop("description", "")

        # Create the correct child row. Child.save() enforces evidence_type.

        if et == EvidenceType.BIOLOGICAL:
            obj = Biological.objects.create(
                case=case,
                title=title,
                description=description,
                sample_type=validated_data.pop("sample_type"),
                images=validated_data.pop("images", []),
                recorded_by=user,
            )
            return obj  # child instance

        if et == EvidenceType.TESTIMONY:
            obj = Testimony.objects.create(
                case=case,
                title=title,
                description=description,
                witness=validated_data.pop("witness", None),
                transcript=validated_data.pop("transcript", ""),
                media_files=validated_data.pop("media_files", []),
                recorded_by=user,
            )
            return obj

        if et == EvidenceType.VEHICLE:
            obj = Vehicle.objects.create(
                case=case,
                title=title,
                description=description,
                number=validated_data.pop("number"),
                is_license=validated_data.pop("is_license", True),
                model=validated_data.pop("model", ""),
                color=validated_data.pop("color", ""),
                images=validated_data.pop("vehicle_images", []),
                recorded_by=user,
            )
            return obj

        if et == EvidenceType.IDENTIFICATION:
            obj = Identification.objects.create(
                case=case,
                title=title,
                description=description,
                owner=validated_data.pop("owner", None),
                document_type=validated_data.pop("document_type"),
                key_values=validated_data.pop("key_values", {}),
                recorded_by=user,
            )
            return obj

        if et == EvidenceType.OTHER:
            obj = OtherEvidence.objects.create(
                case=case,
                title=title,
                description=description,
                files=validated_data.pop("files", []),
                recorded_by=user,
            )
            return obj

        raise serializers.ValidationError({"evidence_type": "Unsupported evidence_type."})


# ------------------------
# Update serializer (PATCH/PUT)
# ------------------------
class EvidenceUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating evidence.
    Only allows updating common fields (title, description).
    Type-specific fields should be updated via their respective serializers.
    """
    class Meta:
        model = Evidence
        fields = ["title", "description"]

    def validate(self, attrs):
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            user = request.user
            # Only users with authority or those related to the case can update
            if not user.has_perm("evidence.authority_view_evidence"):
                if self.instance and self.instance.case:
                    from apps.cases.utils import get_cases_visible_to_user
                    visible_cases = get_cases_visible_to_user(user)
                    if not visible_cases.filter(pk=self.instance.case.pk).exists():
                        raise serializers.ValidationError(
                            "You don't have permission to update this evidence."
                        )
        return attrs


# ------------------------
# Delete serializer (placeholder for permission checks)
# ------------------------
class EvidenceDeleteSerializer(serializers.Serializer):
    """
    Placeholder serializer for delete operations.
    Permission checks are handled in the view.
    """
    pass


# ------------------------
# Coroner serializer for biological evidence
# ------------------------
class CoronerBiologicalEvidenceSerializer(serializers.ModelSerializer):
    """
    Serializer for coroner to view and update biological evidence.
    Allows updating coroner_notes and other biological-specific fields.
    """
    case_title = serializers.CharField(source='case.title', read_only=True)
    case_location = serializers.CharField(source='case.location', read_only=True)
    
    class Meta:
        model = Biological
        fields = [
            'id', 'case', 'case_title', 'case_location',
            'title', 'description', 'sample_type', 'images',
            'dna_result', 'database_match', 'coroner', 'coroner_notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['case', 'created_at', 'updated_at', 'coroner', 'title', 'description']

    def validate(self, attrs):
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            user = request.user
            # Check if user is a coroner or has coroner permission
            if not user.has_perm("evidence.coroner_view_evidence"):
                raise serializers.ValidationError(
                    "You don't have permission to update biological evidence as a coroner."
                )
        return attrs


# ------------------------
# Coroner's assigned evidence list serializer
# ------------------------
class CoronerAssignedEvidenceSerializer(serializers.ModelSerializer):
    """
    Serializer for listing biological evidence assigned to a coroner.
    """
    case_title = serializers.CharField(source='case.title', read_only=True)
    sample_type_display = serializers.CharField(source='get_sample_type_display', read_only=True)
    
    class Meta:
        model = Biological
        fields = [
            'id', 'title', 'description', 'sample_type', 'sample_type_display',
            'case', 'case_title', 'coroner', 'created_at', 'updated_at'
        ]


class BiologicalEvidenceApproveSerializer(serializers.ModelSerializer):

    class Meta:
        model = Biological
        fields = ['title', 'description', '']