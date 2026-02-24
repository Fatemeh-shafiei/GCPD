from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class BaseCase(models.Model):
    
    """
    CRITICAL TODO 

    Add validation for complainant management workflow
        Need methods for:
            - add_complainant (with role-based permissions)
            - remove_complainant
    """

    """
    ENHANCEMENT TODO 

    Add case_number field for public identification
        Cases should have a human-readable number (e.g., "CASE-2025-0001")
        This is different from auto-increment ID

    
    """

    """
    OPTIONAL TODO 
    
    Add is_active flag for soft delete

    Add hard assign

    """

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True) 
    location = models.CharField(max_length=255)
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    detective = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_as_detective',
    )

    sergeant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_as_sergeant',
    ) 
    
    captain = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_as_captain',
    )

    complainants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='%(class)s_as_complainant',
        blank=True,
    )

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        UNDER_CAPTAIN_REVIEW = 'under_captain_review', 'Under Captain Review'
        INVESTIGATION_BY_DETECTIVE = 'investigation_by_detective', 'Investigation by Detective'
        SUSPECT_ASSIGNED = 'suspect_assigned', 'Suspect Assigned'
        INTERROGATION_STARTED = 'interrogation_started', 'Interrogation Started'
        REVIEW = 'review', 'Review'
        PRE_TRIAL_PREPARATION = 'pre_trial_preparation', 'Pre-trial Preparation'
        TRIAL_HELD = 'trial_held', 'Trial Held'
        CLOSED = 'closed', 'Closed'
    
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.CREATED,
        db_index=True,
        verbose_name="Case Status",
    )

    class CaseType(models.TextChoices):
        COMPLAINT = 'complaint', 'Complaint Case'
        CRIME_SCENE = 'crime_scene', 'Crime Scene Case'

    case_type = models.CharField(
        max_length=20,
        choices=CaseType.choices,
        verbose_name="Case Type"
    )

    status_history = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Status History",
        help_text="JSON array tracking all status changes with timestamps"
    )

    def assign_detective(self, user, assigned_by):        
        if not assigned_by or assigned_by != self.captain: # Optional: or has access to hard assign
            raise ValidationError("Only the case captain can assign a detective")
        
        if not user.has_perm('cases.can_be_detective'):
            raise ValidationError(f"User {user.username} is not qualified to be a detective")
        
        if self.status != self.Status.UNDER_CAPTAIN_REVIEW:
            raise ValidationError(f"Cannot assign detective in {self.status} status")

        self.detective = user
        self.save(update_fields=['detective', 'updated_at'])

        if self.sergeant:
            self.status = self.Status.INVESTIGATION_BY_DETECTIVE
            self.save(update_fields=['status', 'updated_at'])
    
        return self
    
    def assign_sergeant(self, user, assigned_by):        
        if not assigned_by or assigned_by != self.captain: # Optional: or has access to hard assign
            raise ValidationError("Only the case captain can assign a sergeant")
        
        if not user.has_perm('cases.can_be_sergeant'):
            raise ValidationError(f"User {user.username} is not qualified to be a sergeant")
        
        if self.status != self.Status.UNDER_CAPTAIN_REVIEW:
            raise ValidationError(f"Cannot assign sergeant in {self.status} status")
        
        self.sergeant = user
        self.save(update_fields=['sergeant', 'updated_at'])

        if self.detective:
            self.status = self.Status.INVESTIGATION_BY_DETECTIVE
            self.save(update_fields=['status', 'updated_at'])

        return self
    
    def assign_captain(self, user, assigned_by):        
        if not assigned_by or not assigned_by.has_perm('cases.assign_captain'):
            raise ValidationError("You don't have permission to assign a captain")
        
        if not user.has_perm('cases.can_be_captain'):
            raise ValidationError(f"User {user.username} is not qualified to be a captain")
        
        if self.status not in [self.Status.CREATED]:
            raise ValidationError(f"Cannot assign captain in {self.status} status")
        
        self.captain = user
        self.status = self.Status.UNDER_CAPTAIN_REVIEW
        self.save(update_fields=['captain', 'status', 'updated_at'])
        return self
    
    def update_detective(self, new_detective, updated_by):
        if not updated_by.has_perm('cases.assign_detective'):
            raise ValidationError("You don't have permission to change detective")
        
        if self.status not in [self.Status.INVESTIGATION_BY_DETECTIVE, self.Status.SUSPECT_ASSIGNED]:
            raise ValidationError(f"Cannot change detective in {self.status} status")
        
        self.detective = new_detective
        self.save(update_fields=['detective', 'updated_at'])
        return self


    def update_sergeant(self, new_sergeant, updated_by):
        if not updated_by.has_perm('cases.assign_sergeant'):
            raise ValidationError("You don't have permission to change sergeant")
        
        if self.status not in [self.Status.INVESTIGATION_BY_DETECTIVE, self.Status.SUSPECT_ASSIGNED]:
            raise ValidationError(f"Cannot change sergeant in {self.status} status")
        
        self.sergeant = new_sergeant
        self.save(update_fields=['sergeant', 'updated_at'])
        return self


    def update_captain(self, new_captain, updated_by):
        if not updated_by.has_perm('cases.assign_captain'):
            raise ValidationError("You don't have permission to change captain")
        
        if self.status in [self.Status.CLOSED, self.Status.PRE_TRIAL_PREPARATION, self.Status.TRIAL_HELD]:
            raise ValidationError(f"Cannot change captain in {self.status} status")
        
        self.captain = new_captain
        self.save(update_fields=['captain', 'updated_at'])
        return self
    
    def is_detective_valid(self):
        if self.detective:
            return self.detective.has_perm('cases.can_be_detective')
        return False
    
    def is_sergeant_valid(self):
        if self.sergeant:
            return self.sergeant.has_perm('cases.can_be_sergeant')
        return False
    
    def is_captain_valid(self):
        if self.captain:
            return self.captain.has_perm('cases.can_be_captain')
        return False

    class Meta:
        permissions = [
            ("can_be_detective", "Can be assigned as detective to a case"),
            ("can_be_sergeant", "Can be assigned as sergeant to a case"),
            ("can_be_captain", "Can be assigned as captain to a case"),
            ("assign_detective", "Can assign detective to case"),
            ("assign_sergeant", "Can assign sergeant to case"),
            ("assign_captain", "Can assign captain to case"),
            ("view_case_history", "Can view case status history"),
        ]

    def __str__(self):
        return f"Case {self.id}: {self.title} ({self.get_status_display()})"

    def add_status_history(self, old_status, new_status):
        history_entry = {
            'old_status': old_status,
            'new_status': new_status,
            'changed_at': timezone.now().isoformat(),
        }
        
        if not self.status_history:
            self.status_history = []
        
        self.status_history.append(history_entry)
    
    def get_status_history(self):
        if not self.status_history:
            return []
        
        history = []
        for entry in self.status_history:
            history.append({
                'from': entry.get('old_status'),
                'to': entry.get('new_status'),
                'at': entry.get('changed_at'),
            })
        return history

    def save(self, *args, **kwargs):
        if self.__class__ == BaseCase:
            raise ValidationError("Cannot create BaseCase directly. Use ComplaintCase or CrimeSceneCase.")
        
        if self.pk:
            try:
                old_instance = self.__class__.objects.get(pk=self.pk)
                if old_instance.status != self.status:
                    self.add_status_history(
                        old_status=old_instance.status,
                        new_status=self.status,
                    )
            except self.__class__.DoesNotExist:
                pass
        
        super().save(*args, **kwargs)
        

