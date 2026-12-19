'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createEncryptedTransactionBridge } = require('../static/secure-offline-bridge.js');

function repository() {
    const snapshots = new Map(), queue = new Map();
    const stores = { snapshots, queue };
    const calls = [];
    return {
        calls, stores,
        async get(name, key) { return stores[name].get(String(key)) || null; },
        async list(name) { return [...stores[name].values()]; },
        async putMany(name, records) {
            calls.push(['putMany', name, records.length]);
            for (const row of records) stores[name].set(String(row.key), row.value);
        },
        async deleteMany(name, keys) {
            calls.push(['deleteMany', name, keys.length]);
            for (const key of keys) stores[name].delete(String(key));
        }
    };
}

test('bridge preserves legacy get/getAll request result semantics', async () => {
    const repo = repository();
    repo.stores.snapshots.set('41:9', { key: '41:9', tasks: [{ id: 1 }] });
    const bridge = createEncryptedTransactionBridge(async () => repo);
    const one = await bridge.transaction('snapshots', 'readonly', store => store.get('41:9'));
    const all = await bridge.transaction('snapshots', 'readonly', store => store.getAll());
    assert.deepEqual(one, { key: '41:9', tasks: [{ id: 1 }] });
    assert.equal(all.length, 1);
});

test('bridge commits multiple puts as one encrypted repository batch', async () => {
    const repo = repository();
    const bridge = createEncryptedTransactionBridge(async () => repo);
    await bridge.transaction('queue', 'readwrite', store => {
        store.put({ action_id: 'a', payload: { amount: 10 } });
        store.put({ action_id: 'b', payload: { amount: 20 } });
    });
    assert.equal(repo.calls.length, 1);
    assert.deepEqual(repo.calls[0], ['putMany', 'queue', 2]);
    assert.equal(repo.stores.queue.size, 2);
});

test('bridge commits deletes as one repository batch', async () => {
    const repo = repository();
    repo.stores.queue.set('a', { action_id: 'a' });
    repo.stores.queue.set('b', { action_id: 'b' });
    const bridge = createEncryptedTransactionBridge(async () => repo);
    await bridge.transaction('queue', 'readwrite', store => {
        store.delete('a');
        store.delete('b');
    });
    assert.deepEqual(repo.calls, [['deleteMany', 'queue', 2]]);
    assert.equal(repo.stores.queue.size, 0);
});

test('callback failure never commits staged writes', async () => {
    const repo = repository();
    const bridge = createEncryptedTransactionBridge(async () => repo);
    await assert.rejects(() => bridge.transaction('queue', 'readwrite', store => {
        store.put({ action_id: 'never-write' });
        throw new Error('callback failed');
    }), /callback failed/);
    assert.equal(repo.calls.length, 0);
    assert.equal(repo.stores.queue.size, 0);
});

test('read-only and mixed mutation transactions are rejected', async () => {
    const repo = repository();
    const bridge = createEncryptedTransactionBridge(async () => repo);
    await assert.rejects(() => bridge.transaction('queue', 'readonly', store => store.put({ action_id: 'x' })), /read-only/);
    await assert.rejects(() => bridge.transaction('queue', 'readwrite', store => {
        store.put({ action_id: 'x' });
        store.delete('y');
    }), /mix encrypted puts and deletes/);
    assert.equal(repo.calls.length, 0);
});
