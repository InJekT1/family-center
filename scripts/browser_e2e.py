#!/usr/bin/env python3
"""Real-browser smoke tests for Family Center (desktop + mobile Chromium)."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
USERNAME = "browser-check"
OPTIONAL_PIN_USERNAME = "browser-check-no-pin"
PASSWORD = "BrowserCheck123!"
LOCAL_PIN = "482915"



def enter_pin_on_keypad(dialog, pin: str, confirmation: bool = False) -> None:
    if confirmation:
        dialog.get_by_role("button", name="Повтор", exact=True).click()
    for digit in pin:
        dialog.get_by_role("button", name=digit, exact=True).click()


def unlock_local_vault(page, skip_setup_pin: bool = False) -> None:
    """Complete the entire PIN/migration flow, not merely the early crypto unlock."""
    try:
        page.wait_for_function(
            "() => !!window.FamilyCenterSecureSession && "
            "!!window.FamilyCenterSecureSession.getIdentity?.()",
            timeout=15000,
        )
    except PlaywrightTimeoutError as error:
        diagnostics = page.evaluate("""() => ({
            url: location.href,
            readyState: document.readyState,
            title: document.title,
            identity: {
                userId: document.body?.dataset?.userId || null,
                familyId: document.body?.dataset?.familyId || null
            },
            globals: {
                secureOffline: typeof window.FamilyCenterSecureOffline,
                secureSession: typeof window.FamilyCenterSecureSession,
                localSecurity: typeof window.FamilyCenterLocalSecurity
            },
            scripts: Array.from(document.scripts).map(script => ({
                src: script.src || '<inline>',
                ready: script.readyState || 'executed-or-inline'
            })),
            failedResources: performance.getEntriesByType('resource')
                .filter(entry => /secure-offline|local-security/.test(entry.name))
                .map(entry => entry.name),
            dialogs: Array.from(document.querySelectorAll('dialog[open]')).length
        })""")
        raise AssertionError(
            "Secure session module did not initialize after navigation: "
            f"{diagnostics}"
        ) from error
    page.evaluate("""() => {
        const session = window.FamilyCenterSecureSession;
        window.__fcUnlockState = 'pending';
        window.__fcUnlockError = '';
        window.__fcUnlockPromise = session.ensureUnlocked().then(() => {
            window.__fcUnlockState = 'done';
        }).catch(error => {
            window.__fcUnlockError = error?.message || String(error);
            window.__fcUnlockState = 'error';
        });
    }""")

    for _ in range(4):
        page.wait_for_function(
            "() => window.__fcUnlockState === 'done' || "
            "window.__fcUnlockState === 'error' || !!document.querySelector('dialog[open]')",
            timeout=30000,
        )
        if page.evaluate("() => window.__fcUnlockState") == "done":
            # ensureUnlocked resolves only after legacy migration and cleanup.
            # Keep a short stability window to catch an immediate lifecycle lock.
            page.wait_for_timeout(500)
            state = page.evaluate("""() => ({
                unlocked: window.FamilyCenterSecureSession?.isUnlocked() === true,
                openDialogs: document.querySelectorAll('dialog[open]').length,
                unlockState: window.__fcUnlockState
            })""")
            if state["unlocked"] and state["openDialogs"] == 0:
                return
            raise AssertionError(f"Local vault locked immediately after completed unlock: {state}")

        if page.evaluate("() => window.__fcUnlockState") == "error":
            error = page.evaluate("() => window.__fcUnlockError || ''")
            raise AssertionError(f"Local vault unlock failed: {error}")

        dialogs = page.locator("dialog[open]")
        assert dialogs.count() == 1, "Expected exactly one local-vault PIN dialog"
        dialog = dialogs.first
        inputs = dialog.locator("input")
        if skip_setup_pin:
            skip_button = dialog.get_by_role("button", name="Продолжить без PIN", exact=True)
            assert skip_button.count() == 1, (
                "Fresh optional-PIN context did not show the no-PIN setup choice"
            )
            skip_button.click()
            dialog.wait_for(state="detached", timeout=15000)
            continue
        assert inputs.nth(0).get_attribute("pattern") == "[0-9]{4,12}", "PIN input must accept only 4–12 digits"
        assert inputs.nth(0).get_attribute("maxlength") == "12", "PIN input must be capped at 12 digits"
        enter_pin_on_keypad(dialog, LOCAL_PIN)
        if dialog.get_by_role("button", name="Повтор", exact=True).count():
            enter_pin_on_keypad(dialog, LOCAL_PIN, confirmation=True)
        dialog.locator('button[type="submit"]').click()
        dialog.wait_for(state="detached", timeout=15000)

    raise AssertionError(
        "Local vault did not finish PIN verification and migration; "
        f"open dialogs={page.locator('dialog[open]').count()}"
    )



def rotate_local_pin(page, old_pin: str, new_pin: str) -> None:
    page.locator("#offline-change-pin").wait_for(state="visible", timeout=5000)
    page.locator("#offline-change-pin").click()
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    enter_pin_on_keypad(dialog, old_pin)
    dialog.locator('button[type="submit"]').click()
    next_dialog = page.locator("dialog[open]").first
    next_dialog.wait_for(state="visible", timeout=5000)
    fields = next_dialog.locator("input")
    enter_pin_on_keypad(next_dialog, new_pin)
    enter_pin_on_keypad(next_dialog, new_pin, confirmation=True)
    next_dialog.locator('button[type="submit"]').click()
    page.wait_for_function(
        "() => document.querySelector('#offline-sync-status')?.textContent.includes('PIN-код обновлён')",
        timeout=10000,
    )


def secure_profile_read(page, identity: dict[str, int], store_name: str) -> list[dict]:
    return page.evaluate("""async ({identity, storeName, pin}) => {
        const store = window.FamilyCenterSecureOffline.createSecureOfflineStore({identity});
        await store.unlock(pin);
        try { return await store.list(storeName); }
        finally { store.lock(); }
    }""", {"identity": identity, "storeName": store_name, "pin": LOCAL_PIN})


def secure_profile_get(page, identity: dict[str, int], store_name: str, key: str):
    return page.evaluate("""async ({identity, storeName, key, pin}) => {
        const store = window.FamilyCenterSecureOffline.createSecureOfflineStore({identity});
        await store.unlock(pin);
        try { return await store.get(storeName, key); }
        finally { store.lock(); }
    }""", {"identity": identity, "storeName": store_name, "key": key, "pin": LOCAL_PIN})


def secure_profile_write(page, identity: dict[str, int], store_name: str, records: list[dict]) -> None:
    page.evaluate("""async ({identity, storeName, records, pin}) => {
        const store = window.FamilyCenterSecureOffline.createSecureOfflineStore({identity});
        if (await store.hasProfile()) await store.unlock(pin);
        else await store.createProfile(pin, {iterations: 100000});
        try {
            for (const row of records) await store.put(storeName, row.key, row.value);
        } finally { store.lock(); }
    }""", {"identity": identity, "storeName": store_name, "records": records, "pin": LOCAL_PIN})


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_for_server(url: str, process: subprocess.Popen, timeout: float = 30) -> None:
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Uvicorn exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception as exc:  # server is still starting
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"Application did not start: {last_error}")


def seed_database(workdir: Path, env: dict[str, str]) -> None:
    code = """
from app import database, models
from app.main import pwd_context
db = database.SessionLocal()
family = models.Family(name="Browser Test Family", invite_code="BROWSER1", food_fund_budget=10000, food_fund_spent=0)
db.add(family)
db.flush()
user = models.User(
    username="browser-check",
    display_name="Browser Check",
    hashed_password=pwd_context.hash("BrowserCheck123!"),
    family_id=family.id,
    is_admin=True,
)
optional_family = models.Family(name="Browser Optional PIN Family", invite_code="BROWSER2")
db.add(optional_family)
db.flush()
optional_user = models.User(
    username="browser-check-no-pin",
    display_name="Browser Optional PIN Check",
    hashed_password=pwd_context.hash("BrowserCheck123!"),
    family_id=optional_family.id,
    is_admin=True,
)
db.add_all([user, optional_user])
db.add(models.TaskItem(
    family_id=family.id, owner_id=user.id, title="Quick panel task",
    is_shared=True, is_done=False, due_date="",
))
db.commit()
db.close()
"""
    subprocess.run([sys.executable, "-c", code], cwd=workdir, env=env, check=True)


def login(page, base_url: str, skip_setup_pin: bool = False, username: str = USERNAME, password: str = PASSWORD) -> None:
    page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
    assert page.locator('form[action="/login"]').is_visible(), "Login form did not render"
    page.locator('form[action="/login"] input[name="username"]').fill(username)
    page.locator('form[action="/login"] input[name="password"]').fill(password)
    page.locator('form[action="/login"] button[type="submit"]').click()
    page.locator("#today.section").wait_for(state="visible", timeout=10000)
    assert page.locator("#nav-today").get_attribute("aria-current") == "page"
    unlock_local_vault(page, skip_setup_pin=skip_setup_pin)


def reveal_offline_data(page) -> None:
    """Idempotently pass whichever offline disclosure gates are still active."""
    reveal_button = page.locator("#offline-reveal-button")
    reveal_button.wait_for(state="attached", timeout=5000)
    # Some scenarios deliberately reuse an already-open page after app restart.
    # Do not wait for a gate that this page has already passed.
    if reveal_button.is_visible():
        reveal_button.click()

    access_gate = page.locator("#offline-access-gate")
    access_button = page.locator("#offline-access-confirm")
    if access_gate.is_visible() and access_button.is_visible():
        access_button.click()
    unlock_local_vault(page)
    page.locator("#offline-task-list").wait_for(state="visible", timeout=15000)


def assert_active_section(page, section_id: str) -> None:
    page.locator(f"#{section_id}.section.active").wait_for(state="visible", timeout=5000)
    assert page.locator(".section.active").count() == 1, (
        f"Expected exactly one active section after navigating to {section_id}"
    )


def assert_shopping_subviews(page) -> None:
    page.locator("#nav-shopping").click()
    assert_active_section(page, "shopping")
    for view in ("list", "history", "mealplan", "recipes"):
        tab = page.locator(f'#shopping [data-shopping-tab="{view}"]')
        if not tab.count():
            continue
        tab.click()
        panel = page.locator(f'#shopping [data-shopping-view="{view}"]')
        panel.wait_for(state="visible", timeout=5000)
        assert page.locator("#shopping .fc-shopping-view:visible").count() == 1
        assert tab.get_attribute("aria-selected") == "true"
    page.locator('#shopping [data-shopping-tab="list"]').click()
    assert page.locator('#shopping [data-shopping-view="list"]').is_visible()


def collect_script_syntax_errors(page) -> list[str]:
    scripts = page.locator("script").evaluate_all("""elements => elements
        .filter(script => !script.type || script.type === 'text/javascript' || script.type === 'module')
        .map(script => ({source: script.src || '<inline script>', url: script.src, content: script.textContent || ''}))
    """)
    errors: list[str] = []
    for script in scripts:
        try:
            source = script["content"]
            if script["url"]:
                response = page.request.get(script["url"])
                if not response.ok:
                    raise RuntimeError("HTTP " + str(response.status))
                source = response.text()
            page.evaluate("(source) => { new Function(source); }", source)
        except Exception as error:
            errors.append(str(script["source"]) + ": " + str(error))
    return errors

def open_more_section(page, button_text: str, section_id: str) -> None:
    page.locator("#nav-more").click()
    dialog = page.locator("#sheet-more-menu")
    dialog.wait_for(state="visible")
    assert dialog.get_attribute("aria-hidden") == "false"
    assert page.locator("#nav-more").get_attribute("aria-expanded") == "true"
    dialog.get_by_role("button", name=button_text).click()
    assert_active_section(page, section_id)
    assert page.locator("#nav-more").get_attribute("aria-expanded") == "false"



def run_no_javascript_navigation(browser, base_url: str) -> None:
    """Ensure primary navigation still works when the app bundle cannot execute."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        java_script_enabled=False,
    )
    page = context.new_page()
    page.goto(base_url, wait_until="domcontentloaded", timeout=15000)
    page.locator('form[action="/login"] input[name="username"]').fill(USERNAME)
    page.locator('form[action="/login"] input[name="password"]').fill(PASSWORD)
    page.locator('form[action="/login"] button[type="submit"]').click()
    page.locator("#today.section.active").wait_for(state="visible", timeout=10000)
    page.locator("#nav-shopping").click()
    page.locator("#shopping.section.active").wait_for(state="visible", timeout=10000)
    assert page.locator("#shopping .fc-shopping-view:visible").count() >= 2, "No-JavaScript shopping content should remain readable"

    for tab_id in ("shopping", "tasks", "chat", "today"):
        link = page.locator(f"#nav-{tab_id}")
        link.wait_for(state="visible", timeout=5000)
        assert link.get_attribute("href") == f"/?tab={tab_id}"
        link.click()
        page.locator(f"#{tab_id}.section.active").wait_for(state="visible", timeout=10000)
        assert page.locator(".section.active").count() == 1

    context.close()
    print("PASS no-JavaScript: primary navigation links open all core sections")


