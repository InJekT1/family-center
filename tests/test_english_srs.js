'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const storage = new Map();
const context = {
  window: { FamilyEnglishSyncReady: true, FamilyEnglishLegacyImportPending: false, addEventListener() {}, dispatchEvent() {} },
  localStorage: {
    getItem(key) { return storage.has(key) ? storage.get(key) : null; },
    setItem(key, value) { storage.set(key, String(value)); }
  },
  Event: function Event(type) { this.type = type; },
  Date,
  console
};
vm.createContext(context);
vm.runInContext(fs.readFileSync('static/english_vocabulary_registry.js', 'utf8'), context);
const now = Date.now();
const oldCanonical = 'lex:get%20up::%D0%B2%D1%81%D1%82%D0%B0%D0%B2%D0%B0%D1%82%D1%8C';
storage.set('familyCenterEnglishSRS_v1', JSON.stringify({
  version: 1,
  items: { [oldCanonical]: { id: oldCanonical, word: 'get up', translation: 'вставать', step: 2, attempts: 5, dueAt: now + 86400000 } },
  imports: {}
}));
vm.runInContext(fs.readFileSync('static/english_srs.js', 'utf8'), context);
const registry = context.window.FamilyEnglishWordRegistry;
const srs = context.window.FamilyEnglishSRS;
const a1 = [{ word: 'get up', translation: 'вставать' }];
const a2 = [{ id: '2-0', word: 'get up', translation: 'подниматься' }];
registry.registerLevel('a1', a1);
registry.registerLevel('a2', a2);
assert.equal(registry.cumulativeCount('a2'), 1, 'same headword with a different translation must not be counted twice');
assert.equal(registry.uniqueWords(a1.concat(a2)).length, 1, 'exam vocabulary pool must deduplicate translation variants');
assert.equal(srs.idOf(a1[0]), srs.idOf(a2[0]));

const canonical = registry.identity('get up', 'вставать');
assert.ok(srs.get({ word: 'get up', translation: 'вставать' }), 'existing translation-sensitive SRS IDs must be rekeyed');
const firstImport = srs.importLegacy('a1', a1, [{
  id: canonical, canonicalId: canonical, word: 'get up', translation: 'вставать',
  interval: 2, streak: 2, attempts: 4, dueAt: now + 86400000
}]);
assert.equal(firstImport.imported, 1);
const secondImport = srs.importLegacy('a2', a2, [{
  id: '2-0', repetitions: 2, interval: 3, attempts: 2, dueAt: now + 2 * 86400000
}]);
assert.equal(secondImport.imported, 1);
assert.equal(srs.get(a2[0]).attempts, 5, 'rekeyed central history must be preserved while merging legacy attempts');
assert.deepEqual(Array.from(registry.get(canonical).translations).sort(), ['вставать', 'подниматься'].sort());
const vocabularyAudit = registry.audit();
assert.equal(vocabularyAudit.uniqueUnits, 1);
assert.equal(vocabularyAudit.sourceEntries, 2);
assert.equal(vocabularyAudit.registeredEntries, 2);
assert.equal(vocabularyAudit.duplicateOccurrences, 1);
assert.equal(vocabularyAudit.levels.a2.uniqueNew, 0, 'a repeated A1 headword must not count as a new A2 unit');
assert.equal(vocabularyAudit.levels.a2.cumulativeUnique, 1);
assert.deepEqual(Array.from(vocabularyAudit.duplicateGroups[0].levels).sort(), ['a1', 'a2']);
registry.registerLevel('c2', [{ word: 'untranslated item' }, { translation: 'без английского слова' }]);
const qualityAudit = registry.audit();
assert.equal(qualityAudit.missingTranslations.length, 1);
assert.equal(qualityAudit.sourceErrors.length, 2, 'invalid source rows must be visible in the audit');
assert.equal(srs.get(a2[0]).step, 2, 'A1 and A2 progress must merge using the strongest interval');
srs.importLegacy('a2', a2, [{ id: '2-0', repetitions: 2, interval: 3, attempts: 4, dueAt: now + 3 * 86400000 }]);
assert.equal(srs.get(a2[0]).attempts, 5, 're-import must be idempotent');
assert.equal(srs.get(a2[0]).step, 2, 'A2 interval in days must be converted to the shared step correctly');
assert.equal(srs.get(a2[0]).dueAt, now + 3 * 86400000, 'migration must preserve the latest scheduled review');
assert.equal(srs.stats('a1').total, 1);
assert.equal(srs.stats('a2').total, 1);
assert.equal(srs.due(a1.concat(a2), now).length, 0, 'a shared item should appear once and obey its due date');


