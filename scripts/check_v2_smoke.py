#!/usr/bin/env python3
"""Import V2 independently and verify the public deployment route registry.

This check deliberately does not import the legacy app package.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.v2.main import app


def collect_paths(routes):
    """FastAPI may expose included routers as nested route containers."""
    paths = set()
    for route in routes:
        path = getattr(route, "path", None)
        if path:
            paths.add(path)
        nested = getattr(route, "routes", None)
        if nested:
            paths.update(collect_paths(nested))
    return paths


def main():
    assert app is not None, "V2 FastAPI application did not import"
    paths = collect_paths(app.routes)
    required = {"/", "/healthz", "/readyz", "/api/v2/meta"}
    missing = required - paths
    if missing:
        raise SystemExit(f"V2 deployment routes are missing: {sorted(missing)}")
    print(f"V2 deployment smoke check passed ({len(paths)} routes registered).")


if __name__ == "__main__":
    main()