def assert_compact_section_headers(page) -> None:
    section_ids = ["today", "shopping", "budget", "tasks", "chat", "auto", "english", "health", "storage", "profile", "settings"]
    sections_with_shared_heading = {"shopping", "budget", "tasks", "chat", "auto", "health", "storage", "profile", "settings"}
    for section_id in section_ids:
        state = page.evaluate("""sectionId => {
            window.showTab(sectionId, null, false);
            const section = document.getElementById(sectionId);
            const heading = section?.querySelector(':scope > .fc-section-heading');
            const title = heading?.querySelector('.fc-section-title');
            const labelledBy = section?.getAttribute('aria-labelledby');
            return {
                exists: !!section,
                headingCount: section?.querySelectorAll(':scope > .fc-section-heading').length ?? -1,
                hasNamedHeading: !!title && !!title.id && labelledBy === title.id,
                top: section?.getBoundingClientRect().top ?? Infinity
            };
        }""", section_id)
        assert state["exists"], f"Expected section {section_id!r} to exist"
        expected_count = 1 if section_id in sections_with_shared_heading else 0
        assert state["headingCount"] == expected_count, f"Unexpected shared heading count in {section_id}: {state!r}"
        if expected_count:
            assert state["hasNamedHeading"], f"Section {section_id!r} must reference its visible heading: {state!r}"
        assert state["top"] <= 12, f"Section {section_id!r} does not start near the top: {state!r}"
    page.evaluate("window.showTab('shopping', null, false)")
    shopping_tabs = page.locator('#shopping [role="tab"][data-shopping-tab]')
    if shopping_tabs.count() > 1:
        first_tab = shopping_tabs.nth(0)
        second_tab = shopping_tabs.nth(1)
        first_tab.focus()
        first_tab.press("ArrowRight")
        assert second_tab.get_attribute("aria-selected") == "true", "ArrowRight did not activate the next shopping tab"
        assert second_tab.evaluate("element => document.activeElement === element"), "ArrowRight did not move focus to the next shopping tab"
        second_tab.press("Home")
        assert first_tab.get_attribute("aria-selected") == "true", "Home did not activate the first shopping tab"
    page.evaluate("window.switchShoppingView('list')")
    page.evaluate("window.showTab('budget', null, false)")
    income_status = page.locator("#budget .fc-budget-income-status")
    if income_status.count():
        summary = income_status.locator(":scope > summary")
        summary.click()
        assert income_status.get_attribute("open") is not None, "Budget income status disclosure did not open"
        summary.click()
        assert income_status.get_attribute("open") is None, "Budget income status disclosure did not close"
    page.evaluate("window.showTab('today', null, false)")


