from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

class Board(models.Model):
    # board has a case, case has a detectie, detective is the author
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

    @property
    def detective(self):
        return self.case.detective if self.case else None

    @classmethod
    def create_for_case(cls, case):
        """Factory method to create a board for a given case"""
        if not case.detective:
            raise ValidationError("Case must have an assigned detective to create a board")
        if cls.objects.filter(case=case).exists():
            raise ValidationError("A board already exists for this case")
        board = cls.objects.create(
            case=case,
            title=f"{case.title} Investigation Board",
            description=f"Detective board for the case: {case.title}",
            is_active=True
        )
        return board

    def __str__(self):
        return f"Board: {self.title} - Detective: {self.detective.username}"


class BoardItem(models.Model):
    """Items that can be added to the detective board (evidence, people, locations, etc.)"""
    
    ITEM_TYPE_CHOICES = [
        ('evidence', 'Evidence'),
        ('person', 'Person'),
        ('location', 'Location'),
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

    def save(self, *args, **kwargs):
        if self.item_type == 'other' and not self.description:
            raise ValidationError("Description is required for 'Other' item type")
        super().save(*args, **kwargs)
    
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
        related_name="added_board_items",
        null=True,
        blank=True,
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
        
    description = models.TextField(blank=True)    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Prevent duplicate connections between same items
        unique_together = ['from_item', 'to_item']
        ordering = ['created_at']

    def __str__(self):
        return f"{self.from_item.title} → {self.to_item.title}"

    def clean(self):
        """Validate that items belong to the same board and connection is not self-referential"""
        from django.core.exceptions import ValidationError
        
        if self.from_item == self.to_item:
            raise ValidationError("Cannot create connection from item to itself")
        
        if self.from_item.board != self.to_item.board:
            raise ValidationError("Both items must belong to the same board")
        
        if self.board != self.from_item.board:
            raise ValidationError("Connection must belong to the same board as the items")