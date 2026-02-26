from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("interrogations", "0003_interrogation_captain_note"),
    ]

    operations = [
        migrations.AddField(
            model_name="interrogation",
            name="chief_note",
            field=models.TextField(blank=True),
        ),
    ]
