from django.contrib import admin
from .models import Evidence, Testimony, Biological, Vehicle, Identification, OtherEvidence


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "evidence_type", "case_id", "recorded_by", "created_at")
    list_filter = ("evidence_type",)
    search_fields = ("title", "description")


@admin.register(Testimony)
class TestimonyAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "witness", "case_id", "recorded_by", "created_at")
    list_filter = ("evidence_type",)
    search_fields = ("title", "transcript")


@admin.register(Biological)
class BiologicalAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "sample_type", "case_id", "recorded_by", "created_at")
    list_filter = ("evidence_type", "sample_type")


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "number", "is_license", "model", "case_id", "created_at")
    list_filter = ("evidence_type", "is_license")


@admin.register(Identification)
class IdentificationAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "document_type", "owner", "case_id", "created_at")
    list_filter = ("evidence_type", "document_type")


@admin.register(OtherEvidence)
class OtherEvidenceAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "case_id", "recorded_by", "created_at")
    list_filter = ("evidence_type",)