def run_desktop(browser, base_url: str) -> None:
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    page.add_init_script("""
        window.__browserWindowErrors = [];
        window.addEventListener('error', event => {
            window.__browserWindowErrors.push({
                message: event.message || '',
                filename: event.filename || '',
                line: event.lineno || 0,
                column: event.colno || 0,
                stack: event.error && event.error.stack ? event.error.stack : ''
            });
        });
    """)
    page_errors: list[str] = []
    console_errors: list[str] = []

    def capture_page_error(error) -> None:
        details = ""
        try:
            details = page.evaluate("""() => ({
                url: location.href,
                scripts: Array.from(document.scripts).map((script, index) => ({
                    index, src: script.src || '<inline>',
                    type: script.type || 'classic',
                    length: (script.textContent || '').length
                })),
                inlineHandlers: Array.from(document.querySelectorAll('*')).flatMap((element, elementIndex) =>
                    Array.from(element.attributes)
                        .filter(attribute => /^on/i.test(attribute.name))
                        .map(attribute => {
                            const description = element.tagName.toLowerCase() + '[' + attribute.name + ']';
                            try {
                                new Function('event', attribute.value);
                                return null;
                            } catch (error) {
                                return description + ': ' + String(error) + ' | ' + attribute.value.slice(0, 320);
                            }
                        }).filter(Boolean)
                ).slice(0, 40),
                windowErrors: window.__browserWindowErrors || [],
                resources: performance.getEntriesByType('resource')
                    .filter(entry => /\.js(?:\?|$)/.test(entry.name))
                    .map(entry => ({name: entry.name, duration: Math.round(entry.duration), transferSize: entry.transferSize}))
                    .slice(-30),
                htmlSourceContext: document.documentElement.outerHTML.split('\\n')
                    .slice(950, 970).map((line, index) => ({line: 951 + index, text: line.slice(0, 500)})),
                inlineScriptContext: Array.from(document.scripts)
                    .filter(script => !script.src)
                    .map((script, scriptIndex) => {
                        const lines = (script.textContent || '').split('\\n');
                        const errorLine = window.__browserWindowErrors?.slice(-1)[0]?.line || 960;
                        const start = Math.max(0, errorLine - 8);
                        return {
                            scriptIndex,
                            totalLines: lines.length,
                            errorLine,
                            context: lines.slice(start, errorLine + 8)
                                .map((line, index) => ({line: start + index + 1, text: line.slice(0, 700)}))
                        };
                    })
            })""")
        except Exception as diagnostic_error:
            details = "diagnostic failed: " + str(diagnostic_error)
        page_errors.append(
            str(error) + " | stack=" + str(getattr(error, "stack", "")) +
            " | page-diagnostics=" + str(details)
        )

    page.on("pageerror", capture_page_error)
    page.on("console", lambda message: console_errors.append(
        f"{message.type}: {message.text} @ {message.location}"
    ) if message.type == "error" else None)

    login(page, base_url)
    assert_compact_section_headers(page)
    assert_shopping_subviews(page)
    # Shopping-subview checks intentionally navigate through the shopping
    # interface; return to Today before testing its floating quick action.
    page.locator("#nav-today").click()
    page.locator("#today.active").wait_for(state="visible", timeout=5000)

    # The Today quick action must open the task form directly and preserve
    # the dashboard as the post-create destination instead of merely navigating away.
    page.locator("#today-quick-fab").click()
    page.get_by_role("button", name="☑️ Задача").click()
    task_sheet = page.locator("#sheet-tasklist")
    task_sheet.wait_for(state="visible", timeout=5000)
    assert task_sheet.locator("#task-return-tab").input_value() == "today", (
        "Creating a task from the Today quick menu must return to the Today dashboard"
    )
    assert task_sheet.locator("#task-main-title").count() == 1, (
        "The Today quick action must open the actual task creation form"
    )
    task_sheet.locator("button").filter(has_text="✕").click()
    assert task_sheet.is_hidden(), "The task sheet should close cleanly after the quick-add check"

    # Another tab may replace the shared session cookie while this page is still
    # rendered for the original account. A foreign snapshot must never be adopted.
    page.wait_for_function("() => document.body.dataset.userId && document.body.dataset.familyId")
    original_identity = page.evaluate("""() => ({
        user_id: Number(document.body.dataset.userId),
        family_id: Number(document.body.dataset.familyId)
    })""")
    foreign_snapshot = {
        "user_id": 999999, "family_id": 888888,
        "generated_at": "2026-12-15T10:00:00",
        "tasks": [{"id": 999999, "title": "FOREIGN ACCOUNT SECRET", "is_done": False}],
        "calendar_reminders": [],
    }
    page.add_init_script("""(() => {
        const foreignSnapshot = """ + __import__("json").dumps(foreign_snapshot) + """;
        const originalFetch = window.fetch.bind(window);
        let intercepted = false;
        window.fetch = (input, init) => {
            const url = typeof input === 'string' ? input : (input?.url || '');
            if (!intercepted && url.includes('/api/offline/tasks')) {
                intercepted = true;
                return Promise.resolve(new Response(JSON.stringify(foreignSnapshot), {
                    status: 200, headers: { 'Content-Type': 'application/json' }
                }));
            }
            return originalFetch(input, init);
        };
    })();""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function(
        "() => document.querySelector('#offline-sync-status')?.textContent.includes('другого аккаунта')",
        timeout=10000,
    )
    stored_identity = {
        "identity": page.evaluate("() => JSON.parse(localStorage.getItem('fc_offline_identity') || 'null')"),
        "foreignSnapshotSaved": any(
            item.get("user_id") == 999999 or item.get("family_id") == 888888
            for item in secure_profile_read(page, original_identity, "snapshots")
        ),
    }
    assert stored_identity["identity"] == original_identity, (
        f"Foreign API response changed the page identity: {stored_identity!r}"
    )
    assert not stored_identity["foreignSnapshotSaved"], (
        "A response belonging to another account was persisted in IndexedDB"
    )
    # A foreign budget response must not overwrite this account's cached budget.
    budget_page = context.new_page()
    foreign_budget = {
        "user_id": 999999, "family_id": 888888,
        "generated_at": "2026-12-15T10:01:00",
        "period_label": "FOREIGN PERIOD", "budget_mode": "shared",
        "transactions": [{
            "id": 999999, "user_id": 999999, "author_name": "FOREIGN",
            "type": "expense", "category": "FOREIGN BUDGET SECRET",
            "comment": "must never be persisted", "amount": 999999,
            "is_personal": False, "created_at": "2026-12-15T10:01:00",
        }],
        "categories": [],
        "totals": {"income": 0, "expense": 999999, "balance": -999999},
    }
    budget_page.add_init_script("""(() => {
        window.__foreignBudgetIntercepted = false;
        window.__foreignBudgetParsed = false;
        const foreignBudget = """ + __import__("json").dumps(foreign_budget) + """;
        const originalFetch = window.fetch.bind(window);
        window.fetch = (input, init) => {
            const url = typeof input === 'string' ? input : (input?.url || '');
            if (url.includes('/api/offline/budget')) {
                window.__foreignBudgetIntercepted = true;
                return Promise.resolve({
                    status: 200, ok: true,
                    json: async () => {
                        window.__foreignBudgetParsed = true;
                        return foreignBudget;
                    },
                });
            }
            return originalFetch(input, init);
        };
    })();""")
    budget_page.goto(base_url, wait_until="domcontentloaded")
    budget_page.locator("#today.section").wait_for(state="visible", timeout=10000)
    unlock_local_vault(budget_page)
    budget_page.wait_for_function("() => window.__foreignBudgetParsed === true", timeout=10000)
    budget_page.wait_for_timeout(150)
    budget_rows = secure_profile_read(budget_page, original_identity, "snapshots")
    own_budget_snapshot = next((row for row in budget_rows if row.get("key") == "1:1"), None)
    budget_cache = own_budget_snapshot.get("budget") if own_budget_snapshot else None
    assert budget_cache is None or (
        budget_cache.get("user_id") == original_identity["user_id"] and
        budget_cache.get("family_id") == original_identity["family_id"] and
        all(item.get("category") != "FOREIGN BUDGET SECRET" for item in budget_cache.get("transactions", []))
    ), f"Foreign budget response was persisted: {budget_cache!r}"
    budget_page.close()

    # Foreign queued work must remain intact and must never be replayed as this user.
    queue_page = context.new_page()
    queue_page.add_init_script("""(() => {
        window.__offlineMutationCalls = [];
        window.__offlineSnapshotCalls = 0;
        window.__offlineSnapshotCompleted = 0;
        const originalFetch = window.fetch.bind(window);
        window.fetch = (input, init) => {
            const url = typeof input === 'string' ? input : (input?.url || '');
            if (url.includes('/api/offline/tasks')) window.__offlineSnapshotCalls += 1;
            const method = String(init?.method || (input instanceof Request ? input.method : 'GET')).toUpperCase();
            if (method === 'POST' && (
                url.includes('/api/offline/task-state') ||
                url.includes('/api/offline/budget/transaction')
            )) window.__offlineMutationCalls.push(url);
            const request = originalFetch(input, init);
            if (url.includes('/api/offline/tasks')) {
                return request.then(response => {
                    window.__offlineSnapshotCompleted += 1;
                    return response;
                });
            }
            return request;
        };
    })();""")
    queue_page.goto(base_url, wait_until="domcontentloaded")
    queue_page.bring_to_front()
    queue_page.locator("#today.section").wait_for(state="visible", timeout=10000)
    foreign_identity = {"user_id": 999999, "family_id": 888888}
    secure_profile_write(queue_page, foreign_identity, "queue", [
        {"key": "99999999-9999-4999-8999-999999999999", "value": {
            "action_id": "99999999-9999-4999-8999-999999999999",
            "user_id": 999999, "family_id": 888888, "task_item_id": 999999,
            "is_done": True, "created_at": "2026-12-15T10:02:00"
        }},
        {"key": "88888888-8888-4888-8888-888888888888", "value": {
            "action_id": "88888888-8888-4888-8888-888888888888",
            "kind": "budget_transaction", "user_id": 999999, "family_id": 888888,
            "operation_key": "77777777-7777-4777-8777-777777777777",
            "payload": {"type": "expense", "category": "FOREIGN", "amount": 10, "is_personal": False},
            "created_at": "2026-12-15T10:03:00", "status": "pending"
        }}
    ])
    queue_page.reload(wait_until="domcontentloaded")
    queue_page.bring_to_front()
    queue_page.wait_for_function("() => !document.hidden", timeout=5000)
    unlock_local_vault(queue_page)
    queue_page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
    queue_page.wait_for_function(
        "() => (window.__offlineSnapshotCompleted || 0) >= 1",
        timeout=10000,
    )
    queue_page.wait_for_timeout(300)
    foreign_queue_rows = secure_profile_read(queue_page, foreign_identity, "queue")
    foreign_queue = {
        "preserved": len(foreign_queue_rows),
        "mutationCalls": queue_page.evaluate("() => window.__offlineMutationCalls || []"),
    }
    assert foreign_queue["preserved"] == 2, (
        f"Foreign queued operations were lost: {foreign_queue!r}"
    )
    assert not foreign_queue["mutationCalls"], (
        f"Foreign queued operations were sent under the active account: {foreign_queue!r}"
    )
    queue_page.close()
    page.bring_to_front()

    page.reload(wait_until="domcontentloaded")
    unlock_local_vault(page)

    for button_id, section in (
        ("nav-today", "today"),
        ("nav-shopping", "shopping"),
        ("nav-tasks", "tasks"),
        ("nav-chat", "chat"),
    ):
        page.locator(f"#{button_id}").click()
        assert_active_section(page, section)

    # Dialog semantics, Escape handling, and focus restoration.
    trigger = page.locator("#nav-more")
    trigger.click()
    dialog = page.locator("#sheet-more-menu")
    dialog.wait_for(state="visible")
    assert dialog.locator(".sheet").get_attribute("role") == "dialog"
    assert dialog.locator(".sheet").get_attribute("aria-modal") == "true"
    page.keyboard.press("Escape")
    page.wait_for_function(
        "() => document.querySelector('#sheet-more-menu').getAttribute('aria-hidden') === 'true'"
    )
    assert trigger.get_attribute("aria-expanded") == "false"

    for label, section in (
        ("Семейный бюджет", "budget"),
        ("Авто", "auto"),
        ("Английский", "english"),
        ("Семья", "family"),
        ("Профиль", "profile"),
        ("Настройки", "settings"),
    ):
        open_more_section(page, label, section)

    # Health and storage are reached through the family hub tiles.
    page.goto(base_url + "/?tab=family", wait_until="domcontentloaded")
    page.locator('#family a[href="/?tab=health"]').click()
    assert_active_section(page, "health")
    page.goto(base_url + "/?tab=family", wait_until="domcontentloaded")
    page.locator('#family a[href="/?tab=storage"]').click()
    assert_active_section(page, "storage")

    # A deep link and browser history must restore the correct section.
    page.goto(base_url + "/?tab=health", wait_until="domcontentloaded")
    unlock_local_vault(page)
    assert_active_section(page, "health")
    page.locator("#nav-tasks").click()
    assert_active_section(page, "tasks")
    page.go_back()
    assert_active_section(page, "health")

    # The app shell and PWA resources must be served successfully.
    assert page.request.get(base_url + "/sw.js").status == 200
    assert page.request.get(base_url + "/static/manifest.json").status == 200
    window_errors = page.evaluate("() => window.__browserWindowErrors || []")
    syntax_errors = collect_script_syntax_errors(page)
    browser_errors = page_errors + console_errors + syntax_errors + [
        "window error: " + str(error) for error in window_errors
    ]
    assert not browser_errors, "Browser JavaScript/console errors: " + " | ".join(browser_errors)
    context.close()
    print("PASS desktop: login, 10 sections, modal accessibility, history, PWA assets")


def run_mobile(browser, base_url: str) -> None:
    global LOCAL_PIN
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()
    page.add_init_script("""
        window.__browserWindowErrors = [];
        window.addEventListener('error', event => {
            window.__browserWindowErrors.push({
                message: event.message || '',
                filename: event.filename || '',
                line: event.lineno || 0,
                column: event.colno || 0,
                stack: event.error && event.error.stack ? event.error.stack : ''
            });
        });
    """)
    page_errors: list[str] = []
    console_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error) + " | " + (error.stack or "")))
    page.on("console", lambda message: console_errors.append(
        f"{message.type}: {message.text} @ {message.location}"
    ) if message.type == "error" else None)

    login(page, base_url)
    assert_compact_section_headers(page)
    today = page.locator("#today")
    assert today.is_visible(), "Today dashboard should be the initial mobile section"
    assert today.locator("#today-theme-trigger, #today-theme-panel").count() == 0, (
        "Theme selection must live in Settings, not on the Today dashboard"
    )
    stat_columns = page.locator("#today .today-stat-grid").evaluate(
        "element => getComputedStyle(element).gridTemplateColumns.split(' ').length"
    )
    assert stat_columns == 2, (
        f"Today quick shortcuts should form a 2x2 grid on a 390px phone, got {stat_columns} columns"
    )
    assert page.locator("#today .today-weather-card").count() == 0, (
        "Weather must not occupy space on the Today dashboard"
    )
    assert page.locator("#today-quick-tasks").is_hidden(), (
        "The daily checklist must stay inside its closed quick panel until requested"
    )
    assert page.locator("#today .today-task:visible").count() == 0, (
        "Task rows must not occupy space on the Today dashboard before the overlay opens"
    )
    page.locator("#today-quick-fab").click()
    quick_sheet = page.locator("#today-quick-sheet")
    assert quick_sheet.is_visible(), "The Today plus button should open quick-add actions"
    quick_sheet.get_by_role("button", name="🛒 Покупка").click()
    page.locator("#today-quick-panel").wait_for(state="visible", timeout=5000)
    product_input = page.locator("#today-quick-panel-body #today-quick-shopping-name")
    assert product_input.is_visible(), "Quick-add purchase should open the actual shopping input"
    page.wait_for_function(
        "() => document.activeElement?.id === 'today-quick-shopping-name'",
        timeout=3000,
    )
    assert product_input.evaluate("element => document.activeElement === element"), (
        "Quick-add purchase should focus the product input"
    )
    page.locator("#today-quick-panel .today-quick-panel-close").click()
    for label, section in (
        ("Покупки", "shopping"), ("Авто", "auto"),
        ("Дела", "tasks"), ("Бюджет", "budget"),
    ):
        tile = page.locator("#today .today-quick-tile").filter(has_text=label)
        tile.click()
        panel = page.locator("#today-quick-panel")
        panel.wait_for(state="visible", timeout=5000)
        assert page.locator("#today.active").is_visible(), (
            f"Opening {label} must keep Today visible underneath the overlay"
        )
        if section == "tasks":
            quick_tasks = page.locator("#today-quick-panel-body > #today-quick-tasks")
            assert quick_tasks.is_visible(), "The task shortcut should show today's compact checklist"
            quick_check = quick_tasks.get_by_role("button", name="Отметить выполненной: Quick panel task")
            if quick_check.count():
                quick_check.click()
                page.wait_for_function(
                    "() => document.querySelector('#today-quick-panel')?.hidden === false && "
                    "document.querySelector('#today-quick-tasks .today-task.is-complete')",
                    timeout=8000,
                )
                assert page.locator("#today.active").is_visible(), (
                    "Completing a task from the overlay must keep the Today dashboard open"
                )
        else:
            assert page.locator(f"#today-quick-panel-body > #today-quick-content-{section}").is_visible(), (
                f"{label} should show only its compact quick-action panel, not the full section"
            )
        page.keyboard.press("Escape")
        panel.wait_for(state="hidden", timeout=5000)
        assert_active_section(page, "today")
    assert_shopping_subviews(page)
    nav = page.locator(".bottom-nav")
    assert nav.is_visible(), "Bottom navigation is not visible on mobile"
    nav_box = nav.bounding_box()
    assert nav_box and nav_box["y"] + nav_box["height"] <= 844, f"Bottom navigation is outside viewport: {nav_box}"

    overflow = page.evaluate(
        "() => ({viewport: document.documentElement.clientWidth, content: document.documentElement.scrollWidth})"
    )
    assert overflow["content"] <= overflow["viewport"] + 1, (
        f"Unexpected horizontal page overflow on mobile: {overflow}"
    )

    page.locator("#nav-shopping").tap()
    assert_active_section(page, "shopping")
    open_more_section(page, "Семейный бюджет", "budget")
    open_more_section(page, "Настройки", "settings")
    open_more_section(page, "Профиль", "profile")

    # The standalone offline shell has no authenticated-page data attributes.
    # It must still initialize from the account-scoped IndexedDB snapshot.
    offline_page = context.new_page()
    offline_page.add_init_script("window.__FC_E2E__ = true;")
    offline_page_errors: list[str] = []
    offline_page.on("pageerror", lambda error: offline_page_errors.append(str(error)))
    offline_page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        window.__testHidden = false;
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__testHidden });
    """)
    own_identity = {"user_id": 1, "family_id": 1}
    secure_profile_write(page, own_identity, "snapshots", [
        {"key": "1:1", "value": {
            "key": "1:1", "user_id": 1, "family_id": 1,
            "generated_at": "2026-12-15T12:00:00",
            "calendar_reminders": [],
            "tasks": [{"id": 7001, "title": "E2E offline task", "is_done": False,
                       "time_slot": "08:30", "due_date": "",
                       "updated_at": "2026-12-15T12:00:00"}],
            "budget": {
                "budget_mode": "shared",
                "period_label": "10.12.2026 – 09.01.2027",
                "transactions": [],
                "categories": [
                    {"id": 1, "type": "expense", "name": "Продукты"},
                    {"id": 2, "type": "income", "name": "Зарплата"}
                ],
                "mandatory_payments": [],
                "totals": {"income": 0, "expense": 0, "balance": 0}
            }
        }}
    ])
    secure_profile_write(page, {"user_id": 2, "family_id": 2}, "snapshots", [
        {"key": "2:2", "value": {
            "key": "2:2", "user_id": 2, "family_id": 2,
            "generated_at": "2026-12-15T12:00:00",
            "calendar_reminders": [],
            "tasks": [{"id": 8002, "title": "E2E foreign account task", "is_done": False}],
            "budget": None
        }}
    ])
    seeded_snapshot = secure_profile_get(page, own_identity, "snapshots", "1:1")
    assert any(task.get("title") == "E2E offline task" for task in seeded_snapshot.get("tasks", [])), (
        f"Offline test fixture was not written before opening offline tabs: {seeded_snapshot!r}"
    )
    offline_page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    parallel_offline_page = context.new_page()
    parallel_offline_page.add_init_script("window.__FC_E2E__ = true;")
    parallel_offline_page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    """)
    parallel_offline_page.goto(base_url + "/static/manifest.json", wait_until="domcontentloaded")
    parallel_offline_page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    # Offline is a device-wide state, not a per-tab override. Keep the authenticated
    # page from replaying a live empty server snapshot over this isolated test fixture.
    context.set_offline(True)
    reveal_offline_data(parallel_offline_page)
    reveal_offline_data(offline_page)
    try:
        parallel_offline_page.get_by_text("E2E offline task", exact=True).wait_for(state="visible", timeout=5000)
    except Exception as error:
        diagnostics = parallel_offline_page.evaluate("""async () => {
            let storedSnapshot = null;
            let storedQueue = null;
            try {
                const store = await window.FamilyCenterSecureSession?.getStore();
                if (store) {
                    storedSnapshot = await store.get('snapshots', '1:1');
                    storedQueue = await store.list('queue');
                }
            } catch (error) {
                storedSnapshot = { readError: error?.message || String(error) };
            }
            return {
                status: document.querySelector('#offline-sync-status')?.textContent || '',
                taskList: document.querySelector('#offline-task-list')?.innerText || '',
                taskListHidden: document.querySelector('#offline-task-list')?.hidden,
                accessGateHidden: document.querySelector('#offline-access-gate')?.hidden,
                identity: localStorage.getItem('fc_offline_identity'),
                sessionIdentity: window.FamilyCenterSecureSession?.getIdentity() || null,
                unlocked: window.FamilyCenterSecureSession?.isUnlocked() || false,
                storedSnapshot: storedSnapshot ? {
                    key: storedSnapshot.key,
                    user_id: storedSnapshot.user_id,
                    family_id: storedSnapshot.family_id,
                    taskTitles: Array.isArray(storedSnapshot.tasks) ? storedSnapshot.tasks.map(task => task.title) : null,
                    taskCount: Array.isArray(storedSnapshot.tasks) ? storedSnapshot.tasks.length : null
                } : null,
                storedQueueCount: Array.isArray(storedQueue) ? storedQueue.length : null,
                secureStoreDebug: window.__fcOfflineStoreDebug || [],
                pageErrors: window.__browserWindowErrors || []
            };
        }""")
        raise AssertionError(f"Parallel offline snapshot did not render: {diagnostics}") from error
    offline_page.get_by_text("E2E offline task", exact=True).wait_for(state="visible", timeout=5000)
    assert offline_page.get_by_text("E2E foreign account task", exact=True).count() == 0, "Offline page leaked another account snapshot"
    offline_page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    offline_page.wait_for_timeout(200)
    assert offline_page.locator("#offline-private-content").is_visible(), "Backgrounding the app must not immediately hide private content"
    assert offline_page.evaluate("() => window.FamilyCenterSecureSession?.isUnlocked() === true"), "Backgrounding the app must not lock the local vault"
    offline_page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    previous_pin = LOCAL_PIN
    rotated_pin = "739104"
    rotate_local_pin(offline_page, previous_pin, rotated_pin)
    rejected_old_pin = offline_page.evaluate("""async ({identity, pin}) => {
        const store = window.FamilyCenterSecureOffline.createSecureOfflineStore({identity});
        try {
            await store.unlock(pin);
            store.lock();
            return false;
        } catch (_) { return true; }
    }""", {"identity": own_identity, "pin": previous_pin})
    assert rejected_old_pin, "The old PIN still unlocked the vault after PIN rotation"
    LOCAL_PIN = rotated_pin

    # Exercise the user-facing PIN preference in the authenticated app settings.
    open_more_section(page, "Настройки", "settings")
    page.evaluate("""() => {
        window.__pinSettingsInit = window.FamilyCenterSecureSession.initialize({user_id: 1, family_id: 1});
    }""")
    unlock_local_vault(page)
    page.locator("#offline-security-manage").click()
    page.locator("#offline-security-toggle-pin").wait_for(state="visible", timeout=5000)
    assert page.locator("#offline-security-toggle-pin").inner_text() == "Отключить PIN"

    page.locator("#offline-security-toggle-pin").click()
    disable_dialog = page.locator("dialog[open]").first
    disable_dialog.wait_for(state="visible", timeout=5000)
    enter_pin_on_keypad(disable_dialog, LOCAL_PIN)
    disable_dialog.locator('button[type="submit"]').click()
    page.wait_for_function(
        "() => document.getElementById('offline-security-settings-status')?.textContent.includes('PIN отключён')",
        timeout=10000,
    )

    # With PIN disabled, returning after a lock must unlock locally without another prompt.
    page.evaluate("() => window.FamilyCenterSecureSession.lock('e2e-pin-disabled')")
    offline_page.wait_for_function(
        "() => window.FamilyCenterSecureSession && !window.FamilyCenterSecureSession.isUnlocked()",
        timeout=5000,
    )
    page.evaluate("""() => {
        window.__pinlessUnlock = window.FamilyCenterSecureSession.ensureUnlocked();
    }""")
    page.wait_for_function(
        "() => window.FamilyCenterSecureSession?.isUnlocked() === true",
        timeout=10000,
    )
    assert page.locator("dialog[open]").count() == 0, "PIN-disabled mode unexpectedly displayed a PIN prompt"

    page.locator("#offline-security-toggle-pin").click()
    enable_dialog = page.locator("dialog[open]").first
    enable_dialog.wait_for(state="visible", timeout=5000)
    new_settings_pin = "852741"
    enter_pin_on_keypad(enable_dialog, new_settings_pin)
    enter_pin_on_keypad(enable_dialog, new_settings_pin, confirmation=True)
    enable_dialog.locator('button[type="submit"]').click()
    page.wait_for_function(
        "() => document.getElementById('offline-security-settings-status')?.textContent.includes('PIN включён')",
        timeout=10000,
    )
    LOCAL_PIN = new_settings_pin
    # The other tab was locked by the shared lock notification. Reload its
    # offline shell so it re-reads the newly rotated credential and renders the
    # account snapshot again, just as a reopened offline PWA would.
    offline_page.reload(wait_until="domcontentloaded")
    reveal_offline_data(offline_page)
    secure_profile_read(offline_page, own_identity, "snapshots")
    offline_checkbox = offline_page.locator("#offline-task-list input[type=checkbox]")
    offline_checkbox.check()
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const [queue, snapshot] = await Promise.all([
            store.list('queue'), store.get('snapshots', '1:1')
        ]);
        return queue.some(item => item.user_id === 1 && item.family_id === 1 &&
            item.task_item_id === 7001 && item.is_done === true) &&
            snapshot?.tasks?.some(task => task.id === 7001 && task.is_done === true);
    }""", timeout=5000)
    offline_checkbox.uncheck()
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.filter(item => item.user_id === 1 && item.task_item_id === 7001).length === 2;
    }""", timeout=5000)
    offline_checkbox.check()
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.filter(item => item.user_id === 1 && item.task_item_id === 7001).length === 3;
    }""", timeout=5000)
    assert offline_checkbox.is_checked(), "Offline task checkbox did not stay checked"

    offline_page.locator("#offline-budget-cache-view").wait_for(state="visible", timeout=5000)
    offline_page.locator("#offline-budget-category").select_option(label="Продукты")
    offline_page.locator('.offline-budget-form input[name="amount"]').fill("125.50")
    offline_page.locator('.offline-budget-form input[name="comment"]').fill("E2E offline expense")
    offline_page.locator('.offline-budget-form button[type="submit"]').click()
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const [queue, snapshot] = await Promise.all([
            store.list('queue'), store.get('snapshots', '1:1')
        ]);
        return queue.some(item => item.user_id === 1 && item.family_id === 1 &&
            item.kind === 'budget_transaction' && item.payload?.category === 'Продукты' &&
            item.payload?.amount === 125.5 && item.status === 'pending') &&
            snapshot?.budget?.totals?.expense === 125.5 &&
            snapshot?.budget?.transactions?.some(item => item.pending && item.comment === 'E2E offline expense');
    }""", timeout=5000)
    encrypted_audit = offline_page.evaluate("""async () => {
        const db = await new Promise((resolve, reject) => {
            const request = indexedDB.open('family-center-offline-secure-v1', 1);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        const read = name => new Promise((resolve, reject) => {
            const request = db.transaction(name, 'readonly').objectStore(name).getAll();
            request.onsuccess = () => resolve(request.result || []);
            request.onerror = () => reject(request.error);
        });
        const [snapshots, queue] = await Promise.all([read('snapshots'), read('queue')]);
        db.close();
        const raw = JSON.stringify({snapshots, queue});
        const legacyDb = await new Promise((resolve, reject) => {
            const request = indexedDB.open('family-center-offline-v1', 2);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        let legacyRows = {snapshots: [], queue: []};
        if (legacyDb.objectStoreNames.contains('snapshots') && legacyDb.objectStoreNames.contains('queue')) {
            legacyRows = await new Promise((resolve, reject) => {
                const tx = legacyDb.transaction(['snapshots', 'queue'], 'readonly');
                const a = tx.objectStore('snapshots').getAll();
                const b = tx.objectStore('queue').getAll();
                tx.oncomplete = () => resolve({snapshots: a.result || [], queue: b.result || []});
                tx.onerror = () => reject(tx.error);
            });
        }
        legacyDb.close();
        return {
            raw,
            legacyProfileRows: [...legacyRows.snapshots, ...legacyRows.queue]
                .filter(row => row.user_id === 1 && row.family_id === 1).length
        };
    }""")
    for secret in ("E2E offline task", "E2E offline expense", "Продукты", "125.5"):
        assert secret not in encrypted_audit["raw"], (
            f"Plaintext offline secret leaked into encrypted IndexedDB: {secret!r}"
        )
    assert encrypted_audit["legacyProfileRows"] == 0, (
        f"Legacy plaintext rows remained after successful migration: {encrypted_audit!r}"
    )

    # Simulate closing every app window and reopening the PWA with the same origin storage.
    offline_page.close()
    parallel_offline_page.close()
    offline_page = context.new_page()
    offline_page.add_init_script("window.__FC_E2E__ = true;")
    offline_page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    """)
    offline_page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    reveal_offline_data(offline_page)
    offline_page.get_by_text("E2E offline task", exact=True).wait_for(state="visible", timeout=5000)
    assert offline_page.locator("#offline-task-list input[type=checkbox]").is_checked(), (
        "Offline task state must survive closing and reopening the app window"
    )
    offline_page.locator("#offline-budget-cache-view").wait_for(state="visible", timeout=5000)
    persisted_queue = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.map(item => ({ kind: item.kind || 'task', user_id: item.user_id, family_id: item.family_id }));
    }""")
    assert len(persisted_queue) == 4 and all(
        item["user_id"] == 1 and item["family_id"] == 1 for item in persisted_queue
    ), f"Offline queue must survive an app restart without leaking another account: {persisted_queue!r}"

    # Reopen a second app window after the restart to exercise the shared-origin queue lock.
    parallel_offline_page = context.new_page()
    parallel_offline_page.add_init_script("window.__FC_E2E__ = true;")
    parallel_offline_page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    """)
    parallel_offline_page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    reveal_offline_data(parallel_offline_page)
    reveal_offline_data(offline_page)
    parallel_offline_page.get_by_text("E2E offline task", exact=True).wait_for(state="visible", timeout=5000)
    offline_checkbox = offline_page.locator("#offline-task-list input[type=checkbox]")

    sync_calls = {"tasks": 0, "task_state": 0, "budget": 0, "budget_transaction": 0}

    def serve_offline_tasks(route):
        sync_calls["tasks"] += 1
        route.fulfill(status=200, json={
            "user_id": 1, "family_id": 1, "generated_at": "2026-12-15T12:00:00",
            "calendar_reminders": [],
            "tasks": [{"id": 7001, "title": "E2E offline task", "is_done": True,
                       "time_slot": "08:30", "due_date": "",
                       "updated_at": "2026-12-15T12:00:00"}]
        })

    def serve_offline_budget(route):
        sync_calls["budget"] += 1
        route.fulfill(status=200, json={
            "user_id": 1, "family_id": 1, "generated_at": "2026-12-15T12:00:00",
            "period_label": "10.12.2026 – 09.01.2027", "budget_mode": "shared",
            "transactions": [{"id": 9001, "user_id": 1, "author_name": "User",
                              "type": "expense", "category": "Продукты",
                              "comment": "E2E offline expense", "amount": 125.5,
                              "is_personal": False}],
            "categories": [{"id": 1, "type": "expense", "name": "Продукты"},
                           {"id": 2, "type": "income", "name": "Зарплата"}],
            "mandatory_payments": [],
            "totals": {"income": 0, "expense": 125.5, "balance": -125.5}
        })

    offline_page.route("**/api/offline/tasks", serve_offline_tasks)
    parallel_offline_page.route("**/api/offline/tasks", serve_offline_tasks)
    parallel_offline_page.route(lambda url: url.endswith("/api/offline/budget?b_mode=shared"), serve_offline_budget)
    offline_page.route(lambda url: url.endswith("/api/offline/budget?b_mode=shared"), serve_offline_budget)

    sync_mock_script = """() => {
        window.__syncReplayMock = { task_state: [], budget_transaction: [], errors: [] };
        window.__fcE2EAllSyncRequests = [];
        const syncRequestChannel = new BroadcastChannel('fc-e2e-sync-requests');
        syncRequestChannel.addEventListener('message', event => {
            if (event.data?.type === 'request') window.__fcE2EAllSyncRequests.push(event.data);
        });
        const recordSyncRequest = (kind, body) => {
            const item = { type: 'request', kind, body, at: Date.now() };
            window.__syncReplayMock[kind].push(body);
            window.__fcE2EAllSyncRequests.push(item);
            syncRequestChannel.postMessage(item);
        };
        const recordSyncError = error => {
            const item = { type: 'request', kind: 'error', body: error, at: Date.now() };
            window.__syncReplayMock.errors.push(error);
            window.__fcE2EAllSyncRequests.push(item);
            syncRequestChannel.postMessage(item);
        };
        window.__rejectTaskConflict = false;
        window.__rejectIdentitySync = false;
        const originalFetch = window.fetch.bind(window);
        const jsonResponse = (body, status = 200) => new Response(JSON.stringify(body), {
            status, headers: { 'Content-Type': 'application/json' }
        });
        window.fetch = async (input, init) => {
            const url = typeof input === 'string' ? input : input.url;
            const body = init?.body ? JSON.parse(init.body) : {};
            if (url.includes('/api/offline/task-state')) {
                recordSyncRequest('task_state', body);
                const errors = [];
                if (body.task_item_id !== 7001) errors.push('unexpected task_item_id');
                if (body.expected_user_id !== 1 || body.expected_family_id !== 1) errors.push('unexpected identity');
                if (typeof body.base_is_done !== 'boolean') errors.push('base_is_done is not boolean');
                if (!['2026-12-15T12:00:00', '2026-12-15T12:05:00'].includes(body.base_updated_at)) {
                    errors.push('unexpected base_updated_at');
                }
                if (errors.length) {
                    recordSyncError({ endpoint: 'task-state', errors, payload: body });
                    return jsonResponse({ error: 'browser_e2e_contract_failure' }, 500);
                }
                if (window.__rejectIdentitySync) {
                    return jsonResponse({ error: 'identity_mismatch' }, 409);
                }
                if (window.__rejectTaskConflict) {
                    window.__rejectTaskConflict = false;
                    return jsonResponse({
                        error: 'task_state_conflict', current_is_done: true,
                        current_updated_at: '2026-12-15T12:05:00'
                    }, 409);
                }
                return jsonResponse({ status: 'applied', action_id: body.action_id });
            }
            if (url.includes('/api/offline/budget/transaction')) {
                recordSyncRequest('budget_transaction', body);
                const errors = [];
                if (body.category !== 'Продукты' || body.amount !== 125.5) errors.push('unexpected category or amount');
                if (body.expected_period_label !== '10.12.2026 – 09.01.2027') errors.push('unexpected period');
                if (body.expected_user_id !== 1 || body.expected_family_id !== 1) errors.push('unexpected budget identity');
                if (errors.length) {
                    recordSyncError({ endpoint: 'budget-transaction', errors, payload: body });
                    return jsonResponse({ error: 'browser_e2e_contract_failure' }, 500);
                }
                return jsonResponse({ status: 'applied', operation_key: body.operation_key });
            }
            return originalFetch(input, init);
        };
    }"""
    offline_page.evaluate(sync_mock_script)
    parallel_offline_page.evaluate(sync_mock_script)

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
        const queue = (await store.list('queue')).filter(
            item => item.user_id === 1 && item.family_id === 1
        );
        return {
            total: queue.length,
            tasks: queue.filter(item => !item.kind || item.kind === 'task').length,
            budget: queue.filter(item => item.kind === 'budget_transaction').length
        };
    }""")
    assert queued_during_replay == {"total": 4, "tasks": 3, "budget": 1}, (
        "A task mutation must wait while another tab is replaying the queue; "
        "the three original task changes and one budget transaction must remain unchanged, "
        f"got {queued_during_replay!r}"
    )
    offline_page.evaluate("() => window.__releaseSnapshot()")
    offline_page.wait_for_function(
        "() => document.querySelector('#offline-task-list input[type=checkbox]')?.checked === false",
        timeout=8000,
    )
    # Do not accept the brief empty-queue interval between the original replay
    # and the mutation that was waiting for the shared lock. Require proof that
    # the concurrent operation reached the server before declaring the queue drained.
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        const requests = window.__fcE2EAllSyncRequests || [];
        const taskCalls = requests.filter(item => item.kind === 'task_state').length;
        const budgetCalls = requests.filter(item => item.kind === 'budget_transaction').length;
        const status = document.getElementById('offline-sync-status')?.textContent || '';
        const stableKey = 'fcE2EQueueEmptySince';
        if (queue.length !== 0 || !status.includes('синхронизированы')) {
            window[stableKey] = null;
            return false;
        }
        if (taskCalls !== 3 || budgetCalls !== 1) return false;
        if (!window[stableKey]) window[stableKey] = Date.now();
        return Date.now() - window[stableKey] >= 750;
    }""", timeout=12000)
    status_text = offline_page.locator("#offline-sync-status").inner_text()
    queue_state = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.map(item => ({ kind: item.kind || 'task', status: item.status || 'pending' }));
    }""")
    sync_debug = {
        "offline": offline_page.evaluate("() => window.__fcOfflineSyncDebug || []"),
        "parallel": parallel_offline_page.evaluate("() => window.__fcOfflineSyncDebug || []"),
        "bridge": offline_page.evaluate("() => window.__fcOfflineBridgeDebug || []"),
        "store": offline_page.evaluate("() => window.__fcOfflineStoreDebug || []"),
    }
    sync_payloads = offline_page.evaluate("""() => {
        const requests = window.__fcE2EAllSyncRequests || [];
        return {
            task_state: requests.filter(item => item.kind === 'task_state').map(item => item.body),
            budget_transaction: requests.filter(item => item.kind === 'budget_transaction').map(item => item.body),
            errors: requests.filter(item => item.kind === 'error').map(item => item.body)
        };
    }""")
    sync_calls["task_state"] = len(sync_payloads["task_state"])
    sync_calls["budget_transaction"] = len(sync_payloads["budget_transaction"])
    task_sync_order = [item["is_done"] for item in sync_payloads["task_state"]]
    task_sync_action_ids = [item["action_id"] for item in sync_payloads["task_state"]]
    assert sync_payloads["errors"] == [], f"Offline sync request contract errors: {sync_payloads['errors']!r}"
    assert sync_calls == {"tasks": 2, "task_state": 3, "budget": 0, "budget_transaction": 1}, (
        "Reconnect should replay the original queue, then replay the task enqueued during "
        f"the first pass; got {sync_calls}; status={status_text!r}; queue={queue_state!r}; "
        f"sync_debug={sync_debug!r}; sync_payloads={sync_payloads!r}"
    )
    assert queue_state == [], (
        "Successfully synced operations should be removed; "
        f"got {queue_state!r}; status={status_text!r}; sync_debug={sync_debug!r}; "
        f"sync_payloads={sync_payloads!r}"
    )
    assert task_sync_order == [True, False, True], (
        f"Offline task changes must sync in creation order, including the concurrent enqueue: {task_sync_order!r}"
    )

    # A task conflict must retain one stable queue key when the user explicitly rebases it.
    offline_page.evaluate("() => { window.__rejectTaskConflict = true; }")
    offline_checkbox.check()
    offline_page.wait_for_function("""() => {
        const panel = document.getElementById('offline-conflict-panel');
        return !!panel && panel.textContent.includes('Повторить моё изменение');
    }""", timeout=8000)
    blocked_task = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.filter(item => item.error_code === 'task_state_conflict').map(item => ({
            action_id: item.action_id, status: item.status
        }));
    }""")
    assert len(blocked_task) == 1 and blocked_task[0]["status"] == "blocked", (
        f"Expected one blocked task operation before explicit rebase: {blocked_task!r}"
    )
    original_action_id = blocked_task[0]["action_id"]
    offline_page.get_by_role("button", name="Повторить моё изменение").click()
    offline_page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.length === 0;
    }""", timeout=8000)
    task_sync_action_ids = offline_page.evaluate(
        "() => window.__syncReplayMock.task_state.map(item => item.action_id)"
    )
    assert task_sync_action_ids[-2:] == [original_action_id, original_action_id], (
        "Rebasing a rejected task operation must preserve its action ID and must not leave a duplicate queue row: "
        f"{task_sync_action_ids[-2:]!r}"
    )

    # A session change after the initial snapshot must leave the operation retryable,
    # not mark it as a permanent data conflict.
    offline_page.evaluate("() => { window.__rejectIdentitySync = true; }")
    offline_checkbox.uncheck()
    offline_page.wait_for_function("""() => {
        const status = document.getElementById('offline-sync-status')?.textContent || '';
        return status.includes('Аккаунт изменился во время синхронизации');
    }""", timeout=8000)
    retryable_queue = offline_page.evaluate("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        const queue = await store.list('queue');
        return queue.map(item => ({ status: item.status || 'pending', user_id: item.user_id,
                                    family_id: item.family_id, is_done: item.is_done }));
    }""")
    assert retryable_queue == [{"status": "pending", "user_id": 1, "family_id": 1, "is_done": False}], (
        "Identity mismatch must preserve the operation as retryable, not block or delete it: "
        f"{retryable_queue!r}"
    )
    assert not offline_page_errors, "Offline/reconnect JavaScript errors: " + " | ".join(offline_page_errors)

    window_errors = page.evaluate("() => window.__browserWindowErrors || []")
    syntax_errors = collect_script_syntax_errors(page)
    browser_errors = page_errors + console_errors + syntax_errors + [
        "window error: " + str(error) for error in window_errors
    ]
    assert not browser_errors, "Mobile browser JavaScript/console errors: " + " | ".join(browser_errors)
    context.close()
    print("PASS mobile: 390x844 viewport, bottom navigation, no horizontal overflow, section switching")