storage.set('familyCenterEnglishVocab_v1', JSON.stringify({
  0: { step: 4, due: '2026-12-20', seen: 7 }
}));
const a1ProgressImport = srs.importLegacy('a1-course', [{ index: 0, word: 'get up', translation: 'вставать' }], {});
assert.equal(a1ProgressImport.imported, 1, 'legacy A1 course progress must migrate by word index');
assert.equal(srs.get(a1[0]).step, 4);
assert.ok(srs.get(a1[0]).dueAt > now, 'legacy YYYY-MM-DD due date must be converted');
const untouchedImport = srs.importLegacy('a1-untouched', [{ index: 0, word: 'book', translation: 'книга' }], {
  0: { step: 0, due: '2026-12-17', seen: 0 }
});
assert.equal(untouchedImport.imported, 0, 'default unstudied rows must not count as learned');

const apple = { word: 'apple', translation: 'яблоко' };
registry.registerLevel('b1', [apple]);
const rated = srs.rate(apple, true, now);
assert.equal(rated.step, 1);
assert.equal(rated.dueAt, now + 86400000);
assert.equal(srs.due([apple], now).length, 0);
assert.equal(srs.due([apple], now + 2 * 86400000).length, 1);

const oldA1Review = {
  id: 'Базовые слова::get up', word: 'get up', category: 'Базовые слова',
  step: 3, seen: 7, dueAt: now + 4 * 86400000
};
storage.set('familyCenterEnglishWordReview_v1', JSON.stringify([oldA1Review]));
srs.importLegacy('a1', a1, []);
assert.ok(srs.get(a1[0]).attempts >= 7, 'A1 category::word review IDs must resolve by their headword');

const wrappedA2Word = { id: '2-1', word: 'take off', translation: 'взлетать' };
registry.registerLevel('a2', [a2[0], wrappedA2Word]);
storage.set('familyCenterEnglishA2WordReview_v1', JSON.stringify({
  items: [{ id: '2-1', repetitions: 3, interval: 3, attempts: 6, dueAt: now + 2 * 86400000 }]
}));
const wrappedA2Import = srs.importLegacy('a2', [wrappedA2Word], []);
assert.equal(wrappedA2Import.imported, 1, 'wrapped A2 {items:[...]} progress must migrate');
assert.equal(srs.get(wrappedA2Word).attempts, 6);

