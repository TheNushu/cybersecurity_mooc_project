from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("reports", "0003_encrypt_existing_notes")]
    operations = [
        # Assignment 2 / OWASP A02, stage 3: plaintext is removed only after verification.
        migrations.RemoveField(model_name="report", name="private_note"),
        migrations.AlterField(
            model_name="report",
            name="private_note_encrypted",
            field=models.TextField(blank=True),
        ),
    ]