class ComplaintCase(BaseCase):

    complaint = models.OneToOneField(
        'complaints.Complaint',
        on_delete=models.PROTECT,
        related_name='case',
    )
    
    def __str__(self):
        return f"Complaint Case #{self.id}: {self.title}"  
    
    def save(self, *args, **kwargs):
        if not self.case_type:
            self.case_type = self.CaseType.COMPLAINT
        super().save(*args, **kwargs)

    @classmethod
    def create_from_complaint(cls, complaint):

        if complaint.status != complaint.Status.CASE_CREATED:
            raise ValidationError("Complaint must be in CASE_CREATED status")
        
        if hasattr(complaint, 'case'):
            raise ValidationError("This complaint already has a case")
        
        case = cls(
            complaint=complaint,
            title=f"Case from Complaint #{complaint.id}",
            description=complaint.text,
            location=complaint.location,
            occurred_at=complaint.occurred_at,
        )
        
        case.save()

        case.complainants.add(complaint.submitter)

        for complainant in complaint.complainants.all():
            case.complainants.add(complainant)   

        return case


class CrimeSceneCase(BaseCase):
    
    reporting_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reported_crime_scenes',
    )
    
    witnesses = models.JSONField(
        default=list,
        blank=True,
    )
    
    def save(self, *args, **kwargs):
        if not self.case_type:
            self.case_type = self.CaseType.CRIME_SCENE
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Crime Scene Case #{self.id}: {self.title}"
    
    class Meta:
        verbose_name = "Crime Scene Case"
        verbose_name_plural = "Crime Scene Cases"
        permissions = [
                ("approve_crime_scene", "Can approve crime scene case"), 
        ]




