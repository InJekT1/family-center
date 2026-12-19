'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
if (!globalThis.crypto?.subtle) throw new Error('Node.js WebCrypto is required');
globalThis.btoa = globalThis.btoa || (value => Buffer.from(value, 'binary').toString('base64'));
globalThis.atob = globalThis.atob || (value => Buffer.from(value, 'base64').toString('binary'));

const crypto = require('../static/local-security.js');
const { createSecureOfflineStore } = require('../static/secure-offline-store.js');
const identity = { user_id: 41, family_id: 9 };
const fast = { iterations: 100000 };

function memoryAdapter(legacy = { snapshots: [], queue: [] }) {
    const meta = new Map(), snapshots = new Map(), queue = new Map();
    const stores = { snapshots, queue };
    return {
        meta, stores, legacy,
        async getMeta(key) { return meta.get(key) || null; },
        async putMeta(value) { meta.set(value.key, structuredClone(value)); },
        async get(store, key) { return stores[store].get(String(key)) || null; },
        async getAll(store) { return [...stores[store].values()]; },
        async put(store, value) { stores[store].set(String(store === 'snapshots' ? value.key : value.action_id), structuredClone(value)); },
        async putMany(store, values) {
            for (const value of values) stores[store].set(String(store === 'snapshots' ? value.key : value.action_id), structuredClone(value));
        },
        async delete(store, key) { stores[store].delete(String(key)); },
        async deleteMany(store, keys) { for (const key of keys) stores[store].delete(String(key)); },
        async deleteProfileData(owner) {
            meta.delete(String(owner.user_id) + ':' + String(owner.family_id));
            for (const store of ['snapshots', 'queue']) {
                for (const [key, row] of stores[store]) {
                    if (row.user_id === owner.user_id && row.family_id === owner.family_id) stores[store].delete(key);
                }
            }
        },
        async readLegacyProfile(owner) {
            return {
                snapshots: legacy.snapshots.filter(x => x.user_id === owner.user_id && x.family_id === owner.family_id).map(row => structuredClone(row)),
                queue: legacy.queue.filter(x => x.user_id === owner.user_id && x.family_id === owner.family_id).map(row => structuredClone(row))
            };
        },
        async commitMigration(profile, encryptedSnapshots, encryptedQueue) {
            meta.set(profile.key, structuredClone(profile));
            for (const row of encryptedSnapshots) snapshots.set(row.key, structuredClone(row));
            for (const row of encryptedQueue) queue.set(row.action_id, structuredClone(row));
        },
        async removeLegacyProfile(owner) {
            legacy.snapshots = legacy.snapshots.filter(x => x.user_id !== owner.user_id || x.family_id !== owner.family_id);
            legacy.queue = legacy.queue.filter(x => x.user_id !== owner.user_id || x.family_id !== owner.family_id);
        }
    };
}

test('encrypted repository requires unlock and persists ciphertext only', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await assert.rejects(() => store.get('snapshots', '41:9'), /locked/i);
    await store.createProfile('482915', fast);
    const snapshot = { key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Private task' }] };
    await store.put('snapshots', '41:9', snapshot);
    const raw = adapter.stores.snapshots.get('41:9');
    assert.equal(raw.user_id, 41);
    assert.equal(raw.family_id, 9);
    assert.equal(JSON.stringify(raw).includes('Private task'), false);
    assert.deepEqual(await store.get('snapshots', '41:9'), snapshot);
    store.lock();
    assert.equal(store.isUnlocked(), false);
    await assert.rejects(() => store.list('snapshots'), /locked/i);
    await store.unlock('482915');
    assert.deepEqual(await store.get('snapshots', '41:9'), snapshot);
});

test('queue action IDs and retry/conflict metadata survive encrypted round-trip', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const operation = {
        action_id: 'stable-action-001', operation_key: 'stable-operation-001',
        user_id: 41, family_id: 9, kind: 'budget_transaction',
        status: 'blocked', attempts: 3, next_attempt_at: '2026-12-15T10:00:00Z',
        error_code: 'period_conflict', error_status: 409,
        server_state: { current_period_label: '2026-12' },
        payload: { amount: 1250, comment: 'Private note' }
    };
    await store.put('queue', operation.action_id, operation);
    const restored = await store.get('queue', operation.action_id);
    assert.deepEqual(restored, operation);
    assert.equal(adapter.stores.queue.has(operation.action_id), true);
    assert.equal(JSON.stringify(adapter.stores.queue.get(operation.action_id)).includes('Private note'), false);
});

