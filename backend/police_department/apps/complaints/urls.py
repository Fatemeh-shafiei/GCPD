from django.urls import path
from .views import ComplaintCreateView

urlpatterns = [
    path("submit/", ComplaintCreateView.as_view(), name="complaint-create"),
]