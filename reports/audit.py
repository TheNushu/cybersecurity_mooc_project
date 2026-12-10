"""Structured persistent audit events and the authentication-failure alert."""
import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.conf import settings


AUDIT_LOGGER_NAME = "security.audit"
FAILURE_WINDOW_SECONDS = 300
FAILURE_THRESHOLD = 3


class DynamicAuditFileHandler(logging.Handler):
    """A JSONL handler whose path can safely be overridden by isolated tests."""

    def emit(self, record):
        try:
            path = Path(settings.AUDIT_LOG_PATH)
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = record.msg if isinstance(record.msg, dict) else {"event_type": "audit.error", "outcome": "invalid_event"}
            line = json.dumps(payload, sort_keys=True, separators=(",", ":"))
            with path.open("a", encoding="utf-8") as sink:
                sink.write(line + "\n")
                sink.flush()
        except Exception:
            self.handleError(record)


class JsonAuditFormatter(logging.Formatter):
    """Render allow-listed audit dictionaries as one-line JSON on stderr."""

    def format(self, record):
        payload = record.msg if isinstance(record.msg, dict) else {
            "event_type": "audit.error",
            "outcome": "invalid_event",
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def utc_now():
    return datetime.now(timezone.utc)


def pseudonymous_account_id(username):
    normalized = (username or "").strip().casefold().encode("utf-8")
    key = settings.AUDIT_PSEUDONYM_KEY.encode("utf-8")
    digest = hmac.new(key, normalized, hashlib.sha256).hexdigest()
    return f"acct_{digest[:24]}"


def _read_events():
    path = Path(settings.AUDIT_LOG_PATH)
    if not path.exists():
        return []
    events = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
    except OSError:
        return []
    return events


def record_login_failure(username, request_id, now=None):
    # Assignment 5 / OWASP A09: record only allow-listed, non-secret fields.
    moment = now or utc_now()
    account_id = pseudonymous_account_id(username)
    event = {
        "timestamp": moment.isoformat().replace("+00:00", "Z"),
        "event_type": "auth.login_failed",
        "request_id": request_id,
        "account_id": account_id,
        "outcome": "denied",
    }
    logger = logging.getLogger(AUDIT_LOGGER_NAME)
    logger.info(event)

    window_start = moment - timedelta(seconds=FAILURE_WINDOW_SECONDS)
    matching = 0
    for candidate in _read_events():
        if candidate.get("event_type") != "auth.login_failed" or candidate.get("account_id") != account_id:
            continue
        try:
            timestamp = datetime.fromisoformat(candidate["timestamp"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            continue
        if window_start <= timestamp <= moment:
            matching += 1

    # Exactly one threshold event is emitted for a run of failures.
    if matching == FAILURE_THRESHOLD:
        logger.warning(
            {
                "timestamp": moment.isoformat().replace("+00:00", "Z"),
                "event_type": "operator.alert",
                "request_id": request_id,
                "account_id": account_id,
                "outcome": "triggered",
                "failed_count": matching,
                "window_seconds": FAILURE_WINDOW_SECONDS,
            }
        )


def _request_event(request, event_type, outcome):
    username = request.user.get_username() if getattr(request, "user", None) else ""
    return {
        "timestamp": utc_now().isoformat().replace("+00:00", "Z"),
        "event_type": event_type,
        "request_id": getattr(request, "request_id", "unavailable"),
        "account_id": pseudonymous_account_id(username),
        "outcome": outcome,
    }


def record_access_denial(request):
    logging.getLogger(AUDIT_LOGGER_NAME).warning(
        _request_event(request, "access.report_denied", "denied")
    )


def record_report_deletion(request):
    logging.getLogger(AUDIT_LOGGER_NAME).info(
        _request_event(request, "report.deleted", "succeeded")
    )