test('legacy migration verifies encrypted copies before removing only the selected profile', async () => {
    const legacy = {
        snapshots: [
            { key: '41:9', user_id: 41, family_id: 9, tasks: [{ id: 7, title: 'Legacy private task' }] },
            { key: '42:9', user_id: 42, family_id: 9, tasks: [{ id: 8, title: 'Other profile' }] }
        ],
        queue: [
            { action_id: 'legacy-action', user_id: 41, family_id: 9, operation_key: 'op-1', kind: 'budget_transaction', status: 'pending', attempts: 2, payload: { amount: 77 } },
            { action_id: 'other-action', user_id: 42, family_id: 9, kind: 'task', status: 'pending' }
        ]
    };
    const adapter = memoryAdapter(legacy);
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const result = await store.migrateLegacy();
    assert.deepEqual(result, {
        migrated: true, legacyCleanupPending: false,
        counts: { snapshots: 1, queue: 1 }
    });
    assert.equal(legacy.snapshots.length, 1);
    assert.equal(legacy.snapshots[0].user_id, 42);
    assert.equal(legacy.queue.length, 1);
    assert.equal(legacy.queue[0].action_id, 'other-action');
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Legacy private task');
    const migratedQueue = await store.get('queue', 'legacy-action');
    assert.equal(migratedQueue.operation_key, 'op-1');
    assert.equal(migratedQueue.attempts, 2);
    assert.equal(migratedQueue.status, 'pending');
    assert.equal(adapter.meta.get('41:9').migrationState, 'complete');
    const repeat = await store.migrateLegacy();
    assert.equal(repeat.legacyCleanupPending, false);
    assert.equal(repeat.migrated, false);
});

test('migration leaves legacy data intact if encrypted commit fails', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Keep me' }] }],
        queue: []
    };
    const adapter = memoryAdapter(legacy);
    adapter.commitMigration = async () => { throw new Error('simulated quota failure'); };
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await assert.rejects(() => store.migrateLegacy(), /quota failure/);
    assert.equal(legacy.snapshots.length, 1);
    assert.equal(legacy.snapshots[0].tasks[0].title, 'Keep me');
});


test('failed unlock clears any previously held in-memory key', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    assert.equal(store.isUnlocked(), true);
    await assert.rejects(() => store.unlock('000000'), /Unable to unlock/);
    assert.equal(store.isUnlocked(), false);
    await assert.rejects(() => store.get('snapshots', '41:9'), /locked/i);
});

test('legacy cleanup failure keeps verified encrypted copy and reports pending cleanup', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Verified task' }] }],
        queue: []
    };
    const adapter = memoryAdapter(legacy);
    adapter.removeLegacyProfile = async () => { throw new Error('simulated cleanup failure'); };
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const result = await store.migrateLegacy();
    assert.equal(result.legacyCleanupPending, true);
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Verified task');
    assert.equal(legacy.snapshots.length, 1);
});


test('batch writes and deletes preserve atomic repository semantics', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await store.putMany('queue', [
        { key: 'a1', value: { action_id: 'a1', user_id: 41, family_id: 9, status: 'pending' } },
        { key: 'a2', value: { action_id: 'a2', user_id: 41, family_id: 9, status: 'blocked' } }
    ]);
    assert.deepEqual((await store.list('queue')).map(x => x.action_id).sort(), ['a1', 'a2']);
    await store.deleteMany('queue', ['a1', 'a2']);
    assert.deepEqual(await store.list('queue'), []);
});

test('completed migration never overwrites newer encrypted data from stale legacy copies', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Old legacy version' }] }],
        queue: []
    };
    const adapter = memoryAdapter(legacy);
    adapter.removeLegacyProfile = async () => { throw new Error('simulated cleanup lock'); };
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await store.migrateLegacy();
    await store.put('snapshots', '41:9', { key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'New encrypted version' }] });
    const retry = await store.migrateLegacy();
    assert.equal(retry.migrated, false);
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'New encrypted version');
    assert.equal(legacy.snapshots.length, 1);
});

test('profile deletion removes only its encrypted records and vault metadata', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await store.put('snapshots', '41:9', { key: '41:9', user_id: 41, family_id: 9, tasks: [] });
    await store.deleteProfile();
    assert.equal(adapter.meta.has('41:9'), false);
    assert.equal(adapter.stores.snapshots.size, 0);
    assert.equal(store.isUnlocked(), false);
});


test('logout-style profile deletion also clears remaining plaintext legacy rows', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Plaintext leftover' }] }],
        queue: [{ action_id: 'old-q', user_id: 41, family_id: 9, status: 'pending' }]
    };
    const adapter = memoryAdapter(legacy);
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await store.migrateLegacy();
    // Simulate a previous cleanup interruption; the profile still owns the encrypted copy.
    legacy.snapshots.push({ key: '41:9-extra', user_id: 41, family_id: 9, tasks: [] });
    await store.deleteProfile();
    assert.equal(legacy.snapshots.length, 0);
    assert.equal(legacy.queue.length, 0);
    assert.equal(adapter.meta.has('41:9'), false);
});


