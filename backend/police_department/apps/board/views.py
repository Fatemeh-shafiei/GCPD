from django.shortcuts import render
from .serializers import BoardSerializer, BoardItemSerializer, BoardItemConnectionSerializer
from .models import Board, BoardItem, BoardItemConnection
from rest_framework import viewsets
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status, permissions
from apps.accounts.permissions import HasPerm
from django.contrib.auth import get_user_model

# Create your views here.

User = get_user_model()

class BoardViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Boards. Only users with 'board.supervise_board' permission can access this endpoint.
    """
    permission_classes = [IsAuthenticated, HasPerm('board.supervise_board')]
    serializer_class = BoardSerializer
    def get_queryset(self):
        return Board.objects.filter(case__detective=self.request.user)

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

class BoardItemDetailAPIView(RetrieveUpdateDestroyAPIView):
    lookup_url_kwarg = 'item_pk'  # tells DRF to use item_pk from URL
    permission_classes = [IsAuthenticated, HasPerm('board.edit_access_board')]
    serializer_class = BoardItemSerializer
    def get_queryset(self):
        board_id = self.kwargs['pk']
        if not Board.objects.filter(id=board_id, case__detective=self.request.user).exists():
            return BoardItem.objects.none()
        return BoardItem.objects.filter(board_id=board_id)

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

