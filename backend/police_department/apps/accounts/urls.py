from django.urls import path
from .views import (
    UserCreateView,
    LoginView,
    RefreshTokenView,
    ProfileView,
    ActiveUsersCountView,
    ActiveStaffCountView,
    SolvedCasesCountView,
    UserRoleManagementListView,
    UserRoleManagementUpdateView,
    RoleListView,
    RoleCreateView,
    RoleDetailView,
    RoleUpdateView,
    RoleDeleteView,
    AvailablePermissionsView,
    AvailableRolesView,
    RolePermissionsListView,
    RolePermissionsDetailView,
)

urlpatterns = [
    # User authentication
    path('register/', UserCreateView.as_view(), name='user-register'),
    path('login/', LoginView.as_view(), name='user-login'),
    path('refresh/', RefreshTokenView.as_view(), name='token-refresh'),
    path('me/', ProfileView.as_view(), name='user-profile'),
    
    # Statistics
    path('stats/active-users/', ActiveUsersCountView.as_view(), name='stats-active-users'),
    path('stats/active-staff/', ActiveStaffCountView.as_view(), name='stats-active-staff'),
    path('stats/solved-cases/', SolvedCasesCountView.as_view(), name='stats-solved-cases'),

    # User role management
    path('users/', UserRoleManagementListView.as_view(), name='user-role-management-list'),
    path('users/<int:pk>/role/', UserRoleManagementUpdateView.as_view(), name='user-role-management-update'),

    # Role Management (CRUD)
    path('roles/', RoleListView.as_view(), name='role-list'),
    path('roles/create/', RoleCreateView.as_view(), name='role-create'),
    path('roles/<int:pk>/', RoleDetailView.as_view(), name='role-detail'),
    path('roles/<int:pk>/permissions/', RolePermissionsDetailView.as_view(), name='role-permissions'),
    path('roles/<int:pk>/update/', RoleUpdateView.as_view(), name='role-update'),
    path('roles/<int:pk>/delete/', RoleDeleteView.as_view(), name='role-delete'),
    
    # Available permissions and roles
    path('roles/permissions/', AvailablePermissionsView.as_view(), name='available-permissions'),
    path('roles/available/', AvailableRolesView.as_view(), name='available-roles'),
    path('roles/with-permissions/', RolePermissionsListView.as_view(), name='roles-with-permissions'),
]
