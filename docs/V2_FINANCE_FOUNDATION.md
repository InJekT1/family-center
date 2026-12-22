# V2 finance foundation

The V2 finance module is isolated from legacy finance tables. It does not read or
write legacy transactions, piggy banks, mandatory payments, family fund balances,
or close snapshots. No legacy records are migrated by this module.

## Current API

- `GET /api/v2/finance/summary` — current-period shared totals, the caller's own
  personal totals, visible transactions, and active categories.
- `GET /api/v2/finance/cycle` — configured payday contributors and current cycle.
- `PUT /api/v2/finance/cycle` — the family administrator configures multiple
  monthly income dates (1–31) for each family member. The finance dashboard exposes
  this editor to administrators. The close day is the latest configured income date
  across the family; without configured dates, the compatibility default is day 9.
- `POST /api/v2/finance/transactions` — records income or expense in the current cycle.
- `POST /api/v2/finance/categories` — adds a family category.
- `GET /api/v2/finance/accounts` — lists shared accounts and the caller's private accounts.
- `POST /api/v2/finance/accounts` — creates a savings account/envelope.
- `POST /api/v2/finance/accounts/{id}/adjust` — adds to or withdraws from an account,
  with a balance floor of zero and an auditable ledger entry.
- `GET /api/v2/finance/accounts/{id}/history` — account change history with resulting
  balance and note.
- `GET /api/v2/finance/mandatory` — lists shared definitions and the caller's private
  definitions.
- `POST /api/v2/finance/mandatory` — creates a recurring mandatory-payment definition
  with due day and category.
- `POST /api/v2/finance/mandatory/{id}/pay` — records payment as an expense transaction
  and creates a per-period run record; duplicate payment is rejected.
- `GET /api/v2/finance/mandatory/runs` — lists payment executions for the current period.
- `POST /api/v2/finance/period/close` and `/reopen` — changes the current cycle's
  open/closed state. Reopen is restricted to the current cycle; it never selects an
  older closed period. The last close timestamp and actor remain as audit metadata
  after reopening. Closed periods reject new transactions.

Mutations require the V2 CSRF token. Records are family-scoped. Personal transactions
are visible only to their owner in summaries; shared totals exclude personal entries.
Money inputs accept no more than two decimal places (kopecks).

## Cycle boundaries

The monthly close day is the latest configured income date across all family members.
Each member can have several income dates (for example, 5, 10, 15, and 25 across the
household). A period starts the day after the previous month's close day and ends on
the current month's close day. Payday days beyond a month's length are clamped to that
month's last day. With no configured paydays, the compatibility default is day 9.

## Deliberate limitations before production use

This is a new V2 ledger foundation, not a cutover of legacy finance. Savings-account
balance adjustments now create auditable entries with resulting balances.
Mandatory-payment execution creates an expense transaction and a per-period run record.

Fund/envelope transfers, salary-arrival reconciliation, receipts, budgets, debt
schedules, and a reversible close snapshot are not yet implemented. Period close
currently changes period status only; it does not archive or move transactions or
reset balances. Do not apply finance migrations 0004–0006 to production or expose
V2 finance as the household's source of truth until the full data mapping,
accounting workflows, migration dry-run, and restore/rollback tests are complete.


## Account-to-account transfers

V2 supports an explicit transfer between two visible, active accounts in the
same family. The operation debits the source and credits the destination in a
single database transaction and creates one transfer record plus two linked
account-ledger entries. Both accounts must be visible to the acting member;
private accounts remain owner-only. Transfers do not create income or expense
transactions and therefore do not inflate monthly income/expense summaries.

The API validates positive amounts to kopeck precision, rejects same-account
transfers and insufficient source balances, and explicitly rolls back the whole operation if the
credit, ledger flush, or commit fails. The paired ledger entries share a transfer_id.

Automatic allocation of a salary transaction across funds is intentionally not
automated yet: it needs an explicit rule for the source account, the relation
to the original income transaction, and whether allocations are editable or
reversible. A transfer is now a safe primitive for that later workflow; it is
not a substitute for an unapproved allocation policy.
