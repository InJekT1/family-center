#!/usr/bin/env python3
"""Enforce the 1,000-line limit for newly rewritten application modules."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


DEFAULT_ROOTS = ("app/v2", "app/legacy_helpers.py", "app/legacy_permissions.py", "app/legacy_periods.py", "app/legacy_security.py", "app/legacy_chat_helpers.py", "app/legacy_request_context.py", "app/legacy_dashboard_helpers.py", "tests/test_legacy_dashboard_helpers.py", "tests", "migrations")


def count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8") as source:
        return sum(1 for _ in source)


def iter_python_files(roots: list[Path]):
    for root in roots:
        if root.is_file() and root.suffix == ".py":
            yield root
        elif root.is_dir():
            yield from sorted(
                path
                for path in root.rglob("*.py")
                if "__pycache__" not in path.parts
                and (
                    path.parts[-2] != "tests"
                    or path.name.startswith("test_v2")
                )
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-lines", type=int, default=1000)
    parser.add_argument(
        "--roots",
        nargs="+",
        type=Path,
        default=[Path(value) for value in DEFAULT_ROOTS],
    )
    args = parser.parse_args()

    violations = []
    checked = 0
    for path in iter_python_files(args.roots):
        checked += 1
        lines = count_lines(path)
        if lines > args.max_lines:
            violations.append((path, lines))

    if violations:
        print(f"Python file limit exceeded ({args.max_lines} lines):")
        for path, lines in violations:
            print(f"  {path}: {lines} lines")
        return 1

    print(
        f"Python file size check passed: {checked} files, "
        f"maximum {args.max_lines} lines."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
