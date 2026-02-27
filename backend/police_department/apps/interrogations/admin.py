from django.contrib import admin

from .models import Interrogation


@admin.register(Interrogation)
class InterrogationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "status",
        "case",
        "suspect",
        "date_time",
        "location",
        "detective_score",
        "sergeant_score",
    )
    list_filter = ("status", "date_time")
    search_fields = (
        "id",
        "location",
        "notes",
        "case__title",
        "case__id",
        "suspect__username",
        "suspect__national_id",
    )
    readonly_fields = ()
    raw_id_fields = ("case", "suspect")
    ordering = ("-date_time",)
