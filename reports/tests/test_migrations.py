from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from .helpers import evidence


class PlaintextNoteMigrationTests(TransactionTestCase):
    """Assignment 2 / OWASP A02 live-flaw migration coverage."""

    migrate_from = [("reports", "0001_initial")]
    migrate_to = [("reports", "0005_restore_plaintext_note")]

    def setUp(self):
        super().setUp()
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps
        User = old_apps.get_model("auth", "User")
        Report = old_apps.get_model("reports", "Report")
        robin = User.objects.create(username="migration-robin", password="not-used")
        self.report_id = Report.objects.create(
            owner_id=robin.pk,
            title="Migrated lathe",
            fault_description="Synthetic old row",
            private_note="violet workbench card",
        ).pk
        self.old_report_model = Report

    def tearDown(self):
        MigrationExecutor(connection).migrate(self.migrate_to)
        super().tearDown()

    def test_current_migration_finishes_with_readable_plaintext(self):
        original_note = "violet workbench card"
        original_row = self.old_report_model.objects.get(pk=self.report_id)
        with connection.cursor() as cursor:
            old_columns = {
                item.name for item in connection.introspection.get_table_description(cursor, "reports_report")
            }
        self.assertIn("private_note", old_columns)
        self.assertEqual(original_row.private_note, original_note)

        MigrationExecutor(connection).migrate(self.migrate_to)
        with connection.cursor() as cursor:
            columns = {item.name for item in connection.introspection.get_table_description(cursor, "reports_report")}
            cursor.execute("SELECT private_note FROM reports_report WHERE id = %s", [self.report_id])
            plaintext_before = cursor.fetchone()[0]
        self.assertIn("private_note", columns)
        self.assertNotIn("private_note_encrypted", columns)
        self.assertEqual(original_note, plaintext_before)

        # Re-applying the same target runs no destructive operations
        MigrationExecutor(connection).migrate(self.migrate_to)
        with connection.cursor() as cursor:
            cursor.execute("SELECT private_note FROM reports_report WHERE id = %s", [self.report_id])
            plaintext_after = cursor.fetchone()[0]
        self.assertEqual(plaintext_after, plaintext_before)

        from reports.models import Report

        migrated_row = Report.objects.get(pk=self.report_id)
        read_back = migrated_row.get_private_note()
        self.assertEqual(read_back, original_note)
        evidence(
            "2 — Confidential note at rest",
            [
                ("before migration: persisted plaintext matches fixture", original_note, original_row.private_note),
                ("current migration: plaintext column exists", True, "private_note" in columns),
                ("current migration: stored plaintext matches fixture", original_note, plaintext_before),
                ("migration rerun: same plaintext", True, plaintext_after == plaintext_before),
            ],
            details=[
                ("BEFORE (0001) row ID", original_row.pk),
                ("BEFORE (0001) SQLite note columns", sorted(name for name in old_columns if "note" in name)),
                ("BEFORE (0001) stored note", original_row.private_note),
                ("CURRENT (0005) row ID", migrated_row.pk),
                ("CURRENT (0005) SQLite note columns", sorted(name for name in columns if "note" in name)),
                ("CURRENT (0005) stored note", plaintext_before),
            ],
            phase="VERIFIED VULNERABLE MIGRATION",
        )
