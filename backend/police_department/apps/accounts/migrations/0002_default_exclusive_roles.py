from django.db import migrations


EXCLUSIVE_ROLE_NAMES = ["Captain", "Chief"]


def set_default_exclusive_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    Role.objects.filter(name__in=EXCLUSIVE_ROLE_NAMES).update(is_exclusive=True)


def unset_default_exclusive_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    Role.objects.filter(name__in=EXCLUSIVE_ROLE_NAMES).update(is_exclusive=False)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            set_default_exclusive_roles,
            reverse_code=unset_default_exclusive_roles,
        ),
    ]
