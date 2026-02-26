from django.urls import path

from .views import (
    InterrogationViewSet,
    InterrogationScoreAPIView,
)


urlpatterns = [
    path('', InterrogationViewSet.as_view({'get': 'list'}), name='interrogation-list'),
    path('<int:pk>/', InterrogationViewSet.as_view({
        'get': 'retrieve',
        'patch': 'partial_update',
    }), name='interrogation-detail'),
    path('<int:pk>/score/', InterrogationScoreAPIView.as_view(), name='interrogation-score'),
]
