(() => {
    'use strict';
    const DB_NAME = 'family-center-offline-v1';
    const DB_VERSION = 1;
    const SNAPSHOTS = 'snapshots';
    const QUEUE = 'queue';
    const STATUS_ID = 'offline-sync-status';
    let identity = null;
    let dbPromise = null;
    let syncRunning = false;

    function openDb() {
        if (dbPromise) return dbPromise;
        dbPromise = new Promise((resolve, reject) => {
            if (!('indexedDB' in window)) return reject(new Error('Локальное хранилище недоступно'));
            const request = indexedDB.open(DB_NAME, DB_VERSION);
            request.onupgradeneeded = () => {
                const db = request.result;
                if (!db.objectStoreNames.contains(SNAPSHOTS)) db.createObjectStore(SNAPSHOTS, { keyPath: 'key' });
                if (!db.objectStoreNames.contains(QUEUE)) db.createObjectStore(QUEUE, { keyPath: 'action_id' });
            };
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error || new Error('Не удалось открыть локальное хранилище'));
        });
        return dbPromise;
    }

    async function tx(store, mode, action) {
        const db = await openDb();
        return new Promise((resolve, reject) => {
            const transaction = db.transaction(store, mode);
            const objectStore = transaction.objectStore(store);
            let result;
            try { result = action(objectStore); } catch (error) { reject(error); return; }
            transaction.oncomplete = () => resolve(result && result.result !== undefined ? result.result : result);
            transaction.onerror = () => reject(transaction.error || new Error('Ошибка локального хранилища'));
            transaction.onabort = () => reject(transaction.error || new Error('Операция отменена'));
        });
    }

    function snapshotKey(userId, familyId) { return String(userId) + ':' + String(familyId); }
    function setStatus(message) {
        const node = document.getElementById(STATUS_ID);
        if (node) node.textContent = message;
    }
    async function currentSnapshot() {
        if (identity) {
            const saved = await tx(SNAPSHOTS, 'readonly', store => store.get(snapshotKey(identity.user_id, identity.family_id)));
            if (saved) return saved;
        }
        const all = await tx(SNAPSHOTS, 'readonly', store => store.getAll());
        if (!all || !all.length) return null;
        all.sort((a, b) => String(b.generated_at || '').localeCompare(String(a.generated_at || '')));
        const latest = all[0];
        identity = { user_id: latest.user_id, family_id: latest.family_id };
        return latest;
    }
    async function saveSnapshot(snapshot) {
        if (!snapshot || !snapshot.user_id || !snapshot.family_id || !Array.isArray(snapshot.tasks)) return;
        const nextIdentity = { user_id: snapshot.user_id, family_id: snapshot.family_id };
        const oldSnapshots = await tx(SNAPSHOTS, 'readonly', store => store.getAll());
        const oldQueue = await tx(QUEUE, 'readonly', store => store.getAll());
        const staleKeys = (oldSnapshots || []).filter(item =>
            item.user_id !== nextIdentity.user_id || item.family_id !== nextIdentity.family_id
        ).map(item => item.key);
        if (staleKeys.length) {
            await tx(SNAPSHOTS, 'readwrite', store => staleKeys.forEach(key => store.delete(key)));
        }
        // Keep other accounts' pending operations isolated in IndexedDB.
        // They are never synced unless their matching account is active again.
        identity = nextIdentity;
        await tx(SNAPSHOTS, 'readwrite', store => store.put({
            key: snapshotKey(identity.user_id, identity.family_id),
            user_id: identity.user_id, family_id: identity.family_id,
            generated_at: snapshot.generated_at || new Date().toISOString(),
            tasks: snapshot.tasks,
            calendar_reminders: Array.isArray(snapshot.calendar_reminders) ? snapshot.calendar_reminders : []
        }));
    }
    async function refreshSnapshot() {
        const response = await fetch('/api/offline/tasks', {
            credentials: 'same-origin', cache: 'no-store',
            headers: { 'Accept': 'application/json' }
        });
        if (response.status === 401) {
            await clearLocalData();
            throw new Error('Сеанс завершён. Войдите снова при подключении к интернету.');
        }
        if (!response.ok) throw new Error('Не удалось обновить сохранённые задачи');
        const snapshot = await response.json();
        await saveSnapshot(snapshot);
        return snapshot;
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
        const snap = await currentSnapshot();
        if (!snap || !snap.tasks.some(task => task.id === taskId)) throw new Error('Задача отсутствует в сохранённом списке. Подключитесь к интернету.');
        const operation = {
            action_id: makeId(), user_id: snap.user_id, family_id: snap.family_id,
            task_item_id: taskId, is_done: desired, created_at: new Date().toISOString()
        };
        await tx(QUEUE, 'readwrite', store => store.put(operation));
        const task = snap.tasks.find(item => item.id === taskId);
        task.is_done = desired;
        task.completed_at = desired ? operation.created_at : null;
        await saveSnapshot(snap);
        return operation;
    }
    async function pendingOperations() {
        return tx(QUEUE, 'readonly', store => store.getAll());
    }
    async function updateQueueStatus() {
        const operations = await pendingOperations();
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
        if (!statusNode) return;
        const oldButton = document.getElementById('offline-clear-conflicts');
        if (oldButton) oldButton.remove();
        if (blocked.length) {
            const button = document.createElement('button');
            button.id = 'offline-clear-conflicts';
            button.type = 'button';
            button.textContent = 'Удалить конфликтующие изменения';
            button.addEventListener('click', async () => {
                if (!window.confirm('Удалить локальные изменения, которые сервер отклонил? Они не будут применены.')) return;
                for (const operation of blocked) {
                    await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
                }
                await updateQueueStatus();
            });
            statusNode.after(button);
        }
    }
    async function syncQueue() {
        if (syncRunning || !navigator.onLine) return;
        syncRunning = true;
        try {
            const operations = await pendingOperations();
            for (const operation of operations) {
                if (!identity || operation.user_id !== identity.user_id || operation.family_id !== identity.family_id) continue;
                if (operation.status === 'blocked') continue;
                const response = await fetch('/api/offline/task-state', {
                    method: 'POST', credentials: 'same-origin', cache: 'no-store',
                    headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                    body: JSON.stringify({
                        action_id: operation.action_id,
                        task_item_id: operation.task_item_id,
                        is_done: operation.is_done
                    })
                });
                if (response.status === 401) throw new Error('Сеанс завершён. Очередь сохранена на устройстве.');
                if (response.status === 409 || response.status === 404 || response.status === 403) {
                    operation.status = 'blocked';
                    operation.error_status = response.status;
                    await tx(QUEUE, 'readwrite', store => store.put(operation));
                    continue;
                }
                if (!response.ok) throw new Error('Синхронизация временно недоступна');
                await tx(QUEUE, 'readwrite', store => store.delete(operation.action_id));
            }
            if (navigator.onLine) {
                await refreshSnapshot();
                await updateQueueStatus();
            }
        } catch (error) {
            setStatus(error.message || 'Нет связи. Изменения сохранены на устройстве.');
        } finally { syncRunning = false; }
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
        if (!('indexedDB' in window)) return;
        if (dbPromise) { try { (await dbPromise).close(); } catch (_) {} dbPromise = null; }
        await new Promise(resolve => {
            const request = indexedDB.deleteDatabase(DB_NAME);
            request.onsuccess = request.onerror = request.onblocked = () => resolve();
        });
        identity = null;
    }
    async function initMainPage() {
        try {
            if (navigator.onLine) await refreshSnapshot();
            else {
                const saved = await currentSnapshot();
                if (saved) identity = { user_id: saved.user_id, family_id: saved.family_id };
            }
            if (identity) {
                await updateQueueStatus();
                if (navigator.onLine) syncQueue();
            }
        } catch (error) { setStatus(error.message); }
    }
    async function renderOfflinePage() {
        const list = document.getElementById('offline-task-list');
        if (!list) return;
        const snap = await currentSnapshot();
        if (!snap) {
            list.innerHTML = '<p>На этом устройстве пока нет сохранённых задач. Откройте Family Center с интернетом, чтобы подготовить офлайн-режим.</p>';
            return;
        }
        identity = { user_id: snap.user_id, family_id: snap.family_id };
        const stamp = document.getElementById('offline-saved-at');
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
                const pending = await pendingOperations();
                if (pending.length && !window.confirm(
                    'Остались несинхронизированные или отклонённые изменения (' + pending.length + '). Если выйти сейчас, они будут удалены с этого устройства. Продолжить выход?'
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
        handleTaskSubmit(event);
    }, true);
    window.addEventListener('online', () => syncQueue());
    window.addEventListener('pageshow', () => { if (navigator.onLine) syncQueue(); });
    document.addEventListener('visibilitychange', () => { if (!document.hidden && navigator.onLine) syncQueue(); });

    if (document.getElementById('offline-task-list')) {
        renderOfflinePage().catch(error => setStatus(error.message));
    } else {
        const status = document.createElement('p');
        status.id = STATUS_ID;
        status.className = 'offline-sync-status';
        const host = document.querySelector('#today .card');
        if (host) host.appendChild(status);
        initMainPage();
    }
})();