from django.urls import path
from .views import (
    PaymentCreateView,
    PaymentListView,
    PaymentDetailView,
    PaymentCallbackView,
    BailPaymentListView,
    FinePaymentListView,
    RewardPaymentListView,
    PaymentVerificationView,
    PaymentStatisticsView,
)

app_name = "payments"

urlpatterns = [
    # Payment CRUD
    path("", PaymentCreateView.as_view(), name="payment-create"),
    path("list/", PaymentListView.as_view(), name="payment-list"),
    path("<int:pk>/", PaymentDetailView.as_view(), name="payment-detail"),
    
    # Payment callback (from gateway)
    path("callback/", PaymentCallbackView.as_view(), name="payment-callback"),
    
    # Payment by type
    path("bail/", BailPaymentListView.as_view(), name="bail-payment-list"),
    path("fine/", FinePaymentListView.as_view(), name="fine-payment-list"),
    path("reward/", RewardPaymentListView.as_view(), name="reward-payment-list"),
    
    # Payment verification (for rewards)
    path("verify/", PaymentVerificationView.as_view(), name="payment-verify"),
    
    # Payment statistics
    path("stats/", PaymentStatisticsView.as_view(), name="payment-stats"),
]
