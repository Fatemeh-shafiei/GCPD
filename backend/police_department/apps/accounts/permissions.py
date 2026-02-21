from rest_framework.permissions import BasePermission

# custom permission class to check if user has a specific permission
class HasPerm(BasePermission):
    def __init__(self, perm):
        self.perm = perm

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.has_perm(self.perm))