from django.urls import path
from .views import (
    EvidenceCreateView,
    EvidenceListByCaseView,
    EvidenceDetailUpdateDestroyView,
)

app_name = "evidence"

urlpatterns = [
    path("", EvidenceCreateView.as_view(), name="create-evidence"),
    path("case/<int:case_id>/", EvidenceListByCaseView.as_view(), name="evidence-list"),
    path("<int:pk>/", EvidenceDetailUpdateDestroyView.as_view(), name="evidence-detail"),
]
