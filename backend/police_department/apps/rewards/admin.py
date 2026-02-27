from django.contrib import admin

from .models import Report, Reward


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "status",
        "informant",
        "case",
        "suspect",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "created_at", "updated_at")
    search_fields = (
        "id",
        "informant__username",
        "informant__national_id",
        "case__id",
        "suspect__id",
        "description",
    )
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("informant", "case", "suspect")
    ordering = ("-created_at",)


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "report",
        "amount",
        "reward_code",
        "is_active",
        "validation_count",
        "last_validated_at",
        "created_at",
    )
    list_filter = ("is_active", "created_at", "last_validated_at")
    search_fields = (
        "id",
        "reward_code",
        "report__id",
        "informant_national_id_snapshot",
        "informant_name_snapshot",
    )
    readonly_fields = (
        "reward_code",
        "informant_national_id_snapshot",
        "informant_name_snapshot",
        "validation_count",
        "last_validated_at",
        "created_at",
        "updated_at",
    )
    raw_id_fields = ("report",)
    ordering = ("-created_at",)
