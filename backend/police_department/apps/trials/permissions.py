from rest_framework.permissions import BasePermission


class CanViewTrialCaseDossier(BasePermission):
    """
    Judge dossier access.

    Requirements:
    - authenticated user
    - role permission: `trials.view_trial_dossier`
    - object-level: user must be the assigned judge for the trial
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "main_role", None)
            and user.main_role.has_perm("trials.view_trial_dossier")
        )

    def has_object_permission(self, request, view, obj):
        user = request.user
        return bool(obj and obj.judge_id == user.id)


class CanViewOwnTrials(BasePermission):
    """
    Judge trial-list access.

    Requirements:
    - authenticated user
    - role permission: `trials.view_trial_dossier`
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "main_role", None)
            and user.main_role.has_perm("trials.view_trial_dossier")
        )
