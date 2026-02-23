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
           "evidence.view_evidence",
            'evidence.add_evidence',
            "complaints.submit_complaint",
            "complaints.edit_complaint",
        ],
    },
    "Patrol Officer": {
        "perms": [
            # "cases.view_case",
           'evidence.add_evidence',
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
           "evidence.view_evidence",
            "complaints.submit_complaint",
            "complaints.edit_complaint",
        ],
    },
    "Sergeant": {
        "perms": [
            # "cases.approve_suspects",
            'evidence.add_evidence',
        ],
    },
    "Judge": {
        "perms": [
            'evidence.view_evidence',
        ],
    },
    "Chief": {
        "perms": [
            'evidence.view_evidence',
            'evidence.add_evidence',
        ],
    },
    "Captain": {
        "perms": [
            "evidence.view_evidence",
            'evidence.add_evidence',
        ],
    },
    "Coroner": {
        "perms": [
            "evidence.view_evidence",
            'evidence.add_evidence',

        ],
    }
    
            "complaints.submit_complaint",
            "complaints.edit_complaint",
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
            "complaints.submit_complaint",
            "complaints.edit_complaint",
        ],
    },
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
                perm_objs.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))

            # Option 1: exact set (recommended for reproducibility)
            group.permissions.set(perm_objs)

        self.stdout.write(self.style.SUCCESS("RBAC bootstrapped"))