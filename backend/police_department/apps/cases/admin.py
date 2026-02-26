from django.contrib import admin
from django.utils.html import format_html
from .models import ComplaintCase, CrimeSceneCase, Suspect, ComplainantRequest


@admin.register(ComplaintCase)
class ComplaintCaseAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'status', 'captain', 'detective', 'created_at']
    list_filter = ['status', 'is_public', 'created_at']
    search_fields = ['title', 'description']
    raw_id_fields = ['detective', 'sergeant', 'captain', 'police_officer', 'patrol_officer']
    filter_horizontal = ['complainants']
    readonly_fields = ['created_at', 'updated_at', 'status_history']


@admin.register(CrimeSceneCase)
class CrimeSceneCaseAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'status', 'reporting_officer', 'created_at']
    list_filter = ['status', 'is_public', 'created_at']
    search_fields = ['title', 'description']
    raw_id_fields = ['detective', 'sergeant', 'captain', 'police_officer', 'patrol_officer', 'reporting_officer']
    filter_horizontal = ['complainants']
    readonly_fields = ['created_at', 'updated_at', 'status_history']


@admin.register(Suspect)
class SuspectAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'case', 'status', 'crime_level', 'wanted_score', 'created_at']
    list_filter = ['status', 'crime_level', 'created_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'notes']
    raw_id_fields = ['user', 'case']
    readonly_fields = ['created_at', 'updated_at', 'wanted_score', 'status_history', 'photo_preview']
    
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="max-height: 100px;" />', obj.photo.url)
        return "No photo"
    photo_preview.short_description = "Photo Preview"


@admin.register(ComplainantRequest)
class ComplainantRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'requester', 'case', 'status', 'assigned_cadet', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['requester__username', 'reason']
    raw_id_fields = ['requester', 'case', 'assigned_cadet']
    readonly_fields = ['created_at', 'reviewed_at']