def run_optional_pin_e2e(browser, base_url: str) -> None:
    """Verify the optional no-PIN path, settings toggle, and device auto-unlock."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(f"{error}\n{error.stack}"))
    login(
        page, base_url, skip_setup_pin=True,
        username=OPTIONAL_PIN_USERNAME, password=PASSWORD
    )
    initial = page.evaluate("""async () => {
        const session = window.FamilyCenterSecureSession;
        const store = await session.getStore();
        return { unlocked: session.isUnlocked(), pinRequired: await store.pinRequired() };
    }""")
    assert initial == {"unlocked": True, "pinRequired": False}, (
        f"First-run no-PIN choice was not respected: {initial!r}"
    )

    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    page.wait_for_timeout(150)
    assert page.evaluate("() => window.FamilyCenterSecureSession.isUnlocked()"), (
        "No-PIN local data must remain available when the app is backgrounded"
    )
    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")

    open_more_section(page, "Настройки", "settings")
    page.locator("#offline-security-manage").click()
    toggle = page.locator("#offline-security-toggle-pin")
    toggle.wait_for(state="visible", timeout=5000)
    assert toggle.inner_text() == "Включить PIN"

    toggle.click()
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    enter_pin_on_keypad(dialog, "1234")
    enter_pin_on_keypad(dialog, "1234", confirmation=True)
    dialog.locator('button[type="submit"]').click()
    page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        return await store.pinRequired() &&
            document.getElementById('offline-security-toggle-pin')?.textContent.trim() === 'Отключить PIN';
    }""", timeout=10000)

    change = page.locator("#offline-security-change-pin")
    page.wait_for_function(
        "() => document.getElementById('offline-security-change-pin')?.textContent.trim() === 'Изменить PIN' && !document.getElementById('offline-security-change-pin').hidden",
        timeout=5000,
    )
    change.click()
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    enter_pin_on_keypad(dialog, "1234")
    dialog.locator('button[type="submit"]').click()
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    enter_pin_on_keypad(dialog, "5678")
    enter_pin_on_keypad(dialog, "5678", confirmation=True)
    dialog.locator('button[type="submit"]').click()
    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    page.wait_for_timeout(150)
    assert page.evaluate("() => window.FamilyCenterSecureSession.isUnlocked()"), (
        "Backgrounding the app must not immediately lock an active PIN session"
    )
    page.evaluate("""() => {
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
        document.dispatchEvent(new Event('visibilitychange'));
    }""")
    assert page.locator("dialog[open]").count() == 0, "Returning to the app must not prompt for PIN again"

    page.evaluate("() => window.FamilyCenterSecureSession.lock('e2e-cancel-pin')")
    page.evaluate("""() => {
        window.__cancelledPinAttempt = window.FamilyCenterSecureSession.ensureUnlocked().catch(() => null);
    }""")
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    dialog.locator("button").filter(has_text="Отмена").click()
    page.wait_for_function("() => !window.FamilyCenterSecureSession.isUnlocked()", timeout=5000)
    page.evaluate("""() => {
        window.__suppressedPinAttempt = window.FamilyCenterSecureSession.ensureUnlocked().catch(() => null);
    }""")
    page.wait_for_timeout(150)
    assert page.locator("dialog[open]").count() == 0, "Cancelling PIN must suppress automatic re-prompts"
    # A real user gesture on the PIN control clears the dismissal and may prompt again.
    toggle.click()
    # The first dialog restores the locked session; the second confirms the
    # sensitive action of removing the PIN. Both must accept the rotated PIN.
    for _ in range(2):
        dialog = page.locator("dialog[open]").first
        dialog.wait_for(state="visible", timeout=5000)
        enter_pin_on_keypad(dialog, "5678")
        dialog.locator('button[type="submit"]').click()
        dialog.wait_for(state="detached", timeout=5000)
    page.wait_for_function("""async () => {
        const store = await window.FamilyCenterSecureSession.getStore();
        return !(await store.pinRequired()) &&
            document.getElementById('offline-security-toggle-pin')?.textContent.trim() === 'Включить PIN';
    }""", timeout=10000)

    page.evaluate("() => window.FamilyCenterSecureSession.lock('test')")
    unlock_local_vault(page)
    assert page.evaluate("() => window.FamilyCenterSecureSession.isUnlocked()"), (
        "No-PIN mode must automatically unlock again on the same device"
    )
    assert not page_errors, "Optional PIN browser errors: " + " | ".join(page_errors)
    context.close()
    print("PASS optional PIN: skip setup, enable, disable, and device auto-unlock")


