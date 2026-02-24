from django.urls import path
from .views import (
    EvidenceCreateView, EvidenceListByCaseView
)

app_name = "evidence"

urlpatterns = [
    path("", EvidenceCreateView.as_view(), name="create-evidence"),
    path("<int:case_id>", EvidenceListByCaseView.as_view(), name="evidence view"),


]
