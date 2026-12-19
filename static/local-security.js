/* Family Center local vault primitives.
 * Vault data keys remain non-extractable and are kept in memory by the session.
 * No-PIN mode may persist a separate non-extractable device wrapping key in IndexedDB.
 */
(() => {
    'use strict';

    const FORMAT_VERSION = 1;
    const ALGORITHM = 'AES-GCM-256';
    const KDF = 'PBKDF2-SHA-256';
    const DEFAULT_ITERATIONS = 600000;
    const MIN_ITERATIONS = 100000;
    const MAX_ITERATIONS = 2000000;
    const IV_BYTES = 12;
    const SALT_BYTES = 16;
    const KEY_BYTES = 32;

    function requireCrypto() {
        if (!globalThis.crypto || !globalThis.crypto.subtle || typeof globalThis.crypto.getRandomValues !== 'function') {
            throw new Error('WebCrypto is required for local encryption.');
        }
        return globalThis.crypto;
    }

    function bytesToBase64(bytes) {
        let binary = '';
        for (let i = 0; i < bytes.length; i += 0x8000) {
            binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
        }
        return btoa(binary);
    }

    function base64ToBytes(value) {
        if (typeof value !== 'string' || !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(value)) {
            throw new Error('Invalid encrypted data encoding.');
        }
        const binary = atob(value);
        return Uint8Array.from(binary, char => char.charCodeAt(0));
    }

    function randomBytes(length) {
        return requireCrypto().getRandomValues(new Uint8Array(length));
    }

    function normalizeContext(context) {
        if (!context || context.userId === undefined || context.familyId === undefined) {
            throw new Error('A user and family context is required.');
        }
        const userId = String(context.userId);
        const familyId = String(context.familyId);
        if (!userId || !familyId || userId.length > 128 || familyId.length > 128) {
            throw new Error('Invalid local vault context.');
        }
        return { userId, familyId };
    }

    function validatePin(pin) {
        if (typeof pin !== 'string' || pin.length < 4 || pin.length > 128) {
            throw new Error('PIN/passphrase must contain at least 4 characters.');
        }
        return pin;
    }

    function validateIterations(iterations) {
        const value = Number(iterations);
        if (!Number.isInteger(value) || value < MIN_ITERATIONS || value > MAX_ITERATIONS) {
            throw new Error('Unsupported PIN derivation work factor.');
        }
        return value;
    }

    function stableJson(value) {
        return JSON.stringify(value);
    }

    function vaultAad(metadata) {
        return new TextEncoder().encode(stableJson([
            'family-center-vault-wrap',
            metadata.version,
            metadata.algorithm,
            metadata.kdf,
            metadata.userId,
            metadata.familyId,
            metadata.keyId
        ]));
    }

    function recordAad(metadata, storeName, recordKey) {
        if (!['snapshots', 'queue'].includes(storeName)) {
            throw new Error('Unsupported encrypted store.');
        }
        if (recordKey === undefined || recordKey === null || String(recordKey).length > 512) {
            throw new Error('Invalid encrypted record key.');
        }
        return new TextEncoder().encode(stableJson([
            'family-center-record',
            FORMAT_VERSION,
            metadata.keyId,
            metadata.userId,
            metadata.familyId,
            storeName,
            String(recordKey)
        ]));
    }

    async function deriveWrappingKey(pin, salt, iterations) {
        validatePin(pin);
        const crypto = requireCrypto();
        const material = await crypto.subtle.importKey(
            'raw', new TextEncoder().encode(pin), 'PBKDF2', false, ['deriveKey']
        );
        return crypto.subtle.deriveKey(
            { name: 'PBKDF2', hash: 'SHA-256', salt, iterations },
            material,
            { name: 'AES-GCM', length: 256 },
            false,
            ['encrypt', 'decrypt']
        );
    }

    async function wrapRawKey(rawKey, pin, context, options = {}) {
        const crypto = requireCrypto();
        const iterations = validateIterations(options.iterations ?? DEFAULT_ITERATIONS);
        const salt = randomBytes(SALT_BYTES);
        const iv = randomBytes(IV_BYTES);
        const keyId = options.keyId || bytesToBase64(randomBytes(16));
        const metadata = {
            version: FORMAT_VERSION,
            algorithm: ALGORITHM,
            kdf: KDF,
            iterations,
            salt: bytesToBase64(salt),
            wrapIv: bytesToBase64(iv),
            wrappedKey: '',
            keyId,
            userId: context.userId,
            familyId: context.familyId
        };
        const wrappingKey = await deriveWrappingKey(pin, salt, iterations);
        const wrapped = await crypto.subtle.encrypt(
            { name: 'AES-GCM', iv, additionalData: vaultAad(metadata), tagLength: 128 },
            wrappingKey,
            rawKey
        );
        metadata.wrappedKey = bytesToBase64(new Uint8Array(wrapped));
        return metadata;
    }

    function validateMetadata(metadata, expectedContext) {
        const context = normalizeContext(expectedContext);
        if (!metadata || metadata.version !== FORMAT_VERSION ||
            metadata.algorithm !== ALGORITHM || metadata.kdf !== KDF ||
            metadata.userId !== context.userId || metadata.familyId !== context.familyId ||
            typeof metadata.keyId !== 'string' || !metadata.keyId) {
            throw new Error('Local vault metadata does not match this account.');
        }
        validateIterations(metadata.iterations);
        const salt = base64ToBytes(metadata.salt);
        const iv = base64ToBytes(metadata.wrapIv);
        const wrapped = base64ToBytes(metadata.wrappedKey);
        if (salt.length !== SALT_BYTES || iv.length !== IV_BYTES || wrapped.length !== KEY_BYTES + 16) {
            throw new Error('Invalid local vault metadata.');
        }
        return { salt, iv, wrapped };
    }

    async function unwrapRawKey(metadata, pin, expectedContext) {
        const crypto = requireCrypto();
        const parts = validateMetadata(metadata, expectedContext);
        const wrappingKey = await deriveWrappingKey(pin, parts.salt, metadata.iterations);
        try {
            const raw = await crypto.subtle.decrypt(
                { name: 'AES-GCM', iv: parts.iv, additionalData: vaultAad(metadata), tagLength: 128 },
                wrappingKey,
                parts.wrapped
            );
            if (raw.byteLength !== KEY_BYTES) throw new Error('Invalid data key length.');
            return new Uint8Array(raw);
        } catch (_) {
            throw new Error('Unable to unlock local vault. Check the PIN and account.');
        }
    }

    async function importDataKey(rawKey) {
        return requireCrypto().subtle.importKey(
            'raw', rawKey, { name: 'AES-GCM' }, false, ['encrypt', 'decrypt']
        );
    }

    async function createVault(pin, context, options = {}) {
        validatePin(pin);
        const normalized = normalizeContext(context);
        const rawKey = randomBytes(KEY_BYTES);
        const metadata = await wrapRawKey(rawKey, pin, normalized, options);
        const key = await importDataKey(rawKey);
        rawKey.fill(0);
        return { metadata, key };
    }

    async function unlockVault(pin, metadata, context) {
        const rawKey = await unwrapRawKey(metadata, pin, context);
        try {
            return await importDataKey(rawKey);
        } finally {
            rawKey.fill(0);
        }
    }

    async function changePin(oldPin, newPin, metadata, context, options = {}) {
        validatePin(newPin);
        const rawKey = await unwrapRawKey(metadata, oldPin, context);
        try {
            const nextMetadata = await wrapRawKey(rawKey, newPin, normalizeContext(context), {
                iterations: options.iterations ?? metadata.iterations,
                keyId: metadata.keyId
            });
            return { metadata: nextMetadata, key: await importDataKey(rawKey) };
        } finally {
            rawKey.fill(0);
        }
    }

    async function encryptRecord(key, metadata, storeName, recordKey, value) {
        if (!key || key.type !== 'secret' || key.algorithm?.name !== 'AES-GCM') {
            throw new Error('An unlocked local vault key is required.');
        }
        const crypto = requireCrypto();
        const iv = randomBytes(IV_BYTES);
        const plaintext = new TextEncoder().encode(JSON.stringify(value));
        const ciphertext = await crypto.subtle.encrypt(
            { name: 'AES-GCM', iv, additionalData: recordAad(metadata, storeName, recordKey), tagLength: 128 },
            key,
            plaintext
        );
        return {
            version: FORMAT_VERSION,
            algorithm: ALGORITHM,
            keyId: metadata.keyId,
            iv: bytesToBase64(iv),
            ciphertext: bytesToBase64(new Uint8Array(ciphertext))
        };
    }

    async function decryptRecord(key, metadata, storeName, recordKey, envelope) {
        if (!key || key.type !== 'secret' || key.algorithm?.name !== 'AES-GCM') {
            throw new Error('An unlocked local vault key is required.');
        }
        if (!envelope || envelope.version !== FORMAT_VERSION ||
            envelope.algorithm !== ALGORITHM || envelope.keyId !== metadata.keyId) {
            throw new Error('Encrypted record metadata is invalid.');
        }
        const iv = base64ToBytes(envelope.iv);
        const ciphertext = base64ToBytes(envelope.ciphertext);
        if (iv.length !== IV_BYTES || ciphertext.length < 16) {
            throw new Error('Encrypted record is truncated.');
        }
        try {
            const plaintext = await requireCrypto().subtle.decrypt(
                { name: 'AES-GCM', iv, additionalData: recordAad(metadata, storeName, recordKey), tagLength: 128 },
                key,
                ciphertext
            );
            return JSON.parse(new TextDecoder().decode(plaintext));
        } catch (_) {
            throw new Error('Encrypted record authentication failed.');
        }
    }

    const api = Object.freeze({
        formatVersion: FORMAT_VERSION,
        defaultIterations: DEFAULT_ITERATIONS,
        minIterations: MIN_ITERATIONS,
        createVault,
        unlockVault,
        changePin,
        encryptRecord,
        decryptRecord
    });

    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    if (typeof globalThis !== 'undefined') globalThis.FamilyCenterCrypto = api;
})();
