import json
import shutil
import subprocess
import unittest
from pathlib import Path


class EnglishCumulativeVocabularyRegistryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.registry = self.root / "static" / "english_vocabulary_registry.js"

    def test_registry_is_loaded_after_all_vocabulary_banks(self):
        index = (self.root / "templates" / "index.html").read_text(encoding="utf-8")
        registry_at = index.index("english_vocabulary_registry.js")
        for level in ("english_course.js", "english_a2.js", "english_b1.js", "english_b2.js", "english_c1.js", "english_c2.js"):
            self.assertLess(index.index(level), registry_at, level)

    def test_each_level_exposes_its_existing_vocabulary_without_replacing_legacy_progress(self):
        a2 = (self.root / "static" / "english_a2.js").read_text(encoding="utf-8")
        self.assertIn("vocabulary:()=>allA2Words()", a2)
        for level in ("b1", "b2", "c1", "c2"):
            script = (self.root / "static" / f"english_{level}.js").read_text(encoding="utf-8")
            self.assertIn("vocabulary:()=>allVocab()", script)
        registry = self.registry.read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishVocabularyProgress_v1", registry)
        self.assertIn("migrateLegacyProgress()", registry)
        self.assertIn("Legacy stores remain intact", registry)
        self.assertIn("!window.FamilyEnglishSyncReady", registry)
        self.assertIn("family-english-sync-ready", registry)

    def test_registry_and_progress_are_in_account_sync_namespace(self):
        sync = (self.root / "static" / "english_sync.js").read_text(encoding="utf-8")
        self.assertIn("familyCenterEnglishVocabularyRegistry_v1", sync)
        self.assertIn("familyCenterEnglishVocabularyProgress_v1", sync)
        for key in ("familyCenterEnglishWordReview_v1", "familyCenterEnglishA2WordReview_v1",
                    "familyCenterEnglishB1Words_v1", "familyCenterEnglishB2Words_v1",
                    "familyCenterEnglishC1Words_v1", "familyCenterEnglishC2Words_v1"):
            self.assertIn(key, sync)
        self.assertIn("FamilyEnglishLegacyImportPending", sync)
        self.assertIn("family-english-legacy-imported", sync)
        self.assertIn("window.FamilyEnglishSyncReady", sync)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for executable JavaScript registry tests")
    def test_deduplication_stable_ids_and_legacy_progress_migration(self):
        source = self.registry.read_text(encoding="utf-8")
        harness = r"""
global.window = global;
global.CustomEvent = class CustomEvent { constructor(type, options) { this.type = type; this.detail = options && options.detail; } };
global.dispatchEvent = () => true;
global.addEventListener = () => true;
global.document = {body:{dataset:{userId:'1',familyId:'1'}}};
window.FamilyEnglishSyncReady = true;
window.FamilyEnglishLegacyImportPending = false;
const store = new Map();
global.localStorage = {
  getItem: key => store.has(key) ? store.get(key) : null,
  setItem: (key, value) => store.set(key, String(value))
};
window.FamilyEnglishVocabulary = {
  words: [{word:'home',translation:'дом',category:'Базовые слова',index:0}],
  getProgress: () => JSON.parse(store.get('familyCenterEnglishVocab_v1'))
};
store.set('familyCenterEnglishVocab_v1', JSON.stringify({0:{step:2,seen:4,due:'2030-01-01'}}));
window.FamilyEnglishA2 = { vocabulary: () => [
  {id:'0-0',word:'HOME',translation:'дом',example:'I am at home.'},
  {id:'0-1',word:'get up',translation:'вставать',example:'I get up early.'}
]};
window.FamilyEnglishB1 = { vocabulary: () => [
  {id:'v0-0',word:'home',ru:'дом',example:'They returned home.'}
]};
window.FamilyEnglishB2 = { vocabulary: () => [{id:'v0-0',word:'home',ru:'дом'}] };
window.FamilyEnglishC1 = { vocabulary: () => [{id:'v0-0',word:'home',ru:'дом'}] };
window.FamilyEnglishC2 = { vocabulary: () => [{id:'v0-0',word:'home',ru:'дом'}] };
store.set('familyCenterEnglishWordReview_v1', JSON.stringify([
  {id:'Базовые слова::home',word:'home',category:'Базовые слова',step:3,seen:5,dueAt:1900000000000}
]));
store.set('familyCenterEnglishA2WordReview_v1', JSON.stringify({
  items:[{id:'0-0',repetitions:2,dueAt:1800000000000},{id:'0-1',repetitions:1,dueAt:1800000000000}]
}));
store.set('familyCenterEnglishB1Words_v1', JSON.stringify({'v0-0':{step:4,attempts:6,dueAt:1700000000000}}));
""" + "\n" + source + r"""
const api = window.FamilyEnglishVocabularyRegistry;
const audit = api.getAudit();
const all = api.getAll();
const home = all.find(x => x.word === 'home');
const phrase = all.find(x => x.word === 'get up');
const p = api.getProgress()[home.id];
if (audit.uniqueUnits !== 2) throw new Error('expected two unique units, got ' + audit.uniqueUnits);
if (audit.sourceEntries !== 7 || audit.duplicateOccurrences !== 5) throw new Error('duplicate audit mismatch');
if (!home || home.levels.length !== 6) throw new Error('home was not merged across levels');
if (api.resolveLegacyId('A2','0-0') !== home.id) throw new Error('legacy alias did not resolve to the canonical ID');
if (!phrase || phrase.word !== 'get up') throw new Error('multiword expression was not preserved');
if (p.step !== 4 || p.seen !== 5 || p.attempts !== 6) throw new Error('legacy progress was not merged');
if (p.dueAt !== 1700000000000) throw new Error('earliest due date was not preserved');
if (!store.has('familyCenterEnglishVocab_v1')) throw new Error('legacy progress was deleted');
console.log(JSON.stringify({uniqueUnits:audit.uniqueUnits,duplicates:audit.duplicateOccurrences,homeId:home.id,progress:p}));
"""
        result = subprocess.run(
            ["node", "-e", harness],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["uniqueUnits"], 2)
        self.assertEqual(payload["duplicates"], 5)
