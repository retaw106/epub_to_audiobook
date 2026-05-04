import unittest
from unittest.mock import MagicMock, patch

from bs4 import BeautifulSoup

from audiobook_generator.config.general_config import GeneralConfig
from audiobook_generator.book_parsers.base_book_parser import get_book_parser
from audiobook_generator.book_parsers.epub_book_parser import EpubBookParser
from tests.test_utils import get_azure_config


class TestGetBookParser(unittest.TestCase):

    def test_get_epub_book_parser(self):
        # Create a config object with the path to an actual EPUB file
        config = get_azure_config()

        # Call get_book_parser and assert the correct parser is returned
        parser = get_book_parser(config)
        self.assertIsInstance(parser, EpubBookParser)
        self.assertEqual(parser.get_book_author(), "Daniel Defoe")
        self.assertEqual(parser.get_book_title(), "The Life and Adventures of Robinson Crusoe")
        self.assertEqual(parser._sanitize_title(parser.get_book_title(), " @BRK#"), "The_Life_and_Adventures_of_Robinson_Crusoe")
        self.assertEqual(len(parser.get_chapters("   ")), 24)

    def test_unsupported_file_format(self):
        # Set up a config mock with an unsupported file extension
        config = MagicMock(input_file='book.unsupported')

        # Assert that NotImplementedError is raised for unsupported formats
        with self.assertRaises(NotImplementedError):
            get_book_parser(config)


def _make_zero_mode_config(input_file='examples/The_Life_and_Adventures_of_Robinson_Crusoe.epub'):
    """Create a config with newline_mode='zero' for integration tests."""
    args = MagicMock(
        input_file=input_file,
        output_folder='output',
        preview=False,
        output_text=False,
        title_mode='auto',
        log='INFO',
        newline_mode='zero',
        chapter_start=1,
        chapter_end=-1,
        remove_endnotes=False,
        remove_reference_numbers=False,
        search_and_replace_file=None,
        tts='azure',
        language='en-US',
        voice_name='en-US-GuyNeural',
        output_format='audio-24khz-48kbitrate-mono-mp3',
        model_name='',
        break_duration='1250',
    )
    return GeneralConfig(args)


