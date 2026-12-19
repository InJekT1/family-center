/* Encrypted repository for Family Center offline records.
 * It is the only persistence path used by the offline task bundle.
 * Plaintext is returned only to an unlocked caller and is never written to IndexedDB.
 */
(() => {
    'use strict';

    const DB_NAME = 'family-center-offline-secure-v1';
    const DB_VERSION = 1;
    const DEVICE_PIN_VERSION = 1;
    const LEGACY_DB_NAME = 'family-center-offline-v1';
    const LEGACY_DB_VERSION = 2;
    const STORES = ['snapshots', 'queue'];
    const META = 'meta';

    function profileKey(identity) {
        return String(identity.user_id) + ':' + String(identity.family_id);
    }

    function normalizeIdentity(identity) {
        const userId = Number(identity?.user_id);
        const familyId = Number(identity?.family_id);
        if (!Number.isSafeInteger(userId) || userId <= 0 ||
            !Number.isSafeInteger(familyId) || familyId <= 0) {
            throw new Error('A valid user and family identity is required.');
        }
        return { user_id: userId, family_id: familyId };
    }

    function assertLegacyOwnership(snapshots, queue) {
        for (const row of [...snapshots, ...queue]) {
            const userId = Number(row?.user_id);
            const familyId = Number(row?.family_id);
            if (!Number.isSafeInteger(userId) || userId <= 0 ||
                !Number.isSafeInteger(familyId) || familyId <= 0) {
                throw new Error('Legacy offline record has no reliable profile owner; automatic migration is blocked.');
            }
        }
    }

    function requestResult(request) {
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error || new Error('IndexedDB request failed.'));
        });
    }

    function transactionDone(transaction) {
        return new Promise((resolve, reject) => {
            transaction.oncomplete = resolve;
            transaction.onerror = () => reject(transaction.error || new Error('IndexedDB transaction failed.'));
            transaction.onabort = () => reject(transaction.error || new Error('IndexedDB transaction aborted.'));
        });
    }

    function openDatabase(name, version, upgrade) {
        return new Promise((resolve, reject) => {
            const request = version ? indexedDB.open(name, version) : indexedDB.open(name);
            request.onupgradeneeded = () => { if (upgrade) upgrade(request.result); };
            let blocked = false;
            request.onsuccess = () => {
                const db = request.result;
                db.onversionchange = () => db.close();
                if (blocked) {
                    db.close();
                    return;
                }
                resolve(db);
            };
            request.onerror = () => reject(request.error || new Error('Unable to open local database.'));
            request.onblocked = () => {
                blocked = true;
                reject(new Error('Close other Family Center tabs to update local storage.'));
            };
        });
    }

    function createIndexedDbAdapter() {
        function trace(event, details = {}) {
            if (typeof window === 'undefined' || !window.__FC_E2E__) return;
            const events = window.__fcOfflineStoreDebug || (window.__fcOfflineStoreDebug = []);
            events.push({ event, at: Date.now(), ...details });
        }
        let secureDbPromise;
        async function secureDb() {
            if (!secureDbPromise) {
                secureDbPromise = openDatabase(DB_NAME, DB_VERSION, db => {
                    if (!db.objectStoreNames.contains(META)) db.createObjectStore(META, { keyPath: 'key' });
                    if (!db.objectStoreNames.contains('snapshots')) db.createObjectStore('snapshots', { keyPath: 'key' });
                    if (!db.objectStoreNames.contains('queue')) db.createObjectStore('queue', { keyPath: 'action_id' });
                }).catch(error => { secureDbPromise = null; throw error; });
            }
            return secureDbPromise;
        }
        async function readOne(storeName, key) {
            const db = await secureDb();
            const tx = db.transaction(storeName, 'readonly');
            const done = transactionDone(tx);
            const [result] = await Promise.all([
                requestResult(tx.objectStore(storeName).get(key)), done
            ]);
            return result || null;
        }
        async function readAll(storeName) {
            const db = await secureDb();
            const tx = db.transaction(storeName, 'readonly');
            const done = transactionDone(tx);
            const [result] = await Promise.all([
                requestResult(tx.objectStore(storeName).getAll()), done
            ]);
            return result || [];
        }
        async function writeOne(storeName, value) {
            return writeMany(storeName, [value]);
        }
        async function writeMany(storeName, values) {
            const db = await secureDb();
            const tx = db.transaction(storeName, 'readwrite');
            for (const value of values) tx.objectStore(storeName).put(value);
            await transactionDone(tx);
        }
        async function deleteMany(storeName, keys) {
            trace('idb-delete-start', { storeName, keys });
            const db = await secureDb();
            trace('idb-delete-db-ready', { storeName });
            const tx = db.transaction(storeName, 'readwrite');
            const requests = keys.map(key => tx.objectStore(storeName).delete(key));
            trace('idb-delete-requests-created', { storeName, count: requests.length });
            tx.addEventListener('complete', () => trace('idb-delete-transaction-complete', { storeName }));
            tx.addEventListener('error', () => trace('idb-delete-transaction-error', { storeName, message: tx.error?.message }));
            tx.addEventListener('abort', () => trace('idb-delete-transaction-abort', { storeName, message: tx.error?.message }));
            await transactionDone(tx);
            trace('idb-delete-finished', { storeName });
        }
        return Object.freeze({
            getMeta: key => readOne(META, key),
            putMeta: value => writeOne(META, value),
            get: (storeName, key) => readOne(storeName, key),
            getAll: storeName => readAll(storeName),
            put: (storeName, value) => writeOne(storeName, value),
            putMany: (storeName, values) => writeMany(storeName, values),
            deleteMany: (storeName, keys) => deleteMany(storeName, keys),
            deleteMeta: async key => {
                const db = await secureDb();
                const tx = db.transaction(META, 'readwrite');
                tx.objectStore(META).delete(key);
                await transactionDone(tx);
            },
            deleteProfileData: async identity => {
                const db = await secureDb();
                const tx = db.transaction([META, 'snapshots', 'queue'], 'readwrite');
                tx.objectStore(META).delete(profileKey(identity));
                for (const storeName of STORES) {
                    const store = tx.objectStore(storeName);
                    const request = store.openCursor();
                    request.onsuccess = () => {
                        const cursor = request.result;
                        if (!cursor) return;
                        const row = cursor.value;
                        if (Number(row.user_id) === identity.user_id && Number(row.family_id) === identity.family_id) cursor.delete();
                        cursor.continue();
                    };
                }
                await transactionDone(tx);
            },
            delete: async (storeName, key) => {
                const db = await secureDb();
                const tx = db.transaction(storeName, 'readwrite');
                tx.objectStore(storeName).delete(key);
                await transactionDone(tx);
            },
            readLegacyProfile: async identity => {
                const db = await openDatabase(LEGACY_DB_NAME, LEGACY_DB_VERSION);
                try {
                    if (!STORES.every(name => db.objectStoreNames.contains(name))) return { snapshots: [], queue: [] };
                    const tx = db.transaction(STORES, 'readonly');
                    const done = transactionDone(tx);
                    const [snapshots, queue] = await Promise.all([
                        requestResult(tx.objectStore('snapshots').getAll()),
                        requestResult(tx.objectStore('queue').getAll()),
                        done
                    ]);
                    assertLegacyOwnership(snapshots, queue);
                    return {
                        snapshots: snapshots.filter(row => Number(row.user_id) === identity.user_id && Number(row.family_id) === identity.family_id),
                        queue: queue.filter(row => Number(row.user_id) === identity.user_id && Number(row.family_id) === identity.family_id)
                    };
                } finally { db.close(); }
            },
            commitMigration: async (meta, snapshots, queue) => {
                const db = await secureDb();
                const tx = db.transaction([META, 'snapshots', 'queue'], 'readwrite');
                tx.objectStore(META).put(meta);
                for (const row of snapshots) tx.objectStore('snapshots').put(row);
                for (const row of queue) tx.objectStore('queue').put(row);
                await transactionDone(tx);
            },
            removeLegacyProfile: async identity => {
                const db = await openDatabase(LEGACY_DB_NAME, LEGACY_DB_VERSION);
                try {
                    if (!STORES.every(name => db.objectStoreNames.contains(name))) return;
                    // Validate every row before deleting only this profile. Unknown-owner
                    // plaintext must never be silently abandoned or attributed to a user.
                    const readTx = db.transaction(STORES, 'readonly');
                    const readDone = transactionDone(readTx);
                    const [snapshots, queue] = await Promise.all([
                        requestResult(readTx.objectStore('snapshots').getAll()),
                        requestResult(readTx.objectStore('queue').getAll()),
                        readDone
                    ]);
                    assertLegacyOwnership(snapshots, queue);
                    const tx = db.transaction(STORES, 'readwrite');
                    for (const storeName of STORES) {
                        const store = tx.objectStore(storeName);
                        const request = store.openCursor();
                        request.onsuccess = () => {
                            const cursor = request.result;
                            if (!cursor) return;
                            const row = cursor.value;
                            if (Number(row.user_id) === identity.user_id && Number(row.family_id) === identity.family_id) cursor.delete();
                            cursor.continue();
                        };
                    }
                    await transactionDone(tx);
                } finally { db.close(); }
            }
        });
    }

    function createSecureOfflineStore(options = {}) {
        const adapter = options.adapter || createIndexedDbAdapter();
        const crypto = options.crypto || globalThis.FamilyCenterCrypto;
        const identity = normalizeIdentity(options.identity);
        const context = { userId: identity.user_id, familyId: identity.family_id };
        const key = profileKey(identity);
        let unlockedKey = null;
        let vaultMetadata = null;

        function requireUnlocked() {
            if (!unlockedKey || !vaultMetadata) throw new Error('Local data is locked. Unlock the profile first.');
        }

        function assertStore(storeName) {
            if (!STORES.includes(storeName)) throw new Error('Unsupported encrypted store.');
        }

        async function encryptRow(storeName, recordKey, value) {
            const envelope = await crypto.encryptRecord(unlockedKey, vaultMetadata, storeName, recordKey, value);
            const owner = { user_id: identity.user_id, family_id: identity.family_id, envelope };
            return storeName === 'snapshots' ? { ...owner, key: String(recordKey) } : { ...owner, action_id: String(recordKey) };
        }

        async function decryptRow(storeName, row) {
            if (!row || Number(row.user_id) !== identity.user_id || Number(row.family_id) !== identity.family_id) {
                throw new Error('Encrypted record belongs to another profile.');
            }
            const recordKey = storeName === 'snapshots' ? row.key : row.action_id;
            return crypto.decryptRecord(unlockedKey, vaultMetadata, storeName, recordKey, row.envelope);
        }

        async function createDevicePinEnvelope(pin) {
            const subtle = globalThis.crypto?.subtle;
            if (!subtle) throw new Error('WebCrypto is required for local security.');
            const key = await subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
            const iv = globalThis.crypto.getRandomValues(new Uint8Array(12));
            const plaintext = new TextEncoder().encode(pin);
            const ciphertext = await subtle.encrypt({ name: 'AES-GCM', iv }, key, plaintext);
            plaintext.fill(0);
            return { version: DEVICE_PIN_VERSION, key, iv, ciphertext };
        }

        async function readDevicePinEnvelope(envelope) {
            if (!envelope || envelope.version !== DEVICE_PIN_VERSION || !envelope.key || !envelope.iv || !envelope.ciphertext) {
                throw new Error('Автоматическая разблокировка на этом устройстве недоступна.');
            }
            try {
                const plaintext = await globalThis.crypto.subtle.decrypt(
                    { name: 'AES-GCM', iv: envelope.iv }, envelope.key, envelope.ciphertext
                );
                return new TextDecoder().decode(plaintext);
            } catch (_) {
                throw new Error('Не удалось открыть ключ устройства. Используйте PIN-код.');
            }
        }

        function makeDevicePin() {
            const bytes = globalThis.crypto.getRandomValues(new Uint8Array(32));
            return Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('');
        }

        return Object.freeze({
            identity: Object.freeze({ ...identity }),
            async hasProfile() {
                return !!(await adapter.getMeta(key));
            },
            async createProfile(pin, cryptoOptions = {}) {
                if (await adapter.getMeta(key)) throw new Error('A local security profile already exists.');
                const vault = await crypto.createVault(pin, context, cryptoOptions);
                const meta = {
                    key, user_id: identity.user_id, family_id: identity.family_id,
                    schemaVersion: 1, migrationState: 'ready', vault: vault.metadata, pinRequired: true
                };
                await adapter.putMeta(meta);
                unlockedKey = vault.key;
                vaultMetadata = vault.metadata;
                return { created: true };
            },
            async pinRequired() {
                const meta = await adapter.getMeta(key);
                return !meta || meta.pinRequired !== false;
            },
            async createProfileWithoutPin(cryptoOptions = {}) {
                if (await adapter.getMeta(key)) throw new Error('A local security profile already exists.');
                const devicePin = makeDevicePin();
                const vault = await crypto.createVault(devicePin, context, cryptoOptions);
                const devicePinEnvelope = await createDevicePinEnvelope(devicePin);
                const meta = {
                    key, user_id: identity.user_id, family_id: identity.family_id,
                    schemaVersion: 1, migrationState: 'ready', vault: vault.metadata,
                    pinRequired: false, devicePinEnvelope
                };
                await adapter.putMeta(meta);
                unlockedKey = vault.key;
                vaultMetadata = vault.metadata;
                return { created: true, pinRequired: false };
            },
            async unlockWithoutPin() {
                unlockedKey = null;
                vaultMetadata = null;
                const meta = await adapter.getMeta(key);
                if (!meta || meta.schemaVersion !== 1 || !meta.vault ||
                    meta.pinRequired !== false || !meta.devicePinEnvelope) {
                    throw new Error('Для этого профиля требуется PIN-код.');
                }
                if (Number(meta.user_id) !== identity.user_id || Number(meta.family_id) !== identity.family_id) {
                    throw new Error('Local security profile belongs to another account.');
                }
                const devicePin = await readDevicePinEnvelope(meta.devicePinEnvelope);
                try { unlockedKey = await crypto.unlockVault(devicePin, meta.vault, context); }
                finally { /* devicePin is an ephemeral in-memory unlock secret */ }
                vaultMetadata = meta.vault;
                return { unlocked: true, pinRequired: false };
            },
            async disablePin(pin) {
                const meta = await adapter.getMeta(key);
                if (!meta || !meta.vault) throw new Error('Local security profile is missing.');
                const devicePin = makeDevicePin();
                const changed = await crypto.changePin(pin, devicePin, meta.vault, context);
                const devicePinEnvelope = await createDevicePinEnvelope(devicePin);
                const nextMeta = { ...meta, vault: changed.metadata, pinRequired: false, devicePinEnvelope };
                await adapter.putMeta(nextMeta);
                unlockedKey = changed.key;
                vaultMetadata = changed.metadata;
                return { pinRequired: false };
            },
            async enablePin(newPin) {
                requireUnlocked();
                const meta = await adapter.getMeta(key);
                if (!meta || !meta.vault || meta.pinRequired !== false || !meta.devicePinEnvelope) {
                    throw new Error('PIN уже включён или профиль недоступен.');
                }
                const devicePin = await readDevicePinEnvelope(meta.devicePinEnvelope);
                const changed = await crypto.changePin(devicePin, newPin, meta.vault, context);
                const nextMeta = { ...meta, vault: changed.metadata, pinRequired: true };
                delete nextMeta.devicePinEnvelope;
                await adapter.putMeta(nextMeta);
                unlockedKey = changed.key;
                vaultMetadata = changed.metadata;
                return { pinRequired: true };
            },
            async unlock(pin) {
                // A failed re-authentication must never leave a previously held key active.
                unlockedKey = null;
                vaultMetadata = null;
                const meta = await adapter.getMeta(key);
                if (!meta || meta.schemaVersion !== 1 || !meta.vault) throw new Error('Local security profile is missing or unsupported.');
                if (Number(meta.user_id) !== identity.user_id || Number(meta.family_id) !== identity.family_id) {
                    throw new Error('Local security profile belongs to another account.');
                }
                if (meta.pinRequired === false) return this.unlockWithoutPin();
                const nextKey = await crypto.unlockVault(pin, meta.vault, context);
                unlockedKey = nextKey;
                vaultMetadata = meta.vault;
                return { unlocked: true };
            },
            lock() {
                unlockedKey = null;
                vaultMetadata = null;
            },
            isUnlocked() { return !!unlockedKey; },
            async changePin(oldPin, newPin, cryptoOptions = {}) {
                requireUnlocked();
                const changed = await crypto.changePin(oldPin, newPin, vaultMetadata, context, cryptoOptions);
                const meta = await adapter.getMeta(key);
                if (!meta) throw new Error('Local security profile disappeared.');
                const nextMeta = { ...meta, vault: changed.metadata, pinRequired: true };
                delete nextMeta.devicePinEnvelope;
                await adapter.putMeta(nextMeta);
                unlockedKey = changed.key;
                vaultMetadata = changed.metadata;
                return { changed: true };
            },
            async get(storeName, recordKey) {
                requireUnlocked(); assertStore(storeName);
                const row = await adapter.get(storeName, String(recordKey));
                return row ? decryptRow(storeName, row) : null;
            },
            async put(storeName, recordKey, value) {
                requireUnlocked(); assertStore(storeName);
                if (recordKey === undefined || recordKey === null || String(recordKey) === '') throw new Error('A record key is required.');
                const row = await encryptRow(storeName, recordKey, value);
                await adapter.put(storeName, row);
                return true;
            },
            async putMany(storeName, records) {
                requireUnlocked(); assertStore(storeName);
                const rows = [];
                for (const item of records) {
                    if (item.key === undefined || item.key === null || String(item.key) === '') throw new Error('A record key is required.');
                    rows.push(await encryptRow(storeName, item.key, item.value));
                }
                await adapter.putMany(storeName, rows);
                return true;
            },
            async deleteMany(storeName, recordKeys) {
                requireUnlocked(); assertStore(storeName);
                await adapter.deleteMany(storeName, recordKeys.map(String));
            },
            async deleteProfile() {
                requireUnlocked();
                if (typeof adapter.deleteProfileData !== 'function') throw new Error('Profile deletion is unavailable.');
                // Close out any stale plaintext copy first. If that cleanup fails,
                // retain the encrypted profile and block logout rather than strand plaintext.
                if (typeof adapter.removeLegacyProfile === 'function') {
                    await adapter.removeLegacyProfile(identity);
                }
                await adapter.deleteProfileData(identity);
                unlockedKey = null;
                vaultMetadata = null;
                return { deleted: true };
            },
            async delete(storeName, recordKey) {
                requireUnlocked(); assertStore(storeName);
                await adapter.delete(storeName, String(recordKey));
            },
            async list(storeName) {
                requireUnlocked(); assertStore(storeName);
                const rows = await adapter.getAll(storeName);
                const owned = rows.filter(row => Number(row.user_id) === identity.user_id && Number(row.family_id) === identity.family_id);
                const values = [];
                for (const row of owned) values.push(await decryptRow(storeName, row));
                return values;
            },
            async migrateLegacy() {
                requireUnlocked();
                if (typeof adapter.readLegacyProfile !== 'function' ||
                    typeof adapter.commitMigration !== 'function' ||
                    typeof adapter.removeLegacyProfile !== 'function') {
                    throw new Error('The storage adapter does not support safe legacy migration.');
                }
                const currentMeta = await adapter.getMeta(key);
                if (currentMeta?.migrationState === 'complete') {
                    // A previous migration committed successfully. Never overwrite newer
                    // encrypted records with a stale plaintext copy left by failed cleanup.
                    const leftover = await adapter.readLegacyProfile(identity);
                    const counts = currentMeta.counts || { snapshots: 0, queue: 0 };
                    if (!leftover.snapshots.length && !leftover.queue.length) {
                        return { migrated: false, legacyCleanupPending: false, counts };
                    }
                    let matchesCommittedMigration = false;
                    if (currentMeta.legacyManifest) {
                        const original = await crypto.decryptRecord(
                            unlockedKey, vaultMetadata, 'snapshots',
                            '__legacy_migration_manifest__', currentMeta.legacyManifest
                        );
                        matchesCommittedMigration =
                            JSON.stringify(leftover) === JSON.stringify(original) &&
                            leftover.snapshots.length === Number(counts.snapshots || 0) &&
                            leftover.queue.length === Number(counts.queue || 0);
                    }
                    if (matchesCommittedMigration) {
                        // Exact encrypted manifest comparison ensures we delete only the
                        // plaintext batch that was actually committed, not newer same-count rows.
                        try {
                            await adapter.removeLegacyProfile(identity);
                            return { migrated: false, legacyCleanupPending: false, counts };
                        } catch (_) {
                            return { migrated: false, legacyCleanupPending: true, counts };
                        }
                    }
                    return { migrated: false, legacyCleanupPending: true, counts };
                }
                const legacy = await adapter.readLegacyProfile(identity);
                const encryptedSnapshots = [];
                const encryptedQueue = [];
                for (const row of legacy.snapshots) {
                    const encrypted = await encryptRow('snapshots', row.key, row);
                    const verified = await crypto.decryptRecord(unlockedKey, vaultMetadata, 'snapshots', row.key, encrypted.envelope);
                    if (JSON.stringify(verified) !== JSON.stringify(row)) throw new Error('Snapshot migration verification failed.');
                    encryptedSnapshots.push(encrypted);
                }
                for (const row of legacy.queue) {
                    const encrypted = await encryptRow('queue', row.action_id, row);
                    const verified = await crypto.decryptRecord(unlockedKey, vaultMetadata, 'queue', row.action_id, encrypted.envelope);
                    if (JSON.stringify(verified) !== JSON.stringify(row)) throw new Error('Queue migration verification failed.');
                    encryptedQueue.push(encrypted);
                }
                // Keep an encrypted manifest of the exact source batch. It allows a
                // later cleanup retry to distinguish stale migrated rows from newer plaintext
                // rows without storing a plaintext hash or trusting counts alone.
                const legacyManifest = await crypto.encryptRecord(
                    unlockedKey, vaultMetadata, 'snapshots',
                    '__legacy_migration_manifest__', legacy
                );
                const meta = {
                    ...currentMeta,
                    key, user_id: identity.user_id, family_id: identity.family_id,
                    schemaVersion: 1, migrationState: 'complete',
                    migratedAt: new Date().toISOString(), vault: vaultMetadata,
                    legacyManifest,
                    counts: { snapshots: encryptedSnapshots.length, queue: encryptedQueue.length }
                };
                // The encrypted copies and completion marker are committed atomically.
                // Legacy plaintext is deleted only after this transaction has committed.
                await adapter.commitMigration(meta, encryptedSnapshots, encryptedQueue);
                try {
                    await adapter.removeLegacyProfile(identity);
                } catch (_) {
                    return { migrated: true, legacyCleanupPending: true, counts: meta.counts };
                }
                return { migrated: true, legacyCleanupPending: false, counts: meta.counts };
            }
        });
    }

    const api = Object.freeze({ createSecureOfflineStore, createIndexedDbAdapter });
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    if (typeof globalThis !== 'undefined') globalThis.FamilyCenterSecureOffline = api;
})();