def run_english_learning_retry_e2e(browser, base_url: str) -> None:
    """Verify English course progression and that failed grammar/dialogue tests can be retried."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    login(page, base_url)
    vocabulary = page.evaluate("""() => {
        const words = window.FamilyEnglishVocabulary?.words || [];
        return {
            count: words.length,
            unique: new Set(words.map(item => item.word.toLowerCase())).size,
            complete: words.every(item => item.word && item.translation && item.hint && item.category)
        };
    }""")
    assert vocabulary == {"count": 700, "unique": 700, "complete": True}, (
        f"English vocabulary runtime data is incomplete: {vocabulary!r}"
    )

    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishA0_v1', JSON.stringify(done(7)));
        localStorage.setItem('familyCenterEnglishReading_v1', JSON.stringify(done(7)));
        localStorage.setItem('familyCenterEnglishFoundationsA0_v1', JSON.stringify(done(10)));
        const units = done(11);
        const vocabulary = window.FamilyEnglishVocabulary?.words || [];
        const dateTimeWords = vocabulary.filter(item => item.category === "Даты и время").length;
        units["7"] = {done: false, offset: Math.max(0, dateTimeWords - 1)};
        localStorage.setItem('familyCenterEnglishUnitsA1_v1', JSON.stringify(units));
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify({}));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.locator("#today.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    open_more_section(page, "Английский", "english")
    assert page.locator("#english-units-list button").first.is_disabled()

    # Eleven reading lessons are not enough; all twelve must be complete.
    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishReading_v1', JSON.stringify(done(12)));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    assert page.locator("#english-units-list button").first.is_enabled()
    exam_buttons = page.locator("#english-exam-levels button")
    assert exam_buttons.nth(0).is_enabled()
    assert exam_buttons.nth(1).is_disabled()

    # The vocabulary unit lives inside a collapsed module panel. Expand it
    # before interacting with the category buttons on the mobile viewport.
    page.locator("#english-panel-english-vocabulary-units > summary").click()
    page.locator("#english-units-list button").nth(7).wait_for(state="visible", timeout=10000)

    # The final vocabulary chunk contains one new word; its quiz must include
    # four previously studied words so the learner still gets five questions.
    page.locator("#english-units-list button").nth(7).click()
    assert page.locator("#english-units-status").inner_text() == "Слова 1 из 1"
    page.locator("#english-units-actions button").filter(has_text="Показать перевод").click()
    page.locator("#english-units-actions button").filter(has_text="Знаю").click()
    assert page.locator("#english-units-status").inner_text() == "Проверка: вопрос 1 из 5"

    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishUnitsA1_v1', JSON.stringify(done(11)));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)

    # Set the panel state explicitly: clicking summary can close it when
    # browser state or a previous test left the panel already expanded.
    page.locator("#english-panel-english-grammar-a1").evaluate("(panel) => { panel.open = true; }")
    page.locator("#grammar-list button").first.wait_for(state="visible", timeout=10000)
    page.locator("#grammar-list button").first.click()
    page.locator("#grammar-stage").wait_for(state="visible")
    wrong_answers = ["they", "he", "we", "he", "you"]
    for index, wrong in enumerate(wrong_answers):
        page.locator("#grammar-options button").filter(has_text=wrong).first.click()
        page.locator("#grammar-next").wait_for(state="visible")
        page.locator("#grammar-next").click()
    retry = page.locator("#grammar-next")
    assert retry.inner_text() == "Повторить тест"
    retry.click()
    assert page.locator("#grammar-qcount").inner_text() == "Вопрос 1 из 5"
    assert page.locator("#grammar-stage").is_visible()

    # Dialogue access must remain locked until every grammar lesson is complete.
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    assert page.locator("#dialogue-list button").first.is_disabled()

    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify(done(11)));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    assert page.locator("#dialogue-list button").first.is_disabled()

    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        // The current A1 grammar course has 18 lessons; 17 must not unlock dialogues.
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify(done(17)));
    }""")
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    assert page.locator("#dialogue-list button").first.is_disabled()

    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify(done(18)));
    }""")
    page.reload(wait_until="domcontentloaded")
    # Navigation preserves the selected tab in the URL, so reload returns to English.
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    assert page.locator("#dialogue-list button").first.is_enabled()
    page.locator("#english-panel-english-dialogues-a1").evaluate("(panel) => { panel.open = true; }")
    page.locator("#dialogue-list button").first.wait_for(state="visible", timeout=10000)

    page.locator("#dialogue-list button").first.click()
    page.locator("#dialogue-stage").wait_for(state="visible")
    assert page.locator("#dialogue-list button").count() == 10
    assert page.locator("#english-exam-levels button").nth(1).is_disabled()
    wrong_answers = ["Kate", "Her brother", "До свидания"]
    for index, wrong in enumerate(wrong_answers):
        page.locator("#dialogue-options button").filter(has_text=wrong).first.click()
        page.locator("#dialogue-next").wait_for(state="visible")
        page.locator("#dialogue-next").click()
    retry = page.locator("#dialogue-next")
    assert retry.inner_text() == "Повторить вопросы"
    retry.click()
    assert page.locator("#dialogue-qcount").inner_text() == "Вопрос 1 из 3"
    assert page.locator("#dialogue-stage").is_visible()

    # The A1 exam opens only after all ten dialogues and a passed A0 exam.
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    # Seed after vault unlock: legacy migration may rewrite local progress keys.
    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishA0_v1', JSON.stringify(done(7)));
        localStorage.setItem('familyCenterEnglishReading_v1', JSON.stringify(done(12)));
        localStorage.setItem('familyCenterEnglishFoundationsA0_v1', JSON.stringify(done(10)));
        localStorage.setItem('familyCenterEnglishUnitsA1_v1', JSON.stringify(done(11)));
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify(done(18)));
        localStorage.setItem('familyCenterEnglishDialogsA1_v1', JSON.stringify(done(10)));
        localStorage.setItem('familyCenterEnglishExams_v1', JSON.stringify({
            a0: [{score: 18, total: 18, percent: 100, passed: true}],
            a1: []
        }));
        window.dispatchEvent(new CustomEvent('family-english-progress'));
        window.dispatchEvent(new Event('storage'));
    }""")
    page.locator("#english-panel-english-daily-plan").evaluate("(panel) => { panel.open = true; }")
    page.wait_for_function(
        "() => (document.querySelector('#english-daily-tasks')?.children.length || 0) >= 2",
        timeout=10000,
    )
    assert page.locator("#english-exam-levels button").nth(1).is_enabled()
    daily_plan = page.locator("#english-daily-tasks").inner_text()
    # All A0/A1 learning stages are complete, but only the A0 exam is
    # passed above; the daily plan must therefore prepare the learner for A1.
    daily_progress = page.evaluate("""() => Object.fromEntries([
        'familyCenterEnglishA0_v1',
        'familyCenterEnglishReading_v1',
        'familyCenterEnglishFoundationsA0_v1',
        'familyCenterEnglishUnitsA1_v1',
        'familyCenterEnglishGrammarA1_v1',
        'familyCenterEnglishDialogsA1_v1',
        'familyCenterEnglishExams_v1'
    ].map(key => [key, localStorage.getItem(key)]))""")
    assert "Подготовка к экзамену" in daily_plan, (
        f"Expected exam preparation; daily plan={daily_plan!r}; "
        f"local progress snapshot={daily_progress!r}"
    )
    assert "Повторение перед экзаменом" in daily_plan, daily_plan
    page.locator("#english-panel-english-weekly-report").evaluate("(panel) => { panel.open = true; }")
    page.locator("#english-week-tests").wait_for(state="visible", timeout=10000)
    assert int(page.locator("#english-week-tests").inner_text()) >= 2

    # A passed A1 attempt unlocks the corresponding course certificate.
    page.reload(wait_until="domcontentloaded")
    page.locator("#english.section.active").wait_for(state="visible", timeout=10000)
    unlock_local_vault(page)
    # Seed all certificate prerequisites after vault migration so neither
    # the A0 prerequisite nor the A1 result is overwritten on this reload.
    page.evaluate("""() => {
        const done = total => Object.fromEntries(
            Array.from({length: total}, (_, index) => [String(index), {
                done: true, score: 5, completedAt: new Date().toISOString()
            }])
        );
        localStorage.setItem('familyCenterEnglishA0_v1', JSON.stringify(done(7)));
        localStorage.setItem('familyCenterEnglishReading_v1', JSON.stringify(done(12)));
        localStorage.setItem('familyCenterEnglishFoundationsA0_v1', JSON.stringify(done(10)));
        localStorage.setItem('familyCenterEnglishUnitsA1_v1', JSON.stringify(done(11)));
        localStorage.setItem('familyCenterEnglishGrammarA1_v1', JSON.stringify(done(18)));
        localStorage.setItem('familyCenterEnglishDialogsA1_v1', JSON.stringify(done(10)));
        const exams = JSON.parse(localStorage.getItem('familyCenterEnglishExams_v1') || '{}');
        exams.a0 = [{score: 18, total: 18, percent: 100, passed: true, at: new Date().toISOString()}];
        exams.a1 = [{score: 28, total: 28, percent: 100, passed: true, at: new Date().toISOString()}];
        localStorage.setItem('familyCenterEnglishExams_v1', JSON.stringify(exams));
        window.dispatchEvent(new CustomEvent('family-english-progress'));
        window.dispatchEvent(new Event('storage'));
    }""")
    page.locator("#english-panel-english-certificates").evaluate("(panel) => { panel.open = true; }")
    certificates = page.locator("#english-certificate-list button")
    page.wait_for_function(
        "() => document.querySelectorAll('#english-certificate-list button').length === 7",
        timeout=10000,
    )
    assert certificates.count() == 7
    assert certificates.nth(0).is_enabled()
    assert certificates.nth(1).is_enabled()
    for index in range(2, 7):
        assert certificates.nth(index).is_disabled()

    assert not page_errors, f"English learning flow raised browser errors: {page_errors!r}"
    print("PASS English learning: sequential unlocks and retry after failed grammar/dialogue tests")
    context.close()


