# complaints/services.py
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils import timezone
from django.contrib.auth import get_user_model
import random
from .models import Complaint

User = get_user_model()


def get_random_cadet(exclude_users=None):
    """
    Get a random cadet, excluding specified users.
    
    Args:
        exclude_users: List of User objects or user IDs to exclude from assignment.
                      Excludes submitter and users already assigned to other complaints.
    
    Returns:
        A random active cadet User object.
    
    Raises:
        ValidationError: If no available cadets are found.
    """
    cadets = User.objects.filter(
        main_role__name='Cadet',
        is_active=True
    )

    # Build exclusion list
    excluded_ids = set()
    
    # Add explicitly excluded users
    if exclude_users:
        for user in exclude_users:
            if hasattr(user, 'id'):
                excluded_ids.add(user.id)
            else:
                excluded_ids.add(user)
    
    # Exclude users already assigned as cadet to other complaints
    assigned_cadet_ids = Complaint.objects.filter(
        assigned_cadet__isnull=False
    ).values_list('assigned_cadet', flat=True)
    excluded_ids.update(assigned_cadet_ids)
    
    if excluded_ids:
        cadets = cadets.exclude(id__in=excluded_ids)

    if not cadets.exists():
        raise ValidationError("No available cadets found for assignment")

    return random.choice(list(cadets))


def get_random_officer(exclude_users=None):
    """
    Get a random officer (Detective or Sergeant), excluding specified users.
    
    Args:
        exclude_users: List of User objects or user IDs to exclude from assignment.
                      Excludes submitter and users already assigned to other complaints.
    
    Returns:
        A random active officer User object.
    
    Raises:
        ValidationError: If no available officers are found.
    """
    officers = User.objects.filter(
        main_role__name__in=['Police Officer', 'Sergeant'],
        is_active=True
    )

    # Build exclusion list
    excluded_ids = set()
    
    # Add explicitly excluded users
    if exclude_users:
        for user in exclude_users:
            if hasattr(user, 'id'):
                excluded_ids.add(user.id)
            else:
                excluded_ids.add(user)
    
    # Exclude users already assigned as officer to other complaints
    assigned_officer_ids = Complaint.objects.filter(
        assigned_officer__isnull=False
    ).values_list('assigned_officer', flat=True)
    excluded_ids.update(assigned_officer_ids)
    
    if excluded_ids:
        officers = officers.exclude(id__in=excluded_ids)

    if not officers.exists():
        raise ValidationError("No available officers found for assignment")

    return random.choice(list(officers))


def submit_complaint(complaint: Complaint, submitted_by) -> Complaint:
    """Complainant submits — moves PENDING → UNDER_CADET_REVIEW."""
    if complaint.submitter != submitted_by:
        raise PermissionDenied("Only the submitter can submit this complaint.")
    
    if complaint.rejection_count >= 3:
        complaint.transition_to(Complaint.Status.CLOSED)
        return complaint

    complaint.transition_to(Complaint.Status.UNDER_CADET_REVIEW)
    return complaint


def cadet_forward_to_officer(complaint: Complaint, cadet, assigned_officer) -> Complaint:
    """Cadet approves — moves UNDER_CADET_REVIEW → UNDER_OFFICER_REVIEW."""
    if complaint.assigned_cadet and complaint.assigned_cadet != cadet:
        raise PermissionDenied("You are not the assigned cadet for this complaint.")

    complaint.assigned_officer = assigned_officer
    complaint.assigned_cadet = cadet
    complaint.save(update_fields=["assigned_officer", "assigned_cadet", "updated_at"])
    complaint.transition_to(Complaint.Status.UNDER_OFFICER_REVIEW)
    return complaint


def cadet_return_to_complainant(complaint: Complaint, cadet, rejection_message: str) -> Complaint:
    """Cadet rejects — moves UNDER_CADET_REVIEW → RETURNED_TO_COMPLAINANT."""
    if not rejection_message.strip():
        raise ValidationError("A rejection message is required.")

    reasons = complaint.rejection_reasons or []
    reasons.append({
        "by": cadet.username,
        "message": rejection_message,
        "at": timezone.now().isoformat(),
    })
    complaint.rejection_reasons = reasons
    complaint.save(update_fields=["rejection_reasons", "updated_at"])
    complaint.transition_to(Complaint.Status.RETURNED_TO_COMPLAINANT)
    return complaint


def complainant_resubmit(complaint: Complaint, submitted_by) -> Complaint:
    """Complainant fixes and resubmits — RETURNED_TO_COMPLAINANT → UNDER_CADET_REVIEW."""
    if complaint.submitter != submitted_by:
        raise PermissionDenied("Only the original submitter can resubmit.")

    complaint.rejection_count += 1
    complaint.save(update_fields=["rejection_count", "updated_at"])

    if complaint.rejection_count >= 3:
        complaint.transition_to(Complaint.Status.CLOSED)
        return complaint

    complaint.transition_to(Complaint.Status.UNDER_CADET_REVIEW)
    return complaint


def officer_approve(complaint: Complaint, officer) -> Complaint:
    """Officer approves — UNDER_OFFICER_REVIEW → CASE_CREATED."""
    if complaint.assigned_officer and complaint.assigned_officer != officer:
        raise PermissionDenied("You are not the assigned officer for this complaint.")
    
    complaint.transition_to(Complaint.Status.CASE_CREATED)
    # hook: trigger case creation here or via signal
    return complaint


def officer_return_to_cadet(complaint: Complaint, officer, note: str) -> Complaint:
    """Officer rejects back to cadet — UNDER_OFFICER_REVIEW → UNDER_CADET_REVIEW."""
    reasons = complaint.rejection_reasons or []
    reasons.append({
        "by": officer.username,
        "role": "officer",
        "message": note,
        "at": timezone.now().isoformat(),
    })
    complaint.rejection_reasons = reasons
    complaint.save(update_fields=["rejection_reasons", "updated_at"])
    complaint.transition_to(Complaint.Status.UNDER_CADET_REVIEW)
    return complaint