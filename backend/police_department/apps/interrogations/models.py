from django.db import models
from django.contrib.auth import get_user_model
from apps.cases.models import BaseCase
from django.core.validators import MinValueValidator, MaxValueValidator
User = get_user_model()
# Create your models here.



class Interrogation(models.Model):
    """
    Model representing an interrogation session. Each interrogation is linked to a specific case and may involve multiple officers and suspects.
    """
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        COMPLETED = 'completed', 'Completed'
        APPROVED = 'approved', 'Approved'
        CAPTAIN_REVIEW = 'captain_review', 'Captain Review'
        CHIEF_REVIEW = 'chief_review', 'Chief Review'

        
    suspect = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='interrogations_as_suspect')
    case = models.ForeignKey(BaseCase, on_delete=models.CASCADE, related_name='interrogations')
    date_time = models.DateTimeField()
    location = models.CharField(max_length=255)
    notes = models.TextField(blank=True)  
    captain_note = models.TextField(blank=True)
    chief_note = models.TextField(blank=True)
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    detective_score = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)])  
    sergeant_score = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)])
    
    def __str__(self):
        return f"Interrogation for Case {self.case.id} on {self.date_time.strftime('%Y-%m-%d %H:%M')}"
    
    class Meta:
        permissions = [
            ("score_interrogation", "Can score interrogation"),
            ("approve_interrogation", "Can approve interrogation"),
            ("review_interrogation", "Can review interrogation"),
        ]
