from rest_framework.permissions import BasePermission


def HasPerm(required_perm: str):
    class _HasPerm(BasePermission):
        @staticmethod
        def _has_required_permission(user) -> bool:
            if not user or not user.is_authenticated:
                return False
            if user.is_superuser:
                return True
            role = getattr(user, "main_role", None)
            return bool(role and role.has_perm(required_perm))

        def has_permission(self, request, view):
            return self._has_required_permission(request.user)

        def has_object_permission(self, request, view, obj):
            return self._has_required_permission(request.user)

    return _HasPerm


def HasStaffOrPerm(required_perm: str):
    class _HasStaffOrPerm(BasePermission):
        @staticmethod
        def _has_required_permission(user) -> bool:
            if not user or not user.is_authenticated:
                return False
            if user.is_superuser or user.is_staff:
                return True
            role = getattr(user, "main_role", None)
            return bool(role and role.has_perm(required_perm))

        def has_permission(self, request, view):
            return self._has_required_permission(request.user)

        def has_object_permission(self, request, view, obj):
            return self._has_required_permission(request.user)

    return _HasStaffOrPerm
