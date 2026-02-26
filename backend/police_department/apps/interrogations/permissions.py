from rest_framework.permissions import BasePermission


def _is_in_group(user, group_name: str) -> bool:
    return bool(user and user.is_authenticated and user.groups.filter(name=group_name).exists())


def _can_review_all_interrogations(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, "main_role", None)
        and user.main_role.has_perm("interrogations.review_interrogation")
    )


def _is_assigned_detective(user, interrogation) -> bool:
    case = getattr(interrogation, "case", None)
    return bool(case and case.detective_id == user.id and _is_in_group(user, "Detective"))


def _is_assigned_sergeant(user, interrogation) -> bool:
    case = getattr(interrogation, "case", None)
    return bool(case and case.sergeant_id == user.id and _is_in_group(user, "Sergeant"))


def _is_captain_ready_for_review(user, interrogation) -> bool:
    case = getattr(interrogation, "case", None)
    return bool(
        case
        and case.captain_id == user.id
        and _is_in_group(user, "Captain")
        and getattr(interrogation, "status", None) in {
            interrogation.Status.CAPTAIN_REVIEW,
            interrogation.Status.CHIEF_REVIEW,
            interrogation.Status.APPROVED,
        }
    )


def _is_chief_post_captain_phase(user, interrogation) -> bool:
    return bool(
        user
        and user.is_authenticated
        and _is_in_group(user, "Chief")
        and getattr(interrogation, "status", None) in {
            interrogation.Status.CHIEF_REVIEW,
            interrogation.Status.APPROVED,
        }
    )


def _is_assigned_captain_can_approve(user, interrogation) -> bool:
    case = getattr(interrogation, "case", None)
    return bool(
        case
        and case.captain_id == user.id
        and _is_in_group(user, "Captain")
        and getattr(interrogation, "status", None) == interrogation.Status.CAPTAIN_REVIEW
    )


def _is_chief_can_approve(user, interrogation) -> bool:
    return bool(
        user
        and user.is_authenticated
        and _is_in_group(user, "Chief")
        and getattr(interrogation, "status", None) == interrogation.Status.CHIEF_REVIEW
    )


class InterrogationReadPermission(BasePermission):
    """
    Read access for interrogation resources.

    Access is allowed when the user:
    - has the global interrogation review permission, or
    - is the assigned detective for the case and belongs to Detective group, or
    - is the assigned sergeant for the case and belongs to Sergeant group.
    - is the assigned captain for the case in Captain group, and the interrogation
      is ready for captain review.
    - is in Chief group and the interrogation is in chief review/final approved phase.
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        return (
            _can_review_all_interrogations(user)
            or _is_assigned_detective(user, obj)
            or _is_assigned_sergeant(user, obj)
            or _is_captain_ready_for_review(user, obj)
            or _is_chief_post_captain_phase(user, obj)
        )


class InterrogationScorePermission(BasePermission):
    """
    Score access for interrogation resources.

    Only the assigned detective/sergeant may score, and the user must also belong
    to the matching Django group.
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return _is_in_group(user, "Detective") or _is_in_group(user, "Sergeant")

    def has_object_permission(self, request, view, obj):
        user = request.user
        return _is_assigned_detective(user, obj) or _is_assigned_sergeant(user, obj)


class InterrogationApprovalPermission(BasePermission):
    """
    Captain/Chief approval access for interrogation resources.

    - Captain: must be assigned case captain and status must be `captain_review`.
    - Chief: must be in Chief group and status must be `chief_review`.
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (_is_in_group(user, "Captain") or _is_in_group(user, "Chief"))
        )

    def has_object_permission(self, request, view, obj):
        user = request.user
        return _is_assigned_captain_can_approve(user, obj) or _is_chief_can_approve(user, obj)
