from rest_framework.permissions import BasePermission


def _is_judge(user) -> bool:
    return bool(user and user.is_authenticated and user.groups.filter(name__iexact="Judge").exists())


def _has_trial_dossier_perm(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, "main_role", None)
        and user.main_role.has_perm("trials.view_trial_dossier")
    )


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
        return _is_judge(user) and _has_trial_dossier_perm(user)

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
        return _is_judge(user) and _has_trial_dossier_perm(user)


class CanDecideTrialResult(BasePermission):
    """
    Judge trial-decision access.

    Requirements:
    - authenticated user in Judge group
    - role permission: `trials.decide_trial`
    - object-level: user must be assigned judge of the trial
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(
            _is_judge(user)
            and user
            and user.is_authenticated
            and getattr(user, "main_role", None)
            and user.main_role.has_perm("trials.decide_trial")
        )

    def has_object_permission(self, request, view, obj):
        return bool(obj and obj.judge_id == request.user.id)
