from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]
    operations = [
        # Assignment 2 / OWASP A02, stage 1: add a separate ciphertext destination.
        migrations.AddField(
            model_name="report",
            name="private_note_encrypted",
            field=models.TextField(blank=True, null=True),
        )
    ]
