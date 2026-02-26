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
        ],
    },
    "Police Officer": {
        "perms": [
            "evidence.submit_evidence",
            "evidence.review_evidence",
            "evidence.edit_delete_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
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
        ],
    },
    "Cadet": {
        "perms": [
            "complaints.review_complaint",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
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
        ],
    },
    "Sergeant": {
        "perms": [
           "evidence.review_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
            "interrogations.score_interrogation",

        ],
    },
    "Judge": {
        "perms": [
            "complaints.submit_complaint",
            "complaints.edit_complaint",
           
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
        ],
    },
    "Captain": {
        "perms": [
            "interrogations.review_interrogation",
            "interrogations.approve_interrogation",
            "complaints.submit_complaint",
            "complaints.edit_complaint",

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