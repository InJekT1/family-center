#!/usr/bin/env python3
"""Create, verify, and restore isolated SQLite backups for V2 Preview."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sqlite3
import sys


def integrity_check(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Database file does not exist: {path}")
    with sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True) as db:
        result = db.execute("PRAGMA integrity_check").fetchone()
    if not result or result[0] != "ok":
        raise RuntimeError(f"SQLite integrity check failed: {result[0] if result else 'no result'}")


def _reserve_new_file(path: Path) -> None:
    """Atomically claim a new destination; never race with or follow an existing path."""
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)


def backup(source: Path, destination: Path) -> None:
    if source.resolve() == destination.resolve():
        raise ValueError("Backup destination must differ from source")
    integrity_check(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # O_EXCL makes the no-overwrite guarantee atomic, including concurrent callers.
    _reserve_new_file(destination)
    try:
        with sqlite3.connect(f"file:{source.resolve()}?mode=ro", uri=True) as source_db:
            with sqlite3.connect(destination) as backup_db:
                source_db.backup(backup_db)
        integrity_check(destination)
        try:
            destination.chmod(0o600)
        except OSError:
            pass
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def restore(source: Path, destination: Path) -> None:
    integrity_check(source)
    if source.resolve() == destination.resolve():
        raise ValueError("Restore destination must differ from source")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Reserve before opening SQLite so an existing database or symlink is untouched.
    _reserve_new_file(destination)
    try:
        with sqlite3.connect(f"file:{source.resolve()}?mode=ro", uri=True) as source_db:
            with sqlite3.connect(destination) as destination_db:
                source_db.backup(destination_db)
        integrity_check(destination)
        try:
            destination.chmod(0o600)
        except OSError:
            pass
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("backup", "verify", "restore"):
        command = subparsers.add_parser(name)
        command.add_argument("source", type=Path, help="SQLite database or backup file")
        if name != "verify":
            command.add_argument("destination", type=Path, help="New output path; existing files are never overwritten")
    args = parser.parse_args()
    try:
        if args.command == "backup":
            backup(args.source, args.destination)
            print(f"Backup created and verified: {args.destination}")
        elif args.command == "restore":
            restore(args.source, args.destination)
            print(f"Restore created and verified: {args.destination}")
        else:
            integrity_check(args.source)
            print(f"SQLite backup integrity is OK: {args.source}")
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
