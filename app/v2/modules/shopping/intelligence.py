"""Deterministic Russian voice-shopping parser and recipe quantity aggregation."""
from __future__ import annotations

import re
from collections import defaultdict

STORE_ALIASES = {
    "чижик": "Чижик", "чижике": "Чижик", "личик": "Чижик", "личике": "Чижик",
    "пятерочка": "Пятёрочка", "пятёрочка": "Пятёрочка", "пятерочке": "Пятёрочка",
    "пятёрочке": "Пятёрочка", "5рочке": "Пятёрочка", "пятерку": "Пятёрочка",
    "ашан": "Ашан", "ашане": "Ашан", "магнит": "Магнит", "магните": "Магнит",
    "вкусвилл": "ВкусВилл", "вкусвилле": "ВкусВилл", "лента": "Лента", "ленте": "Лента",
    "озон": "Ozon", "озоне": "Ozon", "ozon": "Ozon",
    "вб": "Wildberries", "вайб": "Wildberries", "вайлдберриз": "Wildberries",
    "wildberries": "Wildberries",
}
STORE_PATTERN = re.compile(
    r"(?<!\w)(?:в|во|на|из)\s+([а-яёa-z0-9]+)(?!\w)", re.IGNORECASE
)
NUMBER = r"(?:\d+(?:[.,]\d+)?|полтора|полторы|полкило|полкилограмма)"
UNIT = r"(?:кг|килограмм(?:а|ов)?|г|гр|грамм(?:а|ов)?|л|литр(?:а|ов)?|мл|миллилитр(?:а|ов)?|шт\.?|штук(?:а|и)?|десят(?:ок|ка|ка)|дес\.?|уп\.?|упаковк(?:а|и)?|зубчик(?:а|ов)?)"
QTY_RE = re.compile(rf"(?<!\w)({NUMBER})\s*({UNIT})(?!\w)", re.IGNORECASE)
TRAILING_QTY_RE = re.compile(rf"(.+?)\s+({NUMBER})\s*({UNIT})$", re.IGNORECASE)
LEADING_QTY_RE = re.compile(rf"^({NUMBER})\s*({UNIT})\s+(.+)$", re.IGNORECASE)
NOUNS = {
    "морковь": "Морковь", "молоко": "Молоко", "лук": "Лук", "хлеб": "Хлеб",
    "творог": "Творог", "сметана": "Сметана", "чеснок": "Чеснок",
    "укроп": "Укроп", "петрушка": "Петрушка", "кинза": "Кинза",
    "соль": "Соль", "сахар": "Сахар", "мука": "Мука", "вода": "Вода",
    "картошка": "Картошка", "картошку": "Картошка", "картошки": "Картошка", "картофель": "Картофель", "моркови": "Морковь",
    "морковку": "Морковь", "лука": "Лук", "яиц": "Яйца", "яйца": "Яйца",
    "молока": "Молоко", "кефира": "Кефир", "сока": "Сок", "воды": "Вода",
    "хлеба": "Хлеб", "творога": "Творог", "сметаны": "Сметана",
    "чеснока": "Чеснок", "укропа": "Укроп", "петрушки": "Петрушка",
    "кинзы": "Кинза", "масла": "Масло", "соли": "Соль", "сахара": "Сахар",
    "муки": "Мука", "яблок": "Яблоки", "бананов": "Бананы",
}
STOP_WORDS = {"купи", "купить", "надо", "нужно", "возьми", "добавь", "пожалуйста"}


