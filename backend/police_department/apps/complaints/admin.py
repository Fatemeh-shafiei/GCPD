from django.contrib import admin

from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "status",
        "submitter",
        "assigned_cadet",
        "assigned_officer",
        "rejection_count",
        "occurred_at",
        "created_at",
    )
    list_filter = ("status", "rejection_count", "occurred_at", "created_at")
    search_fields = (
        "id",
        "text",
        "location",
        "submitter__username",
        "submitter__national_id",
        "assigned_cadet__username",
        "assigned_officer__username",
    )
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("submitter", "assigned_cadet", "assigned_officer")
    filter_horizontal = ("complainants",)
    ordering = ("-created_at",)
