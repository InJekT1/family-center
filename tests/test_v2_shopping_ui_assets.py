import unittest
from html.parser import HTMLParser
from pathlib import Path

def _read_v2_styles(root):
    css_dir = root / "static/v2/css"
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "today_overrides.css", "shopping.css", "family_finance.css", "english.css"
    ))



class _BalancedMarkupParser(HTMLParser):
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in self.VOID_TAGS:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append((tag, tuple(self.stack[-4:])))
            if tag in self.stack:
                self.stack = self.stack[:len(self.stack) - 1 - self.stack[::-1].index(tag)]
            return
        self.stack.pop()


def _read_v2_scripts(root):
    """Read the modular V2 browser assets as one logical application bundle."""
    return "\\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted((root / "static/v2").glob("*.js"))
    )


class V2ShoppingUiAssetTests(unittest.TestCase):
    def test_archive_uses_receipts_only_and_keeps_repeat_inside_receipt_dialog(self):
        root = Path(__file__).resolve().parents[1]
        script = _read_v2_scripts(root)
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        self.assertIn("/api/v2/shopping/items/receipts?limit=50", script)
        self.assertIn("loadShoppingReceipts", script)
        self.assertIn("shopping-receipts-clear", template)
        self.assertIn("Повторить этот чек", template)
        self.assertNotIn("selectedHistoryIds", script)
        self.assertNotIn("Повторить покупки магазина", script)
        self.assertNotIn("Повторить последний чек", script)
        self.assertNotIn("Повторить чек за дату", script)
        self.assertNotIn("Повторить выбранные (", script)
        self.assertIn("Очистить историю", template)
    def test_shopping_workspace_has_three_persistent_views_and_mobile_layout(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8") + (root / "templates/v2/partials/section_shopping.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)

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
        styles = _read_v2_styles(root)
        self.assertIn('id="shopping-item-dialog"', template)
        self.assertIn('name="quantity"', template)
        self.assertIn('id="shopping-checkout-dialog"', template)
        self.assertIn('name="receipt_total"', template)
        self.assertIn('/api/v2/shopping/items/" + id', script)
        self.assertIn('/api/v2/finance/transactions', script)
        self.assertIn('/api/v2/shopping/items/checkout', script)
        self.assertIn('/api/v2/shopping/items/receipts?limit=50', script)
        self.assertIn('shopping-receipt-dialog', template)
        self.assertIn('shopping-receipts-clear', template)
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
        self.assertIn('row.append(checkbox, copy);', script)
        self.assertIn('fc-shopping-quantity-badge', script)
        self.assertNotIn('row.append(selection, checkbox, copy, edit);', script)

    def test_product_autocomplete_and_store_manager_are_present(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)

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

    def test_personal_mode_keeps_budget_off_and_recipes_private_by_default(self):
        script = _read_v2_scripts(Path(__file__).resolve().parents[1])
        self.assertIn('form.elements.add_to_budget.disabled = false', script)
        self.assertIn('const addToBudget = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name)', script)
        self.assertIn('const hasSharedWorkspace = Boolean(latestDashboardSnapshot?.family?.id || latestDashboardSnapshot?.family?.name)', script)
        self.assertIn('Number(latestDashboardSnapshot?.workspace_member_count || 1) > 1', script)
        self.assertIn('form.elements.is_shared.disabled = false', script)
        self.assertIn('form.elements.is_shared.checked = hasSharedWorkspace', script)



    def test_shopping_entry_keeps_store_and_focus_after_each_addition(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('value="__manage_stores__"', template)
        self.assertIn("Добавить / изменить магазины", template)
        self.assertIn("quickStorePicker.value !== \"__manage_stores__\"", script)
        self.assertIn("await addShoppingProduct(name)", script)
        self.assertIn("const selectedStore = quickStorePicker?.value || \"\"", script)
        self.assertIn("clearProductEntry();", script)
        self.assertIn('productInput?.focus({ preventScroll: true })', script)
        self.assertIn('button[type="submit"]', script)

    def test_voice_capture_shows_live_transcript_meter_and_stop_control(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)
        for marker in ('id="shopping-voice-panel"', 'id="shopping-voice-stop"',
                       'id="shopping-voice-transcript"', 'id="shopping-voice-meter"'):
            self.assertIn(marker, template)
        self.assertIn("recognition.interimResults = true", script)
        self.assertIn("recognition.continuous = true", script)
        self.assertIn("activeRecognition.stop()", script)
        self.assertIn("navigator.mediaDevices.getUserMedia", script)
        self.assertIn("value.split(/\\s+и\\s+/i)", script)
        self.assertIn("normalized.split(/[,;\\n]+/).flatMap(splitAtConjunctions)", script)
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

    def test_store_groups_render_all_products_open_and_without_duplicates(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('const groupedStores = new Map();', script)
        self.assertIn('const visibleShoppingItems = orderedStoreGroups.flatMap(([, items]) => items);', script)
        self.assertIn('pendingCount = items.filter((item) => !item.is_purchased).length', script)
        self.assertIn('expandedShoppingStores.has(storeName)', script)
        self.assertNotIn('Выберите магазин выше, чтобы открыть его список товаров.', script)
        self.assertNotIn('activeShoppingStoreGroup ? filteredShoppingItems', script)


    def test_voice_dictation_splits_words_when_safari_omits_punctuation(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('const splitDictatedProducts = (phrase) => {', script)
        self.assertIn("const explicitParts = normalized.split(/[,;\\n]+/).flatMap(splitAtConjunctions)", script)
        self.assertIn('const connectors = new Set(["без", "с", "со", "для", "из", "от", "до", "на", "в", "во", "к", "по", "под", "над", "при"])', script)
        self.assertIn('explicitParts.flatMap((part) => splitWordsSmartly(part))', script)

    def test_mobile_shopping_and_recipe_archive_are_compact_and_not_duplicated(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)

        self.assertIn("@media (max-width: 768px) {\n  .fc-heading { display: none !important; }", styles)
        self.assertIn("min-height: 40px !important;", styles)
        self.assertIn("padding: 6px 10px !important;", styles)
        self.assertIn("border-bottom: 1px solid var(--fc-border) !important;", styles)
        self.assertIn("font-size: 17px !important;", styles)
        self.assertIn('id="shopping-trash-open"', template)
        self.assertLess(template.index('id="shopping-trash-open"'), template.index('id="shopping-card"'))
        self.assertNotIn("fc-shopping-list-tools", template)

        self.assertNotIn('id="shopping-history-list"', template)
        self.assertNotIn('id="shopping-receipts-list"', template)
        self.assertEqual(template.count('id="shopping-history-archive-list"'), 0)
        self.assertEqual(template.count('id="shopping-receipts-archive-list"'), 1)
        self.assertNotIn('id="shopping-history-archive-list"', template)
        self.assertIn('const receiptsList = document.getElementById("shopping-receipts-archive-list")', script)
        self.assertIn('loadShoppingReceipts', script)
        self.assertIn('font-size: 16px !important;', styles)
        self.assertIn('id="shopping-funds"', template)
        self.assertIn('id="shopping-checkout-fund"', template)
        self.assertNotIn("syncShoppingArchive", script)
        self.assertIn('row.className = "fc-data-row fc-recipe-row"', script)
        self.assertIn('openRecipe.textContent = "Открыть"', script)
        self.assertNotIn('ingredientSummary.textContent = "Выбрать ингредиенты"', script)
        self.assertNotIn('summary.textContent = "Изменить рецепт"', script)
        self.assertIn('id="recipe-detail-shopping"', template)
        self.assertIn('id="recipe-detail-delete"', template)
        self.assertIn('id="meal-slot-error"', template)
        self.assertIn('class="fc-text-button fc-dialog-close"', template)
        self.assertIn('document.getElementById("meal-slot-error")', script)

    def test_quick_add_quantity_chips_and_shopping_layout_polish(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)

        self.assertIn('id="shopping-frequent-products"', template)
        self.assertIn('const renderFrequentShoppingProducts = () =>', script)
        self.assertIn('const parseShoppingQuantity = (rawTitle) =>', script)
        self.assertIn('body: JSON.stringify({ title: parsed.title, quantity: parsed.quantity, store_name: storeName })', script)
        self.assertIn('products[products.length - 1] += " " + item', script)
        self.assertIn('fc-shopping-quantity-badge', styles)
        self.assertIn('stroke="currentColor"', template)
        self.assertEqual(template.count('data-wake-lock-toggle'), 1)
        self.assertIn('placeholder="Найти рецепт..."', template)
        self.assertIn('if (datedMealsArchive) datedMealsArchive.hidden = tab !== "menu" || !canAccess(datedMealsArchive);', script)
        self.assertIn('top:calc(env(safe-area-inset-top) + 58px)!important', styles)
        self.assertIn('#dashboard-note:empty { display: none; }', styles)
        self.assertNotIn('Для начала работы создайте семейное пространство', template)

    def test_receipt_history_clear_is_wired_to_the_receipts_endpoint(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        self.assertIn('const receiptsClear = document.getElementById("shopping-receipts-clear")', script)
        self.assertIn('"/api/v2/shopping/items/receipts"', script)
        self.assertIn('method: "DELETE"', script)
        self.assertNotIn('shopping-history-clear', script)

    def test_shopping_template_nesting_and_mobile_entry_are_valid(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)
        parser = _BalancedMarkupParser()
        parser.feed(template)
        parser.close()
        self.assertEqual(parser.errors, [])
        self.assertEqual(parser.stack, [])
        self.assertIn('placeholder="Что купить..."', template)
        self.assertIn('height: env(safe-area-inset-top);', styles)
        self.assertIn('grid-template-columns: minmax(0, 1fr) minmax(72px, .62fr) 40px 40px !important;', styles)
        self.assertIn('top: calc(env(safe-area-inset-top) + 6px) !important;', styles)


    def test_shopping_sections_are_force_hidden_and_store_accordion_persists(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)
        self.assertIn('panel.style.setProperty("display", "none", "important")', script)
        self.assertIn('englishEntry.style.setProperty("display", "none", "important")', script)
        self.assertIn('fc-v2-shopping-expanded-stores', script)
        self.assertIn('const expandedShoppingStores = new Set()', script)
        self.assertIn('aria-expanded', script)
        self.assertIn('fc-shopping-store-items', script)
        self.assertIn('pendingCount = items.filter((item) => !item.is_purchased).length', script)
        self.assertIn('#shopping-card .fc-shopping-copy strong { font-size:16px !important;', styles)
        self.assertIn('#shopping-card .fc-shopping-store-items[hidden] { display:none !important; }', styles)

    def test_refresh_does_not_reset_section_or_scroll_and_recipe_menu_opens_dialog(self):
        root = Path(__file__).resolve().parents[1]
        template = (root / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (root / "static/v2/today.js").read_text(encoding="utf-8")
        styles = _read_v2_styles(root)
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
