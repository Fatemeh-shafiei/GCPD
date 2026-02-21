from django.contrib import admin
from .models import Role, User
from django.contrib.auth.models import Group, Permission

# Register your models here.
admin.site.register(User)

from django.contrib.auth.forms import AdminPasswordChangeForm
from django.contrib.admin.widgets import FilteredSelectMultiple
from django import forms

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
    list_display = ["name", "is_active", "is_exclusive"]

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