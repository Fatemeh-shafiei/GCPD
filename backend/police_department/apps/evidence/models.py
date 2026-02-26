# evidence/models.py
import os
import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


def _case_part(instance):
    # works for Evidence children (case_id), and EvidenceFile (evidence.case_id)
    case_id = getattr(instance, "case_id", None)
    if case_id is None and hasattr(instance, "evidence"):
        case_id = getattr(instance.evidence, "case_id", None)
    return f"case_{case_id}" if case_id else "case_unknown"


def evidence_upload_path(instance, filename):
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    unique = f"{uuid.uuid4()}.{ext}" if ext else uuid.uuid4().hex
    model = instance.__class__.__name__.lower()
    return f"evidence/{_case_part(instance)}/{model}/{unique}"


def image_upload_path(instance, filename):
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    unique = f"{uuid.uuid4()}.{ext}" if ext else uuid.uuid4().hex
    model = instance.__class__.__name__.lower()
    return f"evidence/{_case_part(instance)}/{model}/images/{unique}"

def validate_file_size_20mb(f):
    max_size = 20 * 1024 * 1024
    if f and f.size > max_size:
        raise ValidationError("File too large (max 20MB).")

class EvidenceAttachment(models.Model):
    class Kind(models.TextChoices):
        IMAGE = "image", "Image"
        VIDEO = "video", "Video"
        AUDIO = "audio", "Audio"
        DOCUMENT = "document", "Document"
        OTHER = "other", "Other"

    evidence = models.ForeignKey(
        "evidence.Evidence",
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.OTHER)
    file = models.FileField(
        upload_to=evidence_upload_path,
        validators=[validate_file_size_20mb],
    )
    caption = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
class EvidenceType(models.TextChoices):
    """Type of evidence for polymorphic handling."""
    TESTIMONY = "testimony", "Testimony"
    BIOLOGICAL = "biological", "Biological"
    VEHICLE = "vehicle", "Vehicle"
    IDENTIFICATION = "identification", "Identification"
    OTHER = "other", "Other"


class BaseEvidence(models.Model):
    # Case this evidence belongs to. Store case PK; when cases app is installed you can
    # add a ForeignKey to cases.Case and migrate, or resolve in app logic.
    case = models.ForeignKey(
        'cases.BaseCase',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="evidence_set",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    evidence_type = models.CharField(
        max_length=20,
        choices=EvidenceType.choices,
        db_index=True,
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evidence_verified",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    case_serial = models.CharField(max_length=100, blank=True)
    class Meta:
        abstract = True
        ordering = ["-created_at"]
        permissions = [('review_evidence', 'Can view evidence details'),
                       ('submit_evidence', 'Can submit evidence'),
                       ('authority_view_evidence', 'Can view evidence details'),
                       ('edit_delete_evidence', 'Can edit evidence')]

    def __str__(self):
        return f"{self.get_evidence_type_display()}: {self.title}"


class Evidence(BaseEvidence):

    class Meta(BaseEvidence.Meta):
        abstract = False
        db_table = "evidence_evidence"
        verbose_name = "Evidence"
        verbose_name_plural = "Evidence"


class Testimony(Evidence):
    """Witness or local testimony evidence."""
    witness = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="testimonies_given",
    )
    transcript = models.TextField(blank=True)
    # Audio/video recordings of testimony
    recording = models.FileField(
        upload_to=evidence_upload_path,
        blank=True,
        null=True,
        help_text="Audio or video recording of testimony"
    )
    # Supporting documents (e.g., signed statements)
    documents = models.FileField(
        upload_to=evidence_upload_path,
        blank=True,
        null=True,
        help_text="Supporting documents"
    )

    class Meta(Evidence.Meta):
        db_table = "evidence_testimony"
        verbose_name = "Testimony"
        verbose_name_plural = "Testimonies"

    def save(self, *args, **kwargs):
        self.evidence_type = EvidenceType.TESTIMONY
        super().save(*args, **kwargs)


class Biological(Evidence):
    """Forensic/biological evidence (blood, hair, fingerprint, DNA, etc.)."""
    class SampleType(models.TextChoices):
        BLOOD = "blood", "Blood"
        HAIR = "hair", "Hair"
        FINGERPRINT = "fingerprint", "Fingerprint"
        DNA = "dna", "DNA"
        OTHER = "other", "Other"

    sample_type = models.CharField(max_length=20, choices=SampleType.choices)
    # Photos of the biological sample
    photos = models.ImageField(
        upload_to=image_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validate_file_size_20mb,
        ],
        help_text="Photos of the biological sample",
    )
    
    lab_report = models.FileField(
        upload_to=evidence_upload_path,
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(["pdf", "doc", "docx", "txt"]),
            validate_file_size_20mb,
        ],
        help_text="Laboratory analysis report",
    )
    dna_result = models.TextField(blank=True)
    database_match = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="biological_evidence_matched",
    )
    coroner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="biological_evidence_coronered",
    )
    coroner_notes = models.TextField(blank=True, help_text="Additional notes added by coroner")

    class Meta(Evidence.Meta):
        db_table = "evidence_biological"
        verbose_name = "Biological evidence"
        verbose_name_plural = "Biological evidence"
        permissions = [('coroner_view_evidence', 'Can view biological evidence details')]

    def save(self, *args, **kwargs):
        self.evidence_type = EvidenceType.BIOLOGICAL
        super().save(*args, **kwargs)

    def assign_coroner(self, user):
        if not user.main_role.has_perm("evidence.coroner_view_evidence"):
            raise ValidationError("User does not have permission to assign coroner")
        self.coroner = user
        self.save(update_fields=["coroner"])
        return self

    def get_coroner(self):
        return self.coroner