class Suspect(models.Model):
    
    class Status(models.TextChoices):
        UNDER_DETECTIVE_INVESTIGATION = 'under_detective_investigation', 'Under investigation by detective'
        INVESTIGATION_ACQUITTED = 'investigation_acquitted', 'Acquitted during investigation'
        UNDER_SERGEANT_REVIEW = 'under_sergeant_review', 'Under sergeant review'
        WANTED = 'wanted', 'Wanted'
        INTENSE_WANTED = 'intense_wanted', 'Intensely wanted'
        ARRESTED = 'arrested', 'Arrested'
        PENDING_INTERROGATION = 'pending_interrogation', 'Pending interrogation'
        INTERROGATION_ACQUITTED = 'interrogation_acquitted', 'Acquitted during interrogation'
        PRE_TRIAL = 'pre_trial', 'Pre-trial'
        TRIAL_ACQUITTED = 'trial_acquitted', 'Acquitted in trial'
        CONVICTED = 'convicted', 'Convicted'

    case = models.ForeignKey(
        BaseCase,
        on_delete=models.PROTECT,
        related_name='suspects',
        verbose_name="Case",
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='suspect_cases',
        verbose_name="User",
    )
    
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.UNDER_DETECTIVE_INVESTIGATION,
        verbose_name="Status",
    )

    status_history = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Status History",
        help_text="JSON array tracking all status changes with timestamps"
    )
        
    arrest_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Arrest Date",
        help_text="When the suspect was arrested"
    )
    
    crime_level = models.IntegerField(
        verbose_name="Criem Level",
        help_text="1-4 based on crime level"
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Additional notes about the suspect"
    )
    
    photo_url = models.URLField(
        blank=True,
        verbose_name="Photo URL",
        help_text="URL to suspect's photo"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Created At"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Updated At"
    )

    wanted_score = models.IntegerField(
        default=0,
        db_index=True,
        verbose_name="Wanted Score",
        help_text="Calculated score for wanted list (updated via signal)"
    )

    class Meta:
        verbose_name = "Suspect"
        verbose_name_plural = "Suspects"
        unique_together = ['case', 'user']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['wanted_score']),
            models.Index(fields=['crime_level']),
        ]
        permissions = [
            # View permissions
            ("view_suspects", "Can view suspects list"),
            ("view_suspect_details", "Can view suspect details"),
            ("view_suspect_history", "Can view suspect status history"),
            
            # Add/Edit permissions
            ("add_suspect_to_case", "Can add suspect to case"),
            ("edit_suspect_info", "Can edit suspect information"),
            
            # Status change permissions
            ("decide_investigation", "Can decide investigation outcome (acquit or send to sergeant)"),
            ("mark_suspect_wanted", "Can mark suspect as wanted"),
            ("mark_suspect_arrested", "Can mark suspect as arrested"),
            
        ]

    def __str__(self):
        return f"Suspect {self.user.username} in Case {self.case.id} ({self.status})"
    
    @property
    def reward_amount(self):
        return self.wanted_score * 20_000_000
    
    def update_wanted_status(self):
        if self.status == self.Status.WANTED:
            days_wanted = (timezone.now() - self.created_at).days
            if days_wanted >= 30:
                self.transition_to(self.Status.INTENSE_WANTED)


    def transition_to(self, new_status, **kwargs):
        valid_transitions = {
            self.Status.UNDER_DETECTIVE_INVESTIGATION: [self.Status.INVESTIGATION_ACQUITTED, self.Status.UNDER_SERGEANT_REVIEW],
            self.Status.INTERROGATION_ACQUITTED: [],    # Final state
            self.Status.UNDER_SERGEANT_REVIEW: [self.Status.UNDER_DETECTIVE_INVESTIGATION, self.Status.WANTED],
            self.Status.WANTED: [self.Status.INTENSE_WANTED, self.Status.ARRESTED],
            self.Status.INTENSE_WANTED: [self.Status.ARRESTED],
            self.Status.ARRESTED: [self.Status.PENDING_INTERROGATION],
            self.Status.PENDING_INTERROGATION: [self.Status.INTERROGATION_ACQUITTED, self.Status.PRE_TRIAL],
            self.Status.INTERROGATION_ACQUITTED: [],    # Final state
            self.Status.PRE_TRIAL: [],                  # Final state
            self.Status.TRIAL_ACQUITTED: [],            # Final state
            self.Status.CONVICTED: [],                  # Final state
        }
        
        if new_status not in valid_transitions.get(self.status, []):
            raise ValidationError(f"Cannot transition from {self.get_status_display()} to {dict(self.Status.choices)[new_status]}")
        
        self.add_status_history(
                        old_status=self.status,
                        new_status=new_status,

                    )

        self.status = new_status
        
        if new_status == self.Status.ARRESTED:
            self.arrest_date = timezone.now()

        self.save(update_fields=['status', 'updated_at'] + [k for k in kwargs if hasattr(self, k)])

        
        return self
    
    def add_status_history(self, old_status, new_status):
        history_entry = {
            'old_status': old_status,
            'new_status': new_status,
            'changed_at': timezone.now().isoformat(),
        }
        
        if not self.status_history:
            self.status_history = []
        
        self.status_history.append(history_entry)
        
    def get_status_history(self):
        if not self.status_history:
            return []
        
        history = []
        for entry in self.status_history:
            history.append({
                'from': entry.get('old_status'),
                'to': entry.get('new_status'),
                'at': entry.get('changed_at'),
                'by': entry.get('changed_by'),
                'notes': entry.get('notes', '')
            })
        return history


    def clean(self):
        if self.wanted_score < 0:
            raise ValidationError({'wanted_score': 'Wanted score cannot be negative'})
        
        if self.crime_level < 1 or self.crime_level > 4:
            raise ValidationError({'crime_level': 'Crime level must be between 1 and 4'})
        
        if self.arrest_date and self.arrest_date > timezone.now():
            raise ValidationError({'arrest_date': 'Arrest date cannot be in the future'})
        
        
    def save(self, *args, **kwargs):
        self.full_clean() 
        super().save(*args, **kwargs) 