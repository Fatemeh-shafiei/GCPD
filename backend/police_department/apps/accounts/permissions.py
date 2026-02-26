from rest_framework.permissions import BasePermission


def HasPerm(required_perm: str):
    class _HasPerm(BasePermission):
        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and user.main_role.has_perm(required_perm))

        def has_object_permission(self, request, view, obj):
            user = request.user
            return bool(user and user.is_authenticated and user.main_role.has_perm(required_perm))

    return _HasPerm