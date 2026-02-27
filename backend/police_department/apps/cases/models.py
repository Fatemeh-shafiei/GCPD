import os
import uuid
from django.db import models
from django.db.models import Q
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.core.validators import FileExtensionValidator


# TODO: cannot transition if ... is null

class BaseCase(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    notes = models.TextField(blank=True)  
    location = models.CharField(max_length=255)
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    detective = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='%(class)s_as_detective',
    )

    sergeant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='%(class)s_as_sergeant',
    ) 
    
    captain = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='%(class)s_as_captain',
    )

    complainants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='%(class)s_as_complainant',
        blank=True,
    )

    police_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='%(class)s_as_police_officer',
        blank=True,
        null=True,
    )

    patrol_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='%(class)s_as_patrol_officer',
        blank=True,
        null=True,
    )

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        UNDER_CAPTAIN_REVIEW = 'under_captain_review', 'Under Captain Review'
        INVESTIGATION_BY_DETECTIVE = 'investigation_by_detective', 'Investigation by Detective'
        SUSPECT_ASSIGNED = 'suspect_assigned', 'Suspect Assigned'
        INTERROGATION_STARTED = 'interrogation_started', 'Interrogation Started'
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

    is_public = models.BooleanField(
        default=True,
        verbose_name="Is Public",
        help_text="If True, case information (title, description, id) is visible to the public"
    )

    def assign_police_officer(self, user, assigned_by):        
        if not assigned_by or assigned_by != self.detective:
            raise ValidationError("Only the case detective can assign a police officer")
        
        if not user.main_role.has_perm('cases.can_be_police_officer'):
            raise ValidationError(f"User {user.username} is not qualified to be a police officer")
    
        if self.status != self.Status.INVESTIGATION_BY_DETECTIVE:
            raise ValidationError(f"Cannot assign police officer in {self.status} status")
        
        self.police_officer = user
        self.save(update_fields=['police_officer', 'updated_at'])
        return self


    def assign_patrol_officer(self, user, assigned_by):        
        if not assigned_by or assigned_by != self.detective:
            raise ValidationError("Only the case detective can assign a patrol officer")
        
        if not user.main_role.has_perm('cases.can_be_patrol_officer'):
            raise ValidationError(f"User {user.username} is not qualified to be a patrol officer")
        
        if self.status != self.Status.INVESTIGATION_BY_DETECTIVE:
            raise ValidationError(f"Cannot assign patrol officer in {self.status} status")
        
        self.patrol_officer = user
        self.save(update_fields=['patrol_officer', 'updated_at'])
        return self


    def assign_detective(self, user, assigned_by):
        can_assign_detective = (
            assigned_by
            and (
                assigned_by == self.captain
                or assigned_by.main_role.has_perm("cases.assign_detective")
                or assigned_by.main_role.has_perm("cases.assign_captain")
            )
        )
        if not can_assign_detective:
            raise ValidationError("Only the case captain or chief can assign a detective")
        
        if not user.main_role.has_perm('cases.can_be_detective'):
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
        can_assign_sergeant = (
            assigned_by
            and (
                assigned_by == self.captain
                or assigned_by.main_role.has_perm("cases.assign_sergeant")
                or assigned_by.main_role.has_perm("cases.assign_captain")
            )
        )
        if not can_assign_sergeant:
            raise ValidationError("Only the case captain or chief can assign a sergeant")
        
        if not user.main_role.has_perm('cases.can_be_sergeant'):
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
        if not assigned_by or not assigned_by.main_role.has_perm('cases.assign_captain'):
            raise ValidationError("You don't have permission to assign a captain")
        
        if not user.main_role.has_perm('cases.can_be_captain'):
            raise ValidationError(f"User {user.username} is not qualified to be a captain")
        
        if self.status not in [self.Status.CREATED]:
            raise ValidationError(f"Cannot assign captain in {self.status} status")
        
        self.captain = user
        self.status = self.Status.UNDER_CAPTAIN_REVIEW
        self.save(update_fields=['captain', 'status', 'updated_at'])
        return self
    
    def update_detective(self, new_detective, updated_by):
        if not (
            updated_by.main_role.has_perm('cases.assign_detective')
            or updated_by.main_role.has_perm('cases.assign_captain')
            or updated_by == self.captain
        ):
            raise ValidationError("You don't have permission to change detective")
        
        if self.status not in [self.Status.INVESTIGATION_BY_DETECTIVE, self.Status.SUSPECT_ASSIGNED]:
            raise ValidationError(f"Cannot change detective in {self.status} status")
        
        self.detective = new_detective
        self.save(update_fields=['detective', 'updated_at'])
        return self


    def update_sergeant(self, new_sergeant, updated_by):
        if not (
            updated_by.main_role.has_perm('cases.assign_sergeant')
            or updated_by.main_role.has_perm('cases.assign_captain')
            or updated_by == self.captain
        ):
            raise ValidationError("You don't have permission to change sergeant")
        
        if self.status not in [self.Status.INVESTIGATION_BY_DETECTIVE, self.Status.SUSPECT_ASSIGNED]:
            raise ValidationError(f"Cannot change sergeant in {self.status} status")
        
        self.sergeant = new_sergeant
        self.save(update_fields=['sergeant', 'updated_at'])
        return self


    def update_captain(self, new_captain, updated_by):
        if not updated_by.main_role.has_perm('cases.assign_captain'):
            raise ValidationError("You don't have permission to change captain")
        
        if self.status in [self.Status.CLOSED, self.Status.PRE_TRIAL_PREPARATION, self.Status.TRIAL_HELD]:
            raise ValidationError(f"Cannot change captain in {self.status} status")
        
        self.captain = new_captain
        self.save(update_fields=['captain', 'updated_at'])
        return self
    
    def is_detective_valid(self):
        if self.detective:
            return self.detective.main_role.has_perm('cases.can_be_detective')
        return False
    
    def is_sergeant_valid(self):
        if self.sergeant:
            return self.sergeant.main_role.has_perm('cases.can_be_sergeant')
        return False
    
    def is_captain_valid(self):
        if self.captain:
            return self.captain.main_role.has_perm('cases.can_be_captain')
        return False
    
    def is_police_officer_valid(self):
        if self.police_officer:
            return self.police_officer.main_role.has_perm('cases.can_be_police_officer')
        return False

    def is_patrol_officer_valid(self):
        if self.patrol_officer:
            return self.patrol_officer.main_role.has_perm('cases.can_be_patrol_officer')
        return False
    
    def set_public(self, is_public, changed_by=None):
        if changed_by and not changed_by.main_role.has_perm('cases.change_case_public_status'):
            raise ValidationError("You don't have permission to change public status")
        
        self.is_public = is_public
        self.save(update_fields=['is_public', 'updated_at'])
        return self

    class Meta:
        permissions = [
            ("can_be_detective", "Can be assigned as detective to a case"),
            ("can_be_sergeant", "Can be assigned as sergeant to a case"),
            ("can_be_captain", "Can be assigned as captain to a case"),
            ("assign_detective", "Can assign detective to case"),
            ("assign_sergeant", "Can assign sergeant to case"),
            ("assign_captain", "Can assign captain to case"),
            ("view_case_history", "Can view case status history"),
            ("change_case_public_status", "Can change case public status"),
            ("can_be_police_officer", "Can be assigned as police officer"),
            ("can_be_patrol_officer", "Can be assigned as patrol officer"),
            ("view_all_case_details" , "View all case details")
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
            
        if not self.pk and not kwargs.get('force_insert'):
            raise ValidationError("Complaint Case can only be created via create_from_complaint method")
            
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
        
        case.save(force_insert=True)  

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

def suspect_photo_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    return os.path.join('suspects', filename)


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
        verbose_name="Crime Level",
        help_text="1-4 based on crime level"
    )
    
    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Additional notes about the suspect"
    )
    
    photo = models.ImageField(
        upload_to=suspect_photo_path,
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'gif']
            )
        ],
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
            ("view_suspect_history", "Can view suspect status history"),
            
            # Add/Edit permissions
            ("add_suspect_to_case", "Can add suspect to case"),
            ("edit_suspect_info", "Can edit suspect information"),
            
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


    def transition_to(self, new_status):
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
            # Update case status to INTERROGATION_STARTED on first arrest
            if self.case and self.case.status != BaseCase.Status.INTERROGATION_STARTED:
                BaseCase.objects.filter(pk=self.case.pk).update(
                    status=BaseCase.Status.INTERROGATION_STARTED,
                    updated_at=timezone.now()
                )

        self.save(update_fields=['status', 'arrest_date', 'updated_at'])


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
        self.clean() 
        super().save(*args, **kwargs) 


