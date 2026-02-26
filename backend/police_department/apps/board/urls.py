from django.urls import path
from .views import BoardViewSet, BoardItemListCreateAPIView , BoardItemDetailAPIView, BoardItemConnectionViewSet



urlpatterns = [
    path('', BoardViewSet.as_view({'get': 'list'}), name='board-list'),
    path('<int:pk>/', BoardViewSet.as_view({'get': 'retrieve'}), name='board-detail'),
    path('<int:pk>/board-items/', BoardItemListCreateAPIView.as_view(), name='boarditem-list'),
    path('<int:pk>/board-items/<int:item_pk>/', BoardItemDetailAPIView.as_view(), name='boarditem-detail'),
    path('<int:pk>/connections/', BoardItemConnectionViewSet.as_view({'get': 'list', 'post': 'create'}), name='boarditemconnection-list'),
    path('<int:pk>/connections/<int:connection_pk>/', BoardItemConnectionViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'}), name='boarditemconnection-detail'),

]