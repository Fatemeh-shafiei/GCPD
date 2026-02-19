from django.urls import path
from .views import UserCreateView, LoginView

urlpatterns = [
    path('accounts/register/', UserCreateView.as_view(), name='user-register'),
    path('accounts/login/', LoginView.as_view(), name='user-login'),
    
]