def _quantity(number: str, unit: str) -> str:
    value = {"полкило": 0.5, "полкилограмма": 0.5, "полтора": 1.5, "полторы": 1.5}.get(number.casefold())
    if value is None:
        value = float(number.replace(",", "."))
    raw_unit = unit.casefold().rstrip(".")
    if raw_unit.startswith(("килограмм", "кг")): normalized = "кг"
    elif raw_unit in {"г", "гр"} or raw_unit.startswith("грамм"): normalized = "г"
    elif raw_unit.startswith("литр") or raw_unit == "л": normalized = "л"
    elif raw_unit.startswith("миллилитр") or raw_unit == "мл": normalized = "мл"
    elif raw_unit.startswith("десят") or raw_unit == "дес": normalized = "дес"
    elif raw_unit.startswith("упаков") or raw_unit == "уп": normalized = "уп"
    elif raw_unit.startswith("зубчик"): normalized = "зубч"
    else: normalized = "шт"
    if normalized == "кг" and value == 0.5: value = 0.5
    return f"{value:g} {normalized}"


def _clean_product(value: str) -> str:
    words = [w.strip(" ,.;:") for w in value.split()]
    words = [w for w in words if w and w.casefold() not in STOP_WORDS and w.casefold() not in {"и", "а"}]
    if not words: return ""
    if len(words) == 1:
        key = words[0].casefold()
        if key in NOUNS: return NOUNS[key]
        return words[0][:1].upper() + words[0][1:]
    return " ".join(words)[:1].upper() + " ".join(words)[1:]


def _parse_product(raw: str, store: str) -> dict | None:
    text = raw.strip(" ,.;")
    if not text: return None
    quantity = ""
    half_match = re.match(r"^(полкило|полкилограмма)\s+(.+)$", text, re.I)
    if half_match:
        quantity, text = "0.5 кг", half_match.group(2)
        match = None
    else:
        match = LEADING_QTY_RE.match(text)
    if match:
        quantity, text = _quantity(match.group(1), match.group(2)), match.group(3)
    else:
        match = TRAILING_QTY_RE.match(text)
        if match:
            quantity, text = _quantity(match.group(2), match.group(3)), match.group(1)
    title = _clean_product(text)
    if not title: return None
    return {"title": title, "quantity": quantity, "store_name": store}


def _split_product_segment(segment: str) -> list[str]:
    """Split unpunctuated STT lists at known Russian product nouns."""
    aliases = sorted(NOUNS, key=len, reverse=True)
    pattern = re.compile(r"(?<![а-яё])(" + "|".join(re.escape(x) for x in aliases) + r")(?![а-яё])", re.I)
    starts = [match.start() for match in pattern.finditer(segment)]
    if len(starts) < 2:
        return [segment]
    chunks = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(segment)
        prefix = segment[:start].strip() if index == 0 else ""
        chunks.append((prefix + " " + segment[start:end]).strip())
    return chunks


def parse_voice_shopping(phrase: str) -> list[dict]:
    """Split one utterance into store-scoped product records."""
    text = re.sub(r"\s+", " ", (phrase or "").strip().lower())
    if not text: return []
    matches = list(STORE_PATTERN.finditer(text))
    segments: list[tuple[str, str]] = []
    if not matches:
        segments.append(("", text))
    else:
        first = matches[0]
        if text[:first.start()].strip(" ,;"): segments.append(("", text[:first.start()]))
        for index, match in enumerate(matches):
            alias = match.group(1).casefold()
            store = STORE_ALIASES.get(alias, match.group(1).capitalize())
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            segments.append((store, text[match.end():end]))
    results = []
    for store, segment in segments:
        segment = re.sub(r"\b(?:а\s+)?(?:потом|затем)\b", ",", segment)
        # Commas/and delimit products; quantities remain attached to their noun.
        parts = re.split(r"\s*,\s*|\s+и\s+", segment)
        parts = [piece for part in parts for piece in _split_product_segment(part)]
        for part in parts:
            item = _parse_product(part, store)
            if item: results.append(item)
    return results


def _ingredient_name(name: str) -> str:
    clean = re.sub(r"\s+", " ", name.strip(" -—,:;"))
    key = clean.casefold()
    return NOUNS.get(key, clean[:1].upper() + clean[1:] if clean else "")