class Vehicle(Evidence):
    """Vehicle-related evidence (plate or serial, model, color)."""
    number = models.CharField(max_length=100, help_text="License plate or chassis/serial number")
    is_license = models.BooleanField(
        default=True,
        help_text="True if number is a license plate; False if serial/chassis only",
    )
    model = models.CharField(max_length=120, blank=True)
    color = models.CharField(max_length=60, blank=True)
    # Photos of the vehicle
    photos = models.ImageField(
        upload_to=image_upload_path,
        blank=True,
        null=True,
        help_text="Photos of the vehicle"
    )
    # Additional images (damage, interior, etc.)
    additional_images = models.ImageField(
        upload_to=image_upload_path,
        blank=True,
        null=True,
        help_text="Additional images (damage, interior, etc.)"
    )
    # Registration documents
    registration_doc = models.FileField(
        upload_to=evidence_upload_path,
        blank=True,
        null=True,
        help_text="Vehicle registration document"
    )

    class Meta(Evidence.Meta):
        db_table = "evidence_vehicle"
        verbose_name = "Vehicle evidence"
        verbose_name_plural = "Vehicle evidence"

    def save(self, *args, **kwargs):
        self.evidence_type = EvidenceType.VEHICLE
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.is_license and not self.number.strip():
            raise ValidationError({"number": "License number is required when is_license is True."})


class Identification(Evidence):
    """Identification document evidence (national_id, passport, etc.) as key-value pairs."""
    class DocumentType(models.TextChoices):
        NATIONAL_ID = "national_id", "National ID"
        PASSPORT = "passport", "Passport"
        DRIVER_LICENSE = "driver_license", "Driver license"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="identification_evidence_owned",
    )
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    # Scanned copy of the document
    document_scan = models.FileField(
        upload_to=evidence_upload_path,
        blank=True,
        null=True,
        help_text="Scanned copy of the identification document"
    )
    # Photo of the document
    document_photo = models.ImageField(
        upload_to=image_upload_path,
        blank=True,
        null=True,
        help_text="Photo of the identification document"
    )
    key_values = models.JSONField(default=dict, blank=True, help_text="Document fields as key-value pairs")

    class Meta(Evidence.Meta):
        db_table = "evidence_identification"
        verbose_name = "Identification evidence"
        verbose_name_plural = "Identification evidence"

    def save(self, *args, **kwargs):
        self.evidence_type = EvidenceType.IDENTIFICATION
        super().save(*args, **kwargs)


class OtherEvidence(Evidence):
    def save(self, *args, **kwargs):
        if not self.evidence_type:
            self.evidence_type = EvidenceType.OTHER
        super().save(*args, **kwargs)
        