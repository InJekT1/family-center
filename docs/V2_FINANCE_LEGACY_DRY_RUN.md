# V2 finance legacy migration — dry-run specification

Status: planning only. This document defines a non-mutating migration audit; it is
not authorization to migrate production data.

## Safety invariants

- Never write into legacy finance tables during V2 rollout.
- Do not copy records between families; every source row must resolve to its
  original `family_id` and an existing destination family.
- Do not silently drop, reinterpret, or deduplicate source rows.
- A dry run must not create destination records or advance Alembic revisions.
- Any unresolved mapping makes the affected family report **blocked**.
- Migration must be repeatable: source identity is retained as a unique
  provenance key in the dedicated `legacy_record_maps_v2` table. The mapping
  row also stores a source fingerprint to detect changed legacy data on a later
  run; it is not permission to overwrite the destination.
- Personal records remain private to their owner; shared records are family
  visible. A missing owner or malformed privacy flag is an exception, not a
  default-to-shared case.

## Source-to-destination mapping candidates

| Legacy source | V2 destination | Mapping rule / unresolved concerns |
|---|---|---|
| `Category` | `FinanceCategory` | Map family, transaction type and name. Verify source type vocabulary and uniqueness. |
| `Transaction` | `FinanceTransaction` | Preserve family/user, type, category, amount, comment, personal flag and timestamp. Resolve a V2 period by the actual occurrence date, not by the legacy label. |
| `PiggyBank` | `FinanceAccount` | Preserve owner, family, name, target/current amount and shared/private visibility. Legacy allocation percentages and allowed-users semantics need explicit policy; never infer access. |
| `MandatoryPayment` | `FinanceMandatoryPayment` | Preserve owner, title, expected amount, sharing. Legacy monthly paid flag is a snapshot; do not convert it to an ongoing V2 run without a matching period and source evidence. |
| legacy salary days / family budget close day | `FinanceIncomeSchedule` / period rules | Normalize only valid day-of-month values. Preserve source values in audit output; conflicting values require visible policy. |
| `PeriodCloseSnapshot` | V2 period state / audit archive | Snapshot JSON may encode multiple sections and is not equivalent to a V2 period close. Archive and inspect before attempting reconstruction. |
| legacy finance transfer/receipt data | not yet mapped | Keep blocked until source model fields and relation semantics are inspected; do not coerce into income/expense rows. |

## Dry-run report per family

Report these values without changing data:

1. Source row counts per table. Destination counts are not reported because
   this dry-run currently opens only the legacy source database.
2. Sum of transaction amounts grouped by source transaction type and personal/shared.
3. Invalid or orphaned family/user/category/account references.
4. Unknown transaction types, non-positive amounts, missing timestamps, and
   category mismatches.
5. Every PiggyBank's source ID, owner, visibility, current balance and target;
   negative balances, sub-kopeck precision, invalid targets/names, unsupported
   per-user allow-lists and allocation metadata block migration.
6. Mandatory-payment definitions are projected individually. The legacy schema
   has no due-day field, so the V2 default is explicitly marked for confirmation.
   A true `remember_amount` flag blocks until its behavior has an approved mapping.
7. A deterministic source identity manifest for every finance row, with a
   SHA-256 fingerprint. Duplicate/missing source primary keys block the report.
   The V2 `legacy_record_maps_v2` table enforces one destination per source key
   and one source per destination row. Existing destination conflicts are not
   checked by the source-only dry-run; that requires a destination database.
8. Each PiggyBank is projected to a V2 account with an explicit opening
   balance and, when positive, a corresponding opening ledger entry. The
   destination balance remains unverified until a destination database is
   supplied; no reconciliation delta is fabricated.
9. Each transaction's occurrence date is projected to inclusive V2 period
   boundaries using the V2 close-day rule, including short-month clamping.
   Legacy labels remain visible and are not treated as authoritative dates.
10. Period labels and snapshots that cannot be deterministically mapped to
    salary-aligned inclusive boundaries.
11. Per-family status: `ready`, `ready_with_warnings`, or `blocked`, with
    explicit reasons.

## Reconciliation gates

- Transaction source count equals projected destination count, excluding only
  explicitly approved exceptions listed by source primary key.
- Amount totals reconcile at the same precision and grouping; rounding
  differences are reported, never hidden.
- Account opening/current balance differences are reported and signed off.
- Every migrated row retains source table + source primary key provenance.
- A second dry run against unchanged input produces an identical report.
- Tests exercise malformed references, duplicate provenance, privacy mapping,
  closed periods, and month-end boundaries.

## Execution phases (not yet implemented)

