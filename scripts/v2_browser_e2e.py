#!/usr/bin/env python3
"""Real Chromium smoke tests for the isolated Family Center V2 application."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
USERNAME = "v2-browser-check"
PASSWORD = "V2BrowserCheck-Only-For-CI"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_for_server(url: str, process: subprocess.Popen, timeout: float = 30) -> None:
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"V2 server exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception as error:
            last_error = error
        time.sleep(0.25)
    raise RuntimeError(f"V2 server did not start: {last_error}")


def prepare_database(database_url: str) -> None:
    # Importing the V2 app registers every V2 model on its isolated metadata.
    from sqlalchemy.orm import Session

    from app.v2.core.database import Base, build_engine
    from app.v2.core.passwords import hash_password
    from app.v2.main import create_app
    from app.v2.modules.family.models import Family, WorkspaceAccess
    from app.v2.modules.identity.models import User

    engine = build_engine(database_url)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        family = Family(name="Browser Test Family", invite_code="v2-browser-ci-family")
        db.add(family)
        db.flush()
        owner = User(
            username=USERNAME,
            display_name="Browser Test",
            hashed_password=hash_password(PASSWORD),
            family_id=family.id,
            is_admin=True,
        )
        guest = User(
            username="v2-browser-guest",
            display_name="Browser Guest",
            hashed_password=hash_password(PASSWORD),
        )
        db.add_all([owner, guest])
        db.flush()
        db.add(WorkspaceAccess(
            owner_id=owner.id,
            member_id=guest.id,
            can_shopping=True,
            can_home=True,
            is_active=True,
            invited_by=owner.id,
        ))
        db.commit()
    engine.dispose()
    # Keep the app factory import explicit: this catches import-time wiring errors.
    assert create_app is not None


def run_browser_checks(base_url: str) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page_errors: list[str] = []
        requested_urls: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on("request", lambda request: requested_urls.append(request.url))

        page.goto(base_url, wait_until="domcontentloaded")
        viewport_meta = page.locator('meta[name="viewport"]').get_attribute("content") or ""
        assert "initial-scale=1.0" in viewport_meta, f"Unexpected default mobile scale: {viewport_meta}"
        assert "user-scalable=yes" in viewport_meta, f"Pinch zoom is disabled: {viewport_meta}"
        page.locator("#login-panel").wait_for(state="visible")
        assert page.get_by_role("heading", name="Войти в Family Center").is_visible()
        assert page.locator("#dashboard-content").is_hidden()

        # The theme control is intentionally housed in the authenticated Profile & Settings section.
        page.evaluate("() => localStorage.setItem('fc-v2-section', 'development')")

        page.locator("#login-username").fill(USERNAME)
        page.locator("#login-password").fill(PASSWORD)
        page.locator("#login-submit").click()
        page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        page.locator("#logout-button").wait_for(state="attached")
        page.locator("#english-card").wait_for(state="hidden")
        page.locator("#today-priority-list").wait_for(state="attached")
        page.locator("#tasks-card").wait_for(state="visible")
        assert any("/assets/v2/english_loader.js" in url for url in requested_urls)
        # Idle prefetch may download assets, but must not execute the English bundle before opening it.
        assert page.locator('script[data-fc-english-module="true"]').count() == 0

        page.locator('[data-section-target="development"]').click()
        page.locator(".fc-settings-card details.fc-meal-tools summary").click()
        page.locator("#logout-button").wait_for(state="visible")
        page.locator("#theme-toggle").click()
        assert page.locator("html").get_attribute("data-theme") == "light"
        page.locator('[data-section-target="today"]').click()

        # Exercise a real write through the browser UI, then verify the refreshed snapshot.
        task_title = "V2 browser smoke task"
        task_form = page.locator("#quick-task-form")
        task_form.locator('input[name="title"]').fill(task_title)
        task_form.locator('button[type="submit"]').click()
        page.locator("#tasks-list").get_by_text(task_title, exact=True).wait_for(timeout=10000)

        # A section is intentionally visible only after its navigation destination is selected.
        page.locator('[data-section-target="shopping"]').click()
        page.locator("#shopping-list").wait_for(state="visible")
        # Shopping has explicit list/menu tabs; select Menu before asserting its panel is visible.
        page.locator('[data-shopping-tab="menu"]').click()
        page.locator("#meals-card").wait_for(state="visible")
        page.get_by_role("button", name="Рецепты и история").click()
        page.locator("#shopping-recipes-archive").wait_for(state="visible")
        # Verify recipe creation opens, saves, closes, and leaves the rest of the UI interactive.
        recipe_title = "V2 browser smoke recipe"
        page.locator("#recipe-create-open").click()
        recipe_dialog = page.locator("#recipe-editor-dialog")
        recipe_dialog.wait_for(state="visible")
        recipe_form = page.locator("#quick-recipe-form")
        recipe_form.locator('input[name="title"]').fill(recipe_title)
        recipe_form.locator('textarea[name="ingredients"]').fill("Тестовые ингредиенты")
        recipe_form.locator('button[type="submit"]').click()
        recipe_dialog.wait_for(state="hidden", timeout=10000)
        page.locator("#recipe-list").get_by_text(recipe_title, exact=True).wait_for(timeout=10000)
        page.locator('[data-shopping-tab="list"]').click()
        page.locator("#shopping-card").wait_for(state="visible")
        page.locator("#shopping-card").wait_for(state="visible")
        assert page.locator("#finance-card").is_hidden()
        page.locator('[data-section-target="finance"]').click()
        page.locator("#finance-card").wait_for(state="visible")
        assert page.locator("#shopping-card").is_hidden()

        # The selected section must survive a full page reload and session restoration.
        page.reload(wait_until="domcontentloaded")
        page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        page.locator("#finance-card").wait_for(state="visible", timeout=10000)
        assert page.locator("#shopping-card").is_hidden()
        page.locator("#finance-period-close").click()
        close_wizard = page.locator("#finance-close-wizard-dialog")
        close_wizard.wait_for(state="visible", timeout=10000)
        assert "Закрытие месяца и распределение остатков" in close_wizard.inner_text()
        page.locator("#finance-close-wizard-submit").click()
        close_wizard.wait_for(state="hidden", timeout=10000)
        page.locator("#finance-close-snapshot").wait_for(state="visible", timeout=10000)
        assert "Итоги последнего закрытия" in page.locator("#finance-close-snapshot").inner_text()
        page.on("dialog", lambda dialog: dialog.accept())
        page.locator("#finance-period-reopen").click()
        page.locator("#finance-period-reopen").wait_for(state="hidden", timeout=10000)
        assert "открыт" in page.locator("#finance-period").inner_text()

        page.locator('[data-section-target="family"]').click()
        page.locator("#birthdays-card").wait_for(state="visible")
        page.locator("#finance-card").wait_for(state="hidden", timeout=10000)
        page.locator('[data-section-target="development"]').click()
        page.locator("#health-card").wait_for(state="visible")

        # Health records are editable through the compact family dashboard card.
        health_form = page.locator("#health-form")
        health_form.evaluate("(node) => { node.closest('details').open = true }")
        health_form.locator('input[name="member_name"]').fill("Тестовый ребёнок")
        health_form.locator('select[name="record_type"]').select_option("vaccination")
        health_form.locator('input[name="title"]').fill("Тестовая прививка")
        health_form.locator('input[name="event_date"]').fill("2027-01-20")
        health_form.locator('input[name="reminder_date"]').fill("2027-01-15")
        health_form.locator('input[name="is_shared"]').check()
        health_form.locator("button[type=submit]").click()
        page.locator("#health-list").get_by_text("Тестовая прививка", exact=True).wait_for(timeout=10000)
        health_records = page.evaluate(
            "() => fetch('/api/v2/health/records').then(response => response.json())"
        )
        assert any(item["title"] == "Тестовая прививка" for item in health_records["items"])

        # Home inventory belongs to Family; navigate before opening its collapsed form.
        page.locator('[data-section-target="family"]').click()
        page.locator("#storage-card").wait_for(state="visible", timeout=10000)
        # The home inventory supports a searchable shared item and warranty metadata.
        home_form = page.locator("#home-form")
        home_form.evaluate("(node) => { node.closest('details').open = true }")
        home_form.locator('input[name="item_name"]').fill("Тестовый пылесос")
        home_form.locator('input[name="category"]').fill("Техника")
        home_form.locator('input[name="room"]').fill("Кладовая")
        home_form.locator('input[name="storage_location"]').fill("Верхняя полка")
        home_form.locator('input[name="warranty_until"]').fill("2027-01-20")
        home_form.locator('input[name="is_shared"]').check()
        home_form.locator("button[type=submit]").click()
        page.locator("#home-list").get_by_text("Тестовый пылесос", exact=True).wait_for(timeout=10000)
        page.locator("#home-search").fill("Кладовая")
        page.locator("#home-list").get_by_text("Тестовый пылесос", exact=True).wait_for(timeout=10000)
        assert page.locator("#home-list").get_by_text("Тестовый пылесос", exact=True).count() == 1

        # English: beginner path, five-word lesson, placement transition, dictionary and games.
        page.locator('[data-section-target="development"]').click()
        page.locator("#english-open").click()
        page.locator("#english-app").wait_for(state="visible")
        page.locator("#english-onboarding").wait_for(state="visible")
        page.locator("#english-start-zero").click()
        assert page.locator("#english-lesson-words .fc-english-lesson-word").count() == 5
        assert page.locator("#english-lesson-exercises .fc-english-lesson-exercise").count() == 5
        page.evaluate("""() => {
          document.querySelectorAll('#english-lesson-exercises .fc-english-lesson-exercise').forEach((group, index) => {
            const wordId = document.querySelectorAll('#english-lesson-words .fc-english-lesson-word')[index].dataset.wordId;
            group.querySelector('[data-lesson-answer="' + wordId + '"]').click();
          });
        }""")
        page.locator("#english-lesson-complete").click()
        page.locator("#english-hub-back").click()
        page.locator('[data-english-hub-target="stats"]').click()
        page.locator("#english-change-level").click()
        page.locator("#english-start-test").click()
        for question_number in range(16):
            page.locator("#english-answers button").first.click()
            page.locator("#english-test-next").click()
        page.locator("#english-placement-result").wait_for(state="visible")
        assert "A1" in page.locator("#english-result-title").inner_text()
        page.locator("#english-result-start").click()
        assert "A1" in page.locator("#english-lesson-level").inner_text()
        assert "Урок 1" in page.locator("#english-lesson-level").inner_text()
        placement_state = page.evaluate(
            "(key) => JSON.parse(localStorage.getItem(key) || '{}')",
            "fc-v2-english-progress-v3:" + str(page.evaluate("() => fetch('/api/v2/auth/me').then(r => r.json()).then(d => d.user.id)")),
        )
        assert "A0" in placement_state.get("completedLevels", [])
        assert len(placement_state.get("known", [])) >= 26

        page.locator("#english-hub-back").click()
        page.locator('[data-english-hub-target="words"]').click()
        page.locator("#english-word-favorite").click()
        page.locator("#english-hub-back").click()
        page.locator('[data-english-hub-target="games"]').click()
        assert page.locator("#english-pairs-grid [data-pair-index]").count() == 8
        page.locator('[data-english-game="builder"]').click()
        assert page.locator("#english-game-stage [data-builder-index]").count() >= 3
        page.locator('[data-english-game="sprint"]').click()
        page.locator('[data-game-action="sprint-start"]').click()
        assert page.locator("#english-sprint-timer").inner_text().endswith("сек.")
        page.locator("#english-hub-back").click()
        page.locator('[data-english-hub-target="stats"]').click()
        assert int(page.locator("#english-stat-words").inner_text()) >= 26

        # Full assessment lifecycle: answer all 20 questions, persist errors, retry one correctly.
        # The exam lives inside the Learn view; opening its details element is not enough
        # while the parent tab is hidden.
        page.locator("#english-hub-back").click()
        page.locator('[data-english-hub-target="learn"]').click()
        assessment = page.locator("#english-level-assessment")
        assessment.evaluate("(node) => { node.open = true }")
        page.locator("#english-assessment-start").click()
        page.locator("#english-assessment-session").wait_for(state="visible")
        for question_number in range(20):
            answers = page.locator("#english-assessment-answers button")
            assert answers.count() >= 2, f"Assessment question {question_number + 1} has no answer choices"
            answers.nth(0).click()
            page.locator("#english-assessment-feedback").wait_for()
            page.locator("#english-assessment-next").click()
        page.locator("#english-assessment-result").wait_for(state="visible")
        profile_id = page.evaluate(
            "() => fetch('/api/v2/auth/me', {credentials: 'same-origin'}).then(r => r.json()).then(d => d.user.id)"
        )
        assessment_key = f"fc-v2-english-assessments:{profile_id}"
        exam_state = page.evaluate(
            "(key) => JSON.parse(localStorage.getItem(key) || '{}')", assessment_key
        )
        assert exam_state.get("attempts") == 1, f"Assessment attempt was not persisted: {exam_state}"
        assert exam_state.get("history") and exam_state["history"][-1]["total"] == 20
        assert exam_state.get("mistakes"), "The assessment did not retain any incorrect answers"

        page.locator("#english-assessment-retry").click()
        page.locator("#english-assessment-session").wait_for(state="visible")
        retry_prompt = page.locator("#english-assessment-question").inner_text()
        correct_index = page.evaluate(
            """({key, prompt}) => {
                const state = JSON.parse(localStorage.getItem(key) || '{}');
                const mistake = (state.mistakes || []).find(item => item.prompt === prompt);
                return mistake ? mistake.correctIndex : null;
            }""",
            {"key": assessment_key, "prompt": retry_prompt},
        )
        assert isinstance(correct_index, int), f"Retry question was not linked to its saved error: {retry_prompt}"
        page.locator("#english-assessment-answers button").nth(correct_index).click()
        assert page.locator("#english-assessment-feedback").inner_text().startswith("Верно.")
        page.locator("#english-assessment-next").click()
        page.wait_for_function(
            """({key, prompt}) => {
                const state = JSON.parse(localStorage.getItem(key) || '{}');
                return !(state.mistakes || []).some(item => item.prompt === prompt);
            }""",
            arg={"key": assessment_key, "prompt": retry_prompt},
        )

        # A reload must preserve the course level and exam history for the same profile.
        page.reload(wait_until="domcontentloaded")
        page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        page.locator('[data-section-target="development"]').click()
        page.locator("#english-open").click()
        page.locator("#english-app").wait_for(state="visible")
        page.locator("#english-current-level").wait_for(state="visible")
        page.wait_for_function(
            "() => document.querySelector('#english-current-level')?.textContent.includes('A1')",
            timeout=10000,
        )
        restored_level_label = page.locator("#english-current-level").inner_text()
        assert "A1" in restored_level_label, (
            f"English level was not restored after reload: {restored_level_label}"
        )
        page.locator('[data-english-hub-target="stats"]').click()
        restored_exam = page.evaluate(
            "(key) => JSON.parse(localStorage.getItem(key) || '{}')", assessment_key
        )
        assert restored_exam.get("attempts") == 1 and restored_exam.get("history"), (
            "Exam history did not survive a full page reload"
        )
        page.locator("#english-sync-status").wait_for(state="visible")
        page.wait_for_function(
            "() => document.querySelector('#english-sync-status').textContent.includes('Синхронизировано между устройствами')",
            timeout=15000,
        )
        server_progress = page.evaluate(
            "() => fetch('/api/v2/english/progress', {credentials:'same-origin'}).then(r => r.json())"
        )
        assert assessment_key in server_progress.get("records", {}), "Assessment progress did not reach the server"
        assert server_progress.get("revision", 0) >= 1

        # A second isolated browser context must pull the same account's server progress.
        second_context = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=3,
        )
        second_page = second_context.new_page()
        second_page.goto(base_url, wait_until="domcontentloaded")
        second_page.locator("#login-panel").wait_for(state="visible")
        second_page.locator("#login-username").fill(USERNAME)
        second_page.locator("#login-password").fill(PASSWORD)
        second_page.locator("#login-submit").click()
        second_page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        second_page.locator('[data-section-target="development"]').click()
        second_page.locator("#english-open").click()
        second_page.locator("#english-app").wait_for(state="visible")
        # The sync status is mounted with the course but can be visually collapsed
        # by the mobile panel layout; the durable assertion is the synced local state below.
        second_page.locator("#english-sync-status").wait_for(state="attached")
        second_page.wait_for_function(
            """(key) => {
                const state = JSON.parse(localStorage.getItem(key) || '{}');
                return state.attempts === 1 && Array.isArray(state.history) && state.history.length > 0;
            }""",
            arg=assessment_key,
            timeout=20000,
        )
        # Server merge can reload the second page once it pulls remote progress.
        # Re-open the course after that reload before switching to statistics.
        if second_page.locator("#english-app").is_hidden():
            second_page.locator('[data-section-target="development"]').click()
            second_page.locator("#english-open").click()
            second_page.locator("#english-app").wait_for(state="visible", timeout=10000)
        second_page.locator('[data-english-hub-target="stats"]').click()
        assert second_page.locator("#english-stat-words").is_visible()
        second_context.close()

        # A2: verify listening content is present and writing drafts are saved per profile.
        page.locator("#english-change-level").click()
        manual_level = page.locator(".fc-english-manual")
        manual_level.evaluate("(node) => { node.open = true }")
        page.locator("#english-manual-level").wait_for(state="visible")
        page.locator("#english-manual-level").select_option("A2")
        page.locator("#english-set-level").click()
        page.locator("#english-current-level").wait_for()
        assert "A2" in page.locator("#english-current-level").inner_text()
        a2_panel = page.locator(".fc-english-practice").first
        a2_panel.wait_for(state="visible", timeout=5000)
        a2_panel.evaluate("(node) => { node.open = true }")
        a2_panel.locator('[data-practice-mode="listening"]').click()
        a2_panel.locator("[data-practice-play]").wait_for(state="visible")
        assert a2_panel.locator("[data-practice-title]").inner_text().strip()
        a2_panel.locator('[data-practice-mode="writing"]').click()
        page.locator("#english-a2-writing-draft").fill(
            "Today I want to describe my family. We live in a comfortable home. "
            "I usually prepare breakfast and help my children. In the evening we read books together."
        )
        a2_panel.locator("[data-practice-save]").click()
        a2_panel.locator("[data-practice-feedback]").get_by_text("Черновик сохранён").wait_for()
        a2_drafts = page.evaluate(
            """(prefix) => Object.keys(localStorage).filter(key => key.startsWith(prefix))""",
            f"fc-v2-english-writing-a2:{profile_id}:",
        )
        assert a2_drafts, "A2 writing draft was not saved for the active profile"

        # The A2 exam bank must also assemble the full vocabulary + grammar assessment.
        page.locator('[data-english-tab="learn"]').click()
        a2_assessment = page.locator("#english-level-assessment")
        a2_assessment.evaluate("(node) => { node.open = true }")
        page.locator("#english-assessment-start").click()
        assert "20" in page.locator("#english-assessment-progress").inner_text(), (
            "A2 exam bank did not produce the expected 20 questions"
        )
        assert page.locator("#english-assessment-answers button").count() >= 2
        page.locator('[data-english-tab="stats"]').click()

        # B1: exercise reading, listening, speaking and writing entry points.
        page.locator("#english-change-level").click()
        manual_level = page.locator(".fc-english-manual")
        manual_level.evaluate("(node) => { node.open = true }")
        page.locator("#english-manual-level").wait_for(state="visible")
        page.locator("#english-manual-level").select_option("B1")
        page.locator("#english-set-level").click()
        assert "B1" in page.locator("#english-current-level").inner_text()
        advanced_panel = page.locator(".fc-english-practice").last
        advanced_panel.wait_for(state="visible", timeout=5000)
        advanced_panel.evaluate("(node) => { node.open = true }")
        advanced_panel.locator('[data-lp-mode="reading"]').click()
        advanced_panel.locator("[data-lp-content]").wait_for(state="visible")
        assert advanced_panel.locator("[data-lp-content]").inner_text().strip()
        assert advanced_panel.locator("[data-lp-answers] button").count() > 0
        advanced_panel.locator("[data-lp-answers] button").first.click()
        assert advanced_panel.locator("[data-lp-feedback]").inner_text().strip()
        advanced_panel.locator('[data-lp-mode="listening"]').click()
        advanced_panel.locator("[data-lp-play]").wait_for(state="visible")
        advanced_panel.locator('[data-lp-mode="speaking"]').click()
        advanced_panel.locator("[data-lp-content]").wait_for(state="visible")
        advanced_panel.locator('[data-lp-mode="writing"]').click()
        page.locator("#english-practice-draft").fill(
            "I would like to improve my English because it helps me communicate with people. "
            "I plan to study every day and practise listening, reading and speaking."
        )
        advanced_panel.locator("[data-lp-save]").click()
        advanced_panel.locator("[data-lp-feedback]").get_by_text("Черновик сохранён").wait_for()
        advanced_drafts = page.evaluate(
            """(prefix) => Object.keys(localStorage).filter(key => key.startsWith(prefix))""",
            f"fc-v2-english-practice-skills:{profile_id}:B1:",
        )
        assert advanced_drafts, "B1 writing draft was not saved for the active profile"

        # The statistics view must aggregate all four skills for the active profile.
        page.locator('[data-english-tab="stats"]').click()
        skill_stats = page.locator("#english-stat-skills").inner_text()
        for skill_label in ("Чтение:", "Аудирование:", "Речь:", "Письмо:"):
            assert skill_label in skill_stats, (
                f"Per-skill statistics omitted {skill_label}: {skill_stats}"
            )
        assert "черновиков" in skill_stats, (
            f"Writing statistics must count drafts, not mark them as correct answers: {skill_stats}"
        )

        # The adaptive plan is rendered in the learning tab, not the statistics tab.
        page.locator('[data-english-tab="learn"]').click()
        page.locator("#english-smart-plan-title").wait_for(state="visible", timeout=5000)
        assert page.locator("[data-smart-plan-open]").is_enabled()

        # Verify that every advanced level builds a complete 20-question exam bank.
        for level in ("B1", "B2", "C1", "C2"):
            page.locator('[data-english-tab="stats"]').click()
            if level != "B1":
                page.locator("#english-change-level").click()
                manual_level = page.locator(".fc-english-manual")
                manual_level.evaluate("(node) => { node.open = true }")
                page.locator("#english-manual-level").wait_for(state="visible")
                page.locator("#english-manual-level").select_option(level)
                page.locator("#english-set-level").click()
                assert level in page.locator("#english-current-level").inner_text()
            page.locator('[data-english-tab="learn"]').click()
            level_assessment = page.locator("#english-level-assessment")
            level_assessment.evaluate("(node) => { node.open = true }")
            page.locator("#english-assessment-start").click()
            progress_label = page.locator("#english-assessment-progress").inner_text()
            assert "20" in progress_label, f"{level} exam bank is incomplete: {progress_label}"
            assert page.locator("#english-assessment-answers button").count() >= 2, (
                f"{level} exam did not render answer choices"
            )

        print("English browser checks passed: A1-C2 20-question exams, error recovery, persistence, A2/B1 four skills.")
        page.locator("#english-close").click()
        page.locator('[data-section-target="today"]').click()
        assert page.locator("#english-app").is_hidden()
        assert page.locator("#english-card").is_hidden()
        page.locator('[data-section-target="development"]').click()
        page.locator("#english-card").wait_for(state="visible")
        page.locator('[data-section-target="today"]').click()
        page.locator("#tasks-card").wait_for(state="visible")

        # Verify the same authenticated UI remains usable at a narrow iPhone-like width.
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(150)
        mobile_layout = page.evaluate(
            "() => ({width: innerWidth, scrollWidth: document.documentElement.scrollWidth, "
            "navVisible: getComputedStyle(document.querySelector('.fc-bottom-nav')).display !== 'none'})"
        )
        assert mobile_layout["scrollWidth"] <= mobile_layout["width"] + 1, (
            f"V2 dashboard overflows horizontally on mobile: {mobile_layout}"
        )
        assert mobile_layout["navVisible"], "Mobile bottom navigation is not visible"

        # Exercise the completed English course on a narrow mobile viewport.
        page.locator('[data-section-target="development"]').click()
        page.locator("#english-card").wait_for(state="visible")
        page.locator("#english-open").click()
        page.locator("#english-app").wait_for(state="visible", timeout=20000)
        page.locator('[data-english-hub-target="stats"]').click()
        page.locator("#english-change-level").click()
        manual_level = page.locator(".fc-english-manual")
        manual_level.evaluate("(node) => { node.open = true }")
        page.locator("#english-manual-level").select_option("A2")
        page.locator("#english-set-level").click()
        assert "A2" in page.locator("#english-current-level").inner_text()
        # Selecting a manual level opens the first lesson directly; the hub tile is not visible here.
        page.locator("#english-lesson").wait_for(state="visible")
        assert page.locator("#english-lesson-words .fc-english-lesson-word").count() == 5
        assert page.locator("#english-lesson-exercises .fc-english-lesson-exercise").count() == 5
        page.evaluate("""() => {
          document.querySelectorAll('#english-lesson-exercises .fc-english-lesson-exercise').forEach((group, index) => {
            const wordId = document.querySelectorAll('#english-lesson-words .fc-english-lesson-word')[index].dataset.wordId;
            const answer = group.querySelector('[data-lesson-answer="' + wordId + '"]');
            if (answer) answer.click();
          });
        }""")
        assert page.locator("#english-lesson-complete").is_enabled()
        page.locator("#english-lesson-complete").click()
        page.locator("#english-lesson-progress").wait_for()

        page.locator('[data-english-tab="games"]').click()
        assert page.locator("#english-pairs-grid [data-pair-index]").count() == 8
        page.locator('[data-english-game="builder"]').click()
        assert page.locator("#english-game-stage [data-builder-index]").count() >= 3
        page.locator('[data-english-game="sprint"]').click()
        page.locator('[data-game-action="sprint-start"]').click()
        assert page.locator("#english-sprint-timer").inner_text().endswith("сек.")
        page.locator('[data-english-game="pairs"]').click()

        page.locator("#english-hub-back").click()
        page.locator('#english-hub [data-english-hub-target="reading"]').click()
        page.locator('[data-read-word="project"]').click()
        page.locator("#english-reading-save").click()
        assert "Сохранено" in page.locator("#english-reading-save").inner_text()
        assert page.locator("#english-reading-dictionary-list").get_by_text("project", exact=False).is_visible()

        page.locator("#english-close").click()
        page.locator('[data-section-target="today"]').click()
        insights = page.locator("#fc-daily-insights-list")
        if insights.count():
            assert "Английский" not in insights.inner_text(), "English must not appear in the Today upcoming plan"

        # The access editor lives in the Family section; activate that panel
        # before opening its disclosure element.
        page.locator('[data-section-target="family"]').click()
        # Exercise the owner-facing ACL editor: update, revoke, and reactivate
        # the same participant without creating duplicate membership rows.
        access_details = page.locator("#workspace-access-details")
        access_details.evaluate("(node) => { node.open = true }")
        access_row = page.locator("#workspace-access-members .fc-data-row").first
        access_row.wait_for(state="visible", timeout=10000)
        access_row.locator('input[name="can_finance"]').check()
        access_row.get_by_role("button", name="Сохранить права").click()
        page.wait_for_function("""async () => {
          const response = await fetch('/api/v2/workspaces', {credentials:'same-origin'});
          const data = await response.json();
          const member = data.members.find(item => item.username === 'v2-browser-guest');
          return Boolean(member && member.can_finance === true);
        }""")
        updated_access = page.evaluate(
            """() => fetch('/api/v2/workspaces', {credentials:'same-origin'})
                .then(response => response.json())
                .then(data => data.members.find(member => member.username === 'v2-browser-guest'))"""
        )
        assert updated_access and updated_access["can_finance"] is True

        # Restore the original denied finance permission before the guest-side
        # visibility assertions later in this smoke scenario.
        access_row = page.locator("#workspace-access-members .fc-data-row").first
        access_row.locator('input[name="can_finance"]').uncheck()
        access_row.get_by_role("button", name="Сохранить права").click()
        page.wait_for_function("""async () => {
          const response = await fetch('/api/v2/workspaces', {credentials:'same-origin'});
          const data = await response.json();
          const member = data.members.find(item => item.username === 'v2-browser-guest');
          return Boolean(member && member.can_finance === false);
        }""")
        reset_access = page.evaluate(
            """() => fetch('/api/v2/workspaces', {credentials:'same-origin'})
                .then(response => response.json())
                .then(data => data.members.find(member => member.username === 'v2-browser-guest'))"""
        )
        assert reset_access and reset_access["can_finance"] is False

        access_row = page.locator("#workspace-access-members .fc-data-row").first
        access_row.get_by_role("button", name="Отозвать доступ").click()
        page.wait_for_function("""async () => {
          const response = await fetch('/api/v2/workspaces', {credentials:'same-origin'});
          const data = await response.json();
          const member = data.members.find(item => item.username === 'v2-browser-guest');
          return Boolean(member && member.is_active === false);
        }""")
        revoked_access = page.evaluate(
            """() => fetch('/api/v2/workspaces', {credentials:'same-origin'})
                .then(response => response.json())
                .then(data => data.members.find(member => member.username === 'v2-browser-guest'))"""
        )
        assert revoked_access and revoked_access["is_active"] is False

        access_row = page.locator("#workspace-access-members .fc-data-row").first
        restore_button = access_row.get_by_role("button", name="Сохранить и восстановить доступ")
        restore_button.scroll_into_view_if_needed()
        restore_button.click(force=True)
        page.wait_for_function("""async () => {
          const response = await fetch('/api/v2/workspaces', {credentials:'same-origin'});
          const data = await response.json();
          const member = data.members.find(item => item.username === 'v2-browser-guest');
          return Boolean(member && member.is_active === true);
        }""")
        restored_access = page.evaluate(
            """() => fetch('/api/v2/workspaces', {credentials:'same-origin'})
                .then(response => response.json())
                .then(data => data.members.find(member => member.username === 'v2-browser-guest'))"""
        )
        assert restored_access and restored_access["is_active"] is True
        assert restored_access["can_shopping"] is True and restored_access["can_home"] is True
        assert restored_access["can_finance"] is False

        page.locator("#logout-button").click()
        page.locator("#login-panel").wait_for(state="visible", timeout=10000)
        assert page.locator("#dashboard-content").is_hidden()
        auth_status = page.evaluate(
            "() => fetch('/api/v2/auth/me', {credentials: 'same-origin'}).then(response => response.status)"
        )
        assert auth_status == 401, f"Logout did not revoke the browser session: {auth_status}"

        # A real invited member must see only modules granted by the selected workspace ACL.
        page.locator("#login-username").fill("v2-browser-guest")
        page.locator("#login-password").fill(PASSWORD)
        page.locator("#login-submit").click()
        page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        workspace_switch = page.locator("#workspace-switch")
        workspace_switch.wait_for(state="visible", timeout=10000)
        owner_workspace_id = workspace_switch.locator("option").evaluate_all(
            "(options) => options.find(option => option.value)?.value || ''"
        )
        assert owner_workspace_id, "Invited workspace was not offered in the workspace selector"
        workspace_switch.select_option(owner_workspace_id)
        assert page.locator('[data-section-target="shopping"]').is_visible()
        assert page.locator('[data-section-target="finance"]').is_hidden()
        assert page.locator('[data-section-target="family"]').is_visible()
        # Check each permitted section while it is active; inactive sections are
        # hidden by navigation independently of the ACL.
        page.locator('[data-section-target="shopping"]').click()
        page.locator("#shopping-card").wait_for(state="visible", timeout=10000)
        page.get_by_role("button", name="Рецепты и история").click()
        page.locator('[data-section-target="family"]').click()
        page.locator("#storage-card").wait_for(state="visible", timeout=10000)
        for denied_id in (
            "finance-card", "tasks-card", "calendar-card", "vehicle-card",
            "health-card", "medication-card", "family-chat-card",
            "workspace-access-details",
        ):
            assert page.locator("#" + denied_id).is_hidden(), (
                f"Guest without permission can see #{denied_id}"
            )
        # Switching tabs and reloading must not resurrect a denied section.
        page.locator('[data-section-target="shopping"]').click()
        page.get_by_role("button", name="Рецепты и история").click()
        page.reload(wait_until="domcontentloaded")
        page.locator("#dashboard-content").wait_for(state="visible", timeout=15000)
        assert page.locator("#workspace-switch").input_value() != ""
        assert page.locator('[data-section-target="finance"]').is_hidden()
        assert page.locator("#finance-card").is_hidden()
        assert page.locator("#tasks-card").is_hidden()
        assert page.locator('[data-section-target="shopping"]').is_visible()
        assert not page_errors, f"Uncaught browser errors: {page_errors}"
        browser.close()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="family-center-v2-browser-") as directory:
        database_path = Path(directory) / "v2-browser.sqlite3"
        database_url = f"sqlite:///{database_path.as_posix()}"
        environment = os.environ.copy()
        environment.update(
            {
                "FC_ENV": "test",
                "FC_DATABASE_URL": database_url,
                "FC_SESSION_SECRET": "v2-browser-ci-session-secret-at-least-32-bytes",
                "FC_TIMEZONE": "Europe/Moscow",
                "FC_COOKIE_SECURE": "0",
            }
        )
        # Ensure module-level app configuration also points only at the temporary database.
        os.environ.update(environment)
        prepare_database(database_url)
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        with open(os.devnull, "w", encoding="utf-8") as sink:
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.v2.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--log-level",
                    "warning",
                ],
                cwd=ROOT,
                env=environment,
                stdout=sink,
                stderr=subprocess.STDOUT,
            )
            try:
                wait_for_server(f"{base_url}/healthz", server)
                run_browser_checks(base_url)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
    print("V2 Chromium browser smoke tests passed (login, task write, English course, mobile layout, logout).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
