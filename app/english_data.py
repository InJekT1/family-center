from sqlalchemy.orm import Session
from . import models

LEVEL_ORDER = ["A0", "A1", "A2", "B1", "B2", "C1", "C2"]

INITIAL_WORDS = [
    # Уровень A0 — Блок 1 (Алфавит, базовые звуки и первые слова)
    ("A0", 1, "I", "[aɪ]", "[ай]", "Я", "pronouns"),
    ("A0", 1, "my", "[maɪ]", "[май]", "мой / моя", "pronouns"),
    ("A0", 1, "me", "[miː]", "[ми]", "мне / меня", "pronouns"),
    ("A0", 1, "he", "[hiː]", "[хи]", "он", "pronouns"),
    ("A0", 1, "she", "[ʃiː]", "[ши]", "она", "pronouns"),
    ("A0", 1, "we", "[wiː]", "[уи]", "мы", "pronouns"),
    ("A0", 1, "cat", "[kæt]", "[кэт]", "кот / кошка", "animals_a0"),
    ("A0", 1, "cut", "[kʌt]", "[кат]", "резать", "animals_a0"),
    ("A0", 1, "dog", "[dɒɡ]", "[дог]", "собака", "animals_a0"),
    ("A0", 1, "big", "[bɪɡ]", "[биг]", "большой", "adj_a0"),
    ("A0", 1, "bag", "[bæɡ]", "[бэг]", "сумка", "adj_a0"),
    ("A0", 1, "see", "[siː]", "[си]", "видеть", "verbs_a0"),
    ("A0", 1, "sea", "[siː]", "[си]", "море", "verbs_a0"),

    # Уровень A0 — Блок 2 (Повседневные основы)
    ("A0", 2, "car", "[kɑː]", "[ка]", "машина", "transport_a0"),
    ("A0", 2, "far", "[fɑː]", "[фа]", "далеко", "transport_a0"),
    ("A0", 2, "home", "[həʊm]", "[хоум]", "дом", "place_a0"),
    ("A0", 2, "come", "[kʌm]", "[кам]", "приходить", "place_a0"),
    ("A0", 2, "day", "[deɪ]", "[дэй]", "день", "time_a0"),
    ("A0", 2, "pay", "[peɪ]", "[пэй]", "платить", "time_a0"),
    ("A0", 2, "red", "[red]", "[рэд]", "красный", "color_a0"),
    ("A0", 2, "read", "[riːd]", "[рид]", "читать", "color_a0"),
    ("A0", 2, "sun", "[sʌn]", "[сан]", "солнце", "sky_a0"),
    ("A0", 2, "son", "[sʌn]", "[сан]", "сын", "sky_a0"),
    ("A0", 2, "two", "[tuː]", "[ту]", "два", "num_a0"),
    ("A0", 2, "too", "[tuː]", "[ту]", "тоже / слишком", "num_a0"),

    # Уровень A1 — Блок 1 (Слова-ловушки начального уровня)
    ("A1", 1, "work", "[wɜːk]", "[уёк]", "работа / работать", "walk_work"),
    ("A1", 1, "walk", "[wɔːk]", "[уок]", "гулять / идти пешком", "walk_work"),
    ("A1", 1, "word", "[wɜːd]", "[уёд]", "слово", "walk_work"),
    ("A1", 1, "world", "[wɜːld]", "[уёлд]", "мир", "walk_work"),
    ("A1", 1, "buy", "[baɪ]", "[бай]", "покупать", "by_buy"),
    ("A1", 1, "by", "[baɪ]", "[бай]", "около / посредством", "by_buy"),
    ("A1", 1, "bye", "[baɪ]", "[бай]", "пока (прощание)", "by_buy"),
    ("A1", 1, "quiet", "[ˈkwaɪət]", "[куайэт]", "тихий", "quite_quiet"),
    ("A1", 1, "quite", "[kwaɪt]", "[куайт]", "довольно / вполне", "quite_quiet"),
    ("A1", 1, "quit", "[kwɪt]", "[куит]", "бросать / увольняться", "quite_quiet"),
    ("A1", 1, "hear", "[hɪə]", "[хиэ]", "слышать", "here_hear"),
    ("A1", 1, "here", "[hɪə]", "[хиэ]", "здесь", "here_hear"),
    ("A1", 1, "their", "[ðeə]", "[зэа]", "их", "there_their"),
    ("A1", 1, "there", "[ðeə]", "[зэа]", "там", "there_their"),

    # Уровень A2 — Блок 1 (Коварные похожие слова)
    ("A2", 1, "through", "[θruː]", "[сру]", "сквозь / через", "though_group"),
    ("A2", 1, "though", "[ðəʊ]", "[зоу]", "хотя / тем не менее", "though_group"),
    ("A2", 1, "thought", "[θɔːt]", "[сот]", "мысль / подумал", "though_group"),
    ("A2", 1, "thorough", "[ˈθʌrə]", "[сара]", "тщательный", "though_group"),
    ("A2", 1, "loose", "[luːs]", "[лус]", "свободный / расшатанный", "lose_loose"),
    ("A2", 1, "lose", "[luːz]", "[луз]", "терять / проигрывать", "lose_loose"),
    ("A2", 1, "loss", "[lɒs]", "[лос]", "потеря / убыток", "lose_loose"),
    ("A2", 1, "desert", "[ˈdezət]", "[дэзэт]", "пустыня", "desert_dessert"),
    ("A2", 1, "dessert", "[dɪˈzɜːt]", "[дизёт]", "десерт", "desert_dessert"),
    ("A2", 1, "weather", "[ˈweðə]", "[уэзэ]", "погода", "weather_whether"),
    ("A2", 1, "whether", "[ˈweðə]", "[уэзэ]", "ли (частица)", "weather_whether"),
    ("A2", 1, "accept", "[əkˈsept]", "[эксэпт]", "принимать", "accept_except"),
    ("A2", 1, "except", "[ɪkˈsept]", "[иксэпт]", "кроме / за исключением", "accept_except"),
    # Уровень B1 — Блок 1
    ("B1", 1, "affect", "[əˈfekt]", "[эфэкт]", "влиять (глагол)", "affect_effect"),
    ("B1", 1, "effect", "[ɪˈfekt]", "[ифэкт]", "эффект / результат", "affect_effect"),
    ("B1", 1, "effort", "[ˈefət]", "[эфэт]", "усилие", "affect_effect"),
    ("B1", 1, "adopt", "[əˈdɒpt]", "[эдопт]", "усыновлять / принимать", "adopt_adapt"),
    ("B1", 1, "adapt", "[əˈdæpt]", "[эдэпт]", "адаптироваться", "adopt_adapt"),
    ("B1", 1, "adept", "[ˈædept]", "[эдэпт]", "знаток / искусный", "adopt_adapt"),
    ("B1", 1, "principal", "[ˈprɪnsəpl]", "[принсипл]", "главный / директор", "principal_principle"),
    ("B1", 1, "principle", "[ˈprɪnsəpl]", "[принсипл]", "принцип / правило", "principal_principle"),
    ("B1", 1, "advice", "[ədˈvaɪs]", "[эдвайс]", "совет (сущ.)", "advice_advise"),
    ("B1", 1, "advise", "[ədˈvaɪz]", "[эдвайз]", "советовать (глагол)", "advice_advise"),

    # Уровень B2 — Блок 1
    ("B2", 1, "compliment", "[ˈkɒmplɪmənt]", "[комплимэнт]", "комплимент / похвала", "compliment_complement"),
    ("B2", 1, "complement", "[ˈkɒmplɪment]", "[комплимэнт]", "дополнение / комплект", "compliment_complement"),
    ("B2", 1, "stationary", "[ˈsteɪʃənri]", "[стэйшэнри]", "неподвижный", "stationary_stationery"),
    ("B2", 1, "stationery", "[ˈsteɪʃənri]", "[стэйшэнри]", "канцелярские товары", "stationary_stationery"),
    ("B2", 1, "elicit", "[ɪˈlɪsɪt]", "[илисит]", "вызывать / выведывать", "elicit_illicit"),
    ("B2", 1, "illicit", "[ɪˈlɪsɪt]", "[илисит]", "незаконный / запрещенный", "elicit_illicit"),
    ("B2", 1, "allusion", "[əˈluːʒn]", "[элужн]", "намек / отсылка", "allusion_illusion"),
    ("B2", 1, "illusion", "[ɪˈluːʒn]", "[илужн]", "иллюзия / обман зрения", "allusion_illusion"),

    # Уровень C1 — Блок 1
    ("C1", 1, "discreet", "[dɪˈskriːt]", "[дискрит]", "осмотрительный / тактичный", "discreet_discrete"),
    ("C1", 1, "discrete", "[dɪˈskriːt]", "[дискрит]", "отдельный / дискретный", "discreet_discrete"),
    ("C1", 1, "eminent", "[ˈemɪnənt]", "[эминэнт]", "выдающийся / знаменитый", "eminent_imminent"),
    ("C1", 1, "imminent", "[ˈɪmɪnənt]", "[иминэнт]", "неминуемый / близкий", "eminent_imminent"),
    ("C1", 1, "prescribe", "[prɪˈskraɪb]", "[прискрайб]", "предписывать / назначать", "prescribe_proscribe"),
    ("C1", 1, "proscribe", "[prəʊˈskraɪb]", "[проускрайб]", "запрещать / объявлять вне закона", "prescribe_proscribe"),

    # Уровень C2 — Блок 1
    ("C2", 1, "censure", "[ˈsenʃə]", "[сэншэ]", "строгое порицание", "censure_censor"),
    ("C2", 1, "censor", "[ˈsensə]", "[сэнсэ]", "цензор / подвергать цензуре", "censure_censor"),
    ("C2", 1, "ingenuous", "[ɪnˈdʒenjuəs]", "[инджэньюэс]", "простодушный / искренний", "ingenuous_ingenious"),
    ("C2", 1, "ingenious", "[ɪnˈdʒiːniəs]", "[инджиниэс]", "изобретательный / гениальный", "ingenuous_ingenious"),
    ("C2", 1, "enervate", "[ˈenəveɪt]", "[энэвэйт]", "ослаблять / лишать сил", "enervate_innervate"),
    ("C2", 1, "innervate", "[ɪˈnɜːveɪt]", "[инёвэйт]", "иннервировать / стимулировать", "enervate_innervate"),
]