class ComplainantRequest(models.Model):

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    case = models.ForeignKey(
        BaseCase,  
        on_delete=models.CASCADE,
        related_name='complainant_requests',
        verbose_name="Case"
    )
    
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='complainant_requests',
        verbose_name="Requester"
    )
    
    reason = models.TextField(
        verbose_name="Reason",
        help_text="Why you should be added as complainant"
    )
    
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="Status"
    )
    
    assigned_cadet = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_complainant_requests',
        verbose_name="Assigned Cadet",
        help_text="Cadet reviewing this request"
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Reviewed At"
    )
    
    rejection_reason = models.TextField(
        blank=True,
        verbose_name="Rejection Reason"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Created At"
    )

    class Meta:
        verbose_name = "Complainant Request"
        verbose_name_plural = "Complainant Requests"
        permissions = [
            ("review_complainant_request", "Can review complainant requests"),
            ("view_all_complainant_requests", "View all complainant requests")
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"Request by {self.requester.username} for case {self.case.id}"

    def assign_to_cadet(self, cadet):
        if not cadet.main_role.has_perm('cases.review_complainant_request'):
            raise ValidationError("User does not have permission to review requests")
        self.assigned_cadet = cadet
        self.save(update_fields=['assigned_cadet'])

    def approve(self):
        if self.status != self.Status.PENDING:
            raise ValidationError("Only pending requests can be approved")
        
        self.case.complainants.add(self.requester)
        self.status = self.Status.APPROVED
        self.reviewed_at = timezone.now()
        self.save(update_fields=['status', 'reviewed_at'])

    def reject(self, reason):
        if self.status != self.Status.PENDING:
            raise ValidationError("Only pending requests can be rejected")
        
        self.status = self.Status.REJECTED
        self.reviewed_at = timezone.now()
        self.rejection_reason = reason
        self.save(update_fields=['status', 'reviewed_at', 'rejection_reason'])


    def clean(self):
        errors = {}
        if not self.pk:
            if not self.case.is_public:
                errors['case'] = "Cannot request to non-public case"
            
            if self.case.complainants.filter(id=self.requester.id).exists():
                errors['requester'] = "You are already a complainant in this case"
            
            existing = ComplainantRequest.objects.filter(
                case=self.case,
                requester=self.requester,
                status=self.Status.PENDING
            ).exclude(pk=self.pk).exists()
            
            if existing:
                errors['requester'] = "You already have a pending request for this case"
        
        if errors:
            raise ValidationError(errors)
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    @classmethod
    def create_request(cls, case, requester, reason):
        request = cls(
            case=case,
            requester=requester,
            reason=reason,
        )
        request.save()
        return request
