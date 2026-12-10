import os

from cryptography.fernet import Fernet, InvalidToken
from django.db import migrations


def encrypt_and_verify_notes(apps, schema_editor):
    """Idempotently copy plaintext to Fernet ciphertext and verify every row."""
    key = os.environ.get("REPORT_NOTE_ENCRYPTION_KEY", "")
    if not key:
        raise RuntimeError(
            "REPORT_NOTE_ENCRYPTION_KEY is required to migrate private notes; "
            "the database was not modified."
        )
    try:
        fernet = Fernet(key.encode("ascii"))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("REPORT_NOTE_ENCRYPTION_KEY is invalid; the database was not modified.") from exc

    Report = apps.get_model("reports", "Report")
    for report in Report.objects.all().iterator():
        plaintext = report.private_note or ""
        if report.private_note_encrypted:
            # Assignment 2 / OWASP A02: reruns preserve already migrated rows.
            try:
                recovered = fernet.decrypt(report.private_note_encrypted.encode("ascii")).decode("utf-8")
            except (InvalidToken, UnicodeError, ValueError, TypeError) as exc:
                raise RuntimeError(f"Existing ciphertext failed verification for report {report.pk}.") from exc
            if recovered != plaintext:
                raise RuntimeError(f"Existing ciphertext does not match report {report.pk}; migration stopped.")
            continue

        report.private_note_encrypted = fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")
        report.save(update_fields=["private_note_encrypted"])
        # Assignment 2 / OWASP A02: verify the value read back from storage before
        # the following migration is permitted to remove the plaintext column.
        stored_ciphertext = Report.objects.values_list("private_note_encrypted", flat=True).get(pk=report.pk)
        try:
            recovered = fernet.decrypt(stored_ciphertext.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError, ValueError, TypeError) as exc:
            raise RuntimeError(f"Stored ciphertext failed verification for report {report.pk}.") from exc
        if recovered != plaintext:
            raise RuntimeError(f"Stored ciphertext does not match report {report.pk}; migration stopped.")


class Migration(migrations.Migration):
    atomic = True
    dependencies = [("reports", "0002_add_encrypted_note")]
    operations = [
        # Assignment 2 / OWASP A02, stage 2: encrypt, persist, re-read, authenticate.
        migrations.RunPython(encrypt_and_verify_notes, migrations.RunPython.noop)
    ]
