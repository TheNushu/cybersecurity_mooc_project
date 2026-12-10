import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from reports.models import Report


FIXTURES = {
    "robin": [
        ("Lathe guard", "Guard interlock needs inspection.", "Synthetic note: inspect before the next shift."),
        ("Operator's lamp", "Lamp flickers when the arm is moved.", ""),
    ],
    "casey": [
        ("Compressor belt", "Drive belt is showing surface cracks.", "Synthetic note: replacement belt is in stores."),
    ],
}


class Command(BaseCommand):
    help = "Create the synthetic Robin and Casey evidence members through Django APIs."

    def handle(self, *args, **options):
        User = get_user_model()
        issued = []
        with transaction.atomic():
            for username, reports in FIXTURES.items():
                user, created = User.objects.get_or_create(username=username)
                if created:
                    # Distinct credentials are generated locally and shown.
                    password = secrets.token_urlsafe(18)
                    user.set_password(password)
                    user.save(update_fields=["password"])
                    issued.append((username, password))
                for title, description, private_note in reports:
                    report, report_created = Report.objects.get_or_create(
                        owner=user,
                        title=title,
                        defaults={"fault_description": description},
                    )
                    if report_created or (private_note and not report.get_private_note()):
                        report.set_private_note(private_note)
                        report.save()

        for username, password in issued:
            self.stdout.write(f"created {username}; one-time local password: {password}")
        if not issued:
            self.stdout.write("Robin and Casey already exist; passwords were not changed.")
        self.stdout.write(self.style.SUCCESS("Synthetic members and reports are ready."))