def run_english_legacy_recovery_e2e(browser, base_url: str) -> None:
    """Verify legacy English progress is offered only when present and imports by consent."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    context.add_init_script("""(() => {
        const key = 'familyCenterEnglishA0_v1';
        if (localStorage.getItem(key) === null) {
            Storage.prototype.setItem.call(localStorage, key, JSON.stringify({
                legacyRecoveryE2E: 'owned-by-current-test-account'
            }));
        }
    })();""")
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    login(page, base_url)
    open_more_section(page, "Английский", "english")
    panel = page.locator("#english-legacy-recovery")
    panel.wait_for(state="visible", timeout=10000)
    panel.locator("summary").click()
    assert panel.locator("summary").inner_text() == "Восстановить старый прогресс на этом устройстве"
    assert panel.locator("button").filter(has_text="Импортировать в этот аккаунт").count() == 1
    panel.locator("button").filter(has_text="Проверить старые данные").click()
    confirm = panel.locator("button").filter(has_text="Импортировать в этот аккаунт")
    confirm.wait_for(state="visible", timeout=5000)
    confirm.click()
    page.wait_for_function("""() => {
        const key = 'familyCenterEnglishAccount_v1:' +
            document.body.dataset.userId + ':' + document.body.dataset.familyId +
            ':familyCenterEnglishA0_v1';
        const raw = Storage.prototype.getItem.call(localStorage, key);
        try { return JSON.parse(raw || '{}').legacyRecoveryE2E === 'owned-by-current-test-account'; }
        catch (_) { return false; }
    }""", timeout=10000)
    assert not page_errors, f"English legacy recovery raised browser errors: {page_errors!r}"
    print("PASS English legacy progress: explicit account-scoped recovery and no implicit import")
    context.close()


def run_legacy_pin_e2e(browser, base_url: str) -> None:
    """Preserve old alphanumeric credentials and let users migrate them to a numeric PIN."""
    global LOCAL_PIN
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.goto(base_url, wait_until="domcontentloaded")
    # Seed the legacy vault before login triggers the app's automatic first-run
    # PIN setup. Otherwise the test can accidentally inspect that setup dialog
    # instead of the legacy-password unlock prompt.
    page.wait_for_function(
        "() => !!window.FamilyCenterSecureOffline?.createSecureOfflineStore",
        timeout=10000,
    )
    page.evaluate("""async () => {
        const store = window.FamilyCenterSecureOffline.createSecureOfflineStore({
            identity: {user_id: 1, family_id: 1}
        });
        await store.createProfile("LegacyVault!2026", {iterations: 100000});
        store.lock();
    }""")
    page.locator('form[action="/login"] input[name="username"]').fill(USERNAME)
    page.locator('form[action="/login"] input[name="password"]').fill(PASSWORD)
    page.locator('form[action="/login"] button[type="submit"]').click()
    page.locator("#today.section").wait_for(state="visible", timeout=10000)
    page.wait_for_function(
        "() => !!window.FamilyCenterSecureSession?.isUnlocked || !!document.querySelector('dialog[open]')",
        timeout=10000,
    )
    dialog = page.locator("dialog[open]").first
    dialog.wait_for(state="visible", timeout=5000)
    dialog.get_by_role("button", name="Старый пароль", exact=True).click()
    dialog.locator('input[aria-label="Старый пароль"]').fill("LegacyVault!2026")
    dialog.locator('button[type="submit"]').click()
    page.wait_for_function(
        "() => window.FamilyCenterSecureSession?.isUnlocked() === true",
        timeout=10000,
    )

    open_more_section(page, "Настройки", "settings")
    page.locator("#offline-security-manage").click()
    page.locator("#offline-security-change-pin").click()
    old_dialog = page.locator("dialog[open]").first
    old_dialog.wait_for(state="visible", timeout=5000)
    legacy_toggle = old_dialog.get_by_role("button", name="Старый пароль", exact=True)
    if legacy_toggle.count() != 1:
        details = old_dialog.evaluate("""dialog => ({
            heading: dialog.querySelector('h2')?.textContent,
            text: dialog.innerText,
            buttons: [...dialog.querySelectorAll('button')].map(button => ({
                text: button.textContent.trim(),
                hidden: button.hidden,
                disabled: button.disabled
            })),
            inputs: [...dialog.querySelectorAll('input')].map(input => ({
                label: input.getAttribute('aria-label'),
                hidden: input.hidden
            }))
        })""")
        raise AssertionError(f"Legacy credential migration prompt is missing its old-password toggle: {details!r}")
    legacy_toggle.click()
    old_dialog.locator('input[aria-label="Старый пароль"]').fill("LegacyVault!2026")
    old_dialog.locator('button[type="submit"]').click()

    new_dialog = page.locator("dialog[open]").first
    new_dialog.wait_for(state="visible", timeout=5000)
    new_pin = "123456"
    enter_pin_on_keypad(new_dialog, new_pin)
    enter_pin_on_keypad(new_dialog, new_pin, confirmation=True)
    new_dialog.locator('button[type="submit"]').click()
    page.wait_for_function(
        "() => document.getElementById('offline-security-settings-status')?.textContent.includes('PIN включён')",
        timeout=10000,
    )
    LOCAL_PIN = new_pin
    page.evaluate("() => window.FamilyCenterSecureSession.lock('legacy-pin-migrated')")
    unlock_local_vault(page)
    assert page.evaluate("() => window.FamilyCenterSecureSession.isUnlocked()"), (
        "Migrated numeric PIN did not unlock the legacy vault"
    )
    assert not page_errors, "Legacy PIN compatibility errors: " + " | ".join(page_errors)
    context.close()
    print("PASS legacy PIN: old alphanumeric credential unlock and numeric migration")


def run_mealplan_e2e(browser, base_url: str) -> None:
    """Exercise weekly meal editing and moving a meal to a specific date in Chromium."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    page.on("dialog", lambda dialog: dialog.accept())
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda message: page_errors.append("console: " + message.text) if message.type == "error" else None)
    login(page, base_url)

    def open_weekly_menu():
        # A form POST performs a full server redirect. Wait for deferred security
        # bundles on the destination document before asking the vault to unlock.
        page.wait_for_load_state("load", timeout=15000)
        if page.locator('form[action="/login"]').count():
            raise AssertionError(
                f"Meal planner redirect lost the authenticated session: url={page.url}"
            )
        unlock_local_vault(page)
        page.locator("#nav-shopping").click()
        # Switching to a data-heavy tab performs a full server render. The
        # local vault is initialized again on that document, so unlock only
        # after the destination page has finished loading.
        page.wait_for_load_state("load", timeout=15000)
        unlock_local_vault(page)
        assert_active_section(page, "shopping")
        tab = page.locator('#shopping [data-shopping-tab="mealplan"]')
        tab.click()
        page.locator('#shopping [data-shopping-view="mealplan"]').wait_for(state="visible", timeout=5000)

    def open_day(day_index: int):
        day = page.locator(".fc-meal-day").nth(day_index)
        if not day.evaluate("(element) => element.open"):
            day.locator("summary").click()
        return day

    open_weekly_menu()
    monday = open_day(0)
    first_slot = monday.locator(".fc-meal-slot").nth(0)
    assert first_slot.get_attribute("onclick"), "Weekly meal slot has no click handler"
    assert page.evaluate("typeof window.openMealCellModal") == "function", "Weekly meal editor handler is not available globally"
    missing_modal_fields = page.evaluate("""() => ['mc-day','mc-meal','mc-title','mc-rec-select','mc-custom','mc-recipe-search','mc-recipe-list']
        .filter(id => !document.getElementById(id))""")
    assert not missing_modal_fields, "Meal editor is missing fields: " + ", ".join(missing_modal_fields)
    first_slot.click()
    try:
        page.locator("#sheet-meal-cell").wait_for(state="visible", timeout=5000)
    except Exception as error:
        state = page.evaluate("""() => ({
            slotHandler: document.querySelector('.fc-meal-slot')?.getAttribute('onclick'),
            editorType: typeof window.openMealCellModal,
            modalClass: document.getElementById('sheet-meal-cell')?.className,
            dayIndex: document.getElementById('mc-day')?.value,
            mealType: document.getElementById('mc-meal')?.value
        })""")
        raise AssertionError(f"Meal editor did not open: {state}; browser errors: {page_errors}") from error
    page.locator("#mc-custom").fill("Тестовый семейный завтрак")
    with page.expect_navigation(wait_until="load"):
        page.locator("#sheet-meal-cell form button[type='submit']").first.click()

    open_weekly_menu()
    monday = open_day(0)
    assert "Тестовый семейный завтрак" in monday.locator(".fc-meal-slot").nth(0).inner_text()

    monday.locator(".fc-meal-slot").nth(0).click()
    page.locator("#sheet-meal-cell").wait_for(state="visible", timeout=5000)
    move_details = page.locator("#sheet-meal-cell details")
    move_details.locator("summary").click()
    target_date = page.locator("#md-target-date").evaluate("""element => {
        const date = new Date(element.min + 'T12:00:00');
        date.setDate(date.getDate() + 5);
        return date.toISOString().slice(0, 10);
    }""")
    page.locator("#md-target-date").fill(target_date)
    source_fields = page.locator("#mealplan-move-date-form").evaluate("""form => ({
        sourceDay: form.elements.source_day?.value,
        sourceMeal: form.elements.source_meal?.value,
        targetDate: form.elements.target_date?.value
    })""")
    assert source_fields == {"sourceDay": "0", "sourceMeal": "breakfast", "targetDate": target_date}, (
        "Move-to-date form must submit all required values: "
        + repr(source_fields)
        + "; DOM diagnostic="
        + repr(page.evaluate("""() => ({
            slotHandler: document.querySelector('.fc-meal-day .fc-meal-slot')?.getAttribute('onclick'),
            mcDay: document.getElementById('mc-day')?.value,
            mcMeal: document.getElementById('mc-meal')?.value,
            weeklyDay: document.getElementById('mm-source-day')?.value,
            weeklyMeal: document.getElementById('mm-source-meal')?.value,
            datedDay: document.getElementById('md-source-day')?.value,
            datedMeal: document.getElementById('md-source-meal')?.value,
            duplicateDatedDayIds: document.querySelectorAll('[id="md-source-day"]').length,
            editorVisible: document.getElementById('sheet-meal-cell')?.classList.contains('open'),
            datedEditorVisible: document.getElementById('sheet-dated-meal')?.classList.contains('open'),
            openMealFn: String(window.openMealCellModal).slice(0, 1200)
        })"""))
    )
    weekly_move_fields = page.locator("#mealplan-move-form").evaluate("""form => ({
        sourceDay: form.elements.source_day?.value,
        sourceMeal: form.elements.source_meal?.value
    })""")
    assert weekly_move_fields == {"sourceDay": "0", "sourceMeal": "breakfast"}, (
        f"Weekly move form must use the currently edited slot: {weekly_move_fields!r}"
    )
    with page.expect_response(
        lambda response: response.request.method == "POST"
        and response.url.rstrip("/").endswith("/mealplan/move_to_date")
    ) as move_post_response, page.expect_navigation(wait_until="load"):
        page.locator("#mealplan-move-date-form button[type='submit']").click()
    move_response = move_post_response.value
    if move_response.status != 303:
        raise AssertionError(
            "Move-to-date POST must return HTTP 303; "
            f"got {move_response.status}, response_url={move_response.url!r}, "
            f"final_page_url={page.url!r}, location={move_response.headers.get('location')!r}, "
            f"redirected_from={move_response.request.redirected_from.url if move_response.request.redirected_from else None!r}"
        )

    open_weekly_menu()
    saturday = open_day(5)
    assert "Тестовый семейный завтрак" in saturday.locator(".fc-meal-slot").nth(0).inner_text()
    monday = open_day(0)
    assert "+ Добавить блюдо" in monday.locator(".fc-meal-slot").nth(0).inner_text()
    assert not page.locator("#sheet-meal-cell").is_visible()
    context.close()
    print("PASS meal planner: weekly edit, date picker bounds, move-to-date without duplicates")


