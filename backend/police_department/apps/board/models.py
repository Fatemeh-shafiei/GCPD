from tkinter import CASCADE
from django.db import models
from django.conf import settings
from backend.police_department.apps.accounts import permissions
# Create your models here.
class Board(models.Model):
    detective = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="detective")

    # note = models.

    
    


    class Meta:
        permissions = [
            ('view_access_board'), ('Can view detective board'),
            ('edit_access_board'), ('Can edit detective board')
        ]

class Note(models.Model):
    title = models.CharField(max_length=128)
    context = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


