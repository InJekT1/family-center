"""Pure shopping normalization and categorization helpers.

Database-backed catalog/store operations remain in the application layer.
"""
def _shopping_aisle(name: str) -> tuple[int, str]:
    """Approximate grocery aisle based on product name; editable item names remain untouched."""
    value = " ".join((name or "").casefold().split())
    groups = [
        ("🥬 Овощи и фрукты", ("овощ", "фрукт", "яблок", "банан", "апельсин", "лимон", "груш", "виноград", "ягод", "картоф", "морков", "огур", "помидор", "томат", "капуст", "лук", "чеснок", "перец", "зелень", "салат", "авокадо")),
        ("🥖 Хлеб и выпечка", ("хлеб", "батон", "булоч", "лаваш", "пита", "багет", "круассан", "пекар", "торт", "пирог", "печень", "сухар")),
        ("🥛 Молочное и яйца", ("молок", "кефир", "йогурт", "творог", "сыр", "сметан", "сливк", "масло слив", "яйц", "ряжен", "айран")),
        ("🥩 Мясо, птица и рыба", ("мяс", "говядин", "свинин", "куриц", "курин", "индейк", "фарш", "колбас", "сосиск", "ветчин", "рыб", "лосос", "форел", "тунец", "кревет", "морепродукт")),
        ("🧊 Заморозка", ("заморож", "морожен", "пельмен", "вареник", "замороз", "лед")),
        ("🥫 Бакалея и консервы", ("круп", "рис", "греч", "макарон", "мук", "сахар", "соль", "спец", "чай", "кофе", "консерв", "фасол", "горох", "масло подсол", "кетчуп", "майонез", "соус", "мед", "джем", "орех", "сухофрукт", "вода")),
        ("🧃 Напитки", ("сок", "газиров", "лимонад", "кола", "напит", "морс", "компот", "минерал")),
        ("🧼 Дом и бытовая химия", ("порош", "гель для стир", "кондиционер для белья", "моющ", "чистящ", "губк", "пакет", "бумаг туалет", "салфет", "мыло", "шампун", "зубн", "подгуз", "пелен", "бытов")),
    ]
    for index, (title, keywords) in enumerate(groups):
        if any(keyword in value for keyword in keywords):
            return index, title
    return len(groups), "🛒 Прочее"


def _shopping_identity(name: str, store_name: str = "Любой") -> tuple[str, str]:
    """Normalize product/store keys consistently for basket deduplication."""
    clean_name = " ".join((name or "").split()).casefold()
    clean_store = " ".join((store_name or "Любой").split()).casefold() or "любой"
    return clean_name, clean_store
