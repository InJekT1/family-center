/* Family Center local security session.
 * User PIN values and the vault data key are never persisted or broadcast.
 * In no-PIN mode, a separate non-extractable device wrapping key and encrypted
 * random device secret are stored in IndexedDB. Only lock notifications cross tabs.
 */
(() => {
    'use strict';

    const CHANNEL_NAME = 'family-center-local-security-v1';
    const IDLE_TIMEOUT_MS = 60 * 60 * 1000;
    let lastActivityAt = Date.now();
    let activeStore = null;
    let activeIdentity = null;
    let channel = null;
    let idleTimer = null;
    let initialized = false;
    let sessionGeneration = 0;
    let unlockAttempt = null;
    let initializeAttempt = null;
    let activePinDialog = null;
    let unlockPromptDismissed = false;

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
            document.getElementById('offline-security-settings-status') ||
            document.getElementById('offline-security-status');
        if (node) node.textContent = message;
    }

    function makeDialog(setup, errorText = '', allowSkip = false) {
        const dialog = document.createElement('dialog');
        dialog.setAttribute('aria-labelledby', 'fc-security-title');
        dialog.style.cssText = 'width:min(360px,calc(100% - 32px));max-width:360px;border:1px solid #8886;border-radius:26px;padding:24px 22px;background:Canvas;color:CanvasText;box-shadow:0 24px 80px #0006;text-align:center;';
        const heading = document.createElement('h2');
        heading.id = 'fc-security-title';
        heading.textContent = setup ? 'Создайте PIN-код' : 'Введите PIN-код';
        heading.style.cssText = 'margin:0 0 8px;font-size:21px;';
        const explanation = document.createElement('p');
        explanation.textContent = setup
            ? 'Используйте от 4 до 12 цифр. Для лучшей защиты рекомендуем PIN из 6 цифр или длиннее.'
            : 'Введите цифровой код для доступа к локальным данным.';
        explanation.style.cssText = 'margin:0 0 18px;color:GrayText;font-size:13px;line-height:1.45;';
        const error = document.createElement('p');
        error.setAttribute('role', 'alert');
        error.style.cssText = 'color:#dc2626;min-height:1.3em;font-size:12px;margin:8px 0;';
        error.textContent = errorText;
        const form = document.createElement('form');
        form.method = 'dialog';
        form.style.cssText = 'display:grid;gap:12px;justify-items:center;';
        const fields = [];
        const createField = labelText => {
            const wrap = document.createElement('div');
            wrap.style.cssText = 'width:100%;';
            const label = document.createElement('div');
            label.textContent = labelText;
            label.style.cssText = 'font-size:12px;color:GrayText;margin-bottom:9px;';
            const input = document.createElement('input');
            input.type = 'password';
            input.inputMode = 'none';
            input.autocomplete = 'off';
            input.maxLength = 12;
            input.pattern = '[0-9]{4,12}';
            input.setAttribute('aria-label', labelText);
            input.style.cssText = 'position:absolute;width:1px;height:1px;opacity:0;pointer-events:none;';
            const dots = document.createElement('div');
            dots.style.cssText = 'display:flex;justify-content:center;gap:12px;min-height:22px;';
            const update = () => {
                dots.replaceChildren();
                const dotCount = Math.max(4, Math.min(12, input.value.length || 6));
                for (let i = 0; i < dotCount; i++) {
                    const dot = document.createElement('span');
                    dot.style.cssText = 'width:10px;height:10px;border-radius:50%;border:1.5px solid #9ca3af;background:' + (i < input.value.length ? 'currentColor' : 'transparent') + ';';
                    dots.appendChild(dot);
                }
            };
            input.addEventListener('input', () => {
                input.value = input.value.replace(/[^0-9]/g, '').slice(0, 12);
                update();
            });
            wrap.append(label, input, dots);
            form.appendChild(wrap);
            fields.push({ input, update });
            return input;
        };
        const first = createField(setup ? 'Новый PIN' : 'PIN-код');
        let confirmation = null;
        if (setup) confirmation = createField('Повторите PIN');
        let activeInput = first;
        const keypad = document.createElement('div');
        keypad.style.cssText = 'display:grid;grid-template-columns:repeat(3,64px);gap:12px;justify-content:center;margin:10px auto 8px;';
        const addKey = (label, value, accessible) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.textContent = label;
            if (accessible) button.setAttribute('aria-label', accessible);
            button.style.cssText = 'width:64px;height:64px;border:1px solid #8884;border-radius:50%;background:color-mix(in srgb, CanvasText 5%, Canvas);color:CanvasText;font-size:25px;font-weight:500;display:grid;place-items:center;padding:0;';
            if (value === 'empty') {
                button.disabled = true;
                button.tabIndex = -1;
                button.style.visibility = 'hidden';
            } else {
                button.addEventListener('click', () => {
                    if (value === 'backspace') activeInput.value = activeInput.value.slice(0, -1);
                    else if (activeInput.value.length < 12) activeInput.value += value;
                    activeInput.dispatchEvent(new Event('input', { bubbles: true }));
                });
            }
            keypad.appendChild(button);
        };
        ['1','2','3','4','5','6','7','8','9'].forEach(value => addKey(value, value));
        addKey('', 'empty');
        addKey('0', '0');
        addKey('⌫', 'backspace', 'Удалить последнюю цифру');

        let legacyMode = false;
        let legacyInput = null;
        let legacyToggle = null;
        if (!setup) {
            legacyInput = document.createElement('input');
            legacyInput.type = 'password';
            legacyInput.autocomplete = 'current-password';
            legacyInput.placeholder = 'Старый пароль';
            legacyInput.setAttribute('aria-label', 'Старый пароль');
            legacyInput.hidden = true;
            legacyInput.style.cssText = 'width:100%;height:46px;padding:0 14px;border:1px solid #8886;border-radius:12px;background:Canvas;color:CanvasText;font:inherit;';
            legacyToggle = document.createElement('button');
            legacyToggle.type = 'button';
            legacyToggle.textContent = 'Старый пароль';
            legacyToggle.style.cssText = 'border:0;background:transparent;color:#2563eb;font:inherit;font-size:13px;padding:6px;';
            legacyToggle.addEventListener('click', () => {
                legacyMode = !legacyMode;
                first.parentElement.hidden = legacyMode;
                keypad.hidden = legacyMode;
                legacyInput.hidden = !legacyMode;
                legacyToggle.textContent = legacyMode ? 'Вернуться к цифровому PIN' : 'Старый пароль';
                if (legacyMode) legacyInput.focus();
                else first.focus();
            });
        }
        const fieldTabs = document.createElement('div');
        if (confirmation) {
            fieldTabs.style.cssText = 'display:flex;gap:8px;width:100%;';
            fields.forEach((field, index) => {
                const button = document.createElement('button');
                button.type = 'button';
                button.textContent = index === 0 ? 'PIN' : 'Повтор';
                button.style.cssText = 'flex:1;padding:8px;border:1px solid #8885;border-radius:10px;background:transparent;color:inherit;';
                button.addEventListener('click', () => { activeInput = field.input; activeInput.focus(); });
                fieldTabs.appendChild(button);
            });
            form.appendChild(fieldTabs);
        }
        const buttons = document.createElement('div');
        buttons.style.cssText = 'display:flex;gap:9px;justify-content:center;flex-wrap:wrap;width:100%;margin-top:5px;';
        const cancel = document.createElement('button');
        cancel.type = 'button';
        cancel.textContent = 'Отмена';
        cancel.style.cssText = 'padding:10px 14px;border:1px solid #8886;border-radius:12px;background:transparent;color:inherit;font:inherit;';
        const submit = document.createElement('button');
        submit.type = 'submit';
        submit.textContent = setup ? 'Сохранить PIN' : 'Разблокировать';
        submit.style.cssText = 'padding:10px 16px;border:0;border-radius:12px;background:#2563eb;color:white;font:inherit;font-weight:600;';
        buttons.append(cancel, submit);
        form.appendChild(keypad);
        if (legacyInput) form.append(legacyInput, legacyToggle);
        form.appendChild(buttons);
        let skip = null;
        if (allowSkip) {
            skip = document.createElement('button');
            skip.type = 'button';
            skip.textContent = 'Продолжить без PIN';
            skip.style.cssText = 'margin-top:12px;border:0;background:transparent;color:#2563eb;font:inherit;font-size:13px;';
            form.appendChild(skip);
        }
        dialog.append(heading, explanation, error, form);
        document.body.appendChild(dialog);
        return { dialog, form, first, confirmation, error, cancel, skip, fields, legacyInput, isLegacyMode: () => legacyMode, submitKey: () => submit.click() };
    }

    function askForPin(setup, errorText = '', allowSkip = false) {
        return new Promise((resolve, reject) => {
            const ui = makeDialog(setup, errorText, allowSkip);
            activePinDialog = ui;
            let settled = false;
            const close = (value, skipped = false) => {
                if (settled) return;
                settled = true;
                try { ui.dialog.close(); } catch (_) {}
                ui.fields.forEach(field => { field.input.value = ''; field.update(); });
                if (ui.legacyInput) ui.legacyInput.value = '';
                ui.dialog.remove();
                if (activePinDialog === ui) activePinDialog = null;
                if (skipped) resolve(null);
                else if (value) resolve(value);
                else reject(new Error('Разблокировка локальных данных отменена.'));
            };
            ui.cancel.addEventListener('click', () => close(null));
            if (ui.skip) ui.skip.addEventListener('click', () => close(null, true));
            ui.dialog.addEventListener('cancel', event => { event.preventDefault(); close(null); });
            ui.form.addEventListener('submit', event => {
                event.preventDefault();
                if (ui.isLegacyMode()) {
                    const legacyPin = ui.legacyInput.value;
                    if (legacyPin.length < 4 || legacyPin.length > 128) {
                        ui.error.textContent = 'Старый пароль должен содержать не менее 4 символов.';
                        return;
                    }
                    close(legacyPin);
                    return;
                }
                const pin = ui.first.value;
                if (!/^\d{4,12}$/.test(pin)) {
                    ui.error.textContent = 'PIN должен содержать от 4 до 12 цифр.';
                    return;
                }
                if (ui.confirmation && pin !== ui.confirmation.value) {
                    ui.error.textContent = 'PIN-коды не совпадают.';
                    ui.confirmation.value = '';
                    ui.fields[1].update();
                    return;
                }
                close(pin);
            });
            ui.dialog.addEventListener('keydown', event => {
                if (/^\d$/.test(event.key) && event.target === activeInput) {
                    event.preventDefault();
                    if (activeInput.value.length < 12) activeInput.value += event.key;
                    ui.fields.find(field => field.input === activeInput)?.update();
                } else if (event.key === 'Backspace' && event.target === activeInput) {
                    event.preventDefault();
                    activeInput.value = activeInput.value.slice(0, -1);
                    ui.fields.find(field => field.input === activeInput)?.update();
                }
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
            const requiresPin = setup || await store.pinRequired();
            let pin = null;
            try {
                if (requiresPin) {
                    pin = await askForPin(setup, lastError, setup);
                    assertCurrentSession(store, identity, generation);
                }
                if (document.hidden) {
                    store.lock();
                    throw new Error('Вернитесь в приложение, чтобы продолжить.');
                }
                if (setup && pin === null) {
                    await store.createProfileWithoutPin();
                    assertCurrentSession(store, identity, generation);
                } else if (setup) {
                    await store.createProfile(pin);
                    assertCurrentSession(store, identity, generation);
                } else if (requiresPin) {
                    await store.unlock(pin);
                    assertCurrentSession(store, identity, generation);
                } else {
                    await store.unlockWithoutPin();
                    assertCurrentSession(store, identity, generation);
                }
                const migration = await store.migrateLegacy();
                assertCurrentSession(store, identity, generation);
                if (migration.legacyCleanupPending) {
                    throw new Error('Старая незашифрованная копия ещё не очищена. Закройте остальные вкладки Family Center и повторите попытку.');
                }
                status((await store.pinRequired()) ? 'Локальные данные разблокированы.' : 'Локальные данные доступны без PIN на этом устройстве.');
                startIdleTimer();
                const changePinButton = document.getElementById('offline-change-pin');
                if (changePinButton) changePinButton.hidden = false;
                await refreshSecuritySettings();
                announce('unlocked');
                return true;
            } catch (error) {
                if (error?.message === 'Разблокировка локальных данных отменена.') {
                    unlockPromptDismissed = true;
                    if (store.isUnlocked()) store.lock();
                    throw error;
                }
                if (error?.message === 'Вернитесь в приложение, чтобы продолжить.') {
                    if (store.isUnlocked()) store.lock();
                    throw error;
                }
                lastError = error?.message || 'Не удалось разблокировать локальные данные.';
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
        if (unlockPromptDismissed) {
            return Promise.reject(new Error('Запрос PIN отложен. Нажмите на действие, которому нужен доступ к локальным данным, чтобы повторить.'));
        }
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
        lastActivityAt = Date.now();
        idleTimer = setTimeout(() => {
            if (Date.now() - lastActivityAt >= IDLE_TIMEOUT_MS) lock('idle');
            else startIdleTimer();
        }, IDLE_TIMEOUT_MS);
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
        if (!(await store.pinRequired())) {
            const newPin = await askForPin(true);
            assertCurrentSession(store, identity, generation);
            await store.enablePin(newPin);
        } else {
            const oldPin = await askForPin(false);
            assertCurrentSession(store, identity, generation);
            const newPin = await askForPin(true);
            assertCurrentSession(store, identity, generation);
            await store.changePin(oldPin, newPin);
        }
        assertCurrentSession(store, identity, generation);
        announce('lock');
        status('PIN-код обновлён.');
        await refreshSecuritySettings();
    }

    async function togglePin() {
        const store = activeStore;
        const identity = activeIdentity ? { ...activeIdentity } : null;
        const generation = sessionGeneration;
        if (!store?.isUnlocked()) throw new Error('Сначала разблокируйте локальные данные.');
        if (await store.pinRequired()) {
            const currentPin = await askForPin(false);
            assertCurrentSession(store, identity, generation);
            await store.disablePin(currentPin);
            status('PIN отключён. Данные остаются зашифрованными ключом этого устройства.');
        } else {
            const newPin = await askForPin(true);
            assertCurrentSession(store, identity, generation);
            await store.enablePin(newPin);
            status('PIN включён.');
        }
        assertCurrentSession(store, identity, generation);
        announce('lock');
        await refreshSecuritySettings();
    }

    async function refreshSecuritySettings() {
        if (!activeStore) return;
        const statusNode = document.getElementById('offline-security-settings-status');
        const changeButton = document.getElementById('offline-security-change-pin');
        const toggleButton = document.getElementById('offline-security-toggle-pin');
        const required = await activeStore.pinRequired();
        if (statusNode) statusNode.textContent = required
            ? 'PIN включён на этом устройстве.'
            : 'PIN отключён. Доступ к локальным данным на этом устройстве будет автоматическим.';
        if (changeButton) {
            changeButton.hidden = false;
            changeButton.textContent = required ? 'Изменить PIN' : 'Задать PIN';
        }
        if (toggleButton) {
            toggleButton.hidden = false;
            toggleButton.textContent = required ? 'Отключить PIN' : 'Включить PIN';
        }
    }

    async function manageSecuritySettings() {
        const userId = Number(document.body?.dataset?.userId);
        const familyId = Number(document.body?.dataset?.familyId);
        if (!Number.isSafeInteger(userId) || userId <= 0 ||
            !Number.isSafeInteger(familyId) || familyId <= 0) {
            throw new Error('Не удалось определить текущий аккаунт.');
        }
        await initialize({ user_id: userId, family_id: familyId });
        await refreshSecuritySettings();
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
                catch (error) { if (error?.message) status(error.message); }
                finally { changePinButton.disabled = false; }
            });
        }
        const activity = () => {
            if (document.hidden) return;
            unlockPromptDismissed = false;
            if (activeStore?.isUnlocked()) startIdleTimer();
        };
        ['pointerdown', 'keydown', 'touchstart'].forEach(name => {
            document.addEventListener(name, activity, { passive: true });
        });
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) return;
            if (activeStore?.isUnlocked()) {
                if (Date.now() - lastActivityAt >= IDLE_TIMEOUT_MS) lock('idle');
                else startIdleTimer();
            }
        });
        window.addEventListener('pageshow', () => {
            if (activeStore?.isUnlocked()) startIdleTimer();
            else if (activeStore) status('Локальные данные заблокированы. Введите PIN при следующем обращении.');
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
        lock, changePin, togglePin, manageSecuritySettings, refreshSecuritySettings,
        async manageSettings(action) {
            try {
                await manageSecuritySettings();
                if (action === 'change') await changePin();
                else if (action === 'toggle') await togglePin();
            } catch (error) { status(error?.message || 'Не удалось изменить настройки PIN.'); }
        },
        isUnlocked: () => !!activeStore?.isUnlocked()
    });
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    window.FamilyCenterSecureSession = api;
})();