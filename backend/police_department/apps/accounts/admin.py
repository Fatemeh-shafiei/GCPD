from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.contrib.auth.models import Group, Permission

from .models import Role, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "username",
        "email",
        "phone",
        "national_id",
        "main_role",
        "is_active",
        "is_staff",
        "is_superuser",
        "created_at",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "main_role", "created_at")
    search_fields = ("username", "email", "phone", "national_id", "first_name", "last_name")
    readonly_fields = ("created_at", "updated_at", "last_login")
    raw_id_fields = ("main_role",)
    ordering = ("-created_at",)

class RoleAdminForm(forms.ModelForm):
    permissions = forms.ModelMultipleChoiceField(
        queryset=Permission.objects.all(),
        required=False,
        widget=FilteredSelectMultiple("permissions", is_stacked=False),
        label="Permissions",
    )

    class Meta:
        model = Role
        exclude = ["group"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # pre-populate with the group's current permissions
        if self.instance.pk and self.instance.group:
            self.fields["permissions"].initial = self.instance.group.permissions.all()

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    form = RoleAdminForm
    list_display = ["name", "group", "is_active", "is_exclusive", "created_at", "updated_at"]
    list_filter = ["is_active", "is_exclusive", "created_at"]
    search_fields = ["name", "description", "group__name"]
    readonly_fields = ["created_at", "updated_at"]

    def save_model(self, request, obj, form, change):
        group, _ = Group.objects.get_or_create(name=obj.name)
        obj.group = group
        super().save_model(request, obj, form, change)
        # sync the permissions chosen in the form to the group
        group.permissions.set(form.cleaned_data["permissions"])

    def delete_model(self, request, obj):
        group = obj.group
        super().delete_model(request, obj)
        if group:
            group.delete()
