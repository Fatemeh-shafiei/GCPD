from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.complaints.models import Complaint

#TODO: check validation in signal (for ?)

@receiver(post_save, sender=Complaint)
def create_case_from_approved_complaint(sender, instance, **kwargs):
    from .models import ComplaintCase 
    
    if instance.status == Complaint.Status.CASE_CREATED:
        if not hasattr(instance, 'case'):
            ComplaintCase.create_from_complaint(complaint=instance)