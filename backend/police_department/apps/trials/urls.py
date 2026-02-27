from django.urls import path

from apps.trials.views import JudgeTrialListView, TrialCaseDossierView

app_name = "trials"

urlpatterns = [
    path("my/", JudgeTrialListView.as_view(), name="judge-trial-list"),
    path("cases/<int:case_id>/dossier/", TrialCaseDossierView.as_view(), name="trial-case-dossier"),
]
