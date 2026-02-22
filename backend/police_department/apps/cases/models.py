from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import models


class BaseCase(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    # status = 
    location = models.CharField(max_length=255)
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    detective = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cases_as_detective',
    )

    def assign_detective(self, user):
        if not user.has_perm('cases.can_be_detective'):
            raise ValidationError(
                f"User {user.username} does not have permission to be detective"
            )
        
        self.detective = user
        self.save(update_fields=['detective', 'updated_at'])
        return self
    
    def is_detective_valid(self):
        if self.detective:
            return self.detective.has_perm('cases.can_be_detective')
        return False
    
    sergeant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cases_as_sergeant',
    )

    def assign_sergeant(self, user):
        if not user.has_perm('cases.can_be_sergeant'):
            raise ValidationError(
                f"User {user.username} does not have permission to be sergeant"
            )
        self.sergeant = user
        self.save(update_fields=['sergeant', 'updated_at'])
        return self

    def is_sergeant_valid(self):
        if self.sergeant:
            return self.sergeant.has_perm('cases.can_be_sergeant')
        return False    
    
    # captain = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+')
    # resolved_at = models.DateTimeField(null=True, blank=True)
    # complainants = models.ManyToManyField(User, related_name='cases_as_complainant')
    
    class Meta:
        abstract = True
        permissions = [
            ("can_be_sergeant", "Can be assigned as sergeant to a case"),
            ("can_be_detective", "Can be assigned as detective to a case"),
            ("assign_detective", "Can assign detective to case"),
            ("approve_warrant", "Can approve warrant"),
            ("close_case", "Can close case"),
            ("view_all_cases", "Can view all cases"),
            ("approve_for_court", "Can approve case for court"),
        ]