STORY_TEMPLATES = [
    {
        "required": {"I", "see", "cat", "dog", "big"},
        "en": "I see a big cat and a dog near my bag.",
        "ru": "Я вижу большого кота и собаку возле моей сумки."
    },
    {
        "required": {"car", "home", "day", "pay"},
        "en": "I come home in my red car today and pay for the day.",
        "ru": "Я приезжаю домой на своей красной машине сегодня и плачу за день."
    },
    {
        "required": {"work", "walk", "quiet", "world"},
        "en": "After work I walk in a quiet place and think about the world.",
        "ru": "После работы я гуляю в тихом месте и думаю о мире."
    },
    {
        "required": {"through", "though", "thought", "lose"},
        "en": "Though the desert was hot, I thought we would not lose our way through it.",
        "ru": "Хотя пустыня была жаркой, я думал, что мы не собьемся с пути через нее."
    }
]

def seed_english_words(db: Session):
    if db.query(models.EnglishWord).count() == 0:
        for lvl, blk, w, en_tr, ru_tr, trans, grp in INITIAL_WORDS:
            db.add(models.EnglishWord(
                level=lvl, block_num=blk, word=w,
                transcription=en_tr, ru_transcription=ru_tr,
                translation=trans, confusable_group=grp
            ))
        db.commit()

