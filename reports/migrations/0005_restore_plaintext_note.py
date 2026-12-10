"""Restore the deliberately vulnerable plaintext schema used by the course demo."""
import os

from cryptography.fernet import Fernet, InvalidToken
from django.db import migrations


def decrypt_notes_for_vulnerable_demo(apps, schema_editor):
    """Convert the previously remediated rows back to readable plaintext."""
    key = os.environ.get("REPORT_NOTE_ENCRYPTION_KEY", "")
    if not key:
        raise RuntimeError("REPORT_NOTE_ENCRYPTION_KEY is required to convert existing demo notes.")
    try:
        fernet = Fernet(key.encode("ascii"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("REPORT_NOTE_ENCRYPTION_KEY is invalid.") from exc

    Report = apps.get_model("reports", "Report")
    for report in Report.objects.all().iterator():
        ciphertext = report.private_note_encrypted or ""
        if not ciphertext:
            plaintext = ""
        else:
            try:
                plaintext = fernet.decrypt(ciphertext.encode("ascii")).decode("utf-8")
            except (InvalidToken, UnicodeError, ValueError, TypeError) as exc:
                raise RuntimeError(f"Could not convert private note for report {report.pk}.") from exc
        report.private_note_encrypted = plaintext
        report.save(update_fields=["private_note_encrypted"])


class Migration(migrations.Migration):
    dependencies = [("reports", "0004_remove_plaintext_note")]
    operations = [
        # --- FLAW 2: A02:2021 Cryptographic Failures ---
        # This deliberately reverses the secure migration so the current teaching
        # version exposes notes at rest. See defensive_migrations/ for FIX 2.
        migrations.RunPython(decrypt_notes_for_vulnerable_demo, migrations.RunPython.noop),
        migrations.RenameField(
            model_name="report",
            old_name="private_note_encrypted",
            new_name="private_note",
        ),
    ]
