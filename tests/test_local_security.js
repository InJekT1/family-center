'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
if (!globalThis.crypto || !globalThis.crypto.subtle) throw new Error('Node.js WebCrypto is required');
globalThis.btoa = globalThis.btoa || (value => Buffer.from(value, 'binary').toString('base64'));
globalThis.atob = globalThis.atob || (value => Buffer.from(value, 'base64').toString('binary'));

const vault = require('../static/local-security.js');
const context = { userId: 41, familyId: 9 };
const fast = { iterations: 100000 };

test('vault encrypts and decrypts a JSON record', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    const value = { amount: 1250.75, comment: 'Семейные расходы', nested: [1, true, null] };
    const envelope = await vault.encryptRecord(key, metadata, 'queue', 'action-1', value);
    assert.deepEqual(await vault.decryptRecord(key, metadata, 'queue', 'action-1', envelope), value);
    assert.equal(envelope.algorithm, 'AES-GCM-256');
    assert.equal(metadata.iterations, fast.iterations);
    assert.equal(key.extractable, false);
});

test('each encryption uses a fresh IV', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    const first = await vault.encryptRecord(key, metadata, 'snapshots', '41:9', { value: 1 });
    const second = await vault.encryptRecord(key, metadata, 'snapshots', '41:9', { value: 1 });
    assert.notEqual(first.iv, second.iv);
    assert.notEqual(first.ciphertext, second.ciphertext);
});

test('wrong PIN cannot unlock the vault', async () => {
    const { metadata } = await vault.createVault('482915', context, fast);
    await assert.rejects(() => vault.unlockVault('000000', metadata, context), /Unable to unlock/);
});

test('vault cannot be unlocked for another user or family', async () => {
    const { metadata } = await vault.createVault('482915', context, fast);
    await assert.rejects(() => vault.unlockVault('482915', metadata, { userId: 42, familyId: 9 }), /does not match/);
    await assert.rejects(() => vault.unlockVault('482915', metadata, { userId: 41, familyId: 10 }), /does not match/);
});

test('ciphertext is bound to store and primary key', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    const envelope = await vault.encryptRecord(key, metadata, 'queue', 'action-1', { amount: 99 });
    await assert.rejects(() => vault.decryptRecord(key, metadata, 'snapshots', 'action-1', envelope), /authentication failed/);
    await assert.rejects(() => vault.decryptRecord(key, metadata, 'queue', 'action-2', envelope), /authentication failed/);
});

test('tampered ciphertext and IV are rejected', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    const envelope = await vault.encryptRecord(key, metadata, 'queue', 'action-1', { amount: 99 });
    const changedCiphertext = { ...envelope, ciphertext: envelope.ciphertext.slice(0, -4) + 'AAAA' };
    const changedIv = { ...envelope, iv: 'AAAAAAAAAAAAAAAA' };
    await assert.rejects(() => vault.decryptRecord(key, metadata, 'queue', 'action-1', changedCiphertext), /authentication failed/);
    await assert.rejects(() => vault.decryptRecord(key, metadata, 'queue', 'action-1', changedIv), /authentication failed/);
});

test('changing PIN re-wraps the same data key and invalidates the old PIN', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    const before = await vault.encryptRecord(key, metadata, 'queue', 'action-1', { stable: true });
    const changed = await vault.changePin('482915', '739104', metadata, context, fast);
    await assert.rejects(() => vault.unlockVault('482915', changed.metadata, context), /Unable to unlock/);
    const unlocked = await vault.unlockVault('739104', changed.metadata, context);
    assert.deepEqual(await vault.decryptRecord(unlocked, changed.metadata, 'queue', 'action-1', before), { stable: true });
});

test('weak PINs and unsupported KDF work factors are rejected', async () => {
    await assert.rejects(() => vault.createVault('123', context, fast), /at least 4/);
    const fourDigit = await vault.createVault('1234', context, fast);
    assert.equal(typeof fourDigit.metadata.keyId, 'string');
    await assert.rejects(() => vault.createVault('123456', context, { iterations: 999 }), /work factor/);
});

test('malformed envelope and unsupported store are rejected', async () => {
    const { metadata, key } = await vault.createVault('482915', context, fast);
    await assert.rejects(() => vault.encryptRecord(key, metadata, 'users', '1', { secret: true }), /Unsupported encrypted store/);
    await assert.rejects(() => vault.decryptRecord(key, metadata, 'queue', 'action-1', { version: 99 }), /metadata is invalid/);
});