def get_available_stories(known_words: set):
    return [st for st in STORY_TEMPLATES if st["required"].issubset(known_words)]

def parse_and_import_words(raw_text: str, level: str, block_num: int, db: Session) -> int:
    """Импортирует слова формата: 'слово | [en] | [ru] | перевод' или просто 'слово - перевод'"""
    if level not in LEVEL_ORDER or isinstance(block_num, bool) or not isinstance(block_num, int) or not 1 <= block_num <= 100:
        return 0
    if not isinstance(raw_text, str) or len(raw_text) > 100000:
        return 0
    added = 0
    for line in raw_text.splitlines():
        if added >= 500:
            break
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 4:
                w, en_tr, ru_tr, trans = parts[0], parts[1], parts[2], parts[3]
            elif len(parts) == 2:
                w, trans = parts[0], parts[1]
                en_tr, ru_tr = "", ""
            else:
                continue
        elif "-" in line:
            parts = line.split("-", 1)
            w, trans = parts[0].strip(), parts[1].strip()
            en_tr, ru_tr = "", ""
        else:
            continue

        w, en_tr, ru_tr, trans = (
            str(value).strip() for value in (w, en_tr, ru_tr, trans)
        )
        if w and trans and len(w) <= 100 and len(trans) <= 300:
            exists = db.query(models.EnglishWord).filter(models.EnglishWord.word.ilike(w)).first()
            if not exists:
                db.add(models.EnglishWord(
                    level=level, block_num=block_num, word=w,
                    transcription=en_tr[:100], ru_transcription=ru_tr[:100],
                    translation=trans
                ))
                added += 1
    db.commit()
    return added