def run_online_shopping_receipt_e2e(browser, base_url: str) -> None:
    """Exercise the complete online shopping-to-receipt workflow in the real UI."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    login(page, base_url)
    page.locator("#nav-shopping").click()
    assert_active_section(page, "shopping")
    # Data-heavy tabs use a server-rendered navigation. A full document load
    # creates a fresh in-memory vault session, so complete the normal PIN flow
    # before interacting with private shopping data on the destination page.
    unlock_local_vault(page)

    item_name = "Online E2E receipt item"
    with page.expect_navigation(wait_until="load"):
        page.locator("#prod-search-input").fill(item_name)
        page.locator('#shopping-view-list button[aria-label="Добавить товар"]').click()

    unlock_local_vault(page)
    page.locator("#nav-shopping").click()
    assert_active_section(page, "shopping")
    row = page.locator("#shopping .shop-check-row").filter(has_text=item_name)
    row.wait_for(state="attached", timeout=5000)
    # Shopping rows are nested inside an aisle <details>, which is itself
    # inside the store <details>. Open the outer store first, then its aisle.
    aisle_group = row.locator("xpath=ancestor::details[1]")
    store_group = row.locator("xpath=ancestor::details[2]")
    for group in (store_group, aisle_group):
        if not group.evaluate("(element) => element.open"):
            group.locator(":scope > summary").click()
    row.wait_for(state="visible", timeout=5000)
    item_id = row.locator("input.shop-item-cb").get_attribute("value")
    assert item_id and item_id.isdigit(), "New shopping item must have a stable item ID"

    page.evaluate("(id) => openBuyConfirmModal(id)", int(item_id))
    buy_sheet = page.locator("#sheet-buy-confirm")
    buy_sheet.wait_for(state="visible", timeout=5000)
    with page.expect_navigation(wait_until="load"):
        buy_sheet.locator("#bc-form button[type='submit']").click()
    page.reload(wait_until="load")
    unlock_local_vault(page)
    page.locator("#nav-shopping").click()
    row = page.locator("#shopping .shop-check-row").filter(has_text=item_name)
    assert row.locator(".fc-shopping-bought-label").count() == 1, (
        "Purchased item status must survive a full page reload"
    )
    # Shopping rows are nested inside an aisle <details>, which is itself
    # inside the store <details>. Open the outer store first, then its aisle.
    aisle_group = row.locator("xpath=ancestor::details[1]")
    store_group = row.locator("xpath=ancestor::details[2]")
    for group in (store_group, aisle_group):
        if not group.evaluate("(element) => element.open"):
            group.locator(":scope > summary").click()
    row.wait_for(state="visible", timeout=5000)
    row.locator("input.shop-item-cb").check()
    page.locator("#shopping-view-list button[onclick='openCloseReceiptModal()']").click()
    receipt_sheet = page.locator("#sheet-close-receipt")
    receipt_sheet.wait_for(state="visible", timeout=5000)
    assert page.locator("#cr-selected-item-ids").input_value() == item_id
    page.locator("#cr-total-input").fill("123.45")
    with page.expect_navigation(wait_until="load"):
        receipt_sheet.locator('form[action="/shopping/close_receipt"] button[type="submit"]').click()

    unlock_local_vault(page)
    page.locator("#nav-shopping").click()
    page.locator('#shopping [data-shopping-tab="history"]').click()
    history = page.locator('#shopping [data-shopping-view="history"]')
    history.wait_for(state="visible", timeout=5000)
    receipt_history = history.locator("details").first
    if not receipt_history.evaluate("(element) => element.open"):
        receipt_history.locator("summary").first.click()
    receipt_entry = history.locator("details").nth(1)
    receipt_entry.wait_for(state="attached", timeout=5000)
    if not receipt_entry.evaluate("(element) => element.open"):
        receipt_entry.locator("summary").click()
    assert item_name in history.inner_text(), "Closed receipt must appear in purchase history"
    assert page.locator("#shopping .shop-check-row").filter(has_text=item_name).count() == 0, (
        "Items included in a closed receipt must leave the active shopping list"
    )
    context.close()
    print("PASS online shopping: add, mark purchased, select receipt, close, and verify history")


def run_offline_shopping_e2e(browser, base_url: str) -> None:
    """Exercise offline shopping CRUD, batching, encrypted queue, and restart recovery."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    """)
    login(page, base_url)
    identity = {"user_id": 1, "family_id": 1}
    shopping_items = [
        {"id": 5001, "name": "Яблоки", "store_name": "Пятёрочка", "weight": "1 кг",
         "max_price": 180, "actual_price": 0, "last_price": 0, "price_weight": "",
         "product_url": "", "is_bought": False, "is_base_basket": False},
        {"id": 5002, "name": "Кофе", "store_name": "Любой", "weight": "250 г",
         "max_price": 500, "actual_price": 0, "last_price": 0, "price_weight": "",
         "product_url": "", "is_bought": False, "is_base_basket": False},
        {"id": 5003, "name": "Йогурт", "store_name": "Любой", "weight": "4 шт.",
         "max_price": 200, "actual_price": 0, "last_price": 0, "price_weight": "",
         "product_url": "", "is_bought": False, "is_base_basket": False},
        {"id": 5004, "name": "Овсянка", "store_name": "Любой", "weight": "1 кг",
         "max_price": 120, "actual_price": 0, "last_price": 0, "price_weight": "",
         "product_url": "", "is_bought": False, "is_base_basket": True},
    ]
    shopping_items.extend({
        "id": 5100 + index, "name": f"Тестовый товар {index:02d}", "store_name": "Любой",
        "weight": "", "max_price": 0, "actual_price": 0, "last_price": 0,
        "price_weight": "", "product_url": "", "is_bought": False, "is_base_basket": False
    } for index in range(60))
    secure_profile_write(page, identity, "snapshots", [{
        "key": "1:1",
        "value": {
            "key": "1:1", "user_id": 1, "family_id": 1,
            "generated_at": "2026-12-15T12:00:00",
            "calendar_reminders": [], "tasks": [],
            "budget": None,
            "shopping": {
                "user_id": 1, "family_id": 1, "generated_at": "2026-12-15T12:00:00",
                "stores": [
                    {"id": 51, "name": "Пятёрочка"},
                    {"id": 52, "name": "Любой"}
                ],
                "items": shopping_items
            }
        }
    }])
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    reveal_offline_data(page)
    page.locator("#offline-shopping-cache-view").wait_for(state="visible", timeout=5000)
    item_rows = page.locator("#offline-shopping-items article.offline-task")
    assert item_rows.count() == 50, (
        f"Large shopping list should render only the first 50 items, got {item_rows.count()}"
    )
    page.get_by_role("button", name="Показать следующие товары").click()
    page.wait_for_function(
        "() => document.querySelectorAll('#offline-shopping-items article.offline-task').length === 64",
        timeout=5000,
    )

    page.locator('#offline-shopping-store-form input[name="name"]').fill("Новый магазин")
    page.locator('#offline-shopping-store-form button[type="submit"]').click()
    page.get_by_text("Новый магазин", exact=True).wait_for(state="visible", timeout=5000)

    page.locator('#offline-shopping-add-form input[name="name"]').fill("Овсяное молоко")
    page.locator('#offline-shopping-add-form input[name="store_name"]').fill("Новый магазин")
    page.locator('#offline-shopping-add-form input[name="weight"]').fill("1 л")
    page.locator('#offline-shopping-add-form input[name="max_price"]').fill("160")
    page.locator('#offline-shopping-add-form button[type="submit"]').click()
    page.get_by_text("Овсяное молоко", exact=True).wait_for(state="visible", timeout=5000)

    apples = page.locator("#offline-shopping-items article.offline-task").filter(has_text="Яблоки")
    apples.get_by_role("button", name="Изменить").click()
    apples.locator('form input[name="name"]').fill("Яблоки зелёные")
    apples.locator('form input[name="max_price"]').fill("190")
    apples.locator('form button[type="submit"]').click()
    page.get_by_text("Яблоки зелёные", exact=True).wait_for(state="visible", timeout=5000)

    coffee = page.locator("#offline-shopping-items article.offline-task").filter(has_text="Кофе")
    coffee.get_by_role("button", name="Куплено").click()
    coffee.get_by_text("Куплено", exact=True).wait_for(state="visible", timeout=5000)

    yogurt = page.locator("#offline-shopping-items article.offline-task").filter(has_text="Йогурт")
    yogurt.get_by_role("button", name="Удалить").click()
    page.get_by_text("Йогурт", exact=True).wait_for(state="hidden", timeout=5000)

    page.locator("#offline-shopping-load-base").click()
    page.locator("#offline-shopping-items").get_by_text("Овсянка", exact=True).first.wait_for(
        state="visible", timeout=5000
    )
    queue = secure_profile_read(page, identity, "queue")
    # IndexedDB getAll() is ordered by its primary key, not insertion time.
    # The queue's created_at timestamp is the authoritative FIFO sequence.
    queue.sort(key=lambda row: row.get("created_at") or "")
    operation_types = [row.get("payload", {}).get("type") for row in queue]
    assert operation_types == ["store_add", "add", "update", "set_bought", "delete", "load_base"], (
        f"Offline shopping operations must be persisted in FIFO order: {operation_types!r}"
    )

    # Closing and reopening the offline page must restore the optimistic snapshot
    # from the encrypted queue without duplicating base-basket or newly added rows.
    page.close()
    page = context.new_page()
    page.add_init_script("""
        Object.defineProperty(navigator, 'onLine', { configurable: true, get: () => false });
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    """)
    page.goto(base_url + "/static/offline.html", wait_until="domcontentloaded")
    reveal_offline_data(page)
    page.get_by_text("Яблоки зелёные", exact=True).wait_for(state="visible", timeout=5000)
    page.get_by_text("Овсяное молоко", exact=True).wait_for(state="visible", timeout=5000)
    coffee_row = page.locator("#offline-shopping-items article.offline-task").filter(has_text="Кофе")
    try:
        coffee_row.get_by_text("Вернуть в список", exact=True).wait_for(state="visible", timeout=5000)
    except Exception as error:
        saved_snapshot = secure_profile_get(page, identity, "snapshots", "1:1") or {}
        saved_coffee = next(
            (item for item in (saved_snapshot.get("shopping") or {}).get("items", [])
             if item.get("name") == "Кофе"),
            None,
        )
        coffee_operations = [
            {"type": row.get("payload", {}).get("type"),
             "item_id": row.get("payload", {}).get("item_id"),
             "is_bought": row.get("payload", {}).get("is_bought"),
             "created_at": row.get("created_at")}
            for row in secure_profile_read(page, identity, "queue")
            if row.get("payload", {}).get("type") == "set_bought"
        ]
        rendered_coffee = coffee_row.inner_text() if coffee_row.count() else "<row missing>"
        raise AssertionError(
            "Bought state was not restored after offline restart: "
            f"rendered={rendered_coffee!r}, snapshot={saved_coffee!r}, "
            f"queued_operations={coffee_operations!r}"
        ) from error
    assert page.get_by_text("Йогурт", exact=True).count() == 0, "Deleted shopping item reappeared after restart"
    oats_rows = page.locator("#offline-shopping-items article.offline-task").filter(has_text="Овсянка")
    oats_snapshot = secure_profile_get(page, identity, "snapshots", "1:1") or {}
    oats_saved = [
        {"id": item.get("id"), "is_base_basket": item.get("is_base_basket"),
         "is_bought": item.get("is_bought"), "pending": item.get("pending")}
        for item in (oats_snapshot.get("shopping") or {}).get("items", [])
        if item.get("name") == "Овсянка"
    ]
    assert oats_rows.count() == 2, (
        "The base-basket template and exactly one active copy must survive offline restart: "
        f"rendered_count={oats_rows.count()}, rendered_rows={oats_rows.all_inner_texts()!r}, "
        f"saved_items={oats_saved!r}"
    )
    assert len(secure_profile_read(page, identity, "queue")) == 6, (
        "Offline shopping queue must survive a full page restart"
    )
    context.close()
    print("PASS offline shopping: 64-item batching, add/edit/buy/delete, base basket, encrypted queue, restart recovery")

