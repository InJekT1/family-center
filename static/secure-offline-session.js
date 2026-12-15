/* Family Center local security session.
 * The PIN and CryptoKey are never persisted or broadcast. Only lock notifications cross tabs.
 */
(() => {
    'use strict';

    const CHANNEL_NAME = 'family-center-local-security-v1';
    const IDLE_TIMEOUT_MS = 5 * 60 * 1000;
    let activeStore = null;
    let activeIdentity = null;
    let channel = null;
    let idleTimer = null;
    let initialized = false;
    let sessionGeneration = 0;
    let unlockAttempt = null;
    let initializeAttempt = null;
    let activePinDialog = null;

    function assertCurrentSession(store, identity, generation) {
        if (generation !== sessionGeneration || store !== activeStore ||
            !sameIdentity(identity, activeIdentity)) {
            throw new Error('Аккаунт изменился во время операции. Повторите действие.');
        }
    }

    function sameIdentity(left, right) {
        return !!left && !!right &&
            Number(left.user_id) === Number(right.user_id) &&
            Number(left.family_id) === Number(right.family_id);
    }

    function normalizeIdentity(value) {
        const userId = Number(value?.user_id);
        const familyId = Number(value?.family_id);
        if (!Number.isSafeInteger(userId) || userId <= 0 ||
            !Number.isSafeInteger(familyId) || familyId <= 0) {
            throw new Error('Не удалось определить аккаунт для защищённого офлайн-хранилища.');
        }
        return { user_id: userId, family_id: familyId };
    }

    function status(message) {
        const node = document.getElementById('offline-sync-status') ||
            document.getElementById('offline-security-status');
        if (node) node.textContent = message;
    }

    function makeDialog(setup, errorText = '') {
        const dialog = document.createElement('dialog');
        dialog.setAttribute('aria-labelledby', 'fc-security-title');
        dialog.style.cssText = 'width:min(440px,calc(100% - 32px));max-width:440px;border:1px solid #8886;border-radius:18px;padding:22px;background:Canvas;color:CanvasText;box-shadow:0 18px 70px #0005;';
        const heading = document.createElement('h2');
        heading.id = 'fc-security-title';
        heading.textContent = setup ? 'Защита офлайн-данных' : 'Разблокировка офлайн-данных';
        const explanation = document.createElement('p');
        explanation.textContent = setup
            ? 'Придумайте PIN или пароль не короче 6 символов. Он будет защищать сохранённые задачи, напоминания и бюджет на этом устройстве. Перед первой настройкой закройте остальные вкладки Family Center: старые вкладки могут продолжать показывать уже загруженные данные.'
            : 'Введите PIN или пароль, созданный для этого аккаунта на этом устройстве.';
        const error = document.createElement('p');
        error.setAttribute('role', 'alert');
        error.style.cssText = 'color:#b91c1c;min-height:1.3em;';
        error.textContent = errorText;
        const form = document.createElement('form');
        form.method = 'dialog';
        form.style.cssText = 'display:grid;gap:12px;';
        const firstLabel = document.createElement('label');
        firstLabel.textContent = setup ? 'Новый PIN / пароль' : 'PIN / пароль';
        const first = document.createElement('input');
        first.type = 'password';
        first.autocomplete = setup ? 'new-password' : 'current-password';
        first.minLength = 6;
        first.maxLength = 128;
        first.required = true;
        first.style.cssText = 'box-sizing:border-box;width:100%;padding:12px;border:1px solid #8888;border-radius:10px;background:Canvas;color:CanvasText;font:inherit;';
        firstLabel.appendChild(first);
        form.appendChild(firstLabel);
        let confirmation = null;
        if (setup) {
            const confirmLabel = document.createElement('label');
            confirmLabel.textContent = 'Повторите PIN / пароль';
            confirmation = document.createElement('input');
            confirmation.type = 'password';
            confirmation.autocomplete = 'new-password';
            confirmation.minLength = 6;
            confirmation.maxLength = 128;
            confirmation.required = true;
            confirmation.style.cssText = first.style.cssText;
            confirmLabel.appendChild(confirmation);
            form.appendChild(confirmLabel);
        }
        const buttons = document.createElement('div');
        buttons.style.cssText = 'display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap;';
        const cancel = document.createElement('button');
        cancel.type = 'button';
        cancel.textContent = 'Позже';
        cancel.style.cssText = 'padding:10px 14px;border:1px solid #8888;border-radius:10px;background:transparent;color:inherit;font:inherit;';
        const submit = document.createElement('button');
        submit.type = 'submit';
        submit.textContent = setup ? 'Создать защиту' : 'Разблокировать';
        submit.style.cssText = 'padding:10px 14px;border:0;border-radius:10px;background:#2563eb;color:white;font:inherit;';
        buttons.append(cancel, submit);
        form.appendChild(buttons);
        dialog.append(heading, explanation, error, form);
        document.body.appendChild(dialog);
        return { dialog, form, first, confirmation, error, cancel };
    }

    function askForPin(setup, errorText = '') {
        return new Promise((resolve, reject) => {
            const ui = makeDialog(setup, errorText);
            activePinDialog = ui;
            let settled = false;
            const close = value => {
                if (settled) return;
                settled = true;
                try { ui.dialog.close(); } catch (_) {}
                // Clear password fields before detaching the dialog from the document.
                ui.first.value = '';
                if (ui.confirmation) ui.confirmation.value = '';
                ui.dialog.remove();
                if (activePinDialog === ui) activePinDialog = null;
                if (value) resolve(value);
                else reject(new Error('Разблокировка локальных данных отменена.'));
            };
            ui.cancel.addEventListener('click', () => close(null));
            ui.dialog.addEventListener('cancel', event => { event.preventDefault(); close(null); });
            ui.form.addEventListener('submit', event => {
                event.preventDefault();
                const pin = ui.first.value;
                if (pin.length < 6) {
                    ui.error.textContent = 'Нужно не менее 6 символов.';
                    ui.first.focus();
                    return;
                }
                if (ui.confirmation && pin !== ui.confirmation.value) {
                    ui.error.textContent = 'Значения не совпадают.';
                    ui.confirmation.value = '';
                    ui.confirmation.focus();
                    return;
                }
                close(pin);
            });
            if (typeof ui.dialog.showModal === 'function') ui.dialog.showModal();
            else ui.dialog.setAttribute('open', '');
            ui.first.focus();
        });
    }

    async function performPromptUnlock() {
        if (!activeStore) throw new Error('Защищённое хранилище не инициализировано.');
        const store = activeStore;
        const identity = { ...activeIdentity };
        const generation = sessionGeneration;
        if (store.isUnlocked()) return true;
        let setup = !(await store.hasProfile());
        assertCurrentSession(store, identity, generation);
        let lastError = '';
        while (true) {
            const pin = await askForPin(setup, lastError);
            assertCurrentSession(store, identity, generation);
            if (document.hidden) {
                store.lock();
                throw new Error('Вернитесь в приложение, чтобы разблокировать локальные данные.');
            }
            try {
                if (setup) {
                    await store.createProfile(pin);
                    assertCurrentSession(store, identity, generation);
                    const migration = await store.migrateLegacy();
                    assertCurrentSession(store, identity, generation);
                    if (migration.legacyCleanupPending) {
                        throw new Error('Старая незашифрованная копия ещё не очищена. Закройте другие вкладки Family Center и повторите разблокировку.');
                    }
                    status('Защита офлайн-данных включена.');
                } else {
                    await store.unlock(pin);
                    assertCurrentSession(store, identity, generation);
                    const migration = await store.migrateLegacy();
                    assertCurrentSession(store, identity, generation);
                    if (migration.legacyCleanupPending) {
                        throw new Error('Старая незашифрованная копия ещё не очищена. Закройте другие вкладки Family Center и повторите разблокировку.');
                    }
                    status('Локальные данные разблокированы.');
                }
                assertCurrentSession(store, identity, generation);
                startIdleTimer();
                const changePinButton = document.getElementById('offline-change-pin');
                if (changePinButton) changePinButton.hidden = false;
                announce('unlocked');
                return true;
            } catch (error) {
                lastError = error?.message || 'Не удалось разблокировать локальные данные.';
                // Any failure after PIN validation (including migration/cleanup) must
                // leave no usable key in memory. A committed new profile now requires PIN.
                if (store.isUnlocked()) store.lock();
                assertCurrentSession(store, identity, generation);
                if (setup && await store.hasProfile()) {
                    assertCurrentSession(store, identity, generation);
                    setup = false;
                }
            }
        }
    }

    function promptUnlock() {
        if (!activeStore) return Promise.reject(new Error('Защищённое хранилище не инициализировано.'));
        // The repository becomes cryptographically unlocked before migration finishes.
        // Wait for the whole session operation, not just the presence of its key.
        if (unlockAttempt && unlockAttempt.generation === sessionGeneration) {
            return unlockAttempt.promise;
        }
        if (activeStore.isUnlocked()) return Promise.resolve(true);
        const generation = sessionGeneration;
        const promise = performPromptUnlock().finally(() => {
            if (unlockAttempt?.promise === promise) unlockAttempt = null;
        });
        unlockAttempt = { generation, promise };
        return promise;
    }

    function clearIdleTimer() {
        if (idleTimer !== null) {
            clearTimeout(idleTimer);
            idleTimer = null;
        }
    }

    function startIdleTimer() {
        clearIdleTimer();
        if (!activeStore?.isUnlocked()) return;
        idleTimer = setTimeout(() => lock('idle'), IDLE_TIMEOUT_MS);
    }

    function announce(type) {
        if (channel) {
            try { channel.postMessage({ type, at: Date.now() }); } catch (_) {}
        }
        if (type === 'lock') {
            try { localStorage.setItem('fc_local_security_lock', String(Date.now())); } catch (_) {}
        }
    }

    function announceProfile() {
        const message = { type: 'profile', identity: { ...activeIdentity }, at: Date.now() };
        if (channel) {
            try { channel.postMessage(message); } catch (_) {}
        }
        try { localStorage.setItem('fc_local_security_profile', JSON.stringify(message.identity)); } catch (_) {}
    }

    function lock(reason = 'manual', broadcast = true) {
        sessionGeneration += 1;
        if (activePinDialog) {
            try { activePinDialog.cancel.click(); } catch (_) {}
        }
        clearIdleTimer();
        if (activeStore) activeStore.lock();
        if (broadcast) announce('lock');
        const offlineContent = document.getElementById('offline-private-content');
        const initialGate = document.getElementById('offline-initial-gate');
        const revealButton = document.getElementById('offline-reveal-button');
        const accessGate = document.getElementById('offline-access-gate');
        const taskList = document.getElementById('offline-task-list');
        const budgetView = document.getElementById('offline-budget-cache-view');
        const changePinButton = document.getElementById('offline-change-pin');
        if (changePinButton) changePinButton.hidden = true;
        if (offlineContent) offlineContent.hidden = true;
        if (initialGate) initialGate.hidden = false;
        if (revealButton) revealButton.setAttribute('aria-expanded', 'false');
        if (accessGate) accessGate.hidden = false;
        if (taskList) {
            taskList.replaceChildren();
            taskList.hidden = true;
        }
        if (budgetView) {
            budgetView.hidden = true;
            const income = document.getElementById('offline-budget-income');
            const expense = document.getElementById('offline-budget-expense');
            const transactions = document.getElementById('offline-budget-transactions');
            if (income) income.textContent = '0 ₽';
            if (expense) expense.textContent = '0 ₽';
            if (transactions) transactions.replaceChildren();
            budgetView.querySelectorAll('input').forEach(input => {
                if (input.type === 'checkbox') input.checked = false;
                else input.value = '';
            });
        }
        const savedAt = document.getElementById('offline-saved-at');
        if (savedAt) {
            savedAt.hidden = true;
            savedAt.textContent = 'Показываются данные, сохранённые на этом устройстве при последнем подключении.';
        }
        status(reason === 'idle'
            ? 'Локальные данные заблокированы после периода бездействия.'
            : 'Локальные данные заблокированы. Для просмотра потребуется PIN.');
    }

    async function changePin() {
        const store = activeStore;
        const identity = activeIdentity ? { ...activeIdentity } : null;
        const generation = sessionGeneration;
        if (!store?.isUnlocked()) throw new Error('Сначала разблокируйте локальные данные.');
        const oldPin = await askForPin(false);
        assertCurrentSession(store, identity, generation);
        const newPin = await askForPin(true);
        assertCurrentSession(store, identity, generation);
        await store.changePin(oldPin, newPin);
        assertCurrentSession(store, identity, generation);
        status('PIN локального хранилища изменён.');
    }

    function bindLifecycle() {
        if (initialized) return;
        initialized = true;
        if ('BroadcastChannel' in window) {
            channel = new BroadcastChannel(CHANNEL_NAME);
            channel.addEventListener('message', event => {
                if (event.data?.type === 'lock') {
                    lock('remote', false);
                } else if (event.data?.type === 'profile' && activeIdentity &&
                    !sameIdentity(activeIdentity, event.data.identity)) {
                    lock('account-switch', false);
                }
            });
        }
        const changePinButton = document.getElementById('offline-change-pin');
        if (changePinButton) {
            changePinButton.addEventListener('click', async () => {
                changePinButton.disabled = true;
                try { await changePin(); }
                catch (error) {
                    if (error?.message) status(error.message);
                } finally { changePinButton.disabled = false; }
            });
        }
        const activity = () => {
            if (activeStore?.isUnlocked()) startIdleTimer();
        };
        ['pointerdown', 'keydown', 'touchstart'].forEach(name => {
            document.addEventListener(name, activity, { passive: true });
        });
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) lock('hidden');
        });
        window.addEventListener('pagehide', () => lock('pagehide'));
        window.addEventListener('pageshow', () => {
            if (activeStore && !activeStore.isUnlocked()) {
                status('Локальные данные заблокированы. Введите PIN при следующем обращении.');
            }
        });
        window.addEventListener('storage', event => {
            if (event.key === 'fc_local_security_lock') lock('remote', false);
            if (event.key === 'fc_local_security_profile' && activeIdentity) {
                try {
                    const announced = JSON.parse(event.newValue || 'null');
                    if (announced && !sameIdentity(activeIdentity, announced)) lock('account-switch', false);
                } catch (_) { lock('account-switch', false); }
            }
        });
    }

    async function performInitialize(normalized) {
        if (sameIdentity(activeIdentity, normalized)) {
            // Several entry points may initialize the same profile at once.
            // Reuse the active store and await any PIN/migration operation already running.
            return promptUnlock();
        }
        if (activeStore) lock('account-switch');
        sessionGeneration += 1;
        activeIdentity = normalized;
        activeStore = window.FamilyCenterSecureOffline.createSecureOfflineStore({
            identity: normalized
        });
        bindLifecycle();
        // Announce the selected profile, not the key. Other tabs lock only if
        // the browser session has switched to a different account.
        announceProfile();
        return promptUnlock();
    }

    function initialize(identity) {
        const normalized = normalizeIdentity(identity);
        if (sameIdentity(activeIdentity, normalized) && activeStore?.isUnlocked()) {
            return Promise.resolve(true);
        }
        if (initializeAttempt && sameIdentity(initializeAttempt.identity, normalized)) {
            return initializeAttempt.promise;
        }
        const promise = performInitialize(normalized).finally(() => {
            if (initializeAttempt?.promise === promise) initializeAttempt = null;
        });
        initializeAttempt = { identity: normalized, promise };
        return promise;
    }

    async function ensureUnlocked() {
        if (!activeStore) throw new Error('Сначала подтвердите аккаунт для офлайн-хранилища.');
        const store = activeStore;
        const identity = { ...activeIdentity };
        const generation = sessionGeneration;
        await promptUnlock();
        assertCurrentSession(store, identity, generation);
        if (!store.isUnlocked()) throw new Error('Локальные данные заблокированы.');
        startIdleTimer();
        return store;
    }

    function getStore() {
        return ensureUnlocked();
    }

    function getIdentity() {
        return activeIdentity ? { ...activeIdentity } : null;
    }

    const api = Object.freeze({
        initialize, ensureUnlocked, getStore, getIdentity,
        lock, isUnlocked: () => !!activeStore?.isUnlocked()
    });
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    window.FamilyCenterSecureSession = api;
})();