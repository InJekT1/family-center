import unittest
from pathlib import Path


class V2ShoppingUiAssetTests(unittest.TestCase):
    def test_purchase_history_supports_restore_and_repeat_as_separate_actions(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('textContent = "Вернуть"', script)
        self.assertIn('textContent = "Повторить"', script)
        self.assertIn('/api/v2/shopping/items/history/repeat', script)
        self.assertIn("Копия добавлена в текущий список покупок.", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-store", script)
        self.assertIn("Повторить покупки магазина", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-latest-store", script)
        self.assertIn("Повторить последний чек", script)
        self.assertIn("/api/v2/shopping/items/history/repeat-date", script)
        self.assertIn("Повторить чек за дату", script)
        self.assertIn("latest_purchase_at", script)
        self.assertIn("latest_purchase_count", script)
        self.assertIn("Повторить выбранные (", script)
        self.assertIn("selectedHistoryIds", script)
        self.assertIn("item_ids: [...selectedHistoryIds]", script)

    def test_shopping_workspace_has_three_persistent_views_and_mobile_layout(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")

        self.assertIn('id="shopping-workspace" data-section="shopping"', template)
        self.assertIn('data-shopping-tab="list"', template)
        self.assertIn('data-shopping-tab="menu"', template)
        self.assertIn('data-shopping-tab="archive"', template)
        self.assertIn('select name="store_name"', template)
        self.assertIn('fc-v2-shopping-tab', script)
        self.assertIn('setShoppingTab', script)
        self.assertIn('@media (max-width: 768px)', styles)
        self.assertIn('.fc-app { padding-bottom: calc(90px + env(safe-area-inset-bottom)); }', styles)
        self.assertIn(':root[data-theme="light"]', styles)
        self.assertIn('--fc-bg: #101318', styles)


    def test_shopping_edit_and_checkout_sheets_use_existing_family_apis(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")
        self.assertIn('id="shopping-item-dialog"', template)
        self.assertIn('name="quantity"', template)
        self.assertIn('id="shopping-checkout-dialog"', template)
        self.assertIn('name="receipt_total"', template)
        self.assertIn('/api/v2/shopping/items/" + id', script)
        self.assertIn('/api/v2/finance/transactions', script)
        self.assertIn('/api/v2/shopping/items/checkout', script)
        self.assertIn('/api/v2/shopping/items/receipts?limit=50', script)
        self.assertIn('shopping-receipt-dialog', template)
        self.assertIn('shopping-receipts-toggle', template)
        self.assertIn('.fc-shopping-dialog::backdrop', styles)
        self.assertIn('var(--fc-surface)', styles)


    def test_recipe_editor_is_a_theme_aware_modal(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="recipe-editor-dialog"', template)
        self.assertIn('id="recipe-create-open"', template)
        self.assertIn('id="quick-recipe-form"', template)
        self.assertIn('id="recipe-form-error"', template)
        self.assertLess(template.index('id="recipe-create-open"'), template.index('id="recipe-editor-dialog"'))
        self.assertIn('recipe-form-error', script)
        self.assertIn('if (editorDialog && typeof editorDialog.close === "function") editorDialog.close();', script)
        self.assertIn('editorDialog.removeAttribute("open")', script)
        self.assertIn('document.body.append(dialog)', script)
        self.assertIn('document.getElementById("recipe-create-open")?.addEventListener', script)
        self.assertIn('recipe-detail-dialog', template)
        self.assertIn('selected_ingredients: selected', script)
        self.assertIn('weekly-ingredients-dialog', template)



    def test_shopping_rows_use_one_checkbox_for_buying_and_batch_selection(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('checkbox.checked = shoppingSelectionMode ? selectedShoppingIds.has(item.id) : Boolean(item.is_purchased)', script)
        self.assertIn('row.append(checkbox, copy, edit);', script)
        self.assertNotIn('row.append(selection, checkbox, copy, edit);', script)

    def test_product_autocomplete_and_store_manager_are_present(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")

        self.assertIn('id="shopping-stores-manage"', template)
        self.assertIn('id="shopping-stores-dialog"', template)
        self.assertIn('id="shopping-store-create-form"', template)
        self.assertIn('id="shopping-product-suggestions"', template)
        self.assertIn('autocomplete="off"', template)
        self.assertIn('/api/v2/shopping/items/suggestions?q=', script)
        self.assertIn('/api/v2/shopping/items/stores/', script)
        self.assertIn('body: JSON.stringify({ name: input.value })', script)
        self.assertIn('fc-product-suggestion', script)
        self.assertIn('fc-shopping-store-row', script)
        self.assertIn('.fc-product-suggestions', styles)
        self.assertIn('.fc-shopping-store-row', styles)

    def test_personal_mode_disables_family_budget_and_recipe_sharing(self):
        script = (Path(__file__).resolve().parents[1] / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('form.elements.add_to_budget.disabled = !hasFamilyBudget', script)
        self.assertIn('form.elements.is_shared.disabled = !hasFamily', script)
        self.assertIn('form.elements.is_shared.checked = hasFamily', script)



    def test_shopping_entry_keeps_store_and_focus_after_each_addition(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('value="__manage_stores__"', template)
        self.assertIn("Добавить / изменить магазины", template)
        self.assertIn("quickStorePicker.value !== \"__manage_stores__\"", script)
        self.assertIn("await addShoppingProduct(name, \"\")", script)
        self.assertIn("clearProductEntry();", script)
        self.assertIn('productInput?.focus({ preventScroll: true })', script)
        self.assertIn('button[type="submit"]', script)

    def test_voice_capture_shows_live_transcript_meter_and_stop_control(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")
        for marker in ('id="shopping-voice-panel"', 'id="shopping-voice-stop"',
                       'id="shopping-voice-transcript"', 'id="shopping-voice-meter"'):
            self.assertIn(marker, template)
        self.assertIn("recognition.interimResults = true", script)
        self.assertIn("recognition.continuous = true", script)
        self.assertIn("activeRecognition.stop()", script)
        self.assertIn("navigator.mediaDevices.getUserMedia", script)
        self.assertIn(r".split(/[,;\n]+|\s+и\s+/i)", script)
        self.assertIn(".fc-shopping-voice-meter", styles)

    def test_checked_items_can_be_checked_out_and_cart_can_be_cleared_selectively(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="shopping-select-all"', template)
        self.assertIn('id="shopping-delete-selected"', template)
        self.assertNotIn('id="shopping-clear-all"', template)
        self.assertIn('id="shopping-selection-toggle"', template)
        self.assertIn('name="item_ids"', template)
        self.assertIn("selectedShoppingIds", script)
        self.assertIn("item_ids: JSON.parse(values.get(\"item_ids\") || \"[]\")", script)
        self.assertIn("checkedForCheckout", script)
        self.assertIn("Закрыть покупку", script)

    def test_trash_menu_supports_selected_and_all_cart_deletion(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('id="shopping-trash-open"', template)
        self.assertIn('id="shopping-trash-select"', template)
        self.assertIn('id="shopping-trash-delete-all"', template)
        self.assertIn('id="shopping-selection-toggle"', template)
        self.assertIn('Удалить всю корзину', template)
        self.assertIn('deleteShoppingItems(ids)', script)

    def test_store_groups_expand_independently_and_sort_by_count(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('activeShoppingStoreGroup', script)
        self.assertIn('aria-expanded', script)
        self.assertIn('groupedShoppingItems', script)
        self.assertIn('Number(b.active_count || 0)', script)
        self.assertIn('Выберите магазин выше, чтобы открыть его список товаров.', script)

    def test_refresh_does_not_reset_section_or_scroll_and_recipe_menu_opens_dialog(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = (root / "static/v2/premium.css").read_text(encoding="utf-8")
        self.assertIn('if (dashboard.hidden) setView(true);', script)
        self.assertNotIn('window.scrollTo({ top: 0, behavior: "smooth" });', script)
        self.assertIn('document.getElementById("meal-slot-dialog").showModal();', script)
        self.assertIn('id="meal-slot-type"', template)
        self.assertIn('id="meal-slot-day"', template)
        self.assertIn('hiddenForm.elements.day_index.value = document.getElementById("meal-slot-day").value;', script)
        self.assertIn('initial-scale=1.0', template)
        self.assertIn('font-size: 16px;', styles)

if __name__ == "__main__":
    unittest.main()
