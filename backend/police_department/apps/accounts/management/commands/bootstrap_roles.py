from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from apps.accounts.models import Role
from django.contrib.auth.models import Permission
from django.db import transaction

RBAC = {
    "Citizen": {
        "perms": [
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "rewards.submit_reward_report",
            "rewards.view_own_reward_report",
            "rewards.edit_own_reward_report",
            "rewards.view_own_reward",
        ],
    },
    "Police Officer": {
        "perms": [
            "evidence.submit_evidence",
            "evidence.review_evidence",
            "evidence.edit_delete_evidence",
            "complaints.review_complaint",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "rewards.view_reward_report_queue",
            "rewards.review_reward_report",
            "rewards.review_reward_report_officer",
            "rewards.view_reward",
            "rewards.lookup_reward_by_code",
            "rewards.deactivate_reward_code",
            "cases.can_be_police_officer",
            "cases.approve_crime_scene"
        ],
    },
    "Patrol Officer": {
        "perms": [
            "evidence.submit_evidence",
            "evidence.review_evidence",
            "evidence.edit_delete_evidence",
            "complaints.review_complaint",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "rewards.lookup_reward_by_code",
            "cases.can_be_patrol_officer",
            "cases.approve_crime_scene",
        ],
    },
    "Cadet": {
        "perms": [
            "complaints.review_complaint",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "cases.review_complainant_request",
        ],
    },
    "Detective": {
        "perms": [
            "evidence.review_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "board.view_access_board",
            "board.edit_access_board",
            "board.supervise_board",
            "interrogations.score_interrogation",
            "rewards.view_reward_report_queue",
            "rewards.review_reward_report",
            "rewards.review_reward_report_investigator",
            "rewards.convert_reward_report_to_evidence",
            "rewards.view_reward",
            "rewards.lookup_reward_by_code",
            "cases.can_be_detective",
            "cases.view_case_history",
            "cases.approve_crime_scene",
            "cases.view_suspects",
            "cases.view_suspect_history",
            "cases.add_suspect_to_case",
            "cases.edit_suspect_info",
        ],
    },
    "Sergeant": {
        "perms": [
           "evidence.review_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "interrogations.score_interrogation",
            "rewards.lookup_reward_by_code",
            "cases.can_be_sergeant",
            "cases.view_case_history",
            "cases.approve_crime_scene",
            "cases.view_suspects",
            "cases.view_suspect_history",
        ],
    },
    "Judge": {
        "perms": [
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "cases.view_case_history",
            "cases.approve_crime_scene",
            "cases.view_suspects",
            "cases.view_suspect_history",
            "trials.view_trial_dossier",
            "trials.decide_trial",
        ],
    },
    "Chief": {
        "perms": [
            "evidence.authority_view_evidence",
            "evidence.review_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "interrogations.review_interrogation",
            "interrogations.approve_interrogation",
            "rewards.lookup_reward_by_code",
            "cases.assign_captain",
            "cases.approve_crime_scene",
            "cases.change_case_public_status",
            "cases.view_case_history",
            "cases.approve_crime_scene",
            "cases.view_suspects",
            "cases.view_suspect_history",
            "cases.view_all_complainant_requests",
            "cases.view_all_case_details",
            "cases.assign_detective",
            "cases.assign_sergeant",
            "payments.create_payment",
            "payments.manage_payment",
        ],
    },
    "Captain": {
        "perms": [
            "interrogations.review_interrogation",
            "interrogations.approve_interrogation",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "rewards.lookup_reward_by_code",
            "cases.can_be_captain",
            "cases.approve_crime_scene",
            "cases.view_case_history",
            "cases.approve_crime_scene",
            "cases.view_suspects",
            "cases.view_suspect_history",
            "evidence.review_evidence",
            "payments.create_payment",
            "payments.manage_payment",
        ],
    },
    "Coroner": {
        "perms": [
            "evidence.coroner_view_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
        ],
    }
}

class Command(BaseCommand):
    help = "Create/update roles, groups, and assign permissions."
    @transaction.atomic
    def handle(self, *args, **options):
        for role_name, cfg in RBAC.items():
            group, _ = Group.objects.get_or_create(name=role_name)

            # Ensure Role -> Group link exists
            role, created = Role.objects.get_or_create(
                name=role_name,
                defaults={"group": group},
            )
            if not created and getattr(role, "group_id", None) != group.id:
                role.group = group
                role.save(update_fields=["group"])

            # Assign permissions (replace group perms with exactly these, if you want)
            perm_objs = []
            for perm_str in cfg.get("perms", []):
                app_label, codename = perm_str.split(".", 1)
                perm = Permission.objects.filter(
                    content_type__app_label=app_label, codename=codename
                ).first()
                if perm:
                    perm_objs.append(perm)

            # Option 1: exact set (recommended for reproducibility)
            group.permissions.set(perm_objs)

        self.stdout.write(self.style.SUCCESS("RBAC bootstrapped"))
