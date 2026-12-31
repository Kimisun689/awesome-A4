"""Unit tests for Multilingual Programmatic Topic & Use-Case Hubs."""
import json
import re
import unittest
from pathlib import Path
from html.parser import HTMLParser
from scripts.build_topic_hubs import load_hubs_data, build_topic_hubs, ORIGIN, WORDS

ROOT = Path(__file__).resolve().parent.parent


class TagExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.metas = []
        self.scripts = []
        self.html_attrs = {}
        self.in_script = False
        self.current_script = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "html":
            self.html_attrs = d
        elif tag == "link":
            self.links.append(d)
        elif tag == "meta":
            self.metas.append(d)
        elif tag == "script":
            if d.get("type") == "application/ld+json":
                self.in_script = True
                self.current_script = []

    def handle_data(self, data):
        if self.in_script:
            self.current_script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.in_script = False
            self.scripts.append("".join(self.current_script))


class TopicHubsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hubs = load_hubs_data(ROOT)
        cls.catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        cls.urls = build_topic_hubs(ROOT, cls.catalog)

    def test_topic_hubs_data_structure(self):
        self.assertEqual(len(self.hubs), 5, "Expected 5 curated topic hubs")
        expected_ids = {
            "offline-classroom-math",
            "low-ink-paper-games",
            "one-sheet-pocket-books",
            "a4-vs-us-letter-guide",
            "ngo-library-starter-pack"
        }
        actual_ids = {h["id"] for h in self.hubs}
        self.assertEqual(actual_ids, expected_ids)

        for hub in self.hubs:
            self.assertTrue(hub["icon"], f"Hub {hub['id']} must have an icon")
            self.assertTrue(len(hub["items"]) >= 2, f"Hub {hub['id']} must curate at least 2 items")
            self.assertIn("locales", hub)
            for lang in WORDS:
                self.assertIn(lang, hub["locales"], f"Hub {hub['id']} missing locale {lang}")
                loc = hub["locales"][lang]
                self.assertTrue(loc.get("title"), f"Hub {hub['id']} missing title for {lang}")
                self.assertTrue(loc.get("description"), f"Hub {hub['id']} missing description for {lang}")
                self.assertTrue(loc.get("lead"), f"Hub {hub['id']} missing lead for {lang}")
                self.assertTrue(loc.get("pedagogy"), f"Hub {hub['id']} missing pedagogy for {lang}")
                self.assertTrue(loc.get("print_guide"), f"Hub {hub['id']} missing print_guide for {lang}")

    def test_hub_html_metadata_and_canonical(self):
        docs = ROOT / "docs"
        test_file = docs / "hubs" / "offline-classroom-math" / "en" / "index.html"
        self.assertTrue(test_file.exists(), f"File {test_file} should exist")

        content = test_file.read_text(encoding="utf-8")
        parser = TagExtractor()
        parser.feed(content)

        canonicals = [l["href"] for l in parser.links if l.get("rel") == "canonical"]
        self.assertEqual(canonicals, ["https://linghui.github.io/awesome-A4/hubs/offline-classroom-math/en/"])

        hreflangs = {l.get("hreflang"): l.get("href") for l in parser.links if l.get("rel") == "alternate"}
        self.assertIn("en", hreflangs)
        self.assertIn("zh", hreflangs)
        self.assertIn("fr", hreflangs)
        self.assertIn("es", hreflangs)
        self.assertIn("sw", hreflangs)
        self.assertIn("pt-BR", hreflangs)
        self.assertIn("ar", hreflangs)
        self.assertIn("x-default", hreflangs)
        self.assertEqual(hreflangs["x-default"], hreflangs["en"])

        og_titles = [m.get("content") for m in parser.metas if m.get("property") == "og:title"]
        self.assertTrue(og_titles)
        self.assertIn("Offline Classroom Math", og_titles[0])

        twitter_cards = [m.get("content") for m in parser.metas if m.get("name") == "twitter:card"]
        self.assertEqual(twitter_cards, ["summary_large_image"])

    def test_schema_org_json_ld(self):
        docs = ROOT / "docs"
        test_file = docs / "hubs" / "offline-classroom-math" / "en" / "index.html"
        content = test_file.read_text(encoding="utf-8")
        parser = TagExtractor()
        parser.feed(content)

        self.assertTrue(parser.scripts, "Should contain JSON-LD script block")
        ld = json.loads(parser.scripts[0])
        self.assertIn("@graph", ld)
        graph = ld["@graph"]

        hub_node = next(n for n in graph if n.get("@id", "").endswith("#hub"))
        self.assertIn("CollectionPage", hub_node["@type"])
        self.assertIn("LearningResource", hub_node["@type"])
        self.assertEqual(hub_node["inLanguage"], "en")
        self.assertTrue(hub_node["isAccessibleForFree"])

        item_list = hub_node.get("mainEntity", {})
        self.assertEqual(item_list.get("@type"), "ItemList")
        self.assertEqual(item_list.get("numberOfItems"), 5)
        elements = item_list.get("itemListElement", [])
        self.assertEqual(len(elements), 5)
        self.assertEqual(elements[0]["position"], 1)
        self.assertTrue(elements[0]["url"].startswith(ORIGIN + "works/"))

        breadcrumb_node = next(n for n in graph if n.get("@type") == "BreadcrumbList")
        crumbs = breadcrumb_node["itemListElement"]
        self.assertEqual(len(crumbs), 4)
        self.assertEqual(crumbs[0]["name"], "Home")
        self.assertEqual(crumbs[1]["item"], ORIGIN + "browse/en/")
        self.assertEqual(crumbs[2]["item"], ORIGIN + "hubs/en/")

    def test_multilingual_arabic_rtl_and_chinese(self):
        docs = ROOT / "docs"
        ar_file = docs / "hubs" / "offline-classroom-math" / "ar" / "index.html"
        self.assertTrue(ar_file.exists())
        ar_content = ar_file.read_text(encoding="utf-8")
        parser_ar = TagExtractor()
        parser_ar.feed(ar_content)
        self.assertEqual(parser_ar.html_attrs.get("dir"), "rtl")
        self.assertEqual(parser_ar.html_attrs.get("lang"), "ar")

        zh_file = docs / "hubs" / "low-ink-paper-games" / "zh" / "index.html"
        self.assertTrue(zh_file.exists())
        zh_content = zh_file.read_text(encoding="utf-8")
        self.assertIn("低耗墨纸上双人对弈与益智桌游", zh_content)
        self.assertIn("即印即玩", zh_content)

    def test_all_35_hub_pages_generated(self):
        docs = ROOT / "docs"
        for hub in self.hubs:
            for lang in WORDS:
                p = docs / "hubs" / hub["id"] / lang / "index.html"
                self.assertTrue(p.exists(), f"Page {p} should exist")
                self.assertTrue(p.stat().st_size > 1000, f"Page {p} too small ({p.stat().st_size} bytes)")

    def test_hubs_directory_pages(self):
        docs = ROOT / "docs"
        for lang in WORDS:
            p = docs / "hubs" / lang / "index.html"
            self.assertTrue(p.exists(), f"Directory page {p} should exist")
            content = p.read_text(encoding="utf-8")
            self.assertIn("awesome-A4", content)
            for hub in self.hubs:
                self.assertIn(f"hubs/{hub['id']}/{lang}/", content)

    def test_llms_manifests_generated(self):
        docs = ROOT / "docs"
        llms = docs / "llms.txt"
        llms_full = docs / "llms-full.txt"
        self.assertTrue(llms.exists(), "llms.txt must exist")
        self.assertTrue(llms_full.exists(), "llms-full.txt must exist")

        llms_text = llms.read_text(encoding="utf-8")
        self.assertIn("Curated Thematic Topic & Use-Case Hubs", llms_text)
        for hub in self.hubs:
            self.assertIn(f"hubs/{hub['id']}/en/", llms_text)

        full_text = llms_full.read_text(encoding="utf-8")
        self.assertIn("Deep Knowledge Base & AI Citation Manifest", full_text)
        self.assertIn("Technical Architecture & Constraints", full_text)
        self.assertIn("ISO 216 Standard A4", full_text)
        for hub in self.hubs:
            self.assertIn(hub["id"], full_text)


if __name__ == "__main__":
    unittest.main()
