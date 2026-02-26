from django.urls import path
from .views import (
    EvidenceCreateView,
    EvidenceListByCaseView,
    EvidenceDetailUpdateDestroyView,
    CoronerAssignedEvidenceListView,
    CoronerEvidenceDetailView,
    EvidenceAttachmentUploadView,
)

app_name = "evidence"

urlpatterns = [
    path("", EvidenceCreateView.as_view(), name="create-evidence"),
    path("case/<int:case_id>/", EvidenceListByCaseView.as_view(), name="evidence-list"),
    path("<int:pk>/", EvidenceDetailUpdateDestroyView.as_view(), name="evidence-detail"),
    path("<int:pk>/attachments/", EvidenceAttachmentUploadView.as_view(), name='evidence-attachment'),

    # Coroner endpoints
    path("coroner/assigned/", CoronerAssignedEvidenceListView.as_view(), name="coroner-assigned"),
    path("coroner/<int:pk>/", CoronerEvidenceDetailView.as_view(), name="coroner-evidence-detail"),
]
