(() => {
    'use strict';
    // This bundle is present on the login screen too; API calls require an authenticated family.
    const isOfflinePage = !!document.getElementById('offline-task-list');
    if (!isOfflinePage && (!document.body?.dataset.userId || !document.body?.dataset.familyId)) return;
    const LOCK_DB_NAME = 'family-center-offline-sync-lock-v1';
    const LOCK_STORE = 'locks';
    const SYNC_LOCK_NAME = 'family-center-offline-queue-sync';
    const SYNC_LEASE_MS = 180000;
    const SNAPSHOTS = 'snapshots';
    const QUEUE = 'queue';
    const STATUS_ID = 'offline-sync-status';
    let identity = null;
    // Keep the initial shopping DOM small on phones; users can reveal the rest on demand.
    let shoppingVisibleLimit = 50;
    let lockDbPromise = null;
    let syncRunning = false;
    let syncRequested = false;
    // Queue mutations can be waiting for the replay lock when a pass finishes.
    // Keep an explicit waiter count so a pass cannot consume their wake-up signal.
    let queueMutationWaiters = 0;
    let syncLockRetryTimer = null;
    let persistenceRequested = false;
    let retryTimer = null;
    let retryAttempt = 0;
    let retryNotBefore = 0;
    // Notify sibling tabs when a queue mutation completes. A tab replaying an
    // earlier queue snapshot must schedule another pass after the shared lock.
    const queueChannel = typeof BroadcastChannel === 'function'
        ? new BroadcastChannel('family-center-offline-queue-v1') : null;
    if (queueChannel) {
        queueChannel.addEventListener('message', event => {
            if (event.data?.type !== 'queue-mutated') return;
            if (syncRunning) syncRequested = true;
            else if (navigator.onLine && !document.hidden) syncQueue();
        });
    }
    function recordSyncDebug(event, details = {}) {
        if (!window.__FC_E2E__) return;
        const events = window.__fcOfflineSyncDebug || (window.__fcOfflineSyncDebug = []);
        events.push({
            event, online: navigator.onLine, hidden: document.hidden,
            at: Date.now(), ...details
        });
        if (events.length > 100) events.shift();
    }

    function requestPersistentStorage() {
        if (persistenceRequested) return;
        persistenceRequested = true;
        try {
            const storage = navigator.storage;
            if (storage && typeof storage.persist === 'function') {
                // Best-effort only: browsers may decline persistent storage, but offline work remains usable.
                Promise.resolve(storage.persist()).catch(() => false);
            }
        } catch (_) { /* Storage persistence is an optional browser capability. */ }
    }
    requestPersistentStorage();

    async function secureStore() {
        if (!identity && window.localStorage) {
            try {
                const savedIdentity = JSON.parse(localStorage.getItem('fc_offline_identity') || 'null');
                if (savedIdentity?.user_id && savedIdentity?.family_id) identity = savedIdentity;
            } catch (_) { /* Ignore malformed local identity hints. */ }
        }
        if (!identity) throw new Error('Не удалось определить аккаунт для защищённого офлайн-хранилища.');
        if (document.hidden) throw new Error('Вернитесь в приложение, чтобы открыть защищённые офлайн-данные.');
        const expected = { user_id: Number(identity.user_id), family_id: Number(identity.family_id) };
        const session = window.FamilyCenterSecureSession;
        if (!session) throw new Error('Модуль защиты офлайн-данных не загружен.');
        const activeIdentity = session.getIdentity();
        if (!activeIdentity ||
            Number(activeIdentity.user_id) !== expected.user_id ||
            Number(activeIdentity.family_id) !== expected.family_id) {
            await session.initialize(expected);
        } else if (!session.isUnlocked()) {
            recordSyncDebug('secure-store-unlock-required', { identity: expected });
            await session.ensureUnlocked();
            recordSyncDebug('secure-store-unlocked', { identity: expected });
        }
        // PIN dialogs and IndexedDB opens are asynchronous. Never let a completed
        // old-account unlock authorize a later operation after this page changed identity.
        if (!identity || Number(identity.user_id) !== expected.user_id ||
            Number(identity.family_id) !== expected.family_id) {
            session.lock('account-switch');
            throw new Error('Аккаунт изменился во время разблокировки. Повторите действие.');
        }
        const current = session.getIdentity();
        if (!current || Number(current.user_id) !== expected.user_id ||
            Number(current.family_id) !== expected.family_id || !session.isUnlocked()) {
            throw new Error('Защищённое хранилище заблокировано или относится к другому аккаунту.');
        }
        return session.getStore();
    }

    let secureBridge = null;
    async function tx(store, mode, action) {
        if (!window.FamilyCenterSecureBridge) throw new Error('Модуль защищённого хранилища не загружен.');
        if (!secureBridge) {
            secureBridge = window.FamilyCenterSecureBridge.createEncryptedTransactionBridge(secureStore);
        }
        return secureBridge.transaction(store, mode, action);
    }

    function snapshotKey(userId, familyId) { return String(userId) + ':' + String(familyId); }
    function setStatus(message) {
        const node = document.getElementById(STATUS_ID);
        if (!node) return;
        if (/синхронизирова/i.test(String(message || ''))) {
            node.textContent = '';
            node.hidden = true;
            return;
        }
        node.hidden = false;
        node.textContent = message;
    }
    async function currentSnapshot() {
        if (!identity && window.localStorage) {
            try {
                const savedIdentity = JSON.parse(localStorage.getItem('fc_offline_identity') || 'null');
                if (savedIdentity && savedIdentity.user_id && savedIdentity.family_id) identity = savedIdentity;
            } catch (_) { /* Ignore malformed local identity hints. */ }
        }
        if (identity) {
            const saved = await tx(SNAPSHOTS, 'readonly', store => store.get(snapshotKey(identity.user_id, identity.family_id)));
            return saved || null;
        }
        // Never guess which account owns local data on a shared device.
        return null;
    }
    async function saveSnapshot(snapshot, expectedIdentity = identity) {
        if (!snapshot || !snapshot.user_id || !snapshot.family_id || !Array.isArray(snapshot.tasks)) return;
        const nextIdentity = { user_id: Number(snapshot.user_id), family_id: Number(snapshot.family_id) };
        if (expectedIdentity && (
            Number(expectedIdentity.user_id) !== nextIdentity.user_id ||
            Number(expectedIdentity.family_id) !== nextIdentity.family_id
        )) {
            throw new Error('Сеанс аккаунта изменился. Данные другого аккаунта не были сохранены.');
        }
        // Keep every asynchronous read/write scoped to the identity that initiated this refresh.
        const existing = await tx(SNAPSHOTS, 'readonly', store => store.get(snapshotKey(nextIdentity.user_id, nextIdentity.family_id)));
        const queued = await tx(QUEUE, 'readonly', store => store.getAll());
        // Upgrade legacy financial queue entries before refreshBudgetSnapshot can replace
        // the cached period with today's period. If the original period is unavailable,
        // block the entry instead of guessing and posting it into the wrong month.
        const legacyBudgetOperations = queued.filter(item =>
            Number(item.user_id) === nextIdentity.user_id &&
            Number(item.family_id) === nextIdentity.family_id &&
            item.kind === 'budget_transaction' && !item.period_label &&
            item.status !== 'blocked'
        );
        const legacyTaskOperations = queued.filter(item =>
            Number(item.user_id) === nextIdentity.user_id &&
            Number(item.family_id) === nextIdentity.family_id &&
            item.kind !== 'budget_transaction' &&
            item.kind !== 'shopping_operation' &&
            !Object.prototype.hasOwnProperty.call(item, 'base_updated_at') &&
            item.status !== 'blocked'
        );
        if (legacyBudgetOperations.length || legacyTaskOperations.length) {
            await tx(QUEUE, 'readwrite', store => {
                for (const operation of legacyBudgetOperations) {
                    if (existing?.budget?.period_label) {
                        operation.period_label = existing.budget.period_label;
                    } else {
                        operation.status = 'blocked';
                        operation.error_code = 'missing_original_budget_period';
                    }
                    store.put(operation);
                }
                // A legacy task entry has no trustworthy base revision. Do not replay
                // it as last-write-wins after another family member may have edited it.
                for (const operation of legacyTaskOperations) {
                    operation.status = 'blocked';
                    operation.error_code = 'missing_original_task_revision';
                    store.put(operation);
                }
            });
        }
        // Re-read after the migration transaction: the first `queued` array
        // still contains pre-migration statuses for legacy operations just blocked above.
        const queueAfterMigration = await tx(QUEUE, 'readonly', store => store.getAll());
        const pendingTaskChanges = queueAfterMigration
            .filter(item => Number(item.user_id) === nextIdentity.user_id &&
                Number(item.family_id) === nextIdentity.family_id &&
                item.kind !== 'budget_transaction' && item.kind !== 'shopping_operation' && item.status !== 'blocked')
            .sort((left, right) => String(left.created_at || '').localeCompare(String(right.created_at || '')));
        const tasks = snapshot.tasks.map(task => ({ ...task }));
        for (const operation of pendingTaskChanges) {
            const task = tasks.find(item => item.id === operation.task_item_id);
            if (task) {
                task.is_done = !!operation.is_done;
                task.completed_at = operation.is_done ? operation.created_at : null;
            }
        }
        // A second tab or an overlapping refresh may have changed this page's active identity.
        if (expectedIdentity && (!identity ||
            Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
            Number(identity.family_id) !== Number(expectedIdentity.family_id))) {
            throw new Error('Аккаунт изменился во время обновления. Повторите загрузку страницы.');
        }
        await tx(SNAPSHOTS, 'readwrite', store => {
            // Recheck the account identity immediately before staging encrypted storage writes.
            if (expectedIdentity && (!identity ||
                Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
                Number(identity.family_id) !== Number(expectedIdentity.family_id))) {
                throw new Error('Аккаунт изменился перед сохранением. Снимок не записан.');
            }
            return store.put({
                key: snapshotKey(nextIdentity.user_id, nextIdentity.family_id),
                user_id: nextIdentity.user_id, family_id: nextIdentity.family_id,
                generated_at: snapshot.generated_at || existing?.generated_at || new Date().toISOString(),
                tasks,
                calendar_reminders: Array.isArray(snapshot.calendar_reminders) ? snapshot.calendar_reminders : [],
                shopping: snapshot.shopping !== undefined ? snapshot.shopping : (existing?.shopping || null),
                budget: snapshot.budget !== undefined ? snapshot.budget : (existing?.budget || null)
            });
        });
        identity = nextIdentity;
        try { localStorage.setItem('fc_offline_identity', JSON.stringify(identity)); } catch (_) {}
    }
    async function refreshSnapshot() {
        // The rendered page is bound to the identity that authenticated its HTML.
        // Cookies are shared across tabs, so another tab may log in as a different user
        // while this request is in flight. Never accept that response into this page.
        const expectedIdentity = identity ? { ...identity } : null;
        const response = await fetch('/api/offline/tasks', {
            credentials: 'same-origin', cache: 'no-store',
            headers: { 'Accept': 'application/json' }
        });
        if (response.status === 401) {
            throw new Error('Сеанс завершён. Локальные данные и несинхронизированные операции сохранены на устройстве.');
        }
        if (!response.ok) throw new Error('Не удалось обновить сохранённые задачи');
        const snapshot = await response.json();
        if (expectedIdentity && (
            Number(snapshot.user_id) !== Number(expectedIdentity.user_id) ||
            Number(snapshot.family_id) !== Number(expectedIdentity.family_id)
        )) {
            throw new Error('Сеанс аккаунта изменился. Обновите страницу; данные другого аккаунта не были показаны.');
        }
        await saveSnapshot(snapshot, expectedIdentity);
        return snapshot;
    }
    async function refreshShoppingSnapshot(lockHeld = false, allowPending = false) {
        const refresh = async () => {
        const expectedIdentity = identity ? { ...identity } : null;
        if (!expectedIdentity) throw new Error('Не удалось определить аккаунт для сохранения покупок.');
        const expectedKey = snapshotKey(expectedIdentity.user_id, expectedIdentity.family_id);
        const response = await fetch('/api/offline/shopping', {
            credentials: 'same-origin', cache: 'no-store',
            headers: { 'Accept': 'application/json' }
        });
        if (response.status === 401) throw new Error('Сеанс завершён. Список покупок не обновлён.');
        if (response.status === 403) {
            // A revoked module permission must not leave an old shopping snapshot visible offline.
            const saved = await tx(SNAPSHOTS, 'readonly', store => store.get(expectedKey));
            if (saved && identity &&
                Number(identity.user_id) === Number(expectedIdentity.user_id) &&
                Number(identity.family_id) === Number(expectedIdentity.family_id)) {
                saved.shopping = null;
                delete saved.shopping_saved_at;
                await tx(SNAPSHOTS, 'readwrite', store => store.put(saved));
            }
            return null;
        }
        if (!response.ok) throw new Error('Не удалось обновить сохранённый список покупок.');
        const shopping = await response.json();
        if (Number(shopping.user_id) !== Number(expectedIdentity.user_id) ||
            Number(shopping.family_id) !== Number(expectedIdentity.family_id)) {
            throw new Error('Список покупок относится к другому аккаунту. Данные не сохранены.');
        }
        if (!identity || Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
            Number(identity.family_id) !== Number(expectedIdentity.family_id)) {
            throw new Error('Аккаунт изменился во время обновления покупок. Повторите загрузку.');
        }
        const queuedShopping = (await pendingOperations()).some(operation =>
            operation.kind === 'shopping_operation' &&
            Number(operation.user_id) === Number(expectedIdentity.user_id) &&
            Number(operation.family_id) === Number(expectedIdentity.family_id));
        const saved = await tx(SNAPSHOTS, 'readonly', store => store.get(expectedKey));
        if (!saved) throw new Error('Сначала сохраните офлайн-данные приложения.');
        // Initial page refreshes can run before queue replay. Never replace optimistic
        // local shopping state while any operation for this account is still pending.
        if (queuedShopping && !allowPending) return saved.shopping || shopping;
        saved.shopping = shopping;
        saved.shopping_saved_at = new Date().toISOString();
        await tx(SNAPSHOTS, 'readwrite', store => {
            if (!identity || Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
                Number(identity.family_id) !== Number(expectedIdentity.family_id)) {
                throw new Error('Аккаунт изменился перед сохранением покупок. Снимок не записан.');
            }
            return store.put(saved);
        });
        return shopping;
        };
        return lockHeld ? refresh() : withQueueMutationLock(refresh);
    }
    async function refreshBudgetSnapshot() {
        // Pin the owner before the request: another tab can replace the shared session cookie.
        const expectedIdentity = identity ? { ...identity } : null;
        if (!expectedIdentity) throw new Error('Не удалось определить аккаунт для сохранения бюджета.');
        const expectedKey = snapshotKey(expectedIdentity.user_id, expectedIdentity.family_id);
        const budgetMode = document.body.dataset.budgetMode === 'personal' ? 'personal' : 'shared';
        const response = await fetch('/api/offline/budget?b_mode=' + budgetMode, {
            credentials: 'same-origin', cache: 'no-store',
            headers: { 'Accept': 'application/json' }
        });
        if (response.status === 401) throw new Error('Сеанс завершён. Бюджет не обновлён.');
        if (!response.ok) throw new Error(response.status === 403 ? 'Нет доступа к семейному бюджету.' : 'Не удалось обновить сохранённый бюджет.');
        const budget = await response.json();
        if (Number(budget.user_id) !== Number(expectedIdentity.user_id) ||
            Number(budget.family_id) !== Number(expectedIdentity.family_id)) {
            throw new Error('Снимок бюджета относится к другому аккаунту. Данные не сохранены.');
        }
        if (!identity || Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
            Number(identity.family_id) !== Number(expectedIdentity.family_id)) {
            throw new Error('Аккаунт изменился во время обновления бюджета. Повторите загрузку страницы.');
        }
        const saved = await tx(SNAPSHOTS, 'readonly', store => store.get(expectedKey));
        if (!saved) throw new Error('Сначала сохраните офлайн-данные приложения.');
        if (!identity || Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
            Number(identity.family_id) !== Number(expectedIdentity.family_id)) {
            throw new Error('Аккаунт изменился во время обновления бюджета. Бюджет не сохранён.');
        }
        saved.budget = budget;
        saved.budget_saved_at = new Date().toISOString();
        await tx(SNAPSHOTS, 'readwrite', store => {
            // The identity may change while tx() is waiting for IndexedDB to open.
            if (!identity || Number(identity.user_id) !== Number(expectedIdentity.user_id) ||
                Number(identity.family_id) !== Number(expectedIdentity.family_id)) {
                throw new Error('Аккаунт изменился перед сохранением. Бюджет не записан.');
            }
            return store.put(saved);
        });
        return budget;
    }
    async function currentBudgetSnapshot() {
        const saved = await currentSnapshot();
        return saved && saved.budget ? saved.budget : null;
    }
    function makeId() {
        if (window.crypto && typeof crypto.randomUUID === 'function') return crypto.randomUUID();
        const bytes = new Uint8Array(16);
        crypto.getRandomValues(bytes);
        bytes[6] = (bytes[6] & 15) | 64;
        bytes[8] = (bytes[8] & 63) | 128;
        return Array.from(bytes, (b, i) => ([4, 6, 8, 10].includes(i) ? '-' : '') + b.toString(16).padStart(2, '0')).join('');
    }
    async function enqueue(taskId, desired) {
        return withQueueMutationLock(async () => {
            const snap = await currentSnapshot();
            if (!snap || !snap.tasks.some(task => task.id === taskId)) throw new Error('Задача отсутствует в сохранённом списке. Подключитесь к интернету.');
            const task = snap.tasks.find(item => item.id === taskId);
            const operation = {
                action_id: makeId(), user_id: snap.user_id, family_id: snap.family_id,
                task_item_id: taskId, base_is_done: !!task.is_done,
                base_updated_at: task.updated_at || null,
                is_done: desired, created_at: new Date().toISOString()
            };
            await tx(QUEUE, 'readwrite', store => store.put(operation));
            task.is_done = desired;
            task.completed_at = desired ? operation.created_at : null;
            await saveSnapshot(snap);
            return operation;
        });
    }
    async function enqueueBudgetTransaction(payload) {
        return withQueueMutationLock(async () => {
            const snap = await currentSnapshot();
            if (!snap || !snap.budget) throw new Error('Нет сохранённого бюджета. Откройте раздел с интернетом и повторите попытку.');
            const validCategory = snap.budget.categories.some(item => item.type === payload.type && item.name === payload.category);
            if (!validCategory) throw new Error('Категория отсутствует в сохранённом бюджете. Подключитесь к интернету и обновите категории.');
            const operation = {
                action_id: makeId(), kind: 'budget_transaction',
                user_id: snap.user_id, family_id: snap.family_id,
                operation_key: makeId(), payload: payload,
                period_label: snap.budget.period_label || '',
                created_at: new Date().toISOString(), status: 'pending'
            };
            await tx(QUEUE, 'readwrite', store => store.put(operation));
            const budget = snap.budget;
            const isVisibleInSnapshot = budget.budget_mode === 'personal'
                ? !!payload.is_personal : !payload.is_personal;
            if (isVisibleInSnapshot) {
                budget.transactions.unshift({
                    id: 'local-' + operation.action_id, user_id: snap.user_id,
                    author_name: 'Вы (на устройстве)', type: payload.type,
                    category: payload.category, comment: payload.comment || '',
                    amount: Number(payload.amount), is_personal: !!payload.is_personal,
                    created_at: operation.created_at, pending: true
                });
                budget.totals[payload.type] = Number(budget.totals[payload.type] || 0) + Number(payload.amount);
                budget.totals.balance = Number(budget.totals.income || 0) - Number(budget.totals.expense || 0);
                await tx(SNAPSHOTS, 'readwrite', store => store.put(snap));
                renderBudgetSnapshot(budget);
            }
            return operation;
        });
    }
    async function enqueueShoppingOperation(type, fields) {
        return withQueueMutationLock(async () => {
        const snap = await currentSnapshot();
        if (!snap || !snap.shopping) throw new Error('Нет сохранённого списка покупок. Сначала откройте покупки с интернетом.');
        const operation = {
            action_id: makeId(), kind: 'shopping_operation',
            operation_key: makeId(), user_id: snap.user_id, family_id: snap.family_id,
            payload: { type, ...fields }, created_at: '', status: 'pending'
        };
        const queued = await pendingOperations();
        let latest = 0;
        for (const entry of queued) {
            if (Number(entry.user_id) !== Number(operation.user_id) ||
                Number(entry.family_id) !== Number(operation.family_id)) continue;
            const parsed = Date.parse(entry.created_at || '');
            if (Number.isFinite(parsed)) latest = Math.max(latest, parsed);
        }
        operation.created_at = new Date(Math.max(Date.now(), latest + 1)).toISOString();
        await tx(QUEUE, 'readwrite', store => store.put(operation));
        const items = snap.shopping.items || [];
        if (type === 'add') {
            items.push({
                id: 'local-' + operation.action_id, name: fields.name, store_name: fields.store_name || 'Любой',
                weight: fields.weight || '', max_price: Number(fields.max_price || 0),
                actual_price: 0, last_price: 0, price_weight: '', product_url: fields.product_url || '',
                is_bought: false, is_base_basket: false, pending: true
            });
            // Keep a newly added item visible even when the list is paginated.
            shoppingVisibleLimit = Math.max(shoppingVisibleLimit, items.length);
        } else if (type === 'store_add') {
            snap.shopping.stores = Array.isArray(snap.shopping.stores) ? snap.shopping.stores : [];
            snap.shopping.stores.push({ id: 'local-store-' + operation.action_id, name: fields.name, pending: true });
        } else if (type === 'store_rename' || type === 'store_delete') {
            const stores = Array.isArray(snap.shopping.stores) ? snap.shopping.stores : [];
            const store = stores.find(entry => String(entry.id) === String(fields.store_id));
            if (store) {
                if (type === 'store_delete') snap.shopping.stores = stores.filter(entry => String(entry.id) !== String(fields.store_id));
                else { store.name = fields.name; store.pending = true; }
                for (const item of items) {
                    if ((item.store_name || '').trim().toLocaleLowerCase('ru-RU') === String(fields.base_state?.name || '').trim().toLocaleLowerCase('ru-RU')) {
                        item.store_name = type === 'store_delete' ? 'Любой' : fields.name;
                        item.pending = true;
                    }
                }
            }
        } else if (type === 'load_base') {
            const activeKeys = new Set(items.filter(item => !item.is_base_basket && !item.is_bought)
                .map(item => [String(item.name || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru-RU'), String(item.store_name || 'Любой').trim().toLocaleLowerCase('ru-RU')].join('|')));
            for (const base of items.filter(item => item.is_base_basket)) {
                const key = [String(base.name || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru-RU'), String(base.store_name || 'Любой').trim().toLocaleLowerCase('ru-RU')].join('|');
                if (!base.name) continue;
                const existingIndex = items.findIndex(item =>
                    !item.is_base_basket && !item.is_bought &&
                    [String(item.name || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru-RU'), String(item.store_name || 'Любой').trim().toLocaleLowerCase('ru-RU')].join('|') === key
                );
                if (existingIndex >= 0) {
                    // An already restored active copy must remain visible after restart.
                    shoppingVisibleLimit = Math.max(shoppingVisibleLimit, existingIndex + 1);
                    continue;
                }
                items.push({ ...base, id: 'local-' + operation.action_id + '-' + items.length, is_base_basket: false, is_bought: false, actual_price: 0, pending: true });
                shoppingVisibleLimit = Math.max(shoppingVisibleLimit, items.length);
                activeKeys.add(key);
            }
        } else {
            const index = items.findIndex(item => String(item.id) === String(fields.item_id));
            if (index >= 0) {
                if (type === 'delete') items.splice(index, 1);
                if (type === 'set_bought') {
                    items[index].is_bought = !!fields.is_bought;
                    items[index].bought_at = fields.is_bought ? operation.created_at : null;
                    if (!fields.is_bought) items[index].actual_price = 0;
                    items[index].pending = true;
                }
                if (type === 'update') Object.assign(items[index], fields.changes || {}, { pending: true });
            }
        }
        snap.shopping.items = items;
        snap.shopping_saved_at = new Date().toISOString();
        await saveSnapshot(snap);
        renderShoppingSnapshot(snap.shopping);
        await updateQueueStatus();
        return operation;
        });
    }
    async function restorePendingShoppingSnapshot(lockHeld = false) {
        const restore = async () => {
            const snap = await currentSnapshot();
            if (!snap?.shopping) return snap;
            const operations = (await pendingOperations())
                .filter(operation => operation.kind === 'shopping_operation' &&
                    Number(operation.user_id) === Number(snap.user_id) &&
                    Number(operation.family_id) === Number(snap.family_id))
                .sort((left, right) =>
                    String(left.created_at || '').localeCompare(String(right.created_at || '')) ||
                    String(left.action_id || '').localeCompare(String(right.action_id || '')));
            if (!operations.length) return snap;

            const shopping = snap.shopping;
            shopping.items = Array.isArray(shopping.items) ? shopping.items : [];
            shopping.stores = Array.isArray(shopping.stores) ? shopping.stores : [];
            const normalize = value => String(value || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru-RU');
            const identityKey = (name, store) => normalize(name) + '|' + normalize(store || 'Любой');
            let changed = false;

            for (const operation of operations) {
                const payload = operation.payload || {};
                const type = payload.type;
                const localItemId = 'local-' + operation.action_id;
                if (type === 'add') {
                    const existingItem = shopping.items.find(item =>
                        String(item.id) === localItemId ||
                        String(item.offline_action_id || '') === String(operation.action_id));
                    if (!existingItem) {
                        shopping.items.push({
                            id: localItemId, name: payload.name, store_name: payload.store_name || 'Любой',
                            weight: payload.weight || '', max_price: Number(payload.max_price || 0),
                            actual_price: 0, last_price: 0, price_weight: '',
                            product_url: payload.product_url || '', is_bought: false,
                            is_base_basket: false, pending: true
                        });
                        changed = true;
                    } else if (!existingItem.pending) {
                        existingItem.pending = true;
                        changed = true;
                    }
                    const restoredIndex = shopping.items.findIndex(item =>
                        String(item.id) === localItemId ||
                        String(item.offline_action_id || '') === String(operation.action_id));
                    if (restoredIndex >= 0) {
                        // Surface locally added items after reopening the offline page,
                        // even when they are beyond the initial 50-row batch.
                        shoppingVisibleLimit = Math.max(shoppingVisibleLimit, restoredIndex + 1);
                    }
                    continue;
                }
                if (type === 'store_add') {
                    const localStoreId = 'local-store-' + operation.action_id;
                    const existingStore = shopping.stores.find(store =>
                        String(store.id) === localStoreId ||
                        String(store.offline_action_id || '') === String(operation.action_id));
                    if (!existingStore) {
                        shopping.stores.push({ id: localStoreId, name: payload.name, pending: true });
                        changed = true;
                    } else if (!existingStore.pending) {
                        existingStore.pending = true;
                        changed = true;
                    }
                    continue;
                }
                if (type === 'store_rename' || type === 'store_delete') {
                    const store = shopping.stores.find(entry => String(entry.id) === String(payload.store_id));
                    if (store) {
                        if (type === 'store_delete') shopping.stores = shopping.stores.filter(entry => String(entry.id) !== String(payload.store_id));
                        else store.name = payload.name;
                        store.pending = true;
                        changed = true;
                    }
                    const oldName = normalize(payload.base_state?.name);
                    for (const item of shopping.items) {
                        if (oldName && normalize(item.store_name) === oldName) {
                            item.store_name = type === 'store_delete' ? 'Любой' : payload.name;
                            item.pending = true;
                            changed = true;
                        }
                    }
                    continue;
                }
                if (type === 'load_base') {
                    const active = new Set(shopping.items
                        .filter(item => !item.is_base_basket && !item.is_bought)
                        .map(item => identityKey(item.name, item.store_name)));
                    for (const base of shopping.items.filter(item => item.is_base_basket)) {
                        const key = identityKey(base.name, base.store_name);
                        if (!base.name) continue;
                        const existingIndex = shopping.items.findIndex(item =>
                            !item.is_base_basket && !item.is_bought &&
                            identityKey(item.name, item.store_name) === key
                        );
                        if (existingIndex >= 0) {
                            // Existing copies may sit just beyond the first visible batch.
                            shoppingVisibleLimit = Math.max(shoppingVisibleLimit, existingIndex + 1);
                            active.add(key);
                            continue;
                        }
                        if (active.has(key)) continue;
                        shopping.items.push({
                            ...base, id: 'local-' + operation.action_id + '-' + shopping.items.length,
                            is_base_basket: false, is_bought: false, actual_price: 0, pending: true
                        });
                        shoppingVisibleLimit = Math.max(shoppingVisibleLimit, shopping.items.length);
                        active.add(key);
                        changed = true;
                    }
                    continue;
                }
                const index = shopping.items.findIndex(item => String(item.id) === String(payload.item_id));
                if (index < 0) continue;
                const item = shopping.items[index];
                if (type === 'delete') {
                    shopping.items.splice(index, 1);
                    changed = true;
                } else if (type === 'set_bought') {
                    item.is_bought = !!payload.is_bought;
                    item.bought_at = payload.is_bought ? operation.created_at : null;
                    if (!payload.is_bought) item.actual_price = 0;
                    item.pending = true;
                    changed = true;
                } else if (type === 'update') {
                    Object.assign(item, payload.changes || {}, { pending: true });
                    changed = true;
                }
            }

            // Pending local shopping rows must remain discoverable after a full
            // reload, even when their originating queue operation is older or
            // the snapshot already contains the provisional row.
            shopping.items.forEach((item, index) => {
                if (item.pending && !item.is_base_basket) {
                    shoppingVisibleLimit = Math.max(shoppingVisibleLimit, index + 1);
                }
            });
            if (changed) {
                snap.shopping_saved_at = new Date().toISOString();
                await saveSnapshot(snap, { user_id: snap.user_id, family_id: snap.family_id });
            }
            return snap;
        };
        return lockHeld ? restore() : withQueueMutationLock(restore);
    }

    async function settleShoppingOperation(operation, result) {
        const snap = await currentSnapshot();
        if (!snap || !snap.shopping || !Array.isArray(snap.shopping.items)) return;
        const items = snap.shopping.items;
        if (operation.payload.type === 'add') {
            const localId = 'local-' + operation.action_id;
            const item = items.find(entry =>
                String(entry.id) === localId ||
                String(entry.offline_action_id || '') === String(operation.action_id));
            if (item && Number(result?.item_id) > 0) {
                item.id = Number(result.item_id);
                item.offline_action_id = operation.action_id;
                item.pending = false;
            }
        } else if (operation.payload.type === 'store_add') {
            const localId = 'local-store-' + operation.action_id;
            const store = (snap.shopping.stores || []).find(entry =>
                String(entry.id) === localId ||
                String(entry.offline_action_id || '') === String(operation.action_id));
            if (store && Number(result?.store_id) > 0) {
                store.id = Number(result.store_id);
                store.offline_action_id = operation.action_id;
                store.pending = false;
            }
        } else if (operation.payload.type === 'store_rename') {
            const store = (snap.shopping.stores || []).find(entry => String(entry.id) === String(operation.payload.store_id));
            if (store) store.pending = false;
            for (const item of items) if (item.store_name === operation.payload.name) item.pending = false;
        } else if (operation.payload.type === 'store_delete') {
            for (const item of items) if (item.store_name === 'Любой') item.pending = false;
        } else if (operation.payload.type === 'load_base') {
            // The authoritative refresh after queue processing replaces local provisional IDs.
        } else {
            const item = items.find(entry => String(entry.id) === String(operation.payload.item_id));
            if (item) item.pending = false;
        }
        snap.shopping_saved_at = new Date().toISOString();
        await saveSnapshot(snap);
        renderShoppingSnapshot(snap.shopping);
    }

    function shoppingBaseState(item) {
        return {
            name: item.name || '', store_name: item.store_name || 'Любой',
            weight: item.weight || '', max_price: Number(item.max_price || 0),
            product_url: item.product_url || '', is_bought: !!item.is_bought,
            is_base_basket: !!item.is_base_basket, actual_price: Number(item.actual_price || 0),
            last_price: Number(item.last_price || 0), price_weight: item.price_weight || ''
        };
    }

    function renderShoppingSnapshot(shopping) {
        const section = document.getElementById('offline-shopping-cache-view');
        const storesNode = document.getElementById('offline-shopping-stores');
        const itemsNode = document.getElementById('offline-shopping-items');
        if (!section || !storesNode || !itemsNode) return;
        section.hidden = !shopping;
        storesNode.replaceChildren();
        itemsNode.replaceChildren();
        if (!shopping) return;
        const stores = Array.isArray(shopping.stores) ? shopping.stores : [];
        const items = Array.isArray(shopping.items) ? shopping.items : [];
        const storeHeading = document.createElement('p');
        storeHeading.textContent = stores.length ? 'Магазины' : 'Дополнительные магазины не созданы.';
        storesNode.appendChild(storeHeading);
        for (const store of stores) {
            const storeRow = document.createElement('div');
            storeRow.className = 'offline-shopping-actions';
            const storeName = document.createElement('strong');
            storeName.textContent = store.name || 'Магазин';
            if (store.pending) {
                const pending = document.createElement('small');
                pending.textContent = 'Ожидает синхронизации';
                storeRow.append(storeName, pending);
            } else {
                storeRow.appendChild(storeName);
                if (!String(store.id).startsWith('local-store-')) {
                    const rename = document.createElement('button');
                    rename.type = 'button';
                    rename.textContent = 'Переименовать';
                    rename.addEventListener('click', async () => {
                        const nextName = window.prompt('Новое название магазина', store.name || '');
                        if (nextName === null) return;
                        const cleanName = nextName.trim().replace(/\s+/g, ' ');
                        if (!cleanName || cleanName.length > 80) { setStatus('Название магазина должно содержать от 1 до 80 символов.'); return; }
                        rename.disabled = true;
                        try {
                            await enqueueShoppingOperation('store_rename', { store_id: store.id, base_state: { name: store.name }, name: cleanName });
                            setStatus('Переименование сохранено на устройстве.');
                            if (navigator.onLine) syncQueue();
                        } catch (error) { setStatus(error.message); rename.disabled = false; }
                    });
                    const remove = document.createElement('button');
                    remove.type = 'button';
                    remove.textContent = 'Удалить';
                    remove.addEventListener('click', async () => {
                        if (!window.confirm('Удалить магазин «' + store.name + '»? Товары будут перенесены в «Любой».')) return;
                        remove.disabled = true;
                        try {
                            await enqueueShoppingOperation('store_delete', { store_id: store.id, base_state: { name: store.name } });
                            setStatus('Удаление магазина сохранено на устройстве.');
                            if (navigator.onLine) syncQueue();
                        } catch (error) { setStatus(error.message); remove.disabled = false; }
                    });
                    storeRow.append(rename, remove);
                }
            }
            storesNode.appendChild(storeRow);
        }
        const activeCount = items.reduce((count, item) => count + (item.is_bought ? 0 : 1), 0);
        const boughtCount = items.length - activeCount;
        const visibleItems = items.slice(0, shoppingVisibleLimit);
        const summary = document.createElement('p');
        summary.textContent = 'В списке: ' + activeCount + ' · Куплено: ' + boughtCount +
            ' · Показано: ' + visibleItems.length + ' из ' + items.length;
        itemsNode.appendChild(summary);
        for (const item of visibleItems) {
            const row = document.createElement('article');
            row.className = 'offline-task';
            const details = document.createElement('span');
            const title = document.createElement('strong');
            title.textContent = item.name || 'Товар';
            if (item.is_bought) title.className = 'done';
            const meta = document.createElement('small');
            const parts = [item.store_name || 'Любой', item.weight || ''].filter(Boolean);
            if (item.is_base_basket) parts.push('Базовая корзина');
            if (item.is_bought) parts.push('Куплено');
            if (item.pending) parts.push('Ожидает синхронизации');
            meta.textContent = parts.join(' · ');
            details.append(title, document.createElement('br'), meta);
            const price = document.createElement('b');
            const knownPrice = Number(item.last_price || item.actual_price || 0);
            price.textContent = knownPrice > 0 ? knownPrice.toLocaleString('ru-RU') + ' ₽' :
                (Number(item.max_price || 0) > 0 ? 'до ' + Number(item.max_price).toLocaleString('ru-RU') + ' ₽' : '');
            row.append(details, price);
            if (!String(item.id).startsWith('local-')) {
                const controls = document.createElement('div');
                controls.className = 'offline-shopping-actions';
                const edit = document.createElement('button');
                edit.type = 'button';
                edit.textContent = 'Изменить';
                edit.disabled = !!item.pending;
                const editForm = document.createElement('form');
                editForm.className = 'offline-shopping-form';
                editForm.hidden = true;
                const editFields = {};
                const addEditField = (key, labelText, type, value, maxLength) => {
                    const label = document.createElement('label');
                    label.textContent = labelText;
                    const input = document.createElement('input');
                    input.name = key;
                    input.type = type;
                    if (maxLength) input.maxLength = maxLength;
                    if (type === 'number') { input.min = '0'; input.max = '10000000'; input.step = '0.01'; }
                    input.value = String(value ?? '');
                    label.appendChild(input);
                    editForm.appendChild(label);
                    editFields[key] = input;
                };
                addEditField('name', 'Название', 'text', item.name, 200);
                addEditField('store_name', 'Магазин', 'text', item.store_name || 'Любой', 120);
                addEditField('weight', 'Количество', 'text', item.weight || '', 100);
                addEditField('max_price', 'Предельная цена, ₽', 'number', item.max_price || 0);
                addEditField('product_url', 'Ссылка на товар', 'url', item.product_url || '', 2048);
                const editActions = document.createElement('div');
                editActions.className = 'offline-shopping-actions';
                const saveEdit = document.createElement('button');
                saveEdit.type = 'submit';
                saveEdit.textContent = 'Сохранить';
                const cancelEdit = document.createElement('button');
                cancelEdit.type = 'button';
                cancelEdit.textContent = 'Отмена';
                cancelEdit.addEventListener('click', () => { editForm.hidden = true; });
                editActions.append(saveEdit, cancelEdit);
                editForm.appendChild(editActions);
                edit.addEventListener('click', () => { editForm.hidden = !editForm.hidden; });
                editForm.addEventListener('submit', async event => {
                    event.preventDefault();
                    const name = editFields.name.value.trim().replace(/\s+/g, ' ');
                    const maxPrice = Number(editFields.max_price.value || 0);
                    if (!name || !Number.isFinite(maxPrice) || maxPrice < 0 || maxPrice > 10000000) {
                        setStatus('Проверьте название и предельную цену товара.');
                        return;
                    }
                    saveEdit.disabled = true;
                    try {
                        await enqueueShoppingOperation('update', {
                            item_id: item.id, base_state: shoppingBaseState(item),
                            changes: {
                                name, store_name: editFields.store_name.value,
                                weight: editFields.weight.value, max_price: maxPrice,
                                product_url: editFields.product_url.value
                            }
                        });
                        setStatus('Изменение товара сохранено на устройстве.');
                        if (navigator.onLine) syncQueue();
                    } catch (error) { setStatus(error.message); saveEdit.disabled = false; }
                });
                controls.appendChild(edit);
                const bought = document.createElement('button');
                bought.type = 'button';
                bought.textContent = item.is_bought ? 'Вернуть в список' : 'Куплено';
                bought.disabled = !!item.pending || !!item.is_base_basket;
                bought.addEventListener('click', async () => {
                    bought.disabled = true;
                    try {
                        await enqueueShoppingOperation('set_bought', {
                            item_id: item.id, base_state: shoppingBaseState(item), is_bought: !item.is_bought
                        });
                        setStatus('Изменение покупки сохранено на устройстве.');
                        if (navigator.onLine) syncQueue();
                    } catch (error) { setStatus(error.message); bought.disabled = false; }
                });
                const remove = document.createElement('button');
                remove.type = 'button';
                remove.textContent = 'Удалить';
                remove.disabled = !!item.pending;
                remove.addEventListener('click', async () => {
                    if (!window.confirm('Удалить «' + (item.name || 'товар') + '» из списка?')) return;
                    remove.disabled = true;
                    try {
                        await enqueueShoppingOperation('delete', { item_id: item.id, base_state: shoppingBaseState(item) });
                        setStatus('Удаление сохранено на устройстве.');
                        if (navigator.onLine) syncQueue();
                    } catch (error) { setStatus(error.message); remove.disabled = false; }
                });
                controls.append(bought, remove);
                row.append(controls, editForm);
            }
            itemsNode.appendChild(row);
        }
        if (visibleItems.length < items.length) {
            const moreRow = document.createElement('div');
            moreRow.className = 'offline-shopping-actions';
            const more = document.createElement('button');
            more.type = 'button';
            const remaining = items.length - visibleItems.length;
            const nextBatch = Math.min(50, remaining);
            more.textContent = 'Показать ещё ' + nextBatch + (remaining > nextBatch ? ' из ' + remaining : '');
            more.setAttribute('aria-label', 'Показать следующие товары');
            more.addEventListener('click', () => {
                shoppingVisibleLimit = Math.min(items.length, shoppingVisibleLimit + 50);
                renderShoppingSnapshot(shopping);
            });
            moreRow.appendChild(more);
            itemsNode.appendChild(moreRow);
        }
        const savedAt = document.createElement('small');
        savedAt.textContent = shopping.generated_at ? 'Снимок списка: ' + new Date(shopping.generated_at).toLocaleString('ru-RU') : 'Сохранённый список покупок';
        storesNode.appendChild(savedAt);
    }
    function renderBudgetSnapshot(budget) {
        const cacheView = document.getElementById('offline-budget-cache-view');
        if (cacheView) cacheView.hidden = navigator.onLine && !document.getElementById('offline-task-list');
        const list = document.getElementById('offline-budget-transactions');
        if (list) {
            list.replaceChildren();
            const heading = document.createElement('p');
            heading.className = 'offline-budget-note';
            heading.textContent = 'Сохранённый бюджет · ' + (budget.period_label || 'текущий период');
            list.appendChild(heading);
            for (const item of budget.transactions || []) {
                const row = document.createElement('div');
                row.className = 'row';
                row.style.cssText = 'padding:8px 0;border-bottom:1px solid var(--border);gap:8px;';
                const details = document.createElement('div');
                details.style.flex = '1';
                const title = document.createElement('strong');
                title.textContent = item.category || 'Операция';
                const meta = document.createElement('small');
                meta.textContent = (item.author_name || 'Участник') + (item.comment ? ' · ' + item.comment : '') + (item.pending ? ' · ожидает отправки' : '');
                details.append(title, document.createElement('br'), meta);
                const amount = document.createElement('b');
                amount.textContent = (item.type === 'income' ? '+' : '−') + Number(item.amount || 0).toLocaleString('ru-RU') + ' ₽';
                row.append(details, amount);
                list.appendChild(row);
            }
        }
        const categorySelect = document.getElementById('offline-budget-category');
        const typeSelect = document.getElementById('offline-budget-type');
        const personalToggle = document.getElementById('offline-budget-personal');
        if (personalToggle && !personalToggle.dataset.initialized) {
            personalToggle.checked = budget.budget_mode === 'personal';
            personalToggle.dataset.initialized = '1';
        }
        if (categorySelect && typeSelect) {
            const selected = categorySelect.value;
            categorySelect.replaceChildren();
            const categories = (budget.categories || []).filter(item => item.type === typeSelect.value);
            for (const item of categories) {
                const option = document.createElement('option');
                option.value = item.name;
                option.textContent = item.name;
                categorySelect.appendChild(option);
            }
            if (categories.some(item => item.name === selected)) categorySelect.value = selected;
            if (!typeSelect.dataset.bound) {
                typeSelect.addEventListener('change', async () => {
                    const latest = await currentBudgetSnapshot();
                    if (latest) renderBudgetSnapshot(latest);
                });
                typeSelect.dataset.bound = '1';
            }
        }
        const totals = budget.totals || {};
        const income = document.getElementById('offline-budget-income');
        const expense = document.getElementById('offline-budget-expense');
        if (income) income.textContent = '+' + Number(totals.income || 0).toLocaleString('ru-RU') + ' ₽';
        if (expense) expense.textContent = '−' + Number(totals.expense || 0).toLocaleString('ru-RU') + ' ₽';
    }
    async function handleBudgetSubmit(event) {
        const form = event.target.closest('form[action="/transaction/add"]');
        if (!form) return;
        const data = new FormData(form);
        if (String(data.get('target_period') || '').trim()) {
            if (!navigator.onLine) {
                event.preventDefault();
                setStatus('Архивные периоды пока нельзя изменять без интернета.');
            }
            return;
        }
        const payload = {
            type: String(data.get('t_type') || ''),
            category: String(data.get('category') || '').trim(),
            amount: Number(data.get('amount')),
            comment: String(data.get('comment') || '').trim(),
            is_personal: data.get('is_personal') === 'on'
        };
        if (!['income', 'expense'].includes(payload.type) || !payload.category ||
            !Number.isFinite(payload.amount) || payload.amount <= 0 || payload.comment.length > 500) return;
        event.preventDefault();
        const button = form.querySelector('button[type="submit"]');
        if (button) button.disabled = true;
        try {
            await enqueueBudgetTransaction(payload);
            form.reset();
            const categoryInput = form.querySelector('[name="category"]');
            if (categoryInput) categoryInput.value = '';
            const sheet = form.closest('.modal-backdrop');
            if (sheet && typeof window.closeSheet === 'function') window.closeSheet(sheet.id);
            setStatus(navigator.onLine ? 'Финансовая операция сохранена. Отправляю на сервер…' : 'Нет интернета. Финансовая операция сохранена на устройстве.');
            if (navigator.onLine) syncQueue();
        } catch (error) {
            setStatus(error.message || 'Не удалось сохранить операцию локально.');
            if (navigator.onLine && !await currentBudgetSnapshot()) form.submit();
        } finally { if (button) button.disabled = false; }
    }
    async function pendingOperations() {
        return tx(QUEUE, 'readonly', store => store.getAll());
    }
    async function withQueueMutationLock(work) {
        // Mark the mutation before waiting for the replay lock. The active replay
        // must schedule another pass after this mutation has actually committed.
        if (syncRunning && navigator.onLine && !document.hidden) syncRequested = true;
        queueMutationWaiters += 1;
        try {
            // Serialize the complete read-modify-write cycle across tabs and against queue replay.
            if (navigator.locks && typeof navigator.locks.request === 'function') {
                const result = await navigator.locks.request(SYNC_LOCK_NAME, work);
                queueChannel?.postMessage({ type: 'queue-mutated', at: Date.now() });
                return result;
            }
            const owner = makeId();
            let acquired = false;
            for (let attempt = 0; attempt < 200 && !acquired; attempt += 1) {
                acquired = await acquireSyncLease(owner);
                if (!acquired) await new Promise(resolve => window.setTimeout(resolve, 50));
            }
            if (!acquired) throw new Error('Не удалось согласовать очередь с другой вкладкой. Повторите действие.');
            const heartbeat = window.setInterval(() => { renewSyncLease(owner).catch(() => {}); }, 60000);
            try {
                const result = await work();
                queueChannel?.postMessage({ type: 'queue-mutated', at: Date.now() });
                return result;
            } finally {
                window.clearInterval(heartbeat);
                await releaseSyncLease(owner);
            }
        } finally {
            queueMutationWaiters = Math.max(0, queueMutationWaiters - 1);
            // BroadcastChannel does not deliver a message back to its sender.
            // Wake this tab directly after its own queue mutation commits.
            if (navigator.onLine && !document.hidden) {
                if (syncRunning) syncRequested = true;
                else Promise.resolve().then(() => syncQueue());
            }
        }
    }
    async function updateQueueStatus() {
        const allOperations = await pendingOperations();
        const operations = identity
            ? allOperations.filter(item => item.user_id === identity.user_id && item.family_id === identity.family_id)
            : [];
        const blocked = operations.filter(item => item.status === 'blocked');
        const waiting = operations.length - blocked.length;
        if (blocked.length) {
            setStatus('Требуют проверки: ' + blocked.length + '. Не отправляются повторно автоматически.' + (waiting ? ' Ожидают отправки: ' + waiting + '.' : ''));
        } else if (waiting) {
            setStatus('Ожидают синхронизации: ' + waiting + '.');
        } else {
            setStatus(navigator.onLine ? 'Задачи и изменения синхронизированы.' : 'Офлайн: изменения сохраняются на устройстве.');
        }
        const statusNode = document.getElementById(STATUS_ID);
        const oldPanel = document.getElementById('offline-conflict-panel');
        if (oldPanel) oldPanel.remove();
        if (!statusNode || !blocked.length) return;

        const panel = document.createElement('section');
        panel.id = 'offline-conflict-panel';
        panel.setAttribute('aria-label', 'Изменения, требующие проверки');
        const heading = document.createElement('h3');
        heading.textContent = 'Нужно ваше решение';
        panel.appendChild(heading);

        for (const operation of blocked) {
            const card = document.createElement('article');
            card.className = 'offline-task';
            const title = document.createElement('strong');
            title.textContent = operation.kind === 'budget_transaction'
                ? 'Финансовая операция'
                : operation.kind === 'shopping_operation' ? 'Изменение списка покупок' : 'Изменение задачи';
            const description = document.createElement('p');
            if (operation.kind === 'shopping_operation') {
                description.textContent = operation.error_code === 'shopping_item_conflict'
                    ? 'Этот товар изменили на другом устройстве. Локальная версия не перезаписала серверные данные.'
                    : operation.error_code === 'shopping_store_conflict'
                        ? 'Этот магазин изменили на другом устройстве. Локальная версия не перезаписала серверные данные.'
                        : 'Сервер отклонил изменение. Оно сохранено локально и не будет отправляться повторно автоматически.';
            } else if (operation.kind === 'budget_transaction') {
                const currentPeriod = operation.server_state?.current_period_label;
                description.textContent = currentPeriod
                    ? 'Период бюджета изменился. Операция не отправлена. Текущий период: ' + currentPeriod + '.'
                    : 'Сервер отклонил операцию. Она не будет отправлена повторно автоматически.';
            } else if (operation.server_state && operation.error_code === 'task_state_conflict') {
                description.textContent = 'Задача на сервере сейчас: ' +
                    (operation.server_state.current_is_done ? 'выполнена' : 'не выполнена') +
                    '. Локальное изменение: ' + (operation.is_done ? 'выполнить' : 'вернуть в работу') + '.';
            } else {
                description.textContent = 'Сервер отклонил изменение. Проверьте актуальные данные перед повтором.';
            }
            card.append(title, description);

            if (operation.kind === 'shopping_operation' &&
                ['shopping_item_conflict', 'shopping_store_conflict'].includes(operation.error_code) &&
                operation.server_state && typeof operation.server_state === 'object') {
                const retryShopping = document.createElement('button');
                retryShopping.type = 'button';
                retryShopping.textContent = 'Повторить изменение с учётом актуальных данных';
                retryShopping.addEventListener('click', async () => {
                    retryShopping.disabled = true;
                    try {
                        // Rebase the same unapplied operation; retain its IndexedDB key and idempotency key.
                        await withQueueMutationLock(async () => {
                            const current = await tx(QUEUE, 'readonly', store => store.get(operation.action_id));
                            if (!current || current.status !== 'blocked') return;
                            current.payload.base_state = current.server_state;
                            current.status = 'pending';
                            delete current.error_code;
                            delete current.error_status;
                            delete current.server_state;
                            await tx(QUEUE, 'readwrite', store => store.put(current));
                        });
                        await updateQueueStatus();
                        if (navigator.onLine) syncQueue();
                    } catch (error) {
                        setStatus(error.message || 'Не удалось подготовить повторную отправку покупки.');
                        retryShopping.disabled = false;
                    }
                });
                const discardShopping = document.createElement('button');
                discardShopping.type = 'button';
                discardShopping.textContent = 'Отменить моё изменение';
                discardShopping.addEventListener('click', async () => {
                    discardShopping.disabled = true;
                    try {
                        await withQueueMutationLock(async () => {
                            await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                            const fresh = await refreshShoppingSnapshot(true, true);
                            const restored = await restorePendingShoppingSnapshot(true);
                            if (isOfflinePage) renderShoppingSnapshot(restored?.shopping || fresh);
                        });
                        await updateQueueStatus();
                        if (navigator.onLine) syncQueue();
                    } catch (error) {
                        setStatus(error.message || 'Не удалось отменить локальное изменение.');
                        discardShopping.disabled = false;
                    }
                });
                card.append(retryShopping, discardShopping);
            } else if (operation.kind === 'shopping_operation') {
                const discardRejected = document.createElement('button');
                discardRejected.type = 'button';
                discardRejected.textContent = 'Удалить локальную операцию';
                discardRejected.addEventListener('click', async () => {
                    discardRejected.disabled = true;
                    try {
                        await withQueueMutationLock(async () => {
                            await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                            const fresh = await refreshShoppingSnapshot(true, true);
                            const restored = await restorePendingShoppingSnapshot(true);
                            if (isOfflinePage) renderShoppingSnapshot(restored?.shopping || fresh);
                        });
                        await updateQueueStatus();
                        if (navigator.onLine) syncQueue();
                    } catch (error) {
                        setStatus(error.message || 'Не удалось удалить локальную операцию.');
                        discardRejected.disabled = false;
                    }
                });
                card.appendChild(discardRejected);
            }

            if (operation.kind !== 'budget_transaction' &&
                operation.error_code === 'task_state_conflict' &&
                operation.server_state &&
                typeof operation.server_state.current_is_done === 'boolean' &&
                typeof operation.server_state.current_updated_at === 'string') {
                const retry = document.createElement('button');
                retry.type = 'button';
                retry.textContent = 'Повторить моё изменение';
                retry.addEventListener('click', async () => {
                    retry.disabled = true;
                    try {
                        // Explicit user choice rebases this un-applied operation onto the
                        // exact server revision returned with the conflict. The server stores
                        // no receipt for a rejected conflict, so retain its stable action ID.
                        await withQueueMutationLock(async () => {
                            const current = await tx(QUEUE, 'readonly', store => store.get(operation.action_id));
                            if (!current || current.status !== 'blocked' || !current.server_state) return;
                            current.base_is_done = current.server_state.current_is_done;
                            current.base_updated_at = current.server_state.current_updated_at;
                            current.status = 'pending';
                            delete current.error_code;
                            delete current.error_status;
                            delete current.server_state;
                            await tx(QUEUE, 'readwrite', store => store.put(current));
                        });
                        await updateQueueStatus();
                        if (navigator.onLine) syncQueue();
                    } catch (error) {
                        setStatus(error.message || 'Не удалось подготовить повторную отправку.');
                        retry.disabled = false;
                    }
                });
                card.appendChild(retry);
            }

            const discard = document.createElement('button');
            discard.type = 'button';
            discard.textContent = 'Принять серверное состояние и удалить локальное изменение';
            discard.addEventListener('click', async () => {
                discard.disabled = true;
                try {
                    await withQueueMutationLock(async () => {
                        await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                        await updateQueueStatus();
                        if (navigator.onLine && operation.kind !== 'budget_transaction') {
                            try { await refreshSnapshot(); } catch (_) { /* Keep the last safe snapshot. */ }
                        }
                    });
                } catch (error) {
                    setStatus(error.message || 'Не удалось удалить локальное изменение.');
                    discard.disabled = false;
                }
            });
            card.appendChild(discard);
            panel.appendChild(card);
        }
        statusNode.after(panel);
    }
    async function isIdentityMismatch(response) {
        if (response.status !== 409) return false;
        try {
            const payload = await response.clone().json();
            return payload?.error === 'identity_mismatch';
        } catch (_) { return false; }
    }
    function openLockDb() {
        if (lockDbPromise) return lockDbPromise;
        lockDbPromise = new Promise((resolve, reject) => {
            if (!('indexedDB' in window)) return reject(new Error('Локальная блокировка синхронизации недоступна'));
            const request = indexedDB.open(LOCK_DB_NAME, 1);
            request.onupgradeneeded = () => {
                const db = request.result;
                if (!db.objectStoreNames.contains(LOCK_STORE)) db.createObjectStore(LOCK_STORE, { keyPath: 'key' });
            };
            request.onsuccess = () => {
                request.result.onversionchange = () => { request.result.close(); lockDbPromise = null; };
                resolve(request.result);
            };
            request.onerror = () => reject(request.error || new Error('Не удалось открыть блокировку синхронизации'));
        });
        return lockDbPromise;
    }
    async function acquireSyncLease(owner) {
        const db = await openLockDb();
        return new Promise((resolve, reject) => {
            const transaction = db.transaction(LOCK_STORE, 'readwrite');
            const store = transaction.objectStore(LOCK_STORE);
            let acquired = false;
            const request = store.get(SYNC_LOCK_NAME);
            request.onsuccess = () => {
                const current = request.result;
                if (current && current.expires_at > Date.now() && current.owner !== owner) return;
                store.put({ key: SYNC_LOCK_NAME, owner, expires_at: Date.now() + SYNC_LEASE_MS });
                acquired = true;
            };
            transaction.oncomplete = () => resolve(acquired);
            transaction.onerror = () => reject(transaction.error || new Error('Не удалось получить блокировку синхронизации'));
            transaction.onabort = () => reject(transaction.error || new Error('Получение блокировки синхронизации отменено'));
        });
    }
    async function renewSyncLease(owner) {
        const db = await openLockDb();
        return new Promise((resolve, reject) => {
            const transaction = db.transaction(LOCK_STORE, 'readwrite');
            const store = transaction.objectStore(LOCK_STORE);
            let renewed = false;
            const request = store.get(SYNC_LOCK_NAME);
            request.onsuccess = () => {
                const current = request.result;
                if (!current || current.owner !== owner) return;
                current.expires_at = Date.now() + SYNC_LEASE_MS;
                store.put(current);
                renewed = true;
            };
            transaction.oncomplete = () => resolve(renewed);
            transaction.onerror = () => reject(transaction.error || new Error('Не удалось продлить блокировку синхронизации'));
            transaction.onabort = () => reject(transaction.error || new Error('Продление блокировки синхронизации отменено'));
        });
    }
    async function releaseSyncLease(owner) {
        const db = await openLockDb();
        return new Promise((resolve, reject) => {
            const transaction = db.transaction(LOCK_STORE, 'readwrite');
            const store = transaction.objectStore(LOCK_STORE);
            const request = store.get(SYNC_LOCK_NAME);
            request.onsuccess = () => {
                if (request.result?.owner === owner) store.delete(SYNC_LOCK_NAME);
            };
            transaction.oncomplete = resolve;
            transaction.onerror = () => reject(transaction.error || new Error('Не удалось освободить блокировку синхронизации'));
            transaction.onabort = () => reject(transaction.error || new Error('Освобождение блокировки синхронизации отменено'));
        });
    }
    async function withSyncLock(work) {
        if (navigator.locks && typeof navigator.locks.request === 'function') {
            let acquired = false;
            // Wait for the active tab's replay or queue mutation to finish. An
            // ifAvailable miss can otherwise strand work when the caller's retry
            // races with the next mutation on the same origin.
            await navigator.locks.request(SYNC_LOCK_NAME, async () => {
                if (!navigator.onLine || document.hidden) return;
                acquired = true;
                await work();
            });
            return acquired;
        }
        const owner = makeId();
        if (!await acquireSyncLease(owner)) return false;
        const heartbeat = window.setInterval(() => { renewSyncLease(owner).catch(() => {}); }, 60000);
        try {
            await work();
        } finally {
            window.clearInterval(heartbeat);
            await releaseSyncLease(owner);
        }
        return true;
    }
    function scheduleSyncRetry(reason = '') {
        if (retryTimer !== null) window.clearTimeout(retryTimer);
        const delay = Math.min(300000, 5000 * (2 ** Math.min(retryAttempt, 6)));
        retryAttempt += 1;
        retryNotBefore = Date.now() + delay;
        retryTimer = window.setTimeout(() => {
            retryTimer = null;
            if (navigator.onLine) syncQueue();
        }, delay);
        setStatus((reason ? reason + ' ' : 'Сервер временно недоступен. ') + 'Повторная попытка через ' + Math.ceil(delay / 1000) + ' сек. Изменения сохранены на устройстве.');
    }
    async function syncQueue() {
        recordSyncDebug('called', { running: syncRunning, requested: syncRequested });
        // Never prompt for a PIN or replay private operations from a backgrounded tab.
        if (syncRunning) { recordSyncDebug('coalesced'); syncRequested = true; return; }
        if (syncLockRetryTimer !== null) {
            window.clearTimeout(syncLockRetryTimer);
            syncLockRetryTimer = null;
        }
        if (!navigator.onLine || document.hidden) return;
        if (Date.now() < retryNotBefore) {
            if (retryTimer === null) {
                retryTimer = window.setTimeout(() => {
                    retryTimer = null;
                    if (navigator.onLine) syncQueue();
                }, retryNotBefore - Date.now());
            }
            return;
        }
        if (retryTimer !== null) window.clearTimeout(retryTimer);
        retryTimer = null;
        syncRequested = false;
        syncRunning = true;
        recordSyncDebug('started');
        let syncLockUnavailable = false;
        try {
            const acquired = await withSyncLock(async () => {
                recordSyncDebug('lock-acquired');
                // A shared origin-wide lock prevents two tabs/PWA windows from replaying
                // the same IndexedDB queue at the same time.
                // Revalidate the active server session before sending queued work.
                await refreshSnapshot();
                recordSyncDebug('snapshot-refreshed');
                const operations = (await pendingOperations()).sort((left, right) =>
                    String(left.created_at || '').localeCompare(String(right.created_at || '')) ||
                    String(left.action_id || '').localeCompare(String(right.action_id || '')));
                recordSyncDebug('queue-loaded', { count: operations.length, kinds: operations.map(item => item.kind || 'task') });
                let shoppingQueuePaused = false;
                for (const operation of operations) {
                    if (!identity || operation.user_id !== identity.user_id || operation.family_id !== identity.family_id) continue;
                    if (operation.kind === 'shopping_operation') {
                        // A rejected earlier shopping change may be a prerequisite for later
                        // operations (for example store creation before adding its products).
                        // Keep the remaining shopping queue intact until the user resolves it.
                        if (operation.status === 'blocked') { shoppingQueuePaused = true; continue; }
                        if (shoppingQueuePaused) continue;
                    }
                    if (operation.status === 'blocked') continue;
                    if (operation.kind === 'shopping_operation') {
                        const response = await fetch('/api/offline/shopping/operation', {
                            method: 'POST', credentials: 'same-origin', cache: 'no-store',
                            headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                            body: JSON.stringify({
                                ...operation.payload, operation_key: operation.operation_key,
                                expected_user_id: operation.user_id, expected_family_id: operation.family_id
                            })
                        });
                        if (response.status === 401) throw new Error('Сеанс завершён. Изменение покупок сохранено на устройстве.');
                        if (await isIdentityMismatch(response)) {
                            throw new Error('Аккаунт изменился. Изменение покупок осталось в очереди исходного аккаунта.');
                        }
                        if ([400, 403, 404, 409, 422].includes(response.status)) {
                            operation.status = 'blocked';
                            operation.error_status = response.status;
                            try {
                                const failure = await response.clone().json();
                                operation.error_code = failure.error || 'server_rejected';
                                operation.server_state = failure.current_state || null;
                            } catch (_) { operation.error_code = 'server_rejected'; }
                            await tx(QUEUE, 'readwrite', store => store.put(operation));
                            shoppingQueuePaused = true;
                            continue;
                        }
                        if (!response.ok) throw new Error('Не удалось синхронизировать изменение покупок.');
                        const applied = await response.json();
                        await settleShoppingOperation(operation, applied);
                        await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                        continue;
                    }
                    if (operation.kind === 'budget_transaction') {
                        recordSyncDebug('budget-started', { action_id: operation.action_id });
                        // Older queued entries predate period pinning. Recover their original
                        // period from the preserved budget snapshot; never guess the new period.
                        const savedBudget = await currentBudgetSnapshot();
                        const expectedPeriodLabel = operation.period_label || savedBudget?.period_label || '';
                        if (!expectedPeriodLabel) {
                            operation.status = 'blocked';
                            operation.error_code = 'missing_original_budget_period';
                            await tx(QUEUE, 'readwrite', store => store.put(operation));
                            continue;
                        }
                        const response = await fetch('/api/offline/budget/transaction', {
                            method: 'POST', credentials: 'same-origin', cache: 'no-store',
                            headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                            body: JSON.stringify({ ...operation.payload, operation_key: operation.operation_key,
                                expected_period_label: expectedPeriodLabel,
                                expected_user_id: operation.user_id, expected_family_id: operation.family_id })
                        });
                        if (response.status === 401) throw new Error('Сеанс завершён. Финансовая операция сохранена на устройстве.');
                        if (await isIdentityMismatch(response)) {
                            throw new Error('Аккаунт изменился во время синхронизации. Финансовая операция сохранена в очереди; вернитесь в исходный аккаунт.');
                        }
                        if (response.status === 400 || response.status === 409 || response.status === 403 || response.status === 422) {
                            operation.status = 'blocked';
                            operation.error_status = response.status;
                            try {
                                const failure = await response.clone().json();
                                operation.error_code = failure.error || 'server_rejected';
                                operation.server_state = {
                                    current_period_label: failure.current_period_label || null,
                                    expected_period_label: failure.expected_period_label || null
                                };
                            } catch (_) { operation.error_code = 'server_rejected'; }
                            await tx(QUEUE, 'readwrite', store => store.put(operation));
                            continue;
                        }
                        if (!response.ok) throw new Error('Не удалось синхронизировать финансовую операцию.');
                        await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                        continue;
                    }
                    recordSyncDebug('task-started', { action_id: operation.action_id, is_done: operation.is_done });
                    const response = await fetch('/api/offline/task-state', {
                        method: 'POST', credentials: 'same-origin', cache: 'no-store',
                        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                        body: JSON.stringify({
                            action_id: operation.action_id,
                            task_item_id: operation.task_item_id,
                            is_done: operation.is_done,
                            base_is_done: operation.base_is_done,
                            base_updated_at: operation.base_updated_at,
                            expected_user_id: operation.user_id,
                            expected_family_id: operation.family_id
                        })
                    });
                    recordSyncDebug('task-response', { status: response.status, ok: response.ok, unlocked: window.FamilyCenterSecureSession?.isUnlocked?.() });
                    if (response.status === 401) throw new Error('Сеанс завершён. Очередь сохранена на устройстве.');
                    if (await isIdentityMismatch(response)) {
                        throw new Error('Аккаунт изменился во время синхронизации. Изменение задачи сохранено в очереди; вернитесь в исходный аккаунт.');
                    }
                    if (response.status === 409 || response.status === 404 || response.status === 403) {
                        operation.status = 'blocked';
                        operation.error_status = response.status;
                        try {
                            const failure = await response.clone().json();
                            operation.error_code = failure.error || 'server_rejected';
                            operation.server_state = failure.current_state && typeof failure.current_state === 'object'
                                ? failure.current_state
                                : (failure.server_state && typeof failure.server_state === 'object'
                                    ? failure.server_state
                                    : {
                                        current_is_done: failure.current_is_done,
                                        current_updated_at: failure.current_updated_at || null
                                    });
                        } catch (_) { operation.error_code = 'server_rejected'; }
                        await tx(QUEUE, 'readwrite', store => store.put(operation));
                        continue;
                    }
                    if (!response.ok) throw new Error('Синхронизация временно недоступна');
                    recordSyncDebug('task-before-delete', { action_id: operation.action_id });
                    await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                    recordSyncDebug('task-after-delete', { action_id: operation.action_id });
                    recordSyncDebug('task-applied', { action_id: operation.action_id });
                }
                if (navigator.onLine) {
                    await refreshSnapshot();
                    try { renderBudgetSnapshot(await refreshBudgetSnapshot()); } catch (_) { /* Keep last saved budget. */ }
                    const remainingShopping = (await pendingOperations()).some(entry =>
                        entry.kind === 'shopping_operation' &&
                        Number(entry.user_id) === Number(identity?.user_id) &&
                        Number(entry.family_id) === Number(identity?.family_id));
                    if (!remainingShopping) {
                        try {
                            const freshShopping = await refreshShoppingSnapshot(true);
                            if (isOfflinePage) renderShoppingSnapshot(freshShopping);
                        } catch (_) { /* Keep the last safe shopping snapshot. */ }
                    }
                    await updateQueueStatus();
                }
            });
            recordSyncDebug('lock-finished', { acquired });
            if (!acquired) {
                // Another tab owns the queue. Do not silently abandon this pass:
                // retry after a short pause so pending work is replayed after its lock is released.
                syncLockUnavailable = true;
                syncRequested = true;
                return;
            }
            retryAttempt = 0;
            retryNotBefore = 0;
        } catch (error) {
            recordSyncDebug('error', { message: error.message || String(error) });
            setStatus(error.message || 'Нет связи. Изменения сохранены на устройстве.');
            scheduleSyncRetry(error.message || 'Синхронизация временно недоступна.');
        } finally {
            recordSyncDebug('finally', { requested: syncRequested, lockUnavailable: syncLockUnavailable });
            syncRunning = false;
            // An enqueue can finish while this tab is replaying an older queue snapshot.
            // Run one more pass after releasing the shared lock so the new operation is not stranded.
            if ((syncRequested || queueMutationWaiters > 0) && navigator.onLine && !document.hidden && Date.now() >= retryNotBefore) {
                syncRequested = false;
                if (syncLockUnavailable) {
                    if (syncLockRetryTimer === null) {
                        syncLockRetryTimer = window.setTimeout(() => {
                            syncLockRetryTimer = null;
                            syncQueue();
                        }, 250);
                    }
                } else {
                    Promise.resolve().then(() => syncQueue());
                }
            }
        }
    }
    function updateTaskRow(form, desired) {
        const row = form.closest('.today-task');
        const button = form.querySelector('button');
        if (button) {
            button.textContent = desired ? '✓' : '□';
            button.setAttribute('aria-label', (desired ? 'Вернуть в работу: ' : 'Отметить выполненной: ') + (row?.querySelector('div[style*="font-weight:600"]')?.textContent || 'задача'));
        }
        if (row) {
            row.classList.toggle('is-complete', desired);
            const title = row.querySelector('div[style*="font-weight:600"]');
            if (title) {
                title.style.textDecoration = desired ? 'line-through' : 'none';
                title.style.color = desired ? 'var(--muted)' : '';
            }
        }
        const progress = document.querySelector('#today [role="progressbar"]');
        if (progress) {
            const count = document.querySelectorAll('#today .today-task.is-complete').length;
            const max = Number(progress.getAttribute('aria-valuemax') || 0);
            progress.setAttribute('aria-valuenow', String(count));
            const fill = progress.querySelector('span');
            if (fill) fill.style.width = (max ? Math.round(count / max * 100) : 0) + '%';
        }
    }
    async function handleTaskSubmit(event) {
        const form = event.target.closest('form[action^="/taskitem/toggle/"]');
        if (!form || !form.querySelector('.today-check')) return;
        event.preventDefault();
        const match = form.action.match(/\/taskitem\/toggle\/(\d+)/);
        if (!match) return;
        const taskId = Number(match[1]);
        const button = form.querySelector('button');
        const desired = !(button && button.textContent.trim() === '✓');
        try {
            await enqueue(taskId, desired);
            updateTaskRow(form, desired);
            setStatus(navigator.onLine ? 'Сохраняю изменения…' : 'Нет интернета. Изменение сохранено на устройстве.');
            syncQueue();
        } catch (error) {
            setStatus(error.message);
            if (navigator.onLine) {
                // Keep the normal server form as a safe fallback when no local snapshot exists.
                form.submit();
            }
        }
    }
    async function clearLocalData() {
        if (!('indexedDB' in window) || !identity) return;
        const departingIdentity = { user_id: identity.user_id, family_id: identity.family_id };
        const repository = await secureStore();
        await repository.deleteProfile();
        if (window.FamilyCenterSecureSession) window.FamilyCenterSecureSession.lock('logout');
        identity = null;
        try {
            const savedIdentity = JSON.parse(localStorage.getItem('fc_offline_identity') || 'null');
            if (savedIdentity && savedIdentity.user_id === departingIdentity.user_id && savedIdentity.family_id === departingIdentity.family_id) {
                localStorage.removeItem('fc_offline_identity');
            }
        } catch (_) {}
    }
    async function initMainPage() {
        try {
            if (navigator.onLine) {
                await refreshSnapshot();
                try { renderBudgetSnapshot(await refreshBudgetSnapshot()); } catch (_) { /* Budget may not be enabled. */ }
                try { await refreshShoppingSnapshot(); } catch (_) { /* Shopping may not be enabled. */ }
            } else {
                const saved = await currentSnapshot();
                if (saved) {
                    identity = { user_id: saved.user_id, family_id: saved.family_id };
                    if (saved.budget) renderBudgetSnapshot(saved.budget);
                }
            }
            if (identity) {
                await updateQueueStatus();
                if (navigator.onLine) syncQueue();
            }
        } catch (error) { setStatus(error.message); }
    }
    async function renderOfflinePage(confirmed = false) {
        const list = document.getElementById('offline-task-list');
        if (!list) return;
        const gate = document.getElementById('offline-access-gate');
        if (confirmed) {
            // Authenticate before hiding the access gate or revealing any cached content.
            await secureStore();
        }
        const savedAt = document.getElementById('offline-saved-at');
        if (!confirmed) {
            if (gate) gate.hidden = false;
            if (list) list.hidden = true;
            const budgetView = document.getElementById('offline-budget-cache-view');
            if (budgetView) budgetView.hidden = true;
            return;
        }
        if (gate) gate.hidden = true;
        if (savedAt) savedAt.hidden = false;
        list.hidden = false;
        const snap = await currentSnapshot();
        if (!snap) {
            list.innerHTML = '<p>На этом устройстве пока нет сохранённых задач. Откройте Family Center с интернетом, чтобы подготовить офлайн-режим.</p>';
            return;
        }
        identity = { user_id: snap.user_id, family_id: snap.family_id };
        try { localStorage.setItem('fc_offline_identity', JSON.stringify(identity)); } catch (_) {}
        const recoveredSnapshot = await restorePendingShoppingSnapshot();
        if (recoveredSnapshot) Object.assign(snap, recoveredSnapshot);
        if (snap.budget) renderBudgetSnapshot(snap.budget);
        renderShoppingSnapshot(snap.shopping);
        const stamp = document.getElementById('offline-saved-at');
        const storeForm = document.getElementById('offline-shopping-store-form');
        if (storeForm && !storeForm.dataset.bound) {
            storeForm.dataset.bound = '1';
            storeForm.addEventListener('submit', async event => {
                event.preventDefault();
                const data = new FormData(storeForm);
                const name = String(data.get('name') || '').trim().replace(/\s+/g, ' ');
                if (!name || name.length > 80) { setStatus('Название магазина должно содержать от 1 до 80 символов.'); return; }
                const submit = storeForm.querySelector('button[type="submit"]');
                if (submit) submit.disabled = true;
                try {
                    await enqueueShoppingOperation('store_add', { name });
                    storeForm.reset();
                    setStatus('Магазин сохранён на устройстве.');
                    if (navigator.onLine) syncQueue();
                } catch (error) { setStatus(error.message); }
                finally { if (submit) submit.disabled = false; }
            });
        }
        const loadBaseButton = document.getElementById('offline-shopping-load-base');
        if (loadBaseButton && !loadBaseButton.dataset.bound) {
            loadBaseButton.dataset.bound = '1';
            loadBaseButton.addEventListener('click', async () => {
                loadBaseButton.disabled = true;
                try {
                    await enqueueShoppingOperation('load_base', {});
                    setStatus('Добавление базовой корзины сохранено на устройстве.');
                    if (navigator.onLine) syncQueue();
                } catch (error) { setStatus(error.message); }
                finally { loadBaseButton.disabled = false; }
            });
        }
        const shoppingForm = document.getElementById('offline-shopping-add-form');
        if (shoppingForm && !shoppingForm.dataset.bound) {
            shoppingForm.dataset.bound = '1';
            shoppingForm.addEventListener('submit', async event => {
                event.preventDefault();
                const data = new FormData(shoppingForm);
                const name = String(data.get('name') || '').trim().replace(/\s+/g, ' ');
                const maxPrice = Number(data.get('max_price') || 0);
                if (!name || name.length > 200 || !Number.isFinite(maxPrice) || maxPrice < 0 || maxPrice > 10000000) {
                    setStatus('Проверьте название и предельную цену товара.');
                    return;
                }
                const submit = shoppingForm.querySelector('button[type="submit"]');
                if (submit) submit.disabled = true;
                try {
                    await enqueueShoppingOperation('add', {
                        name, store_name: String(data.get('store_name') || 'Любой'),
                        weight: String(data.get('weight') || '').trim(), max_price: maxPrice,
                        product_url: String(data.get('product_url') || '').trim()
                    });
                    shoppingForm.reset();
                    setStatus('Товар сохранён на устройстве и ожидает синхронизации.');
                    if (navigator.onLine) syncQueue();
                } catch (error) { setStatus(error.message); }
                finally { if (submit) submit.disabled = false; }
            });
        }
        if (stamp) stamp.textContent = 'Сохранено: ' + new Date(snap.generated_at).toLocaleString('ru-RU');
        list.replaceChildren();
        const reminders = document.createElement('section');
        const remindersTitle = document.createElement('h2');
        remindersTitle.textContent = 'Напоминания';
        reminders.appendChild(remindersTitle);
        const repeatNames = { once: 'Разово', daily: 'Каждый день', weekly: 'Раз в неделю', monthly: 'Раз в месяц', '3months': 'Раз в 3 месяца', '6months': 'Раз в 6 месяцев', yearly: 'Раз в год', custom: 'Своя дата' };
        const savedReminders = Array.isArray(snap.calendar_reminders) ? snap.calendar_reminders : [];
        if (!savedReminders.length) {
            const empty = document.createElement('p');
            empty.textContent = 'Сохранённых напоминаний нет.';
            reminders.appendChild(empty);
        }
        for (const reminder of savedReminders) {
            const item = document.createElement('article');
            item.className = 'offline-task';
            const details = document.createElement('span');
            const title = document.createElement('strong');
            title.textContent = reminder.title;
            const when = document.createElement('small');
            const parsed = new Date(reminder.remind_at);
            when.textContent = (Number.isNaN(parsed.getTime()) ? reminder.remind_at : parsed.toLocaleString('ru-RU')) + ' · ' + (repeatNames[reminder.repeat_interval] || 'Разово');
            details.append(title, document.createElement('br'), when);
            item.appendChild(details);
            reminders.appendChild(item);
        }
        list.appendChild(reminders);
        const tasksTitle = document.createElement('h2');
        tasksTitle.textContent = 'Задачи';
        list.appendChild(tasksTitle);
        for (const task of snap.tasks) {
            const label = document.createElement('label');
            label.className = 'offline-task';
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox'; checkbox.checked = !!task.is_done;
            checkbox.addEventListener('change', async () => {
                checkbox.disabled = true;
                try {
                    await enqueue(task.id, checkbox.checked);
                    text.classList.toggle('done', checkbox.checked);
                    setStatus('Изменение сохранено на устройстве.');
                    if (navigator.onLine) syncQueue();
                } catch (error) { checkbox.checked = !checkbox.checked; setStatus(error.message); }
                finally { checkbox.disabled = false; }
            });
            const details = document.createElement('span');
            const text = document.createElement('strong');
            text.textContent = task.title;
            text.className = task.is_done ? 'done' : '';
            const meta = document.createElement('small');
            const parts = [];
            if (task.list_title) parts.push(task.list_title);
            if (task.time_slot) parts.push(task.time_slot);
            if (task.due_date) parts.push('Срок: ' + task.due_date);
            meta.textContent = parts.join(' · ');
            details.append(text);
            if (parts.length) details.append(document.createElement('br'), meta);
            label.append(checkbox, details);
            list.appendChild(label);
        }
        await updateQueueStatus();
        if (navigator.onLine) syncQueue();
    }

    let logoutRunning = false;
    document.addEventListener('submit', async event => {
        const form = event.target;
        if (form.matches('form[action="/logout"]')) {
            event.preventDefault();
            if (logoutRunning) return;
            logoutRunning = true;
            try {
                if (!navigator.onLine) {
                    window.alert('Для безопасного выхода подключитесь к интернету. Локальные данные и несинхронизированные изменения сохранены.');
                    return;
                }
                const allPending = await pendingOperations();
                const pending = identity
                    ? allPending.filter(item => item.user_id === identity.user_id && item.family_id === identity.family_id)
                    : [];
                if (pending.length && !window.confirm(
                    'У этого аккаунта остались несинхронизированные или отклонённые изменения (' + pending.length + '). При выходе локальные данные только этого аккаунта будут удалены; данные других аккаунтов останутся. Продолжить выход?'
                )) return;
                await clearLocalData();
                HTMLFormElement.prototype.submit.call(form);
            } catch (error) {
                window.alert('Не удалось безопасно завершить выход: ' + (error.message || 'ошибка локального хранилища'));
            } finally {
                logoutRunning = false;
            }
            return;
        }
        await handleBudgetSubmit(event);
        if (!event.defaultPrevented) await handleTaskSubmit(event);
    }, true);
    window.addEventListener('online', () => { if (!document.hidden) syncQueue(); });
    window.addEventListener('offline', async () => {
        try {
            const gate = document.getElementById('offline-access-gate');
            // Do not open a PIN prompt or render cached data in a backgrounded tab.
            if (document.hidden) return;
            // Do not render cached personal/financial data while the access gate is visible.
            if (!gate || gate.hidden) {
                const budget = await currentBudgetSnapshot();
                if (budget) renderBudgetSnapshot(budget);
            }
            setStatus('Нет интернета. Бюджет и новые операции доступны из локальной копии.');
        } catch (_) { setStatus('Нет интернета.'); }
    });
    window.addEventListener('pageshow', () => { if (!document.hidden && navigator.onLine) syncQueue(); });
    document.addEventListener('visibilitychange', () => { if (!document.hidden && navigator.onLine) syncQueue(); });

    if (document.getElementById('offline-task-list')) {
        const accessButton = document.getElementById('offline-access-confirm');
        if (accessButton) {
            accessButton.addEventListener('click', () => {
                accessButton.disabled = true;
                renderOfflinePage(true)
                    .catch(error => setStatus(error.message))
                    .finally(() => { accessButton.disabled = false; });
            });
        }
        renderOfflinePage(false).catch(error => setStatus(error.message));
    } else {
        const status = document.createElement('p');
        status.id = STATUS_ID;
        status.className = 'offline-sync-status';
        status.hidden = true;
        const host = document.querySelector('#today .card');
        if (host) host.appendChild(status);
        const pageUser = document.body.dataset.userId;
        const pageFamily = document.body.dataset.familyId;
        if (pageUser && pageFamily) {
            identity = { user_id: Number(pageUser), family_id: Number(pageFamily) };
            try { localStorage.setItem('fc_offline_identity', JSON.stringify(identity)); } catch (_) {}
        }
        initMainPage();
    }
})();