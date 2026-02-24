from django.urls import path
from .views import (
    EvidenceTypeListView,
    TestimonyListCreateView, TestimonyDetailView,
    BiologicalListCreateView, BiologicalDetailView,
    VehicleListCreateView, VehicleDetailView,
    IdentificationListCreateView, IdentificationDetailView,
    OtherEvidenceListCreateView, OtherEvidenceDetailView,
)

app_name = "evidence"

urlpatterns = [
    # Evidence types
    path('types/', EvidenceTypeListView.as_view(), name='evidence-types'),

    # Testimony evidence
    path('testimonies/', TestimonyListCreateView.as_view(), name='testimony-list-create'),
    path('testimonies/<int:pk>/', TestimonyDetailView.as_view(), name='testimony-detail'),

    # Biological evidence
    path('biological/', BiologicalListCreateView.as_view(), name='biological-list-create'),
    path('biological/<int:pk>/', BiologicalDetailView.as_view(), name='biological-detail'),

    # Vehicle evidence
    path('vehicles/', VehicleListCreateView.as_view(), name='vehicle-list-create'),
    path('vehicles/<int:pk>/', VehicleDetailView.as_view(), name='vehicle-detail'),

    # Identification evidence
    path('identifications/', IdentificationListCreateView.as_view(), name='identification-list-create'),
    path('identifications/<int:pk>/', IdentificationDetailView.as_view(), name='identification-detail'),

    # Other evidence
    path('other/', OtherEvidenceListCreateView.as_view(), name='other-evidence-list-create'),
    path('other/<int:pk>/', OtherEvidenceDetailView.as_view(), name='other-evidence-detail'),
]
