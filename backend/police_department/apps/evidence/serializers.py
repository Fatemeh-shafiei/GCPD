from django.db.models import Q
from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    Evidence,
    EvidenceAttachment,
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



class EvidenceAttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = EvidenceAttachment
        fields = ["id", "kind", "caption", "file_url", "created_at"]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return None
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url
    
class EvidenceDetailSerializer(serializers.ModelSerializer):
    def build_file_url(self, field):
        if not field:
            return None
        request = self.context.get("request")
        url = field.url
        return request.build_absolute_uri(url) if request else url
    details = serializers.SerializerMethodField()
    attachments = EvidenceAttachmentSerializer(many=True, read_only=True)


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
            "attachments",
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.DictField())
    def get_details(self, obj):
        request = self.context.get("request")
           # With multi-table inheritance, obj might already be a child instance
        # but often you query Evidence and need downcasting:
        # simplest: try attribute access via reverse one-to-one-like relation names
        # NOTE: these names depend on Django's inheritance; a child has parent ptr,
        # but parent doesn't get "biological" attr by default. So we detect using hasattr and query.

        # If you pass child objects (Biological/Testimony/...), isinstance checks work:
        bio = getattr(obj, "biological", None)
        if bio:
            return {
            "sample_type": bio.sample_type,
            "photos": self.build_file_url(bio.photos),
            "lab_report": self.build_file_url(bio.lab_report),
            "dna_result": bio.dna_result,
            "database_match": bio.database_match_id,
            "coroner": bio.coroner_id,
        }
        testimony = getattr(obj, "testimony", None)
        if testimony:
            return {
                "witness": testimony.witness_id,
                "transcript": testimony.transcript,
                "recording": self.build_file_url(testimony.recording),
                "documents": self.build_file_url(testimony.documents),
            }
        vehicle = getattr(obj, "vehicle", None)
        if vehicle:
            return {
                "number": vehicle.number,
                "is_license": vehicle.is_license,
                "model": vehicle.model,
                "color": vehicle.color,
                "photos": self.build_file_url(vehicle.photos),
                "additional_images": self.build_file_url(vehicle.additional_images),
                "registration_doc": self.build_file_url(vehicle.registration_doc),
            }
        identification = getattr(obj, "identification", None)
        if identification:
            return {
                "owner": identification.owner_id,
                "document_type": identification.document_type,
                "document_scan": self.build_file_url(identification.document_scan),
                "document_photo": self.build_file_url(identification.document_photo),
                "key_values": identification.key_values,
            }

        other = getattr(obj, "otherevidence", None)
        if other:
            return {}
        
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
    photos = serializers.ImageField(required=False, allow_null=True)
    lab_report = serializers.FileField(required=False, allow_null=True)

    # testimony
    witness_id = serializers.PrimaryKeyRelatedField(
        source="witness",
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    transcript = serializers.CharField(required=False, allow_blank=True)
    recording = serializers.FileField(required=False, allow_null=True)
    documents = serializers.FileField(required=False, allow_null=True)

    # vehicle
    number = serializers.CharField(required=False, allow_blank=False)
    is_license = serializers.BooleanField(required=False, default=True)
    model = serializers.CharField(required=False, allow_blank=True)
    color = serializers.CharField(required=False, allow_blank=True)
    vehicle_photos = serializers.ImageField(required=False, allow_null=True)
    vehicle_additional_images = serializers.ImageField(required=False, allow_null=True)
    registration_doc = serializers.FileField(required=False, allow_null=True)

    # identification
    owner_id = serializers.PrimaryKeyRelatedField(
        source="owner",
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    document_type = serializers.ChoiceField(choices=Identification.DocumentType.choices, required=False)
    document_scan = serializers.FileField(required=False, allow_null=True)
    document_photo = serializers.ImageField(required=False, allow_null=True)
    key_values = serializers.DictField(required=False, default=dict)

    COMMON_FIELDS = {"evidence_type", "case", "title", "description"}
    TYPE_FIELDS = {
        EvidenceType.BIOLOGICAL: {"sample_type", "photos", "lab_report"},
        EvidenceType.TESTIMONY: {"witness_id", "transcript", "recording", "documents"},
        EvidenceType.VEHICLE: {"number", "is_license", "model", "color", "vehicle_photos", "vehicle_additional_images", "registration_doc"},
        EvidenceType.IDENTIFICATION: {"owner_id", "document_type", "document_scan", "document_photo", "key_values"},
        EvidenceType.OTHER: set(),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return

        u = request.user
        # If authority: allow any case
        if u.main_role.has_perm("evidence.authority_view_evidence"):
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

        elif et == EvidenceType.TESTIMONY:
            # choose your strictness:
            # require at least transcript or witness or media
            if not attrs.get("witness") and not (attrs.get("transcript") or "").strip() and not attrs.get("recording") and not attrs.get("documents"):
                raise serializers.ValidationError({
                    "non_field_errors": ["Provide at least one of witness_id, transcript, recording, or documents for testimony."]
                })

        elif et == EvidenceType.VEHICLE:
            if not (attrs.get("number") or "").strip():
                raise serializers.ValidationError({"number": "number is required for vehicle evidence."})

        elif et == EvidenceType.IDENTIFICATION:
            if not attrs.get("document_type"):
                raise serializers.ValidationError({"document_type": "document_type is required for identification evidence."})

        elif et == EvidenceType.OTHER:
            # nothing extra required; title already required globally
            pass

        else:
            raise serializers.ValidationError({"evidence_type": "Unsupported evidence_type."})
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
                photos=validated_data.pop("photos", None),
                lab_report=validated_data.pop("lab_report", None),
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
                recording=validated_data.pop("recording", None),
                documents=validated_data.pop("documents", None),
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
                photos=validated_data.pop("vehicle_photos", None),
                additional_images=validated_data.pop("vehicle_additional_images", None),
                registration_doc=validated_data.pop("registration_doc", None),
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
                document_scan=validated_data.pop("document_scan", None),
                document_photo=validated_data.pop("document_photo", None),
                key_values=validated_data.pop("key_values", {}),
                recorded_by=user,
            )
            return obj

        if et == EvidenceType.OTHER:
            obj = OtherEvidence.objects.create(
                case=case,
                title=title,
                description=description,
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
            if not user.main_role.has_perm("evidence.authority_view_evidence"):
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
    photos_url = serializers.SerializerMethodField()
    lab_report_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Biological
        fields = [
            'id', 'case', 'case_title', 'case_location',
            'title', 'description', 'sample_type', 'photos', 'photos_url',
            'lab_report', 'lab_report_url',
            'dna_result', 'database_match', 'coroner', 'coroner_notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['case', 'created_at', 'updated_at', 'coroner', 'title', 'description']
    
    def get_photos_url(self, obj):
        request = self.context.get('request')
        if request and obj.photos:
            return request.build_absolute_uri(obj.photos.url)
        return None
    
    def get_lab_report_url(self, obj):
        request = self.context.get('request')
        if request and obj.lab_report:
            return request.build_absolute_uri(obj.lab_report.url)
        return None

    def validate(self, attrs):
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            user = request.user
            # Check if user is a coroner or has coroner permission
            if not user.main_role.has_perm("evidence.coroner_view_evidence"):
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
    
    class Meta:
        model = Biological
        fields = [
            'id', 'title', 'description', 'sample_type',
            'case', 'case_title', 'coroner', 'created_at', 'updated_at'
        ]