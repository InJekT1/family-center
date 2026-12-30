#!/usr/bin/env python3
"""Read-only inventory of legacy files and references before the V2 cleanup.

This deliberately does not delete or rewrite anything. It combines Python import
analysis with conservative text-reference scanning so dynamic references remain
visible for manual review.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_PATTERNS = (
    re.compile(r"^app/legacy_.*\.py$"),
    re.compile(r"^templates/(?:index|modals|tab_[^/]+)\.html$"),
    re.compile(r"^static/english_[^/]+\.js$"),
)
TEXT_SUFFIXES = {".py", ".html", ".js", ".css", ".json", ".yml", ".yaml", ".toml", ".ini", ".txt", ".md"}
SKIP_PARTS = {".git", "__pycache__", "node_modules", ".venv"}

def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return sorted(p for p in result.stdout.decode().split("\0") if p)

def read_text(path: str) -> str | None:
    file_path = ROOT / path
    if file_path.suffix.lower() not in TEXT_SUFFIXES:
        return None
    try:
        return file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None

def python_imports(source: str, source_path: str) -> set[str]:
    try:
        tree = ast.parse(source, filename=source_path)
    except SyntaxError:
        return set()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.replace(".", "/") for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.replace(".", "/"))
    return found

def is_candidate(path: str) -> bool:
    return any(pattern.match(path) for pattern in CANDIDATE_PATTERNS)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--strict", action="store_true", help="exit 1 when any candidate has references")
    args = parser.parse_args()

    paths = tracked_files()
    sources = {path: read_text(path) for path in paths}
    candidates = [path for path in paths if is_candidate(path)]
    report = []
    for candidate in candidates:
        basename = Path(candidate).name
        stem = Path(candidate).stem
        refs = []
        for source_path, content in sources.items():
            if content is None or source_path == candidate:
                continue
            reasons = []
            if basename in content:
                reasons.append("filename")
            if candidate in content:
                reasons.append("repository_path")
            if candidate.startswith("app/") and source_path.endswith(".py"):
                module = candidate[:-3].replace("/", ".")
                imported = python_imports(content, source_path)
                if module.replace(".", "/") in imported:
                    reasons.append("python_import")
            if candidate.startswith("templates/") and (
                re.search(r"""{%\s*(?:include|extends|import|from)\s+['"][^'"]*""" + re.escape(basename), content)
                or re.search(r"""(?:TemplateResponse|Jinja2Templates)[\s\S]{0,180}['"]""" + re.escape(basename), content)
            ):
                reasons.append("template_reference")
            if reasons:
                refs.append({"file": source_path, "reasons": sorted(set(reasons))})
        report.append({
            "candidate": candidate,
            "reference_count": len(refs),
            "references": refs,
            "assessment": "referenced_or_needs_review" if refs else "no_static_reference_found_manual_review_required",
        })

    if args.json:
        print(json.dumps({"branch_scope": "current_checkout", "candidate_count": len(report), "candidates": report}, ensure_ascii=False, indent=2))
    else:
        print(f"Legacy cleanup inventory: {len(report)} candidates across {len(paths)} tracked files")
        for item in report:
            print(f"\n{item['candidate']} — {item['reference_count']} static reference(s)")
            for ref in item["references"]:
                print(f"  <- {ref['file']} [{', '.join(ref['reasons'])}]")
            if not item["references"]:
                print("  No static reference found; dynamic use and runtime compatibility still require review.")
        print("\nThis is an inventory only. No files were changed or deleted.")

    has_references = any(item["reference_count"] for item in report)
    return 1 if args.strict and has_references else 0

if __name__ == "__main__":
    raise SystemExit(main())
