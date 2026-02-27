from django.db.models import Q


def is_case_visible_to_user(case, user):
    """
    Check if a case is visible to the given user.
    
    A case is visible to users who are:
    - high-level supervisors (e.g. police chief) with `cases.view_all_case_details`
    - captain, sergeant, detective, police_officer, or patrol_officer on the case
    - a complainant on the case
    
    Args:
        case: A BaseCase instance to check
        user: The user to check visibility for
        
    Returns:
        bool: True if the case is visible to the user, False otherwise
    """
    # Chiefs / high-level roles with full case visibility can see all cases
    if (
        getattr(user, "main_role", None)
        and user.main_role.has_perm("cases.view_all_case_details")
    ):
        return True

    return (
        case.captain == user
        or case.sergeant == user
        or case.detective == user
        or case.police_officer == user
        or case.patrol_officer == user
        or case.complainants.filter(pk=user.pk).exists()
    )


def get_cases_visible_to_user(user):
    """
    Returns a queryset of cases visible to the given user.
    
    A case is visible to users who are:
    - high-level supervisors (e.g. police chief) with `cases.view_all_case_details`
    - captain, sergeant, detective, police_officer, or patrol_officer on the case
    - a complainant on the case
    
    Args:
        user: The user to get visible cases for
        
    Returns:
        QuerySet: A queryset of BaseCase instances visible to the user
    """
    from .models import BaseCase

    # Chiefs / high-level roles with full case visibility can see all cases
    if (
        getattr(user, "main_role", None)
        and user.main_role.has_perm("cases.view_all_case_details")
    ):
        return BaseCase.objects.all()

    return BaseCase.objects.filter(
        Q(captain=user)
        | Q(sergeant=user)
        | Q(detective=user)
        | Q(police_officer=user)
        | Q(patrol_officer=user)
        | Q(complainants=user)
    ).distinct()
