/* Transaction-shaped compatibility bridge for the encrypted offline repository.
 * It stages mutations in memory, encrypts them before IndexedDB transactions, and batches
 * writes/deletes atomically. It intentionally exposes no raw IndexedDB object store.
 */
(() => {
    'use strict';

    const ALLOWED_STORES = ['snapshots', 'queue'];
    function trace(event, details = {}) {
        if (typeof window === 'undefined' || !window.__FC_E2E__) return;
        const events = window.__fcOfflineBridgeDebug || (window.__fcOfflineBridgeDebug = []);
        events.push({ event, at: Date.now(), ...details });
    }

    function createEncryptedTransactionBridge(getRepository) {
        if (typeof getRepository !== 'function') throw new Error('A repository provider is required.');

        async function transaction(storeName, mode, action) {
            if (!ALLOWED_STORES.includes(storeName)) throw new Error('Unsupported encrypted store.');
            if (!['readonly', 'readwrite'].includes(mode)) throw new Error('Unsupported transaction mode.');
            if (typeof action !== 'function') throw new Error('A transaction callback is required.');

            trace('bridge-start', { storeName, mode });
            const repository = await getRepository();
            trace('repository-ready', { storeName, mode });
            const reads = [];
            const puts = [];
            const deletes = [];
            const store = {
                get(key) {
                    const request = { result: undefined };
                    reads.push(repository.get(storeName, String(key)).then(value => { request.result = value; }));
                    return request;
                },
                getAll() {
                    const request = { result: undefined };
                    reads.push(repository.list(storeName).then(value => { request.result = value; }));
                    return request;
                },
                put(value) {
                    if (mode !== 'readwrite') throw new Error('The encrypted store is read-only.');
                    const key = storeName === 'snapshots' ? value?.key : value?.action_id;
                    if (key === undefined || key === null || String(key) === '') {
                        throw new Error('Encrypted record is missing its primary key.');
                    }
                    puts.push({ key: String(key), value });
                    return { result: undefined };
                },
                delete(key) {
                    if (mode !== 'readwrite') throw new Error('The encrypted store is read-only.');
                    deletes.push(String(key));
                    return { result: undefined };
                }
            };

            // Run the legacy-shaped callback first, but do not persist anything until it
            // has completed successfully. Reads resolve before the staged batch is committed.
            const result = action(store);
            trace('callback-staged', { storeName, mode, puts: puts.length, deletes: deletes.length, reads: reads.length });
            await Promise.all(reads);
            if (puts.length && deletes.length) {
                throw new Error('A transaction cannot mix encrypted puts and deletes.');
            }
            if (puts.length) await repository.putMany(storeName, puts);
            if (deletes.length) {
                trace('repository-delete-start', { storeName, deletes });
                await repository.deleteMany(storeName, deletes);
                trace('repository-delete-complete', { storeName, deletes });
            }
            return result && result.result !== undefined ? result.result : result;
        }

        return Object.freeze({ transaction });
    }

    const api = Object.freeze({ createEncryptedTransactionBridge });
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    if (typeof globalThis !== 'undefined') globalThis.FamilyCenterSecureBridge = api;
})();