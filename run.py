#!/usr/bin/env python3
"""Initialize and run the notebook on localhost."""
import argparse
import importlib.util
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOCAL_SECRETS = ROOT / "var" / "local-secrets.json"
SECRET_NAMES = ("REPORT_NOTE_ENCRYPTION_KEY", "DJANGO_SECRET_KEY", "AUDIT_PSEUDONYM_KEY")


def local_secrets(database):
    from cryptography.fernet import Fernet

    try:
        with LOCAL_SECRETS.open(encoding="utf-8") as file:
            values = json.load(file)
        if not isinstance(values, dict) or any(
            not isinstance(values.get(name), str) or not values[name] for name in SECRET_NAMES
        ):
            raise ValueError("Incomplete local secrets")
        Fernet(values["REPORT_NOTE_ENCRYPTION_KEY"].encode("ascii"))
        return {name: values[name] for name in SECRET_NAMES}
    except FileNotFoundError:
        pass
    except ValueError:
        raise SystemExit("Local secrets are invalid. Restore var/local-secrets.json from backup.") from None

    if database.exists() and database.stat().st_size:
        raise SystemExit(
            "The database already exists. Restore var/local-secrets.json or start with its original deployment keys."
        )

    values = {
        "REPORT_NOTE_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(50),
        "AUDIT_PSEUDONYM_KEY": secrets.token_urlsafe(32),
    }
    LOCAL_SECRETS.parent.mkdir(mode=0o700, exist_ok=True)
    try:
        descriptor = os.open(LOCAL_SECRETS, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(values, file)
    except FileExistsError:
        raise SystemExit("Another launch created the local secrets. Rerun the command.") from None
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-demo", action="store_true", help="Create the synthetic Robin and Casey accounts.")
    args = parser.parse_args()

    if any(importlib.util.find_spec(package) is None for package in ("django", "cryptography")):
        parser.exit(1, "Install the dependencies with python3 -m pip install -r requirements.txt first.\n")

    if not os.environ.get("REPORT_NOTE_ENCRYPTION_KEY"):
        database = Path(os.environ.get("DJANGO_DB_PATH", ROOT / "db.sqlite3"))
        for name, value in local_secrets(database).items():
            if not os.environ.get(name):
                os.environ[name] = value

    command = [sys.executable, str(ROOT / "manage.py")]
    tasks = [["migrate", "--noinput"]]
    if args.seed_demo:
        tasks.append(["seed_demo"])
    for arguments in tasks:
        result = subprocess.call([*command, *arguments])
        if result:
            raise SystemExit(result)
    try:
        raise SystemExit(subprocess.call([*command, "runserver", "127.0.0.1:8000"]))
    except KeyboardInterrupt:
        raise SystemExit(0)


if __name__ == "__main__":
    main()
