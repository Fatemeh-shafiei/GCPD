from django.urls import path
from .views import (
    ComplaintCreateListView,
    ComplaintDetailView,
    AssignedComplaintListView,
    AssignedComplaintDetailView,
    ComplaintCadetReviewView,
    ComplaintOfficerReviewView,
    ComplaintResubmissionView,
)

urlpatterns = [
    # Create new complaint
    path("", ComplaintCreateListView.as_view(), name="complaint-create"),

    # Complaint detail (retrieve/update)
    path("<int:pk>/", ComplaintDetailView.as_view(), name="complaint-detail"),

    # Assigned complaints list (for both cadet and officer)
    path("assigned/", AssignedComplaintListView.as_view(), name="assigned-complaint-list"),

    # Assigned complaint detail (for both cadet and officer)
    path("assigned/<int:pk>/", AssignedComplaintDetailView.as_view(), name="assigned-complaint-detail"),

    # Cadet review (approve/return)
    path("<int:pk>/reviews/cadet/", ComplaintCadetReviewView.as_view(), name="complaint-cadet-review"),

    # Officer review (approve/return)
    path("<int:pk>/reviews/officer/", ComplaintOfficerReviewView.as_view(), name="complaint-officer-review"),

    # Complainant resubmit (after return)
    path("<int:pk>/resubmissions/", ComplaintResubmissionView.as_view(), name="complaint-resubmission"),
]