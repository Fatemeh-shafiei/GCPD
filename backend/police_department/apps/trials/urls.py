from django.urls import path

from apps.trials.views import JudgeTrialListView, TrialCaseDossierView, TrialResultDecisionView

app_name = "trials"

urlpatterns = [
    path("my/", JudgeTrialListView.as_view(), name="judge-trial-list"),
    path("<int:trial_id>/result/", TrialResultDecisionView.as_view(), name="trial-result-decision"),
    path("cases/<int:case_id>/dossier/", TrialCaseDossierView.as_view(), name="trial-case-dossier"),
]
