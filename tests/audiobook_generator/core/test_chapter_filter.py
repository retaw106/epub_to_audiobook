import unittest
from unittest.mock import MagicMock

from audiobook_generator.config.general_config import GeneralConfig
from audiobook_generator.core.audiobook_generator import AudiobookGenerator


def _make_generator(chapter_list=None):
    """Create an AudiobookGenerator with a mock config for testing."""
    args = MagicMock()
    args.chapter_list = chapter_list
    args.chapter_start = 1
    args.chapter_end = -1
    config = GeneralConfig(args)
    return AudiobookGenerator(config)


SAMPLE_CHAPTERS = [
    ("Chapter 1", "Text of chapter 1"),
    ("Chapter 2", "Text of chapter 2"),
    ("Chapter 3", "Text of chapter 3"),
    ("Chapter 4", "Text of chapter 4"),
    ("Chapter 5", "Text of chapter 5"),
]


class TestSelectChaptersByList(unittest.TestCase):
    """Tests for AudiobookGenerator._select_chapters_by_list."""

    def test_discrete_selection(self):
        """Selecting [1, 3, 5] returns those chapters in order with correct indices."""
        gen = _make_generator()
        result = gen._select_chapters_by_list(SAMPLE_CHAPTERS, [1, 3, 5])

        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], ("Chapter 1", "Text of chapter 1", 1))
        self.assertEqual(result[1], ("Chapter 3", "Text of chapter 3", 3))
        self.assertEqual(result[2], ("Chapter 5", "Text of chapter 5", 5))

    def test_dedup_preserves_order(self):
        """Duplicate indices are removed while preserving first-occurrence order."""
        gen = _make_generator()
        result = gen._select_chapters_by_list(SAMPLE_CHAPTERS, [3, 1, 3])

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], ("Chapter 3", "Text of chapter 3", 3))
        self.assertEqual(result[1], ("Chapter 1", "Text of chapter 1", 1))

    def test_out_of_range_raises(self):
        """Indices outside [1, total] raise ValueError listing all invalid indices."""
        gen = _make_generator()
        with self.assertRaises(ValueError) as ctx:
            gen._select_chapters_by_list(SAMPLE_CHAPTERS, [1, 99])

        self.assertIn("99", str(ctx.exception))
        self.assertIn("[1, 5]", str(ctx.exception))

    def test_single_chapter(self):
        """A single-element list returns exactly one chapter tuple."""
        gen = _make_generator()
        result = gen._select_chapters_by_list(SAMPLE_CHAPTERS, [5])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0], ("Chapter 5", "Text of chapter 5", 5))

    def test_empty_list(self):
        """An empty chapter_list returns an empty result list."""
        gen = _make_generator()
        result = gen._select_chapters_by_list(SAMPLE_CHAPTERS, [])

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
