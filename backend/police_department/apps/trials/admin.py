from django.contrib import admin
from django.db.models import Count

from apps.trials.models import Trial, TrialDecision


class TrialDecisionInline(admin.TabularInline):
    model = TrialDecision
    extra = 0
    fields = (
        "suspect",
        "verdict",
        "title",
        "description_preview",
        "decided_by",
        "decided_at",
        "created_at",
    )
    readonly_fields = ("description_preview", "decided_at", "created_at")
    raw_id_fields = ("suspect", "decided_by")
    show_change_link = True

    def description_preview(self, obj):
        if not obj.description:
            return "-"
        return (obj.description[:120] + "...") if len(obj.description) > 120 else obj.description

    description_preview.short_description = "Description"


@admin.register(Trial)
class TrialAdmin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    list_display = (
        "id",
        "case",
        "judge",
        "status",
        "scheduled_at",
        "started_at",
        "ended_at",
        "decisions_count",
        "created_at",
    )
    list_filter = ("status", "judge", "scheduled_at", "created_at")
    search_fields = (
        "id",
        "case__id",
        "case__title",
        "judge__username",
        "judge__national_id",
        "courtroom",
        "summary",
    )
    raw_id_fields = ("case", "judge")
    readonly_fields = ("created_at", "updated_at")
    list_select_related = ("case", "judge")
    ordering = ("-created_at",)
    inlines = [TrialDecisionInline]

    fieldsets = (
        (
            "Trial",
            {
                "fields": (
                    "case",
                    "judge",
                    "status",
                    "courtroom",
                    "summary",
                )
            },
        ),
        (
            "Schedule",
            {
                "fields": (
                    "scheduled_at",
                    "started_at",
                    "ended_at",
                )
            },
        ),
        (
            "Tracking",
            {
                "fields": ("created_at", "updated_at"),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("case", "judge")
            .annotate(_decisions_count=Count("decisions"))
        )

    def decisions_count(self, obj):
        return getattr(obj, "_decisions_count", 0)

    decisions_count.short_description = "Decisions"


@admin.register(TrialDecision)
class TrialDecisionAdmin(admin.ModelAdmin):
    date_hierarchy = "decided_at"
    list_display = (
        "id",
        "trial",
        "suspect",
        "verdict",
        "title",
        "decided_by",
        "decided_at",
        "created_at",
    )
    list_filter = ("verdict", "decided_at", "created_at")
    search_fields = (
        "id",
        "title",
        "description",
        "trial__id",
        "trial__case__title",
        "suspect__user__username",
        "suspect__user__national_id",
        "decided_by__username",
    )
    raw_id_fields = ("trial", "suspect", "decided_by")
    readonly_fields = ("decided_at", "created_at", "updated_at")
    list_select_related = ("trial", "suspect", "suspect__user", "decided_by")
    ordering = ("-created_at",)

    fieldsets = (
        (
            "Decision",
            {
                "fields": (
                    "trial",
                    "suspect",
                    "verdict",
                    "title",
                    "description",
                )
            },
        ),
        (
            "Decider",
            {
                "fields": (
                    "decided_by",
                    "decided_at",
                )
            },
        ),
        (
            "Tracking",
            {
                "fields": ("created_at", "updated_at"),
            },
        ),
    )
