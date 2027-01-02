# V2 finance legacy mapping review

This document describes a conservative mapping review for the legacy ORM in
`app/models.py` and the V2 finance models in
`app/v2/modules/finance/models.py`. It is a design inventory, not an
authorization to migrate data.

## Candidate mappings

| Legacy source | V2 destination | Current assessment |
| --- | --- | --- |
| `Category` (`family_id`, `t_type`, `name`) | `FinanceCategory` | Candidate mapping. Duplicate family/type/name identities must be resolved first. |
| `Transaction` (`family_id`, `user_id`, `type`, `category`, `amount`, `comment`, `is_personal`, `is_salary_contribution`, `created_at`) | `FinanceTransaction` | Candidate only after owner, category, amount, and historical period reconciliation. |
| `PiggyBank` (`owner_id`, `name`, `current_amount`, `target_amount`, `is_shared`) | `FinanceAccount` | Candidate mapping for core account fields. Opening balance ledger entry and metadata retention still need a defined migration contract. |
| `MandatoryPayment` (`owner_id`, `title`, `default_amount`, `is_shared`) | `FinanceMandatoryPayment` | Candidate mapping for recurring definition only. |
| `Family.budget_close_day` | Existing V2 family setting / `FinancePeriod` rules | Preserve configured value; historical period boundaries still require reconciliation. |

## Known semantic gaps — do not silently discard

- `Transaction.period_label` and `Transaction.is_archived` have no direct
  fields on `FinanceTransaction`. A historical period must not be guessed from
  a display label or current salary schedule. Archived transactions need an
  explicit retention strategy because V2 transactions do not carry an archive
  flag.
- `Transaction.author_name` is display/audit context. Confirm that the legacy
  `user_id` is valid and decide whether the V2 user relation is sufficient
  before dropping the copied author text.
- `PiggyBank.sub_tag`, `is_main`, `months_to_goal`, allocation settings,
  and `allowed_users` do not all have direct V2 account fields. In particular,
  the legacy allowed-user list can express finer visibility than V2's
  owner/shared model. Any account whose visibility cannot be represented
  exactly must block automatic migration.
- `PiggyBank.current_amount` can seed a V2 account balance, but a matching
  opening `FinanceAccountEntry` (with the same resulting balance) is needed
  if the ledger is expected to explain the balance.
- `MandatoryPayment.is_paid_this_month` is a mutable single flag, not a
  payment history. It cannot safely become a V2
  `FinanceMandatoryPaymentRun` without identifying the exact historical
  period, payer, and linked expense transaction.
- `PeriodCloseSnapshot` is an undo snapshot (`previous_period`,
  `next_period`, JSON payload, active marker), not a complete period-close
  event log. Its JSON keys can be inventoried, but the payload must be
  interpreted before it can influence V2 periods or balances.
- The legacy ORM defines no separate finance-transfer model. A transaction
  with an unknown type such as `transfer` is therefore an exception, not
  something to convert automatically. `PurchaseReceipt` belongs to the
  shopping/receipt workflow and must not be treated as a finance transfer or
  ledger transaction without a separately approved reconciliation rule.

## Migration gates

1. Keep the source database read-only and preserve a separate backup.
2. Resolve every blocking issue in the dry-run report, including ownership,
   category identity, invalid amounts, malformed snapshot JSON, and multiple
   active snapshots.
3. Approve explicit rules for archived transactions, historical period
   assignment, account metadata/visibility, opening ledger entries, and
   mandatory-payment state.
4. Run a trial only against a disposable copy of the source and an isolated
   destination database.
5. Compare source and destination counts, signed/unsigned totals by type and
   privacy scope, account balances, and all excluded/retained rows.
6. Do not write to production or deploy until the trial report is reviewed and
   separately approved.

No production data, credentials, or personal transaction values belong in
fixtures or this document.
