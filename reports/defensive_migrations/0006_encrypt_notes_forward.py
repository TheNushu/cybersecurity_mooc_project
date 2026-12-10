"""FIX 2 example: forward-only upgrade from the teaching baseline's 0005.

This file deliberately lives outside reports/migrations so normal baseline
migration discovery still ends at 0005. Copy it to
reports/migrations/0006_encrypt_notes_forward.py before applying FIX 2.
"""
import os

from cryptography.fernet import Fernet, InvalidToken
from django.db import migrations, models


def encrypt_and_verify_notes(apps, schema_editor):
    key = os.environ.get("REPORT_NOTE_ENCRYPTION_KEY", "")
    if not key:
        raise RuntimeError("REPORT_NOTE_ENCRYPTION_KEY is required; no plaintext fields were removed.")
    try:
        fernet = Fernet(key.encode("ascii"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("REPORT_NOTE_ENCRYPTION_KEY is invalid; no plaintext fields were removed.") from exc

    Report = apps.get_model("reports", "Report")
    for report in Report.objects.all().iterator():
        plaintext = report.private_note or ""
        ciphertext = fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")
        report.private_note_encrypted = ciphertext
        report.save(update_fields=["private_note_encrypted"])

        stored = Report.objects.values_list("private_note_encrypted", flat=True).get(pk=report.pk)
        try:
            recovered = fernet.decrypt(stored.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError, ValueError, TypeError) as exc:
            raise RuntimeError(f"Stored ciphertext failed verification for report {report.pk}.") from exc
        if recovered != plaintext:
            raise RuntimeError(f"Stored ciphertext does not match report {report.pk}; migration stopped.")


class Migration(migrations.Migration):
    atomic = True
    dependencies = [("reports", "0005_restore_plaintext_note")]
    operations = [
        migrations.AddField(
            model_name="report",
            name="private_note_encrypted",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.RunPython(encrypt_and_verify_notes, migrations.RunPython.noop),
        migrations.RemoveField(model_name="report", name="private_note"),
        migrations.AlterField(
            model_name="report",
            name="private_note_encrypted",
            field=models.TextField(blank=True),
        ),
    ]
