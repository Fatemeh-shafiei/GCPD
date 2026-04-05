from django.shortcuts import render
from .serializers import BoardSerializer, BoardItemSerializer, BoardItemConnectionSerializer
from .models import Board, BoardItem, BoardItemConnection
from rest_framework import viewsets
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status, permissions
from apps.accounts.permissions import HasPerm
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, extend_schema_view

# Create your views here.

User = get_user_model()

@extend_schema_view(
    list=extend_schema(
        tags=["board"],
        summary="List detective boards",
        description="Return investigation boards for cases where the authenticated detective is assigned.",
    ),
    retrieve=extend_schema(
        tags=["board"],
        summary="Get detective board",
        description="Retrieve a single investigation board for an accessible case.",
    ),
)
class BoardViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Boards. Only users with 'board.supervise_board' permission can access this endpoint.
    """
    permission_classes = [IsAuthenticated, HasPerm('board.supervise_board')]
    serializer_class = BoardSerializer
    def get_queryset(self):
        return Board.objects.filter(case__detective=self.request.user)

@extend_schema_view(
    list=extend_schema(
        tags=["board"],
        summary="List board items",
        description="Return the evidence, person, location, and custom items attached to a board.",
    ),
    create=extend_schema(
        tags=["board"],
        summary="Create board item",
        description="Create a new board item on the specified board and optionally link it to evidence or a user.",
    ),
)
class BoardItemListCreateAPIView(ListCreateAPIView):
    """
    View for listing and creating BoardItems. Only users with 'board.supervise_board' permission can access this endpoint. \
    item types are: evidence, person, location, other. If item type is 'other', description is required. \
    each board item can be linked to an evidence (id) and a user (id)
    """
    permission_classes = [IsAuthenticated, HasPerm('board.supervise_board')]
    serializer_class = BoardItemSerializer
    def get_queryset(self):
        board_id = self.kwargs['pk']
        if not Board.objects.filter(id=board_id, case__detective=self.request.user).exists():
            return BoardItem.objects.none()  # Return empty queryset if user doesn't have access to the board
        return BoardItem.objects.filter(board_id=board_id)

@extend_schema_view(
    retrieve=extend_schema(
        tags=["board"],
        summary="Get board item",
        description="Retrieve one item from the specified board.",
    ),
    update=extend_schema(
        tags=["board"],
        summary="Replace board item",
        description="Replace a board item's editable fields.",
    ),
    partial_update=extend_schema(
        tags=["board"],
        summary="Update board item",
        description="Partially update a board item's editable fields.",
    ),
    destroy=extend_schema(
        tags=["board"],
        summary="Delete board item",
        description="Delete a board item from the specified board.",
    ),
)
class BoardItemDetailAPIView(RetrieveUpdateDestroyAPIView):
    lookup_url_kwarg = 'item_pk'  # tells DRF to use item_pk from URL
    permission_classes = [IsAuthenticated, HasPerm('board.edit_access_board')]
    serializer_class = BoardItemSerializer
    def get_queryset(self):
        board_id = self.kwargs['pk']
        if not Board.objects.filter(id=board_id, case__detective=self.request.user).exists():
            return BoardItem.objects.none()
        return BoardItem.objects.filter(board_id=board_id)

@extend_schema_view(
    list=extend_schema(
        tags=["board"],
        summary="List board connections",
        description="Return connections between items on the specified detective board.",
    ),
    create=extend_schema(
        tags=["board"],
        summary="Create board connection",
        description="Create a relationship between two items on the specified detective board.",
    ),
    retrieve=extend_schema(
        tags=["board"],
        summary="Get board connection",
        description="Retrieve one connection between board items.",
    ),
    destroy=extend_schema(
        tags=["board"],
        summary="Delete board connection",
        description="Remove a relationship between two board items.",
    ),
)
class BoardItemConnectionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing connections between BoardItems. Only users with 'board.supervise_board' permission can access this endpoint.
    """
    lookup_url_kwarg = 'connection_pk'
    permission_classes = [IsAuthenticated, HasPerm('board.supervise_board')]
    serializer_class = BoardItemConnectionSerializer
    def get_queryset(self):
        board_id = self.kwargs['pk']
        if not Board.objects.filter(id=board_id, case__detective=self.request.user).exists():
            return BoardItemConnection.objects.none()
        return BoardItemConnection.objects.filter(board_id=board_id)
