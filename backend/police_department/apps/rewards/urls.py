from django.urls import path

from .views import (
    RewardReportCreateView,
    RewardReportDetailView,
    RewardReportReviewView,
    RewardValidationCreateView,
)


urlpatterns = [
    path("reports/", RewardReportCreateView.as_view(), name="reward-report-create"),
    path("reports/<int:pk>/", RewardReportDetailView.as_view(), name="reward-report-detail"),
    path("reports/<int:pk>/reviews/", RewardReportReviewView.as_view(), name="reward-report-reviews"),
    path("reward-validations/", RewardValidationCreateView.as_view(), name="reward-validation-create"),
]
