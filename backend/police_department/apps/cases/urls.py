from django.urls import path

from apps.cases.views.case_views import *
from apps.cases.views.suspect_views import *
from apps.cases.views.request_views import *


urlpatterns = [
    path("public/", PublicCaseListView.as_view(), name="case-public-list"),
    path("my/", MyCaseListView.as_view(), name="case-my-list"),
    path("my-as-complainant/", MyComplainantCaseListView.as_view(), name="case-my-as-complainant-list"),
    path("<int:pk>/", CaseDetailView.as_view(), name="case-detail"),
    path("crime-scene/", CrimeSceneCaseCreateView.as_view(), name="crime-scene-case-create"),
    path("<int:pk>/update/", CaseUpdateView.as_view(), name="case-update"),

    path("suspects/intense-wanted/", IntenseWantedSuspectListView.as_view(), name="suspect-intense-wanted-list"),
    path("suspects/", SuspectListView.as_view(), name="suspect-list"),
    path("<int:case_id>/suspects/", CaseSuspectListView.as_view(), name="case-suspect-list"),
    path("suspects/<int:pk>/", SuspectDetailView.as_view(), name="suspect-detail"),
    path("<int:case_id>/suspects/create/", CaseSuspectCreateView.as_view(), name="case-suspect-create"),
    path("suspects/<int:pk>/update/", SuspectUpdateView.as_view(), name="suspect-update"),
    path("suspects/<int:pk>/arrest/", SuspectArrestView.as_view(), name="suspect-arrest"),

    path("<int:case_id>/request-complainant/", CaseComplainantRequestCreateView.as_view(), name="case-request-complainant-create"),
    path("complainant-requests/my/", MyComplainantRequestListView.as_view(), name="complainant-request-my-list"),
    path("complainant-requests/pending/", PendingComplainantRequestListView.as_view(), name="complainant-request-pending-list"),
    path("complainant-requests/", ComplainantRequestListView.as_view(), name="complainant-request-list"),
    path("complainant-requests/<int:pk>/", ComplainantRequestDetailView.as_view(), name="complainant-request-detail"),
    path("complainant-requests/<int:pk>/review/", ComplainantRequestReviewView.as_view(), name="complainant-request-review"),
]