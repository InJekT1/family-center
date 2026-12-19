# Cumulative English vocabulary registry

## Purpose

The A1–C2 lesson banks remain the authored source of course content. A shared registry gives each English headword/expression one stable identity so repeated words across levels do not inflate unique vocabulary totals.

## Identity rules

- The canonical identity is the normalized English headword/expression; translation does not create a second identity.
- When a source explicitly supplies `senseId`, that normalized sense is appended to the identity so distinct meanings of one spelling can be studied and tracked separately. Without `senseId`, the legacy `lex:` ID remains unchanged.
- Normalization applies Unicode NFKC, case normalization, apostrophe and dash normalization, punctuation cleanup, and whitespace collapsing.
- Multiword expressions remain one unit (for example, `get up`).
- Different translations and examples are retained on the same entry when they share the same explicit sense.
- IDs use the `lex:` prefix and the encoded normalized headword, with an optional `::sense:` suffix; reordering level arrays does not change identity.

## Runtime API

The browser API is `window.FamilyEnglishWordRegistry` in `static/english_vocabulary_registry.js`.

- `identity(word, translation, senseId)`: stable canonical ID.
- `registerLevel(level, items)`: register a level's vocabulary bank.
- `uniqueCount(level)`: count unique identities within one level.
- `cumulativeCount(level)`: count unique identities introduced through the selected level.
- `uniqueWords(items)`: deduplicate a list by canonical identity.
- `wordsForLevel(level)`: return the unique words for a level with merged translations, aliases, levels, and examples.
- `allUniqueWords()`: return the complete deduplicated registry.
- `snapshot()`: return configured targets and registered entry/unique counts.

Configured planning targets are A1 700, A2 1,200, B1 2,000, B2 4,000, C1 6,000, and C2 8,000 unique learning units (headwords/expressions, with explicit senses where needed). These are targets, not claims that the current content has already reached those counts.

## Vocabulary audit

Use `FamilyEnglishWordRegistry.audit()` when validating a content import. It reports:
- `sourceEntries`: raw rows supplied by the level banks.
- `registeredEntries`: rows accepted into the registry after required-field validation.
- `uniqueUnits`: canonical headwords/expressions after deduplication.
- `duplicateOccurrences` and `duplicateGroups`: repeated canonical identities and the levels in which they occur.
- `missingTranslations` and `sourceErrors`: incomplete or invalid source rows.
- `byLevel`: source, registered, unique, and within-level duplicate counts.
- `levels.{LEVEL}.uniqueNew` and `cumulativeUnique`: units first introduced at a level and the running unique total through that level.

`uniqueCount(level)` counts distinct identities within one level; `cumulativeCount(level)` counts the union of identities from A1 through that level. Never use raw source-row counts as a learning-progress total. The configured targets in the registry are planning targets and must remain separate from achieved counts.

## Review progress

`static/english_srs.js` stores review state separately from vocabulary definitions. It keys progress by the canonical lexical ID, rekeys existing records when the registry becomes available, and merges imported records while retaining the strongest learning counters and review history. This merges progress when the same headword and sense appear in several levels, while keeping explicitly distinct senses in separate progress records.

Legacy progress is imported through the SRS adapter using the level's local word IDs. Original lesson banks and legacy stores are not deleted by the registry.

Progress written by the previous cumulative registry (`ev1-` IDs) is also migrated once into the shared SRS after all six level banks are registered. The adapter reconstructs each old registry ID from its legacy normalization rules, maps it to the current canonical lexical ID, and records a `legacy-registry-v1` migration marker. The original compatibility stores are retained.

## Lesson-bank sources and legacy keys

The registry indexes the existing lesson banks; it does not replace them or rewrite their lesson/exam logic. The A1 bank is `FamilyEnglishVocabulary.words` and is registered by `static/english_units.js`; A2 and B1–C2 register their current level banks from their respective level modules. Registration is performed once the registry and the level bank are both available.

The shared SRS key is `familyCenterEnglishSRS_v1`. During migration, the adapter can read the legacy progress stores:
- A1 course progress: `familyCenterEnglishVocab_v1`
- A1 word review: `familyCenterEnglishWordReview_v1`
- A2 word review: `familyCenterEnglishA2WordReview_v1`
- B1–C2 word review: `familyCenterEnglish{LEVEL}Words_v1`

The registry metadata and compatibility progress stores are `familyCenterEnglishVocabularyRegistry_v1` and `familyCenterEnglishVocabularyProgress_v1`. The SRS also migrates progress written by the earlier cumulative registry (its `ev1-` IDs) after all six banks are registered and account sync/legacy consent are complete. Keep these legacy keys in the account-scoped sync allowlist while old course screens or migration code still read them. New review history belongs in the shared SRS store and is keyed by canonical lexical identity, not by a level-specific array index. Original compatibility stores are not deleted by migration.

## Account-scoped sync and legacy consent

English progress keys are namespaced by both the signed-in user and family, so switching family members on the same device does not mix their learning records. The sync module exposes `FamilyEnglishSyncReady` and the `family-english-sync-ready` event only after the account snapshot has been applied (also when the server is temporarily unavailable); migration code can wait for this boundary before reading account data.

Unscoped legacy keys are not imported automatically because their owner cannot be inferred on a shared device. The learner can inspect the old sections and explicitly confirm importing them into the current account. The sync layer signals a pending import with `FamilyEnglishLegacyImportPending`, clears it after confirmation, and emits `family-english-legacy-imported`. Original unscoped records are retained on the device; the account-scoped copy is then synchronized with the server.

The server allowlist and client sync-key list must remain identical. When adding a progress key, update both `static/english_sync.js` and `ENGLISH_COURSE_PROGRESS_KEYS` in `app/main.py`; test exact parity to avoid silent loss during synchronization.

## Counting rules

A source row is not automatically a unique learning unit. Unique totals must be calculated from canonical IDs after registration and deduplication. Repeated headwords across levels count once in cumulative totals; multiword expressions count as one unit. Do not describe target counts as achieved until the runtime registry snapshot confirms them.
