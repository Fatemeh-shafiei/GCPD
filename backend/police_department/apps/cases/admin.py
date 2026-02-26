from django.contrib import admin
from django.utils.html import format_html

from .models import ComplaintCase, CrimeSceneCase, Suspect, ComplainantRequest


class SuspectInline(admin.TabularInline):
    """
    Inline admin for suspects related to a case.
    """

    model = Suspect
    extra = 0
    fields = ("user", "status", "crime_level", "wanted_score", "created_at")
    readonly_fields = ("wanted_score", "created_at")
    raw_id_fields = ("user",)
    show_change_link = True


@admin.register(ComplaintCase)
class ComplaintCaseAdmin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    list_display = [
        "id",
        "title",
        "status",
        "captain",
        "detective",
        "is_public",
        "created_at",
    ]
    list_filter = ["status", "is_public", "created_at", "captain", "detective"]
    search_fields = ["title", "description", "complainants__username", "complainants__first_name", "complainants__last_name"]
    raw_id_fields = [
        "detective",
        "sergeant",
        "captain",
        "police_officer",
        "patrol_officer",
    ]
    filter_horizontal = ["complainants"]
    readonly_fields = ["created_at", "updated_at", "status_history"]
    list_editable = ["status", "is_public"]
    inlines = [SuspectInline]
    list_select_related = ["captain", "detective", "sergeant"]

    fieldsets = (
        (
            "Case Information",
            {
                "fields": (
                    "title",
                    "description",
                    "location",
                    "occurred_at",
                    "is_public",
                    "status",
                )
            },
        ),
        (
            "Assignments",
            {
                "fields": (
                    "captain",
                    "sergeant",
                    "detective",
                    "police_officer",
                    "patrol_officer",
                )
            },
        ),
        (
            "Complainants",
            {
                "fields": ("complainants",),
            },
        ),
        (
            "Tracking",
            {
                "fields": ("created_at", "updated_at", "status_history"),
            },
        ),
    )


@admin.register(CrimeSceneCase)
class CrimeSceneCaseAdmin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    list_display = [
        "id",
        "title",
        "status",
        "reporting_officer",
        "captain",
        "is_public",
        "created_at",
    ]
    list_filter = ["status", "is_public", "created_at", "reporting_officer"]
    search_fields = ["title", "description", "location", "reporting_officer__username"]
    raw_id_fields = [
        "detective",
        "sergeant",
        "captain",
        "police_officer",
        "patrol_officer",
        "reporting_officer",
    ]
    filter_horizontal = ["complainants"]
    readonly_fields = ["created_at", "updated_at", "status_history"]
    list_editable = ["status", "is_public"]
    inlines = [SuspectInline]
    list_select_related = ["reporting_officer", "captain", "detective", "sergeant"]

    fieldsets = (
        (
            "Crime Scene Information",
            {
                "fields": (
                    "title",
                    "description",
                    "location",
                    "occurred_at",
                    "reporting_officer",
                    "witnesses",
                    "is_public",
                    "status",
                )
            },
        ),
        (
            "Assignments",
            {
                "fields": (
                    "captain",
                    "sergeant",
                    "detective",
                    "police_officer",
                    "patrol_officer",
                )
            },
        ),
        (
            "Complainants",
            {
                "fields": ("complainants",),
            },
        ),
        (
            "Tracking",
            {
                "fields": ("created_at", "updated_at", "status_history"),
            },
        ),
    )


@admin.register(Suspect)
class SuspectAdmin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    list_display = [
        "id",
        "user",
        "case",
        "status",
        "crime_level",
        "wanted_score",
        "reward_amount_display",
        "created_at",
    ]
    list_filter = ["status", "crime_level", "created_at"]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "case__title",
        "notes",
    ]
    raw_id_fields = ["user", "case"]
    readonly_fields = [
        "created_at",
        "updated_at",
        "wanted_score",
        "status_history",
        "photo_preview",
    ]
    list_select_related = ["user", "case"]
    list_editable = ["status", "crime_level"]

    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="max-height: 100px;" />', obj.photo.url)
        return "No photo"

    photo_preview.short_description = "Photo Preview"

    def reward_amount_display(self, obj):
        if obj.wanted_score:
            return f"{obj.reward_amount:,} ریال"
        return "-"

    reward_amount_display.short_description = "Reward Amount"


@admin.register(ComplainantRequest)
class ComplainantRequestAdmin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    list_display = [
        "id",
        "requester",
        "case",
        "status",
        "assigned_cadet",
        "created_at",
        "reviewed_at",
    ]
    list_filter = ["status", "created_at", "reviewed_at"]
    search_fields = [
        "requester__username",
        "requester__first_name",
        "requester__last_name",
        "case__title",
        "reason",
    ]
    raw_id_fields = ["requester", "case", "assigned_cadet"]
    readonly_fields = ["created_at", "reviewed_at"]
    list_editable = ["status", "assigned_cadet"]
    list_select_related = ["requester", "assigned_cadet", "case"]

    fieldsets = (
        (
            "Request Information",
            {
                "fields": (
                    "case",
                    "requester",
                    "reason",
                    "status",
                    "assigned_cadet",
                )
            },
        ),
        (
            "Review",
            {
                "fields": (
                    "reviewed_at",
                    "rejection_reason",
                ),
            },
        ),
        (
            "Tracking",
            {
                "fields": ("created_at",),
            },
        ),
    )
