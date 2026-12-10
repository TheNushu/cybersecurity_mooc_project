from django.conf import settings
from django.db import models

# Supporting import for the commented FIX 2 entry points below:
# from .crypto import decrypt_note, encrypt_note


class Report(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    title = models.CharField(max_length=200)
    fault_description = models.TextField()
    # --- FIX 2: persist only authenticated ciphertext with an external key ---
    # private_note_encrypted = models.TextField(blank=True)
    # --- FLAW 2: A02:2021 Cryptographic Failures ---
    private_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "id"]

    def __str__(self):
        return self.title

    def set_private_note(self, plaintext):
        # --- FIX 2: authenticate and encrypt each note before persistence ---
        # self.private_note_encrypted = encrypt_note(plaintext)
        # --- FLAW 2: A02:2021 Cryptographic Failures ---
        self.private_note = plaintext

    def get_private_note(self):
        # --- FIX 2: authenticate and decrypt the stored ciphertext on read ---
        # return decrypt_note(self.private_note_encrypted)
        # --- FLAW 2: A02:2021 Cryptographic Failures ---
        return self.private_note
