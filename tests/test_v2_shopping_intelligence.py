"""Unit tests for Russian voice shopping and recipe ingredient aggregation."""
import unittest

from app.v2.modules.shopping.intelligence import aggregate_ingredients, parse_voice_shopping


class ShoppingIntelligenceTests(unittest.TestCase):
    def test_voice_splits_multiple_stores_and_unpunctuated_products(self):
        items = parse_voice_shopping("купить в чижике картошку морковь молоко а в пятерочке лук и яйца")
        self.assertEqual([(x["title"], x["store_name"]) for x in items], [
            ("Картошка", "Чижик"), ("Морковь", "Чижик"), ("Молоко", "Чижик"),
            ("Лук", "Пятёрочка"), ("Яйца", "Пятёрочка"),
        ])

    def test_voice_corrects_stt_store_aliases_and_keeps_unassigned_items(self):
        items = parse_voice_shopping("картошка, в личике морковь, на 5рочке яйца, в ашане хлеб, в новомаркете сыр")
        self.assertEqual([x["store_name"] for x in items], ["", "Чижик", "Пятёрочка", "Ашан", "Новомаркете"])

    def test_voice_extracts_leading_and_trailing_weights(self):
        items = parse_voice_shopping("600 грамм картошки, картошка 2 кг, молоко 2 литра, яйца 2 десятка, полкило творога, полтора литра воды")
        self.assertEqual([(x["title"], x["quantity"]) for x in items], [
            ("Картошка", "600 г"), ("Картошка", "2 кг"), ("Молоко", "2 л"),
            ("Яйца", "2 дес"), ("Творог", "0.5 кг"), ("Вода", "1.5 л"),
        ])

    def test_aggregates_millilitres_and_eggs_to_shop_packs(self):
        result = aggregate_ingredients(["Молоко 300 мл", "молока 600 мл", "Молоко 500 мл", "Яйца 7 шт."])
        self.assertIn("Молоко — 1.4 л (ориентир: 2 л / 2 уп.)", result)
        self.assertIn("Яйца — 1 дес. (нужно 7 шт.)", result)

    def test_aggregates_grams_and_pantry_checks(self):
        result = aggregate_ingredients(["Творог 150 г", "творога 100 г", "Соль 1 ч.л.", "Укроп 20 г"])
        self.assertIn("Творог — 250 г", result)
        self.assertIn("Соль — проверить наличие дома", result)
        self.assertIn("Укроп — 1 пучок", result)
        garlic = aggregate_ingredients(["Чеснок 2 зубчика", "чеснока 3 зубчика"])
        self.assertIn("Чеснок — 1 головка (нужно 5 зубч.)", garlic)
        mixed = aggregate_ingredients(["Сыр 300 г", "сыр 2 шт."])
        self.assertIn("Сыр — 300 г + 2 шт.", mixed)


if __name__ == "__main__":
    unittest.main()