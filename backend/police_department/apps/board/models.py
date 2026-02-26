from django.db import models
from django.conf import settings

class Board(models.Model):
    """Detective investigation board for organizing case information"""
    detective = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="detective_boards",
        limit_choices_to={'main_role__name__icontains': 'detective'}
    )
    
    sergeant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="supervised_boards",
        limit_choices_to={'main_role__name__icontains': 'sergeant'},
        null=True,
        blank=True
    )
    
    case = models.ForeignKey(
        'cases.BaseCase',
        on_delete=models.CASCADE,
        related_name="investigation_boards",
        null=True,
        blank=True
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    is_active = models.BooleanField(default=True)

    class Meta:
        permissions = [
            ('view_access_board', 'Can view detective board'),
            ('edit_access_board', 'Can edit detective board'),
            ('supervise_board', 'Can supervise detective board'),
        ]
        ordering = ['-updated_at']

    def __str__(self):
        return f"Board: {self.title} - Detective: {self.detective.username}"


class Note(models.Model):
    """Investigation notes for the detective board"""
    title = models.CharField(max_length=128)
    content = models.TextField()  # Changed from 'context' to 'content' (more standard)
    
    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="notes"
    )
    
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="authored_notes"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Note priority/importance
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    
    # Note categories
    CATEGORY_CHOICES = [
        ('observation', 'Observation'),
        ('hypothesis', 'Hypothesis'),
        ('evidence', 'Evidence Related'),
        ('witness', 'Witness Information'),
        ('suspect', 'Suspect Information'),
        ('timeline', 'Timeline'),
        ('other', 'Other'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='observation')
    
    is_pinned = models.BooleanField(default=False)

    class Meta:
        ordering = ['-is_pinned', '-updated_at']

    def __str__(self):
        return f"{self.title} - {self.board.title}"


class BoardItem(models.Model):
    """Items that can be added to the detective board (evidence, people, locations, etc.)"""
    
    ITEM_TYPE_CHOICES = [
        ('evidence', 'Evidence'),
        ('person', 'Person'),
        ('location', 'Location'),
        ('vehicle', 'Vehicle'),
        ('document', 'Document'),
        ('timeline_event', 'Timeline Event'),
        ('other', 'Other'),
    ]
    
    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="items"
    )
    
    item_type = models.CharField(max_length=20, choices=ITEM_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Generic foreign key fields for linking to actual objects
    # This allows linking to evidence, cases, users, etc.
    related_evidence = models.ForeignKey(
        'evidence.Evidence',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="board_items"
    )
    
    related_person = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="person_board_items"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="added_board_items"
    )

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.title} ({self.item_type}) - {self.board.title}"



class BoardItemConnection(models.Model):
    """Connections between items on the detective board"""
    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="item_connections"
    )
    
    from_item = models.ForeignKey(
        BoardItem,
        on_delete=models.CASCADE,
        related_name="outgoing_connections"
    )
    
    to_item = models.ForeignKey(
        BoardItem,
        on_delete=models.CASCADE,
        related_name="incoming_connections"
    )
    
    # Connection properties
    CONNECTION_TYPE_CHOICES = [
        ('related', 'Related'),
        ('leads_to', 'Leads To'),
        ('caused_by', 'Caused By'),
        ('witnessed_by', 'Witnessed By'),
        ('owned_by', 'Owned By'),
        ('located_at', 'Located At'),
        ('timeline', 'Timeline Sequence'),
        ('contradicts', 'Contradicts'),
        ('supports', 'Supports'),
        ('custom', 'Custom'),
    ]
    
    connection_type = models.CharField(max_length=20, choices=CONNECTION_TYPE_CHOICES, default='related')
    label = models.CharField(max_length=100, blank=True, help_text="Custom label for the connection")
    description = models.TextField(blank=True)
    
    # Visual properties for the connection line
    color = models.CharField(max_length=7, default='#000000')  # Hex color
    line_style = models.CharField(
        max_length=10,
        choices=[
            ('solid', 'Solid'),
            ('dashed', 'Dashed'),
            ('dotted', 'Dotted'),
        ],
        default='solid'
    )
    
    # Strength or confidence in the connection
    STRENGTH_CHOICES = [
        ('weak', 'Weak'),
        ('medium', 'Medium'),
        ('strong', 'Strong'),
        ('confirmed', 'Confirmed'),
    ]
    strength = models.CharField(max_length=10, choices=STRENGTH_CHOICES, default='medium')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_connections"
    )

    class Meta:
        # Prevent duplicate connections between same items
        unique_together = ['from_item', 'to_item', 'connection_type']
        ordering = ['created_at']

    def __str__(self):
        return f"{self.from_item.title} → {self.to_item.title} ({self.connection_type})"

    def clean(self):
        """Validate that items belong to the same board and connection is not self-referential"""
        from django.core.exceptions import ValidationError
        
        if self.from_item == self.to_item:
            raise ValidationError("Cannot create connection from item to itself")
        
        if self.from_item.board != self.to_item.board:
            raise ValidationError("Both items must belong to the same board")
        
        if self.board != self.from_item.board:
            raise ValidationError("Connection must belong to the same board as the items")