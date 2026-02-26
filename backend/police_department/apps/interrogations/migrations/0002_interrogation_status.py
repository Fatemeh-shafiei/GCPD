from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('interrogations', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='interrogation',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('completed', 'Completed'),
                    ('approved', 'Approved'),
                    ('captain_review', 'Captain Review'),
                    ('chief_review', 'Chief Review'),
                ],
                db_index=True,
                default='pending',
                max_length=30,
            ),
        ),
    ]
