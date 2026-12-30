#!/usr/bin/env python3
"""Read-only inventory of legacy files and references before the V2 cleanup."""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_PATTERNS = (
    re.compile(r"^app/(?!v2/)[^/]+\.py$"),
    re.compile(r"^templates/(?:index|modals|tab_[^/]+)\.html$"),
    re.compile(r"^static/english_[^/]+\.js$"),
)
TEXT_SUFFIXES = {".py", ".html", ".js", ".css", ".json", ".yml", ".yaml", ".toml", ".ini", ".txt", ".md"}


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    return sorted(path for path in result.stdout.decode().split("\0") if path)


def read_text(path: str) -> str | None:
    file_path = ROOT / path
    if file_path.suffix.lower() not in TEXT_SUFFIXES:
        return None
    try:
        return file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def python_imports(source: str, source_path: str) -> set[str]:
    """Return absolute module names, including package-level imported modules."""
    try:
        tree = ast.parse(source, filename=source_path)
    except SyntaxError:
        return set()

    found: set[str] = set()
    source_parts = source_path[:-3].split("/") if source_path.endswith(".py") else source_path.split("/")
    package_parts = source_parts[:-1]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = max(0, len(package_parts) - node.level + 1)
                base_parts = package_parts[:keep]
                if node.module:
                    base_parts.extend(node.module.split("."))
                base = ".".join(base_parts)
            else:
                base = node.module or ""

            if base:
                found.add(base)
            for alias in node.names:
                if alias.name != "*":
                    found.add(f"{base}.{alias.name}" if base else alias.name)

    return found


def is_candidate(path: str) -> bool:
    return any(pattern.match(path) for pattern in CANDIDATE_PATTERNS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--strict", action="store_true", help="exit 1 when any candidate has references")
    parser.add_argument("--fail-on-candidates", action="store_true", help="exit 1 when any legacy candidate remains")
    args = parser.parse_args()

    paths = tracked_files()
    sources = {path: read_text(path) for path in paths}
    # Parse each Python source once; candidate-by-source reparsing made this audit
    # unnecessarily expensive as the repository grew.
    imports_by_file = {
        source_path: python_imports(source, source_path)
        for source_path, source in sources.items()
        if source is not None and source_path.endswith(".py")
    }
    candidates = [path for path in paths if is_candidate(path)]
    report = []

    for candidate in candidates:
        basename = Path(candidate).name
        refs = []
        module_name = candidate[:-3].replace("/", ".") if candidate.startswith("app/") else None

        for source_path, content in sources.items():
            if content is None or source_path == candidate:
                continue
            reasons = []
            if candidate.startswith("app/"):
                # Python module basenames such as models.py and database.py are
                # common in unrelated V2 package paths; use AST imports instead.
                if candidate in content:
                    reasons.append("repository_path")
                if module_name and source_path.endswith(".py"):
                    imported = imports_by_file.get(source_path, set())
                    if module_name in imported:
                        reasons.append("python_import")
            elif candidate.startswith("static/"):
                asset_name = candidate.removeprefix("static/")
                if candidate in content or f"/assets/{asset_name}" in content or f"/static/{asset_name}" in content:
                    reasons.append("static_asset_reference")
                if f"filename='{asset_name}'" in content or f'filename="{asset_name}"' in content:
                    reasons.append("static_asset_reference")
            else:
                if basename in content:
                    reasons.append("filename")
                if candidate in content:
                    reasons.append("repository_path")
            if candidate.startswith("templates/") and (
                re.search(r"{%\s*(?:include|extends|import|from)\s+['\"][^'\"]*" + re.escape(basename), content)
                or re.search(r"(?:TemplateResponse|Jinja2Templates)[\s\S]{0,180}['\"]" + re.escape(basename), content)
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
        print(json.dumps({
            "branch_scope": "current_checkout",
            "candidate_count": len(report),
            "candidates": report,
        }, ensure_ascii=False, indent=2))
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
    if args.fail_on_candidates and report:
        return 1
    return 1 if args.strict and has_references else 0


if __name__ == "__main__":
    raise SystemExit(main())
