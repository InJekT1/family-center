"""Read-only schema and referential-integrity inventory for legacy SQLite.
Usage: python scripts/legacy_domain_inventory.py /path/to/family.db [--json report.json]
Only schema metadata and aggregate counts are reported; row values are never exported.
"""
from __future__ import annotations
import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import quote

def _identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'

def _foreign_key_groups(rows: list[tuple[Any, ...]]) -> list[list[tuple[Any, ...]]]:
    grouped: dict[int, list[tuple[Any, ...]]] = {}
    for row in rows:
        grouped.setdefault(int(row[0]), []).append(row)
    return [sorted(group, key=lambda item: int(item[1])) for _, group in sorted(grouped.items())]

def _orphan_count(connection: sqlite3.Connection, child: str, parent: str,
                   group: list[tuple[Any, ...]], parent_columns: list[str]) -> int:
    child_columns = [str(row[3]) for row in group]
    target_columns = [str(row[4] or parent_columns[int(row[1])]) for row in group]
    if not child_columns or len(child_columns) != len(target_columns):
        return 0
    non_null = " AND ".join(f"c.{_identifier(column)} IS NOT NULL" for column in child_columns)
    matches = " AND ".join(f"p.{_identifier(target)} = c.{_identifier(source)}"
                           for source, target in zip(child_columns, target_columns))
    query = (f"SELECT COUNT(*) FROM {_identifier(child)} AS c WHERE {non_null} "
             f"AND NOT EXISTS (SELECT 1 FROM {_identifier(parent)} AS p WHERE {matches})")
    return int(connection.execute(query).fetchone()[0])

def build_report(connection: sqlite3.Connection) -> dict[str, Any]:
    table_names = [str(row[0]) for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    tables, total_rows, orphan_total = [], 0, 0
    for table_name in table_names:
        quoted = _identifier(table_name)
        columns = connection.execute(f"PRAGMA table_info({quoted})").fetchall()
        row_count = int(connection.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0])
        total_rows += row_count
        fk_rows = connection.execute(f"PRAGMA foreign_key_list({quoted})").fetchall()
        fk_reports = []
        for group in _foreign_key_groups(fk_rows):
            parent = str(group[0][2])
            parent_exists = parent in table_names
            parent_columns = []
            if parent_exists:
                info = connection.execute(f"PRAGMA table_info({_identifier(parent)})").fetchall()
                parent_columns = [str(item[1]) for item in sorted(
                    (item for item in info if int(item[5]) > 0), key=lambda item: int(item[5]))]
            orphan_count = _orphan_count(connection, table_name, parent, group, parent_columns) if parent_exists else None
            if orphan_count is not None:
                orphan_total += orphan_count
            fk_reports.append({
                "parent_table": parent,
                "columns": [{"source": str(item[3]), "target": str(item[4] or "")} for item in group],
                "on_update": str(group[0][5]), "on_delete": str(group[0][6]),
                "parent_table_exists": parent_exists, "orphan_count": orphan_count,
            })
        tables.append({
            "name": table_name, "row_count": row_count,
            "columns": [{"name": str(item[1]), "type": str(item[2] or ""),
                         "not_null": bool(item[3]), "primary_key_order": int(item[5])} for item in columns],
            "foreign_keys": fk_reports,
        })
    return {
        "report_version": 1, "mode": "read_only_schema_inventory",
        "table_count": len(tables), "total_rows": total_rows,
        "foreign_key_orphan_count": orphan_total, "tables": tables,
        "data_values_exported": False, "database_mutated": False,
        "limitations": [
            "Counts are point-in-time aggregates and do not establish feature parity.",
            "Only declared SQLite foreign keys are checked; application-level references and JSON IDs need domain-specific audits.",
            "A zero orphan count does not prove authorization, visibility, or semantic equivalence.",
        ],
    }

def open_read_only(database_path: Path) -> sqlite3.Connection:
    resolved = database_path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"database file does not exist: {resolved}")
    uri = "file:" + quote(resolved.as_posix(), safe="/:") + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path)
    args = parser.parse_args()
    connection = open_read_only(args.database)
    try:
        report = build_report(connection)
    finally:
        connection.close()
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
