import os

from django.contrib.auth import get_user_model

from reports.models import Report


VALID_PASSWORD = "M4rble!Workshop-2026"


def create_user(username, password=VALID_PASSWORD):
    return get_user_model().objects.create_user(username=username, password=password)


def create_report(owner, title, note="private note", description="Synthetic equipment fault."):
    report = Report(owner=owner, title=title, fault_description=description)
    report.set_private_note(note)
    report.save()
    return report


def evidence(case, assertions, details=(), *, phase="VERIFIED AFTER"):
    if os.environ.get("EVIDENCE_OUTPUT") != "1":
        return
    print(f"\nCASE {case} — {phase}")
    for label, observed in details:
        print(f"{label}: {observed!r}")
    all_passed = True
    for label, expected, observed in assertions:
        passed = expected == observed
        all_passed = all_passed and passed
        print(f"assertion: {label}")
        print(f"expected: {expected!r}")
        print(f"observed: {observed!r}")
        print(f"result: {'PASS' if passed else 'FAIL'}")
    print(f"case result: {'PASS' if all_passed else 'FAIL'}")
