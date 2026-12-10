"""Authenticated encryption boundary for confidential handover notes."""
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class NoteEncryptionError(Exception):
    """A controlled, non-secret-bearing failure at the note crypto boundary."""


def _fernet():
    key = settings.REPORT_NOTE_ENCRYPTION_KEY
    if not key:
        raise NoteEncryptionError("Private note service is unavailable.")
    try:
        return Fernet(key.encode("ascii") if isinstance(key, str) else key)
    except (TypeError, ValueError) as exc:
        raise NoteEncryptionError("Private note service is unavailable.") from exc


def encrypt_note(plaintext):
    # Assignment 2 / OWASP A02: authenticated ciphertext is the only persisted form.
    try:
        return _fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")
    except NoteEncryptionError:
        raise
    except Exception as exc:
        raise NoteEncryptionError("Private note could not be protected.") from exc


def decrypt_note(ciphertext):
    if not ciphertext:
        return ""
    # Assignment 2 / OWASP A02: invalid/tampered data becomes a controlled failure.
    try:
        return _fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeError, ValueError, TypeError) as exc:
        raise NoteEncryptionError("Private note could not be read.") from exc