test('legacy cleanup is retried only after the committed migration batch is identified', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Retry me' }] }],
        queue: []
    };
    const adapter = memoryAdapter(legacy);
    const originalCleanup = adapter.removeLegacyProfile.bind(adapter);
    let failOnce = true;
    adapter.removeLegacyProfile = async owner => {
        if (failOnce) { failOnce = false; throw new Error('temporary blocked database'); }
        return originalCleanup(owner);
    };
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const first = await store.migrateLegacy();
    assert.equal(first.legacyCleanupPending, true);
    assert.equal(legacy.snapshots.length, 1);
    const second = await store.migrateLegacy();
    assert.equal(second.legacyCleanupPending, false);
    assert.equal(legacy.snapshots.length, 0);
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Retry me');
});


test('profile deletion is scoped and leaves another family profile untouched', async () => {
    const adapter = memoryAdapter();
    const first = createSecureOfflineStore({ adapter, crypto, identity: { user_id: 41, family_id: 9 } });
    const second = createSecureOfflineStore({ adapter, crypto, identity: { user_id: 52, family_id: 12 } });
    await first.createProfile('482915', fast);
    await second.createProfile('739184', fast);
    await first.put('snapshots', '41:9', { key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'First profile' }] });
    await second.put('snapshots', '52:12', { key: '52:12', user_id: 52, family_id: 12, tasks: [{ title: 'Second profile' }] });
    await first.deleteProfile();
    assert.equal(adapter.meta.has('41:9'), false);
    assert.equal(adapter.meta.has('52:12'), true);
    assert.equal(adapter.stores.snapshots.size, 1);
    assert.equal((await second.get('snapshots', '52:12')).tasks[0].title, 'Second profile');
});

test('profile deletion does not remove encrypted data when legacy cleanup fails', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    await store.put('snapshots', '41:9', { key: '41:9', user_id: 41, family_id: 9, tasks: [] });
    adapter.removeLegacyProfile = async () => { throw new Error('legacy database is blocked'); };
    await assert.rejects(() => store.deleteProfile(), /legacy database is blocked/);
    assert.equal(adapter.meta.has('41:9'), true);
    assert.equal(adapter.stores.snapshots.size, 1);
    assert.equal(store.isUnlocked(), true);
});

test('cleanup retry rejects changed legacy content with unchanged row counts', async () => {
    const legacy = {
        snapshots: [{ key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Original' }] }],
        queue: []
    };
    const adapter = memoryAdapter(legacy);
    adapter.removeLegacyProfile = async () => { throw new Error('simulated cleanup interruption'); };
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const first = await store.migrateLegacy();
    assert.equal(first.legacyCleanupPending, true);
    legacy.snapshots[0].tasks[0].title = 'Changed';
    const retry = await store.migrateLegacy();
    assert.equal(retry.legacyCleanupPending, true);
    assert.equal(legacy.snapshots.length, 1);
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Original');
});


test('optional device PIN preserves encrypted data and can be enabled again', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfile('482915', fast);
    const snapshot = { key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Still encrypted' }] };
    await store.put('snapshots', '41:9', snapshot);
    assert.equal(await store.pinRequired(), true);

    await store.disablePin('482915');
    assert.equal(await store.pinRequired(), false);
    store.lock();
    await store.unlockWithoutPin();
    assert.deepEqual(await store.get('snapshots', '41:9'), snapshot);

    await store.enablePin('739184');
    assert.equal(await store.pinRequired(), true);
    store.lock();
    await store.unlock('739184');
    assert.deepEqual(await store.get('snapshots', '41:9'), snapshot);
});

test('a profile can be created without PIN and later protected with a numeric PIN', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfileWithoutPin(fast);
    assert.equal(await store.pinRequired(), false);
    await store.put('snapshots', '41:9', { key: '41:9', user_id: 41, family_id: 9, tasks: [{ title: 'Optional PIN' }] });
    store.lock();
    await store.unlockWithoutPin();
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Optional PIN');
    await store.enablePin('1234');
    store.lock();
    await assert.rejects(() => store.unlock('0000'));
    await store.unlock('1234');
    assert.equal((await store.get('snapshots', '41:9')).tasks[0].title, 'Optional PIN');
});


test('legacy migration preserves the optional device PIN profile', async () => {
    const adapter = memoryAdapter();
    const store = createSecureOfflineStore({ adapter, crypto, identity });
    await store.createProfileWithoutPin(fast);
    const migration = await store.migrateLegacy();
    assert.equal(migration.legacyCleanupPending, false);
    assert.equal(await store.pinRequired(), false);

    store.lock();
    await store.unlockWithoutPin();
    assert.equal(await store.pinRequired(), false);
});
