(() => {
  'use strict';
  // One canonical registry for vocabulary across A1-C2. Legacy stores remain intact.
  const VERSION = 1;
  const STORAGE_KEY = 'familyCenterEnglishVocabularyRegistry_v1';
  const PROGRESS_KEY = 'familyCenterEnglishVocabularyProgress_v1';
  const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
  const normalize = value => String(value || '').normalize('NFKC').toLocaleLowerCase('en')
    .replace(/[’‘]/g, "'").replace(/^[\s"'“”([{]+|[\s"'“”.,!?;:)}\]]+$/g, '')
    .replace(/\s+/g, ' ').trim();
  const hash = value => {
    let h = 2166136261, g = 0x9e3779b9;
    for (let i = 0; i < value.length; i++) {
      const code = value.charCodeAt(i);
      h ^= code; h = Math.imul(h, 16777619);
      g = Math.imul(g ^ code, 0x85ebca6b);
    }
    return (h >>> 0).toString(36) + (g >>> 0).toString(36);
  };
  const keyOf = row => normalize(row.word) + '::' + normalize(row.senseId || 'default');
  const read = key => { try { return JSON.parse(localStorage.getItem(key) || 'null'); } catch (_) { return null; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (_) { return false; } };
  const registry = new Map(), aliases = new Map(), occurrences = [];
  const sourceErrors = [];

  function addSource(level, rows, sourceName) {
    if (!LEVELS.includes(level) || !Array.isArray(rows)) {
      sourceErrors.push({ level, source: sourceName, reason: 'invalid-source' }); return;
    }
    rows.forEach((raw, index) => {
      const row = raw || {};
      const word = String(row.word || '').trim();
      const translation = String(row.translation || row.ru || '').trim();
      if (!word) { sourceErrors.push({ level, source: sourceName, index, reason: 'missing-word' }); return; }
      const key = keyOf(row);
      let item = registry.get(key);
      if (!item) {
        item = {
          id: 'ev1-' + hash(key), key, word, translation,
          translations: translation ? [translation] : [],
          hint: String(row.hint || ''), partOfSpeech: String(row.partOfSpeech || ''),
          example: String(row.example || ''), exampleRu: String(row.exampleRu || ''),
          category: String(row.category || row.group || row.theme || ''),
          firstLevel: level, levels: [], sources: [], sourceIds: []
        };
        registry.set(key, item);
      } else {
        if (translation && !item.translations.includes(translation)) item.translations.push(translation);
        if (!item.translation && translation) item.translation = translation;
        if (!item.example && row.example) item.example = String(row.example);
        if (!item.exampleRu && row.exampleRu) item.exampleRu = String(row.exampleRu);
        if (!item.hint && row.hint) item.hint = String(row.hint);
        if (!item.category && (row.category || row.group || row.theme)) item.category = String(row.category || row.group || row.theme);
      }
      if (!item.levels.includes(level)) item.levels.push(level);
      const sourceId = row.id !== undefined ? String(row.id) : (row.index !== undefined ? String(row.index) : String(index));
      const sourceRef = { level, source: sourceName, sourceId, index };
      item.sources.push(sourceRef);
      item.sourceIds.push(level + ':' + sourceId);
      aliases.set(level + ':' + sourceId, item.id);
      aliases.set(level + ':' + key, item.id);
      // A1's historic review queue used category::word rather than an index.
      if (row.category) aliases.set('A1:legacy:' + normalize(row.category + '::' + word), item.id);
      occurrences.push({ level, key, word, id: item.id, source: sourceName, index });
    });
  }

  function collectSources() {
    const a1 = window.FamilyEnglishVocabulary;
    if (a1 && Array.isArray(a1.words)) addSource('A1', a1.words, 'english_course');
    const a2 = window.FamilyEnglishA2;
    if (a2 && typeof a2.vocabulary === 'function') addSource('A2', a2.vocabulary(), 'english_a2');
    ['B1', 'B2', 'C1', 'C2'].forEach(level => {
      const api = window['FamilyEnglish' + level];
      if (api && typeof api.vocabulary === 'function') addSource(level, api.vocabulary(), 'english_' + level.toLowerCase());
    });
  }

  function mergeProgress(target, incoming) {
    const next = { ...(target || {}) };
    const source = incoming || {};
    ['step', 'seen', 'attempts', 'repetitions', 'mistakes', 'interval', 'streak', 'correct', 'total'].forEach(k => {
      if (Number.isFinite(Number(source[k]))) next[k] = Math.max(Number(next[k]) || 0, Number(source[k]) || 0);
    });
    ['dueAt', 'due'].forEach(k => {
      const values = [Number(next[k]) || 0, Number(source[k]) || 0].filter(Boolean);
      if (values.length) next[k] = Math.min(...values);
    });
    if (source.due && (!next.due || String(source.due) < String(next.due))) next.due = source.due;
    if (source.lastReviewedAt && (!next.lastReviewedAt || source.lastReviewedAt > next.lastReviewedAt)) next.lastReviewedAt = source.lastReviewedAt;
    if (source.updatedAt && (!next.updatedAt || source.updatedAt > next.updatedAt)) next.updatedAt = source.updatedAt;
    next.migratedFrom = Array.from(new Set([...(next.migratedFrom || []), ...(source.migratedFrom || [])]));
    return next;
  }

  function migrateLegacyProgress() {
    if (window.FamilyEnglishLegacyImportPending) return 0;
    const priorStatus = read(STORAGE_KEY) || {};
    if (Number(priorStatus.version) >= VERSION && priorStatus.migratedAt) return 0;
    const loadedLevels = new Set(occurrences.map(row => row.level));
    if (!LEVELS.every(level => loadedLevels.has(level))) return 0;
    const progress = read(PROGRESS_KEY) || {};
    let migrated = 0;
    const put = (id, value, legacyKey) => {
      if (!id || !value || typeof value !== 'object') return;
      progress[id] = mergeProgress(progress[id], { ...value, migratedFrom: [legacyKey] });
      migrated++;
    };
    const a1 = window.FamilyEnglishVocabulary;
    if (a1 && typeof a1.getProgress === 'function') {
      const old = a1.getProgress() || {};
      Object.keys(old).forEach(index => {
        const id = aliases.get('A1:' + index);
        put(id, old[index], 'familyCenterEnglishVocab_v1[' + index + ']');
      });
    }
    const a1Review = read('familyCenterEnglishWordReview_v1');
    if (Array.isArray(a1Review)) a1Review.forEach(item => {
      if (!item) return;
      const id = aliases.get('A1:legacy:' + normalize(item.id || ((item.category || '') + '::' + (item.word || ''))))
        || aliases.get('A1:' + normalize(item.category + '::' + item.word));
      put(id, item, 'familyCenterEnglishWordReview_v1');
    });
    const a2Review = read('familyCenterEnglishA2WordReview_v1');
    const a2Items = Array.isArray(a2Review) ? a2Review : (Array.isArray(a2Review && a2Review.items) ? a2Review.items : []);
    a2Items.forEach(item => put(aliases.get('A2:' + String(item.id)), item, 'familyCenterEnglishA2WordReview_v1'));
    LEVELS.slice(2).forEach(level => {
      const old = read('familyCenterEnglish' + level + 'Words_v1') || {};
      Object.keys(old).forEach(sourceId => put(aliases.get(level + ':' + sourceId), old[sourceId], 'familyCenterEnglish' + level + 'Words_v1'));
    });
    // Never mark migration complete unless the canonical progress snapshot was saved.
    if (migrated && !write(PROGRESS_KEY, progress)) return 0;
    const savedStatus = write(STORAGE_KEY, {
      version: VERSION, migratedAt: new Date().toISOString(),
      migratedRecords: migrated, sourceLevels: LEVELS.slice()
    });
    return savedStatus ? migrated : 0;
  }

  function audit() {
    const byLevel = {};
    LEVELS.forEach(level => {
      const rows = occurrences.filter(x => x.level === level);
      const unique = new Set(rows.map(x => x.key));
      byLevel[level] = { sourceEntries: rows.length, uniqueEntries: unique.size, duplicateEntries: rows.length - unique.size };
    });
    const groups = new Map();
    occurrences.forEach(row => {
      if (!groups.has(row.key)) groups.set(row.key, []);
      groups.get(row.key).push(row);
    });
    const duplicates = Array.from(groups.entries()).filter(([, rows]) => rows.length > 1).map(([key, rows]) => ({
      key, word: rows[0].word, levels: Array.from(new Set(rows.map(x => x.level))), occurrences: rows.length,
      canonicalId: rows[0].id
    }));
    const missing = Array.from(registry.values()).filter(x => !x.translation).map(x => ({ id: x.id, word: x.word }));
    let cumulative = 0;
    const levelSummary = {};
    LEVELS.forEach(level => {
      const introduced = Array.from(registry.values()).filter(x => x.firstLevel === level).length;
      cumulative += introduced;
      levelSummary[level] = { uniqueNew: introduced, cumulativeUnique: cumulative };
    });
    return {
      version: VERSION, uniqueUnits: registry.size, sourceEntries: occurrences.length,
      duplicateOccurrences: occurrences.length - registry.size, duplicateGroups: duplicates,
      missingTranslations: missing, sourceErrors, byLevel, levels: levelSummary
    };
  }

  collectSources();
  let migratedRecords = 0;
  const maybeMigrateLegacyProgress = () => {
    if (!document.body?.dataset.userId || !document.body?.dataset.familyId) return;
    if (!window.FamilyEnglishSyncReady || window.FamilyEnglishLegacyImportPending) return;
    migratedRecords = migrateLegacyProgress();
  };
  if (window.FamilyEnglishSyncReady) maybeMigrateLegacyProgress();
  else window.addEventListener('family-english-sync-ready', maybeMigrateLegacyProgress, { once: true });
  window.addEventListener('family-english-legacy-imported', maybeMigrateLegacyProgress);
  const api = {
    version: VERSION,
    normalizeWord: normalize,
    getAll: () => Array.from(registry.values()).map(item => ({ ...item, levels: item.levels.slice(), sources: item.sources.slice(), translations: item.translations.slice() })),
    getById: id => { const item = Array.from(registry.values()).find(x => x.id === id); return item ? { ...item } : null; },
    getProgress: () => read(PROGRESS_KEY) || {},
    saveProgress: (id, patch) => {
      if (!Array.from(registry.values()).some(item => item.id === id)) return false;
      const progress = read(PROGRESS_KEY) || {};
      progress[id] = { ...(progress[id] || {}), ...(patch || {}), updatedAt: new Date().toISOString() };
      if (!write(PROGRESS_KEY, progress)) return false;
      window.dispatchEvent(new CustomEvent('family-english-progress'));
      return true;
    },
    getDue: (now = Date.now()) => {
      const progress = read(PROGRESS_KEY) || {};
      return Array.from(registry.values()).filter(item => {
        const state = progress[item.id] || {};
        const dueAt = Number(state.dueAt) || (state.due ? Date.parse(String(state.due) + 'T00:00:00') : 0);
        return !dueAt || dueAt <= now;
      }).map(item => ({ ...item, progress: progress[item.id] || {} }));
    },
    getAudit: audit,
    getMigratedRecordCount: () => Number((read(STORAGE_KEY) || {}).migratedRecords) || migratedRecords,
    resolveLegacyId: (level, sourceId) => aliases.get(level + ':' + String(sourceId)) || null,
    isReady: () => registry.size > 0
  };
  window.FamilyEnglishVocabularyRegistry = api;
  window.dispatchEvent(new CustomEvent('family-english-vocabulary-registry-ready', { detail: { version: VERSION, uniqueUnits: registry.size } }));
})();