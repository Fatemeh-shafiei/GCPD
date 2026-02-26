from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('interrogations', '0002_interrogation_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='interrogation',
            name='captain_note',
            field=models.TextField(blank=True),
        ),
    ]
