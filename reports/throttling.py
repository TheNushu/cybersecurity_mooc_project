"""Server-side account throttling used by the commented A07 correction."""
import time

from django.core.cache import cache

from .audit import FAILURE_WINDOW_SECONDS, pseudonymous_account_id


LOGIN_FAILURE_THRESHOLD = 5


def _cache_key(username):
    return f"reports:login-failures:{pseudonymous_account_id(username)}"


def _recent_failures(username, now=None):
    moment = time.time() if now is None else now
    cutoff = moment - FAILURE_WINDOW_SECONDS
    return [stamp for stamp in cache.get(_cache_key(username), []) if stamp >= cutoff]


def record_login_failure_for_throttle(username, now=None):
    moment = time.time() if now is None else now
    failures = _recent_failures(username, moment)
    failures.append(moment)
    cache.set(_cache_key(username), failures, timeout=FAILURE_WINDOW_SECONDS)
    return len(failures)


def is_login_throttled(username, now=None):
    return len(_recent_failures(username, now)) >= LOGIN_FAILURE_THRESHOLD


def clear_login_failures(username):
    cache.delete(_cache_key(username))
