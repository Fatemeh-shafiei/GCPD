from django.urls import path

from .views import (
    MyRewardListView,
    RewardReportCreateView,
    RewardReportDetailView,
    RewardReportReviewView,
    RewardValidationCreateView,
)


urlpatterns = [
    path("my/", MyRewardListView.as_view(), name="reward-my-list"),
    path("reports/", RewardReportCreateView.as_view(), name="reward-report-create"),
    path("reports/<int:pk>/", RewardReportDetailView.as_view(), name="reward-report-detail"),
    path("reports/<int:pk>/reviews/", RewardReportReviewView.as_view(), name="reward-report-reviews"),
    path("reward-validations/", RewardValidationCreateView.as_view(), name="reward-validation-create"),
]