def aggregate_ingredients(ingredients: list[str]) -> list[str]:
    """Combine like quantities and apply practical purchase pack hints."""
    totals: dict[str, dict] = {}
    pantry = []
    for raw in ingredients:
        text = str(raw or "").strip()
        if not text: continue
        if re.search(r"\b(?:ч\.?\s*л\.?|ст\.?\s*л\.?|щепотк)", text, re.I):
            pantry.append(_ingredient_name(re.sub(r"\s*[-—:]?\s*\d.*$", "", text)) + " — проверить наличие дома")
            continue
        match = re.match(rf"^(.+?)\s*[-—:]?\s*({NUMBER})\s*({UNIT})$", text, re.I)
        if not match:
            match = re.match(rf"^({NUMBER})\s*({UNIT})\s+(.+)$", text, re.I)
            if match:
                name, number, unit = match.group(3), match.group(1), match.group(2)
            else:
                pantry.append(text)
                continue
        else:
            name, number, unit = match.group(1), match.group(2), match.group(3)
        title = _ingredient_name(name)
        qty = _quantity(number, unit)
        amount, normalized_unit = qty.split()
        amount = float(amount)
        entry = totals.setdefault(title.casefold(), {"title": title, "grams": 0.0, "ml": 0.0, "pieces": 0.0, "unit": normalized_unit, "raw": []})
        entry["raw"].append(qty)
        if normalized_unit in {"г", "кг"}: entry["grams"] += amount * (1000 if normalized_unit == "кг" else 1); entry["unit"] = "г"
        elif normalized_unit in {"мл", "л"}: entry["ml"] += amount * (1000 if normalized_unit == "л" else 1); entry["unit"] = "мл"
        elif normalized_unit in {"шт", "дес"}: entry["pieces"] += amount * (10 if normalized_unit == "дес" else 1); entry["unit"] = "шт"
        else: entry["pieces"] += amount
    result = []
    for entry in totals.values():
        title = entry["title"]
        if title.casefold() in {"яйца", "яйцо"} and entry["pieces"]:
            dozens = max(1, int((entry["pieces"] + 9) // 10))
            result.append(f"{title} — {dozens} дес. (нужно {entry['pieces']:g} шт.)")
        elif title.casefold() in {"чеснок"} and entry["pieces"]:
            heads = max(1, int((entry["pieces"] + 5) // 6))
            result.append(f"{title} — {heads} головка (нужно {entry['pieces']:g} зубч.)")
        elif title.casefold() in {"укроп", "петрушка", "кинза", "зелёный лук", "зеленый лук"}:
            result.append(f"{title} — 1 пучок")
        elif entry["grams"] and entry["pieces"]:
            amount = entry["grams"] / 1000 if entry["grams"] >= 1000 else entry["grams"]
            unit = "кг" if entry["grams"] >= 1000 else "г"
            result.append(f"{title} — {amount:g} {unit} + {entry['pieces']:g} шт.")
        elif entry["ml"] and entry["pieces"]:
            amount = entry["ml"] / 1000 if entry["ml"] >= 1000 else entry["ml"]
            unit = "л" if entry["ml"] >= 1000 else "мл"
            result.append(f"{title} — {amount:g} {unit} + {entry['pieces']:g} шт.")
        elif entry["grams"]:
            amount = entry["grams"] / 1000 if entry["grams"] >= 1000 else entry["grams"]
            unit = "кг" if entry["grams"] >= 1000 else "г"
            result.append(f"{title} — {amount:g} {unit}")
        elif entry["ml"]:
            amount = entry["ml"] / 1000 if entry["ml"] >= 1000 else entry["ml"]
            unit = "л" if entry["ml"] >= 1000 else "мл"
            hint = " (ориентир: 2 л / 2 уп.)" if title.casefold() in {"молоко", "кефир", "сок", "масло"} and entry["ml"] > 1000 else ""
            result.append(f"{title} — {amount:g} {unit}{hint}")
        elif entry["pieces"]:
            result.append(f"{title} — {entry['pieces']:g} шт.")
        else:
            result.append(title)
    result.extend(dict.fromkeys(pantry))
    return result