function oldRegistryId(word) {
  const normalize = value => String(value || '').normalize('NFKC').toLocaleLowerCase('en')
    .replace(/[’‘]/g, "'").replace(/^[\s"'“”([{]+|[\s"'“”.,!?;:)}\]]+$/g, '').replace(/\s+/g, ' ').trim();
  const key = normalize(word.word) + '::' + normalize(word.senseId || 'default');
  let h = 2166136261, g = 0x9e3779b9;
  for (let i = 0; i < key.length; i++) {
    const code = key.charCodeAt(i);
    h ^= code; h = Math.imul(h, 16777619);
    g = Math.imul(g ^ code, 0x85ebca6b);
  }
  return 'ev1-' + (h >>> 0).toString(36) + (g >>> 0).toString(36);
}
storage.set('familyCenterEnglishVocabularyProgress_v1', JSON.stringify({
  [oldRegistryId(a1[0])]: { step: 4, attempts: 9, seen: 9, dueAt: now + 5 * 86400000 }
}));
for (const level of ['b1', 'b2', 'c1', 'c2']) {
  const word = { id: 'legacy-0', word: 'legacy ' + level, translation: 'старое ' + level };
  registry.registerLevel(level, [word]);
  const key = 'familyCenterEnglish' + level.toUpperCase() + 'Words_v1';
  storage.set(key, JSON.stringify({ 'legacy-0': { step: 2, attempts: 5, dueAt: now + 3 * 86400000 } }));
  const result = srs.importLegacy(level, [word], {});
  assert.equal(result.imported, 1, level + ' legacy progress must migrate by stable source ID');
  assert.equal(srs.get(word).attempts, 5);
}
assert.equal(srs.get(a1[0]).attempts, 9, 'prior cumulative-registry progress must merge into the canonical SRS record');
assert.equal(srs.get(a1[0]).step, 4, 'prior cumulative-registry learning step must be preserved');
assert.ok(storage.has('familyCenterEnglishVocabularyProgress_v1'), 'legacy cumulative progress must remain on the device');
const retry = srs.rate(apple, false, now + 2 * 86400000);
assert.equal(retry.step, 0);
assert.equal(retry.dueAt, now + 2 * 86400000 + 10 * 60 * 1000);

const deferredStorage = new Map();
const deferredListeners = {};
const deferredContext = {
  window: {
    FamilyEnglishSyncReady: false,
    FamilyEnglishLegacyImportPending: true,
    addEventListener(name, callback) { deferredListeners[name] = callback; },
    dispatchEvent() {}
  },
  localStorage: {
    getItem(key) { return deferredStorage.has(key) ? deferredStorage.get(key) : null; },
    setItem(key, value) { deferredStorage.set(key, String(value)); }
  },
  Event: function Event(type) { this.type = type; },
  Date,
  console
};
vm.createContext(deferredContext);
vm.runInContext(fs.readFileSync('static/english_vocabulary_registry.js', 'utf8'), deferredContext);
vm.runInContext(fs.readFileSync('static/english_srs.js', 'utf8'), deferredContext);
const deferredRegistry = deferredContext.window.FamilyEnglishWordRegistry;
const deferredSrs = deferredContext.window.FamilyEnglishSRS;
const deferredWord = { id: '2-0', word: 'take care', translation: 'заботиться' };
deferredRegistry.registerLevel('a2', [deferredWord]);
deferredStorage.set('familyCenterEnglishA2WordReview_v1', JSON.stringify([
  { id: '2-0', repetitions: 3, interval: 3, attempts: 6, dueAt: now + 86400000 }
]));
const deferredResult = deferredSrs.importLegacy('a2', [deferredWord], []);
assert.equal(deferredResult.pending, true, 'legacy migration must wait for account sync and explicit consent');
assert.equal(deferredSrs.get(deferredWord), null, 'unscoped legacy progress must not be imported before consent');
const remoteWord = { word: 'book', translation: 'книга' };
const remoteId = deferredRegistry.identity(remoteWord.word, remoteWord.translation);
deferredStorage.set('familyCenterEnglishSRS_v1', JSON.stringify({
  version: 1,
  items: { [remoteId]: { id: remoteId, ...remoteWord, step: 2, attempts: 4, dueAt: now + 86400000 } },
  imports: {}
}));
deferredContext.window.FamilyEnglishSyncReady = true;
deferredListeners['family-english-sync-ready']();
assert.equal(deferredSrs.get(deferredWord), null, 'sync readiness alone must not bypass legacy ownership consent');
assert.equal(deferredSrs.get(remoteWord).attempts, 4, 'SRS state from the server snapshot must hydrate after the sync-ready event');
deferredContext.window.FamilyEnglishLegacyImportPending = false;
deferredListeners['family-english-legacy-imported']();
assert.equal(deferredSrs.get(deferredWord).attempts, 6, 'confirmed account-scoped legacy progress must be imported after consent');
assert.equal(deferredSrs.get(deferredWord).step, 3);


const legacyRegistryWord = { word: 'legacy cumulative', translation: 'старый прогресс' };
registry.registerLevel('a1', a1.concat([legacyRegistryWord]));
registry.registerLevel('a2', a2);
registry.registerLevel('b1', [apple]);
registry.registerLevel('b2', []);
registry.registerLevel('c1', []);
registry.registerLevel('c2', []);
const legacyNormalize = value => String(value || '').normalize('NFKC').toLocaleLowerCase('en')
  .replace(/[’‘]/g, "'").replace(/^[\s"'“”([{]+|[\s"'“”.,!?;:)}\]]+$/g, '').replace(/\s+/g, ' ').trim();
const legacyKey = legacyNormalize(legacyRegistryWord.word) + '::' + legacyNormalize('default');
let legacyHashA = 2166136261, legacyHashB = 0x9e3779b9;
for (let i = 0; i < legacyKey.length; i++) {
  const code = legacyKey.charCodeAt(i);
  legacyHashA ^= code;
  legacyHashA = Math.imul(legacyHashA, 16777619);
  legacyHashB = Math.imul(legacyHashB ^ code, 0x85ebca6b);
}
const oldRegistryWordId = 'ev1-' + (legacyHashA >>> 0).toString(36) + (legacyHashB >>> 0).toString(36);
storage.set('familyCenterEnglishVocabularyProgress_v1', JSON.stringify({
  [oldRegistryWordId]: { step: 3, attempts: 8, dueAt: now + 4 * 86400000 }
}));
srs.importLegacy('c2', [], {});
assert.equal(srs.get(legacyRegistryWord).attempts, 8, 'old cumulative-registry progress must migrate to the canonical SRS ID');
assert.equal(srs.get(legacyRegistryWord).step, 3);
srs.importLegacy('c2', [], {});
assert.equal(srs.get(legacyRegistryWord).attempts, 8, 'legacy registry progress migration must be one-time and idempotent');

console.log('Shared English SRS tests passed: canonical deduplication, migration, idempotency, intervals, and retry scheduling.');