1. Read-only extractor, typed source inventory and deterministic source fingerprints.
2. Deterministic projection into V2-shaped objects with no database writes.
3. Machine-readable JSON report plus human-readable summary.
4. Dedicated provenance schema is installed by V2 migration 0015; no legacy rows
   are written by this migration.
5. Review exceptions and approve explicit per-family decisions.
6. Only after separate authorization: transactional migration in staging,
   destination-side provenance conflict checks, reconciliation, backup
   verification, and rollback rehearsal.
7. Production migration requires explicit user approval and a deployment window.

This spec deliberately leaves unclear historical semantics unmapped. It is safer
to block and ask than to produce plausible but incorrect family-finance history.


## Destination provenance reconciliation

The read-only helper `reconcile_provenance_manifest(expected, existing)` compares
the source manifest with rows already present in `legacy_record_maps_v2`.
It distinguishes:

- `complete`: every source row has exactly one matching destination mapping;
- `incomplete`: mappings are missing, with no detected identity conflict;
- `blocked`: duplicate source/destination keys, changed source fingerprints,
  family mismatch, malformed mapping rows, or mappings for source rows that no
  longer exist.

A fingerprint mismatch is never auto-repaired. A missing mapping is not
automatically inserted. The helper is deliberately read-only and reports
`database_mutated: false`; actual staging writes and transaction/rollback
rehearsal remain a separate, explicitly authorized phase.


### Strict destination validation

Provenance reconciliation now validates destination type against the source
record kind: categories → `finance_categories_v2`, transactions →
`finance_transactions_v2`, piggy banks → `finance_accounts_v2`, and
mandatory payments → `finance_mandatory_payments_v2`. Period-close snapshots
remain intentionally unmapped because there is no approved archive destination.
Destination IDs must be positive integers, family IDs must be positive integers,
and SHA-256 fingerprints must be 64 hexadecimal characters. Invalid mappings
block reconciliation rather than being counted as missing or matched.


## Target-schema loss prevention

The dry-run blocks transaction amounts that cannot be represented to kopeck
precision, comments over 500 characters, category names over 80 characters,
account names over 100 characters, and mandatory-payment titles over 120
characters. It also blocks archived transactions and non-empty legacy
`author_name`: the current V2 transaction schema has no equivalent fields.
These values must not be truncated or silently discarded. Active transactions
with representable fields remain eligible for a later staging rehearsal.


## Transactional staging rehearsal (provenance layer only)

`scripts/finance_migration_rehearsal.py` adds a guarded SQLite-only rehearsal
for provenance rows. It refuses to write unless the target contains exactly one
`migration_rehearsal_guard` row marked `staging`, checks that the proposed
mapping set is complete and conflict-free before writes, inserts the batch in
one transaction, and rechecks the full manifest before commit. An insert or
verification failure rolls back the entire batch. Tests cover successful
commit, incomplete preflight, a simulated mid-batch insert failure, absent
guard, and a database marked as production.

This exercises the provenance ledger transaction boundary only. It does not
copy finance categories, transactions, accounts, or mandatory payments and is
not a production migration tool.


### Idempotent reruns

A repeated staging rehearsal now recognizes exact pre-existing provenance
mappings and skips them without inserting duplicates. Existing mappings with a
different family, destination, or source fingerprint are treated as conflicts
and block the run. The test suite executes the same batch twice and confirms
that the second run inserts zero rows, then attempts a conflicting destination
and confirms the existing ledger remains unchanged.


### Destination-row existence and family checks

The staging provenance rehearsal now verifies each proposed destination row
before writing its provenance link. The destination table must match the source
kind, exist in the staging schema, contain the referenced destination ID, and
belong to the same family as the source row. Missing or cross-family destination
rows abort the transaction before any provenance record is written. This is
still a provenance verification step; it does not itself create or copy finance
records.


### Deterministic V2-shaped projections

The read-only report now includes explicit V2-shaped projections for finance
categories and eligible transactions. Transaction projections preserve source
ID, family/user, type, category, amount, comment, privacy and salary-contribution
flags, occurrence timestamp, and the calculated inclusive period boundaries.
They deliberately do not invent a destination period ID: period rows must be
created and verified separately before a transaction writer can attach them.
The projections are sorted deterministically and remain non-mutating.


### Staging destination-field equivalence checks

The guarded staging rehearsal accepts optional expected destination field values on each candidate mapping. When supplied, it checks that every projected field exists in the target schema and exactly matches the existing destination row; identity fields (`id`, `family_id`) cannot be overridden. A missing field, unknown field, or value mismatch aborts the same transaction before provenance rows are committed. This verifies pre-created staging rows only: it does not write or update finance data. The check is opt-in per candidate until each legacy source kind has a fully approved projection contract.
