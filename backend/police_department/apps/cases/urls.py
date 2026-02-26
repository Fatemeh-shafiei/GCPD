from django.urls import path

from cases.views.case_views import (
    PublicCaseListView,
    MyCaseListView,
    MyComplainantCaseListView,
    CaseDetailView,
    CrimeSceneCaseCreateView,
    CaseUpdateView,
)
from cases.views.assign_views import (
    AssignCaptainView,
    AssignDetectiveView,
    AssignSergeantView,
    AssignPoliceOfficerView,
    AssignPatrolOfficerView,
)
from cases.views.suspect_views import (
    IntenseWantedSuspectListView,
    SuspectListView,
    CaseSuspectListView,
    SuspectDetailView,
    CaseSuspectCreateView,
    SuspectUpdateView,
)
from cases.views.request_views import (
    CaseComplainantRequestCreateView,
    MyComplainantRequestListView,
    PendingComplainantRequestListView,
    ComplainantRequestListView,
    ComplainantRequestDetailView,
    ComplainantRequestReviewView,
)


urlpatterns = [
    # =========================
    # Case Views
    # =========================
    path(
        "cases/public/",
        PublicCaseListView.as_view(),
        name="case-public-list",
    ),
    path(
        "cases/my/",
        MyCaseListView.as_view(),
        name="case-my-list",
    ),
    path(
        "cases/my-as-complainant/",
        MyComplainantCaseListView.as_view(),
        name="case-my-as-complainant-list",
    ),
    path(
        "cases/<int:pk>/",
        CaseDetailView.as_view(),
        name="case-detail",
    ),
    path(
        "cases/crime-scene/",
        CrimeSceneCaseCreateView.as_view(),
        name="crime-scene-case-create",
    ),
    path(
        "cases/<int:pk>/update/",
        CaseUpdateView.as_view(),
        name="case-update",
    ),

    # =========================
    # Assignment Views
    # =========================
    path(
        "cases/<int:pk>/assign-captain/",
        AssignCaptainView.as_view(),
        name="case-assign-captain",
    ),
    path(
        "cases/<int:pk>/assign-detective/",
        AssignDetectiveView.as_view(),
        name="case-assign-detective",
    ),
    path(
        "cases/<int:pk>/assign-sergeant/",
        AssignSergeantView.as_view(),
        name="case-assign-sergeant",
    ),
    path(
        "cases/<int:pk>/assign-police-officer/",
        AssignPoliceOfficerView.as_view(),
        name="case-assign-police-officer",
    ),
    path(
        "cases/<int:pk>/assign-patrol-officer/",
        AssignPatrolOfficerView.as_view(),
        name="case-assign-patrol-officer",
    ),

    # =========================
    # Suspect Views
    # =========================
    path(
        "suspects/intense-wanted/",
        IntenseWantedSuspectListView.as_view(),
        name="suspect-intense-wanted-list",
    ),
    path(
        "suspects/",
        SuspectListView.as_view(),
        name="suspect-list",
    ),
    path(
        "cases/<int:case_id>/suspects/",
        CaseSuspectListView.as_view(),
        name="case-suspect-list",
    ),
    path(
        "suspects/<int:pk>/",
        SuspectDetailView.as_view(),
        name="suspect-detail",
    ),
    path(
        "cases/<int:case_id>/suspects/create/",
        CaseSuspectCreateView.as_view(),
        name="case-suspect-create",
    ),
    path(
        "suspects/<int:pk>/update/",
        SuspectUpdateView.as_view(),
        name="suspect-update",
    ),

    # =========================
    # Complainant Request Views
    # =========================
    path(
        "cases/<int:case_id>/request-complainant/",
        CaseComplainantRequestCreateView.as_view(),
        name="case-request-complainant-create",
    ),
    path(
        "complainant-requests/my/",
        MyComplainantRequestListView.as_view(),
        name="complainant-request-my-list",
    ),
    path(
        "complainant-requests/pending/",
        PendingComplainantRequestListView.as_view(),
        name="complainant-request-pending-list",
    ),
    path(
        "complainant-requests/",
        ComplainantRequestListView.as_view(),
        name="complainant-request-list",
    ),
    path(
        "complainant-requests/<int:pk>/",
        ComplainantRequestDetailView.as_view(),
        name="complainant-request-detail",
    ),
    path(
        "complainant-requests/<int:pk>/review/",
        ComplainantRequestReviewView.as_view(),
        name="complainant-request-review",
    ),
]