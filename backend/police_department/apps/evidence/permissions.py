# evidence/permissions.py
from rest_framework.permissions import BasePermission



class CanViewBiological(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if user.main_role.has_perm("evidence.officer_view_evidence"):
            return True

        return user.main_role.has_perm("evidence.coroner_view_evidence") and obj.coroner_id == user.id