def main() -> None:
    with tempfile.TemporaryDirectory(prefix="family-center-browser-") as temporary:
        workdir = Path(temporary)
        (workdir / "static").symlink_to(ROOT / "static", target_is_directory=True)
        (workdir / "templates").symlink_to(ROOT / "templates", target_is_directory=True)
        (workdir / "uploads").mkdir()
        port = free_port()
        env = os.environ.copy()
        env.update(
            {
                "PYTHONPATH": str(ROOT),
                "SESSION_SECRET": "browser-e2e-only-session-secret",
                "VOICE_UPLOAD_DIR": str(workdir / "uploads"),
                "PYTHONUNBUFFERED": "1",
            }
        )
        seed_database(workdir, env)
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            cwd=workdir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        base_url = f"http://localhost:{port}"
        try:
            wait_for_server(base_url, server)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    # Keep independent high-value browser scenarios ahead of legacy
                    # migration coverage, so a legacy PIN regression cannot mask them.
                    run_optional_pin_e2e(browser, base_url)
                    run_mealplan_e2e(browser, base_url)
                    run_online_shopping_receipt_e2e(browser, base_url)
                    run_english_learning_retry_e2e(browser, base_url)
                    run_english_legacy_recovery_e2e(browser, base_url)
                    run_legacy_pin_e2e(browser, base_url)
                    run_desktop(browser, base_url)
                    run_mobile(browser, base_url)
                    run_offline_shopping_e2e(browser, base_url)
                    run_no_javascript_navigation(browser, base_url)
                finally:
                    browser.close()
        except Exception:
            if server.poll() is not None and server.stdout:
                print(server.stdout.read(), file=sys.stderr)
            raise
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    main()
