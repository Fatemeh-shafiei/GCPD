from django.urls import path
from .views import (
    UserCreateView,
    LoginView,
    RefreshTokenView,
    ProfileView,
    ActiveUsersCountView,
    ActiveOfficersCountView,
    SolvedCasesCountView,
)

urlpatterns = [
    path('register/', UserCreateView.as_view(), name='user-register'),
    path('login/', LoginView.as_view(), name='user-login'),
    path('refresh/', RefreshTokenView.as_view(), name='token-refresh'),
    path('me/', ProfileView.as_view(), name='user-profile'),
    path('stats/active-users/', ActiveUsersCountView.as_view(), name='stats-active-users'),
    path('stats/active-officers/', ActiveOfficersCountView.as_view(), name='stats-active-officers'),
    path('stats/solved-cases/', SolvedCasesCountView.as_view(), name='stats-solved-cases'),
]
