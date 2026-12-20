# V2 finance foundation

The v2 finance module is isolated from legacy finance tables. It does not read or write
legacy transactions, piggy banks, mandatory payments, family fund balances, or close
snapshots. No legacy records are migrated by this change.

## Current API

- `GET /api/v2/finance/summary` — current-period shared totals, the caller's own
  personal totals, visible transactions, and active categories.
- `GET /api/v2/finance/cycle` — configured payday contributors and current cycle.
- `PUT /api/v2/finance/cycle` — the family administrator configures multiple monthly
  income dates (1–31) for each family member. The close day is derived from the latest
  configured income date across the family; if none are configured, it remains day 9.
- `POST /api/v2/finance/transactions` — records income or expense in the current cycle.
- `POST /api/v2/finance/categories` — adds a family category.
- `GET /api/v2/finance/accounts` — lists shared accounts and the caller's private accounts.
- `POST /api/v2/finance/accounts` — creates a savings account/envelope.
- `POST /api/v2/finance/accounts/{id}/adjust` — adds to or withdraws from an account, with a balance floor of zero and an auditable entry.\n- `GET /api/v2/finance/accounts/{id}/history` — account change history with resulting balance and note.
- `GET /api/v2/finance/mandatory` — lists shared definitions and the caller's private definitions.
- `POST /api/v2/finance/mandatory` — creates a recurring mandatory-payment definition with due day and category.\n- `POST /api/v2/finance/mandatory/{id}/pay` — records payment as an expense transaction and creates a per-period run record; duplicate payment is rejected.\n- `GET /api/v2/finance/mandatory/runs` — lists payment executions for the current period.
- `POST /api/v2/finance/period/close` and `/reopen` — changes the current cycle's
  open/closed state. Closed periods reject new transactions.

Mutations require the v2 CSRF token. All records are family-scoped. Personal transactions
are visible only to their owner in summaries; shared totals exclude personal entries.

## Cycle boundaries

The monthly close day is the latest configured income date across all family members. Each member can have several income dates (for example, 5, 10, 15, and 25 across the household). A period
starts the day after the previous month's close day and ends on the current month's close
day. Payday days beyond a month's length are clamped to that month's last day. With no
configured paydays, the compatibility default is day 9.

## Deliberate limitations before production use

This is a new v2 ledger foundation, not a cutover of legacy finance. Savings-account balance adjustments are supported, but are not yet backed by
auditable ledger entries. Mandatory-payment execution, fund/envelope transfers,
salary-arrival reconciliation, receipts, budgets, debt schedules, and a reversible
close snapshot are not yet implemented. Period close currently changes period status only; it does not
archive or move transactions or reset balances. Do not apply finance migrations 0004–0006 to production
or expose v2 finance as the household's source of truth until the full data mapping,
accounting workflows, migration dry-run, and restore/rollback tests are complete.
