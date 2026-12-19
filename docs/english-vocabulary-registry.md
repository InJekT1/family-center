# Cumulative English vocabulary registry

## Purpose

The A1–C2 lesson banks remain the authored source of course content. A shared registry gives each English headword/expression one stable identity so repeated words across levels do not inflate unique vocabulary totals.

## Identity rules

- The canonical identity is the normalized English headword/expression; translation does not create a second identity.
- Normalization applies Unicode NFKC, case normalization, apostrophe and dash normalization, punctuation cleanup, and whitespace collapsing.
- Multiword expressions remain one unit (for example, `get up`).
- Different translations and examples are retained on the same entry.
- IDs use the `lex:` prefix and the encoded normalized headword, so reordering level arrays does not change identity.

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

Configured planning targets are A1 700, A2 1,200, B1 2,000, B2 4,000, C1 6,000, and C2 8,000 unique headwords/expressions. These are targets, not claims that the current content has already reached those counts.

## Review progress

`static/english_srs.js` stores review state separately from vocabulary definitions. It keys progress by the canonical lexical ID, rekeys existing records when the registry becomes available, and merges imported records while retaining the strongest learning counters and review history. This prevents the same headword from receiving separate progress records merely because it appears in several levels.

Legacy progress is imported through the SRS adapter using the level's local word IDs. Original lesson banks and legacy stores are not deleted by the registry.

## Counting rules

A source row is not automatically a unique learning unit. Unique totals must be calculated from canonical IDs after registration and deduplication. Repeated headwords across levels count once in cumulative totals; multiword expressions count as one unit. Do not describe target counts as achieved until the runtime registry snapshot confirms them.
