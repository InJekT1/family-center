#!/usr/bin/env python3
"""Fail-closed preflight for an isolated V2 staging service."""
from __future__ import annotations

import os
from pathlib import Path
import sys


def validate_environment(environ: dict[str, str]) -> list[str]:
    errors: list[str] = []
    if environ.get("FC_ENV", "").strip().lower() != "staging":
        errors.append("FC_ENV must be staging")
    secret = environ.get("FC_SESSION_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        errors.append("FC_SESSION_SECRET must contain at least 32 bytes")
    if environ.get("FC_COOKIE_SECURE", "").strip().lower() not in {"1", "true", "yes", "on"}:
        errors.append("FC_COOKIE_SECURE must be enabled")
    database_url = environ.get("FC_DATABASE_URL", "").strip()
    if not database_url.startswith("sqlite:////data/"):
        errors.append("FC_DATABASE_URL must point to a dedicated SQLite file under /data")
    elif database_url.removeprefix("sqlite:////data/").startswith("/") or ".." in database_url.removeprefix("sqlite:////data/").split("/"):
        errors.append("FC_DATABASE_URL must not contain an empty or parent-traversal path")
    elif database_url.endswith("/"):
        errors.append("FC_DATABASE_URL must identify a database file")
    data_dir = Path(environ.get("FC_PREVIEW_DATA_DIR", "/data"))
    if not data_dir.is_dir():
        errors.append("Preview persistent storage directory does not exist")
    elif not os.access(data_dir, os.W_OK | os.X_OK):
        errors.append("Preview persistent storage directory is not writable")
    return errors


def main() -> int:
    errors = validate_environment(dict(os.environ))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("V2 Preview environment preflight passed.")
    print("Secrets were checked but are never displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
