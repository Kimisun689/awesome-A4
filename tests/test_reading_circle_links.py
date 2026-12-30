import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class ReadingCircleLinkTests(unittest.TestCase):
    def test_reading_circle_links_use_canonical_works_not_source_html(self):
        pages = list((REPO / "docs/reading-circle").glob("*/index.html"))
        self.assertTrue(pages)
        for html_file in pages:
            text = html_file.read_text(encoding="utf-8")
            self.assertNotIn("/source.html", text, f"Raw source.html link found in {html_file}")
            self.assertIn("/works/", text)


if __name__ == "__main__":
    unittest.main()
