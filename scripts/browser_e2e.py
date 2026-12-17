    # Hold an actual queue replay inside its snapshot request. A new task change
    # must wait for the replay lock and then trigger a second pass instead of being stranded.
    offline_page.evaluate("""() => {
        if (!navigator.locks?.request) throw new Error('Chromium Web Locks API is unavailable');
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => true });
        let release;
        let markStarted;
        window.__snapshotStarted = new Promise(resolve => { markStarted = resolve; });
        window.__releaseSnapshot = () => release();
        const originalFetch = window.fetch.bind(window);
        window.fetch = async (input, init) => {
            const url = typeof input === 'string' ? input : input.url;
            if (window.__holdNextOfflineSnapshot && url.includes('/api/offline/tasks')) {
                window.__holdNextOfflineSnapshot = false;
                markStarted();
                await new Promise(resolve => { release = resolve; });
            }
            return originalFetch(input, init);
        };
        window.__holdNextOfflineSnapshot = true;
        window.dispatchEvent(new Event('online'));
    }""")
    offline_page.wait_for_function("() => window.__holdNextOfflineSnapshot === false", timeout=5000)
    parallel_offline_page.evaluate("""() => {
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => true });
        window.dispatchEvent(new Event('online'));
    }""")
    offline_page.wait_for_timeout(150)
    offline_checkbox.uncheck()
    offline_page.wait_for_timeout(150)
    queued_during_replay = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        return (await store.list('queue')).filter(item => item.user_id === 1 && item.family_id === 1).length;
    }""")
    assert queued_during_replay == 3, (
        "A task mutation must wait while another tab is replaying the queue; "
        f"found {queued_during_replay} queued operations before releasing the snapshot"
    )
    offline_page.evaluate("() => window.__releaseSnapshot()")
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        const status = document.getElementById('offline-sync-status')?.textContent || '';
        return queue.length === 0 && status.includes('синхронизированы');
    }""", timeout=12000)
    status_text = offline_page.locator("#offline-sync-status").inner_text()
    queue_state = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.map(item => ({ kind: item.kind || 'task', status: item.status || 'pending' }));
    }""")
    assert sync_calls == {"tasks": 4, "task_state": 4, "budget": 2, "budget_transaction": 1}, (
        "Reconnect should replay the original queue, then replay the task enqueued during "
        f"the first pass; got {sync_calls}; status={status_text!r}; queue={queue_state!r}"
    )
    assert queue_state == [], f"Successfully synced operations should be removed; got {queue_state!r}"
    assert task_sync_order == [True, False, True, False], (
        f"Offline task changes must sync in creation order, including the concurrent enqueue: {task_sync_order!r}"
    )