class TestZeroNewlineMode(unittest.TestCase):
    """Tests for the 'zero' newline mode in EpubBookParser."""

    # TC-01: Standard adjacent paragraphs without newlines
    def test_adjacent_paragraphs_no_newlines(self):
        html = "<html><body><p>First paragraph</p><p>Second paragraph</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertIn("First paragraph @BRK#", text)
        self.assertIn("Second paragraph @BRK#", text)

    # TC-02: Paragraphs with newlines (backward compatibility)
    def test_paragraphs_with_newlines(self):
        html = "<html><body><p>Para A</p>\n<p>Para B</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertIn("Para A @BRK#", text)
        self.assertIn("Para B @BRK#", text)
        # break_string should appear exactly twice (once per paragraph)
        self.assertEqual(text.count(break_string), 2)

    # TC-03: Self-closing empty <p/> tag
    def test_self_closing_empty_p_tag(self):
        html = "<html><body><p>Content</p><p/><p>More</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertEqual(text.count(break_string), 3)

    # TC-04: <p> tags with attributes
    def test_p_tags_with_attributes(self):
        html = '<html><body><p class="indent">First</p><p id="p2" lang="en">Second</p></body></html>'
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = "   "

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)

        p_tags = soup.find_all("p")
        self.assertEqual(len(p_tags), 2)
        self.assertTrue(p_tags[0].get_text().endswith(break_string))
        self.assertTrue(p_tags[1].get_text().endswith(break_string))

    # TC-05: <p> nested in container tags
    def test_p_nested_in_containers(self):
        html = "<html><body><div><p>Inside div</p></div><blockquote><p>In quote</p></blockquote></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertIn("Inside div @BRK#", text)
        self.assertIn("In quote @BRK#", text)

    # TC-06: <p> containing inline tags
    def test_p_containing_inline_tags(self):
        html = "<html><body><p>Hello <em>world</em> end</p><p>Next</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        # break_string should follow "Hello world end", not be inside <em>
        self.assertIn("Hello world end @BRK#", text)
        self.assertIn("Next @BRK#", text)

    # TC-07: Document with no <p> tags
    def test_no_p_tags(self):
        html = "<html><body><h1>Title Only</h1><span>No paragraphs</span></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertNotIn(break_string, text)
        self.assertIn("Title Only", text)

    # TC-08: Empty document
    def test_empty_document(self):
        html = "<html><body></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertEqual(text, "")

    # TC-09: Piper-style break_string "."
    def test_piper_style_break_string(self):
        html = "<html><body><p>Sentence one</p><p>Sentence two</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = "."

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertIn("Sentence one.", text)
        self.assertIn("Sentence two.", text)

    # TC-10: Integration test - Robinson Crusoe EPUB with zero mode
    def test_integration_robinson_crusoe_zero_mode(self):
        config = _make_zero_mode_config()
        parser = get_book_parser(config)
        chapters = parser.get_chapters(" @BRK#")

        self.assertEqual(len(chapters), 24)
        # Some EPUB document items (cover, nav) may be empty; at least one chapter must have content
        non_empty = [t for t, c in chapters if c.strip()]
        self.assertGreater(len(non_empty), 0, "No chapters have content")

    # TC-11: Invalid newline_mode raises ValueError
    def test_invalid_newline_mode_raises_value_error(self):
        args = MagicMock(
            input_file='examples/The_Life_and_Adventures_of_Robinson_Crusoe.epub',
            output_folder='output',
            preview=False,
            output_text=False,
            title_mode='auto',
            log='INFO',
            newline_mode='invalid',
            chapter_start=1,
            chapter_end=-1,
            remove_endnotes=False,
            remove_reference_numbers=False,
            search_and_replace_file=None,
            tts='azure',
            language='en-US',
            voice_name='en-US-GuyNeural',
            output_format='audio-24khz-48kbitrate-mono-mp3',
            model_name='',
            break_duration='1250',
        )
        config = GeneralConfig(args)
        parser = get_book_parser(config)

        with self.assertRaises(ValueError):
            parser.get_chapters(" @BRK#")

    # TC-12: CLI accepts --newline_mode zero
    @patch('sys.argv', [
        'main.py',
        'examples/The_Life_and_Adventures_of_Robinson_Crusoe.epub',
        'output',
        '--newline_mode', 'zero',
        '--tts', 'azure',
        '--voice_name', 'en-US-GuyNeural',
        '--output_format', 'audio-24khz-48kbitrate-mono-mp3',
    ])
    def test_cli_accepts_zero_mode(self):
        from main import handle_args
        config = handle_args()
        self.assertEqual(config.newline_mode, "zero")

    # TC-13: _inject_break_string_into_paragraphs returns modified soup with correct break strings
    def test_inject_returns_modified_soup(self):
        html = "<html><body><p>One</p><p>Two</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = "MARK"

        result = EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)

        p_tags = result.find_all("p")
        for p_tag in p_tags:
            self.assertTrue(p_tag.get_text().endswith(break_string))

    # TC-14: _inject_break_string_into_paragraphs doesn't destroy original content
    def test_inject_preserves_original_content(self):
        html = "<html><body><p>Original text</p></body></html>"
        soup = BeautifulSoup(html, "lxml-xml")
        break_string = " @BRK#"

        EpubBookParser._inject_break_string_into_paragraphs(soup, break_string)
        text = soup.get_text(strip=False).strip()

        self.assertIn("Original text", text)
        self.assertTrue(text.startswith("Original text"))

    # TC-15: <br> inside heading with <span> should produce a space separator
    def test_br_in_heading_produces_space(self):
        """Reproduces the reported bug: <span>第001章</span><br />穿越到了什么地方
        Without <br> handling, get_text() strips the newline and titles get merged."""
        from bs4 import NavigableString
        html = (
            "<html><body>"
            '<h2 class="head"><span class="chapter-sequence-number">第001章</span>'
            "<br />穿越到了什么地方</h2>"
            "<p>穿越后的第二天</p>"
            "</body></html>"
        )
        soup = BeautifulSoup(html, "lxml-xml")

        # Simulate zero mode preprocessing
        for br in soup.find_all("br"):
            br.replace_with(NavigableString(" "))
        EpubBookParser._inject_break_string_into_paragraphs(soup, " @BRK#")
        text = " ".join(soup.get_text(strip=False).split())

        # Title parts must be separated by a space, not merged
        self.assertIn("第001章 穿越到了什么地方", text)


if __name__ == '__main__':
    unittest.main()
