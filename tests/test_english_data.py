import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.english_data import (
    INITIAL_WORDS,
    LEVEL_ORDER,
    get_available_stories,
    parse_and_import_words,
    seed_english_words,
)


class EnglishDataTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        models.EnglishWord.__table__.create(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_seed_populates_initial_words_and_is_idempotent(self):
        seed_english_words(self.db)
        self.assertEqual(self.db.query(models.EnglishWord).count(), len(INITIAL_WORDS))
        seed_english_words(self.db)
        self.assertEqual(self.db.query(models.EnglishWord).count(), len(INITIAL_WORDS))
        word = self.db.query(models.EnglishWord).filter_by(word="cat").one()
        self.assertEqual((word.level, word.block_num, word.translation), ("A0", 1, "кот / кошка"))

    def test_seed_does_not_overwrite_existing_course_content(self):
        self.db.add(models.EnglishWord(level="A1", block_num=2, word="custom", translation="своё"))
        self.db.commit()
        seed_english_words(self.db)
        self.assertEqual(self.db.query(models.EnglishWord).count(), 1)
        self.assertIsNotNone(self.db.query(models.EnglishWord).filter_by(word="custom").first())

    def test_available_stories_require_every_word(self):
        stories = get_available_stories({"I", "see", "cat", "dog", "big"})
        self.assertEqual(len(stories), 1)
        self.assertIn("big cat", stories[0]["en"])
        self.assertEqual(get_available_stories(set()), [])

    def test_import_supports_full_pipe_short_pipe_and_hyphen_formats(self):
        imported = parse_and_import_words(
            "apple | [ˈæpl] | [эпл] | яблоко\n"
            "home | дом\n"
            "book - книга",
            "A0", 3, self.db,
        )
        self.assertEqual(imported, 3)
        apple = self.db.query(models.EnglishWord).filter_by(word="apple").one()
        self.assertEqual((apple.transcription, apple.ru_transcription, apple.translation),
                         ("[ˈæpl]", "[эпл]", "яблоко"))
        home = self.db.query(models.EnglishWord).filter_by(word="home").one()
        self.assertEqual((home.transcription, home.ru_transcription, home.translation),
                         ("", "", "дом"))
        book = self.db.query(models.EnglishWord).filter_by(word="book").one()
        self.assertEqual(book.translation, "книга")

    def test_import_skips_malformed_empty_overlong_and_duplicate_rows(self):
        self.db.add(models.EnglishWord(level="A1", block_num=1, word="Apple", translation="старое"))
        self.db.commit()
        imported = parse_and_import_words(
            "\n"
            "no separator\n"
            "only | three | fields\n"
            " | [x] | [y] | без слова\n"
            "pear | [p] | [р] | \n"
            + "w" * 101 + " | перевод\n"
            "Apple | [a] | [а] | дубль\n"
            "grape | " + "x" * 301,
            "A1", 1, self.db,
        )
        self.assertEqual(imported, 0)
        self.assertEqual(self.db.query(models.EnglishWord).count(), 1)

    def test_import_rejects_invalid_level_block_and_input_size(self):
        for raw, level, block in (
            ("word - слово", "Z9", 1),
            ("word - слово", "A0", 0),
            ("word - слово", "A0", 101),
            ("word - слово", "A0", True),
            ("x" * 100001, "A0", 1),
            (None, "A0", 1),
        ):
            with self.subTest(level=level, block=block, raw_type=type(raw).__name__):
                self.assertEqual(parse_and_import_words(raw, level, block, self.db), 0)
        self.assertEqual(self.db.query(models.EnglishWord).count(), 0)

    def test_import_caps_rows_at_500_and_truncates_transcriptions(self):
        # Keep the 510-row fixture below the separate 100 KB request-size limit.
        rows = "\n".join(f"word{i} | {'e' * 101} | {'r' * 10} | t" for i in range(510))
        imported = parse_and_import_words(rows, "A2", 2, self.db)
        self.assertEqual(imported, 500)
        first = self.db.query(models.EnglishWord).filter_by(word="word0").one()
        self.assertEqual(len(first.transcription), 100)
        self.assertEqual(len(first.ru_transcription), 10)
        self.assertIsNone(self.db.query(models.EnglishWord).filter_by(word="word500").first())

        self.assertEqual(
            parse_and_import_words(
                f"truncation | {'e' * 120} | {'r' * 120} | translation",
                "A2", 2, self.db,
            ),
            1,
        )
        truncated = self.db.query(models.EnglishWord).filter_by(word="truncation").one()
        self.assertEqual(len(truncated.transcription), 100)
        self.assertEqual(len(truncated.ru_transcription), 100)


if __name__ == "__main__":
    unittest.main()
