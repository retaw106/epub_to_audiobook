"""chapter_selection.py 单元测试。"""

import pytest

from audiobook_generator.ui.chapter_selection import parse_chapter_input, validate_chapter_input


class TestParseChapterInput:
    def test_single_number(self):
        assert parse_chapter_input("5") == [5]

    def test_comma_list(self):
        assert parse_chapter_input("1,3,5") == [1, 3, 5]

    def test_range(self):
        assert parse_chapter_input("1-5") == [1, 2, 3, 4, 5]

    def test_mixed(self):
        assert parse_chapter_input("1-3,5,7-9") == [1, 2, 3, 5, 7, 8, 9]

    def test_with_spaces(self):
        assert parse_chapter_input(" 1, 3 , 5 ") == [1, 3, 5]

    def test_dedup_preserves_order(self):
        assert parse_chapter_input("3,1,3") == [3, 1]

    def test_invalid_chars(self):
        with pytest.raises(ValueError, match="无效的章节格式"):
            parse_chapter_input("abc")

    def test_negative(self):
        with pytest.raises(ValueError, match="正整数"):
            parse_chapter_input("-1")

    def test_zero(self):
        with pytest.raises(ValueError, match="正整数"):
            parse_chapter_input("0")

    def test_reverse_range(self):
        with pytest.raises(ValueError, match="小于起始值"):
            parse_chapter_input("5-2")

    def test_empty_string(self):
        with pytest.raises(ValueError, match="不能为空"):
            parse_chapter_input("")


class TestValidateChapterInput:
    def test_valid(self):
        assert validate_chapter_input("1,5", 10) is None

    def test_out_of_range(self):
        err = validate_chapter_input("1,15", 10)
        assert err is not None
        assert "15" in err

    def test_total_zero_skips_range_check(self):
        assert validate_chapter_input("1,999", 0) is None

    def test_empty_input(self):
        assert validate_chapter_input("", 10) is not None
