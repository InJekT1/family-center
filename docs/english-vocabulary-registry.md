# Cumulative English vocabulary registry

## Purpose

The course has one canonical vocabulary identity across A1, A2, B1, B2, C1 and C2. Level-specific lesson banks remain the authoring sources; the registry is the shared index used for unique-unit counting, progress migration and later unified review.

## Unit identity

- The default identity is the normalized English headword or expression.
- Normalization applies Unicode NFKC, case folding, apostrophe normalization, trimming of surrounding punctuation and whitespace collapsing.
- Multiword expressions remain intact: `get up` is one unit and is not split into two words.
- A repeated headword in a later level maps to the existing unit. Its translations, examples, levels and source references are merged; it does not increase the unique count.
- A genuinely different sense may be represented explicitly with `senseId`. Do not add a new sense merely because a translation has stylistic synonyms.
- Stable IDs are generated from the normalized identity, not from array position or level. Reordering a lesson bank therefore does not change the canonical ID.

## Source adapters

The registry reads the existing A1 source from `FamilyEnglishVocabulary.words`, A2 from `FamilyEnglishA2.vocabulary()`, and B1-C2 from each level module's `vocabulary()` adapter. These adapters expose the existing content without changing the level-specific lesson and exam logic.

## Progress migration

Legacy keys are read-only migration sources:

- A1 course progress: `familyCenterEnglishVocab_v1`
- A1 word review: `familyCenterEnglishWordReview_v1`
- A2 word review: `familyCenterEnglishA2WordReview_v1`
- B1-C2 word review: `familyCenterEnglish{LEVEL}Words_v1`

Migrated progress is merged by canonical ID into `familyCenterEnglishVocabularyProgress_v1`. Higher repetition/knowledge counters are retained and the original stores are never deleted or overwritten. A migration-version marker makes the migration one-time; future schema changes must increment the registry version and add an explicit migration.

The registry metadata is stored in `familyCenterEnglishVocabularyRegistry_v1`. Both canonical keys are included in account-scoped English sync.

## Audit semantics

- `uniqueUnits`: distinct canonical learning units across all registered levels.
- `sourceEntries`: number of source rows before deduplication.
- `duplicateOccurrences`: source rows that resolve to an already registered unit.
- Per-level `uniqueEntries` counts unique identities within that level.
- Per-level `duplicateEntries` detects repeated rows inside the same level.
- `levels.{LEVEL}.uniqueNew` counts units first introduced at that level.
- `levels.{LEVEL}.cumulativeUnique` is the running total of unique units first introduced up to that level.

A row count is never presented as a unique vocabulary count. A1's 700-unit target must be validated against A1's own unique identities, not the total number of rows or the cumulative total.
