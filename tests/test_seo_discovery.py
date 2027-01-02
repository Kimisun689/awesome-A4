import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from build_discovery import ORIGIN, build_discovery


def extract_json_ld(html_text):
    matches = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_text, re.S)
    return [json.loads(m) for m in matches]


def node_map(graph):
    nodes = {}
    for n in graph.get("@graph", []):
        t = n.get("@type")
        if isinstance(t, list):
            for sub in t:
                nodes[sub] = n
        elif t:
            nodes[t] = n
    return nodes


class SeoDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.docs = self.root / "docs"
        self.docs.mkdir()
        shutil.copyfile(REPO / "docs/gallery-locales.js", self.docs / "gallery-locales.js")
        shutil.copyfile(REPO / "docs/index.html", self.docs / "index.html")
        (self.root / "scripts").mkdir()
        shutil.copyfile(REPO / "scripts/categories.json", self.root / "scripts/categories.json")
        for pl in ("hi", "vi"):
            pdir = self.docs / "language-pilots" / pl
            (pdir / "assets").mkdir(parents=True)
            (pdir / "assets" / "sample.pdf").write_bytes(b"%PDF-1.4\npilot")
            (pdir / "index.html").write_text(
                f'<!doctype html><html lang="{pl}"><head>'
                f'<link rel="canonical" href="{ORIGIN}language-pilots/{pl}/"></head>'
                f'<body><a href="assets/sample.pdf">PDF</a></body></html>',
                encoding="utf-8",
            )

        self.langs = ("en", "zh", "fr", "es", "sw", "pt", "ar")
        items = []
        for idx, slug in enumerate(("paper-fan-a", "paper-fan-b"), 1):
            rel = f"printables/01-paper-crafts/{slug}"
            (self.root / rel).mkdir(parents=True)
            (self.root / rel / "printable.pdf").write_bytes(b"%PDF-1.4\nfixture")
            (self.root / rel / "preview.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
            items.append({
                "id": slug,
                "category": "01-paper-crafts",
                "path": rel,
                "pages": 1,
                "created_at": f"2026-12-0{idx}",
                "license": "CC0-1.0",
                "ink_friendly": True,
                "tools_needed": ["none"],
                "editions": {
                    lang: {"pdf": f"{rel}/printable.pdf", "preview": f"{rel}/preview.png"}
                    for lang in self.langs
                },
                "i18n": {
                    lang: {
                        "title": f"Work {idx} {lang}",
                        "summary": f"Summary {idx} {lang}",
                        "instructions": "1. Fold along center line.\n2. Crease firmly.",
                    }
                    for lang in self.langs
                },
            })

        math_rel = "printables/04-learning-and-kids/kids-math-sheet"
        (self.root / math_rel).mkdir(parents=True)
        (self.root / math_rel / "printable.pdf").write_bytes(b"%PDF-1.4\nmath fixture")
        (self.root / math_rel / "preview.png").write_bytes(b"\x89PNG\r\n\x1a\nmath fixture")
        items.append({
            "id": "kids-math-sheet",
            "category": "04-learning-and-kids",
            "path": math_rel,
            "pages": 1,
            "created_at": "2026-12-03",
            "license": "CC0-1.0",
            "ink_friendly": True,
            "tools_needed": ["pen"],
            "editions": {
                lang: {"pdf": f"{math_rel}/printable.pdf", "preview": f"{math_rel}/preview.png"}
                for lang in self.langs
            },
            "i18n": {
                lang: {
                    "title": f"Math {lang}",
                    "summary": f"Math summary {lang}",
                    "instructions": "1. Solve problem.\n2. Check answer.",
                }
                for lang in self.langs
            },
        })
        self.catalog = {"items": items}

    def test_sitemap_includes_verified_pilots_categories_and_lastmod_and_excludes_recognition(self):
        build_discovery(self.root, self.catalog)
        xml = ET.parse(self.docs / "sitemap.xml").getroot()
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = {u.findtext("s:loc", namespaces=ns): u.findtext("s:lastmod", namespaces=ns)
                for u in xml.findall("s:url", namespaces=ns)}
        self.assertIn(f"{ORIGIN}language-pilots/hi/", locs)
        self.assertIn(f"{ORIGIN}language-pilots/vi/", locs)
        self.assertIn(f"{ORIGIN}category/01-paper-crafts/en/", locs)
        self.assertIn(f"{ORIGIN}category/04-learning-and-kids/en/", locs)
        self.assertIn(f"{ORIGIN}works/paper-fan-a/en/", locs)
        self.assertEqual(locs[f"{ORIGIN}works/paper-fan-a/en/"], "2026-12-01")
        self.assertFalse(any("/recognition/" in url for url in locs))

    def test_hreflang_twitter_breadcrumbs_related_and_json_ld(self):
        build_discovery(self.root, self.catalog)
        work_en = (self.docs / "works/paper-fan-a/en/index.html").read_text(encoding="utf-8")
        self.assertIn('hreflang="pt-BR"', work_en)
        self.assertIn(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN}works/paper-fan-a/en/">', work_en)
        self.assertIn('name="twitter:card" content="summary_large_image"', work_en)
        self.assertIn('class="discovery-breadcrumb"', work_en)
        self.assertIn('href="../../../category/01-paper-crafts/en/"', work_en)
        self.assertIn('href="../../../works/paper-fan-b/en/"', work_en)
        self.assertIn('href="../../../"', work_en)
        self.assertNotIn('href="../../../?lang=en"', work_en)

        graphs = extract_json_ld(work_en)
        self.assertEqual(len(graphs), 1)
        nodes = node_map(graphs[0])
        self.assertIn("CreativeWork", nodes)
        self.assertIn("HowTo", nodes)
        self.assertIn("BreadcrumbList", nodes)
        self.assertTrue(nodes["CreativeWork"]["image"].endswith("preview.png"))
        self.assertEqual(nodes["HowTo"]["estimatedCost"]["value"], "0")
        self.assertEqual(nodes["CreativeWork"]["material"], "A4 Paper (80 gsm)")

        cat_en = (self.docs / "category/01-paper-crafts/en/index.html").read_text(encoding="utf-8")
        self.assertIn('hreflang="pt-BR"', cat_en)
        self.assertIn('hreflang="x-default"', cat_en)
        cat_graphs = extract_json_ld(cat_en)
        cat_nodes = node_map(cat_graphs[0])
        self.assertIn("CollectionPage", cat_nodes)
        self.assertEqual(cat_nodes["CollectionPage"]["mainEntity"]["numberOfItems"], 2)

        llms = (self.docs / "llms.txt").read_text(encoding="utf-8")
        llms_full = (self.docs / "llms-full.txt").read_text(encoding="utf-8")
        self.assertIn("language-pilots/hi/", llms)
        self.assertIn("category/01-paper-crafts/en/", llms)
        self.assertIn("Work 1 en", llms_full)

    def test_learning_resource_schema_and_facts_badges(self):
        build_discovery(self.root, self.catalog)
        math_en = (self.docs / "works/kids-math-sheet/en/index.html").read_text(encoding="utf-8")
        graphs = extract_json_ld(math_en)
        self.assertEqual(len(graphs), 1)
        nodes = node_map(graphs[0])
        self.assertIn("LearningResource", nodes)
        self.assertEqual(nodes["LearningResource"]["learningResourceType"], "Worksheet")
        self.assertEqual(nodes["LearningResource"]["teaches"], "Math en")
        self.assertEqual(nodes["LearningResource"]["audience"]["educationalRole"], "student")
        self.assertIn("Monochrome vector (ink-saving)", math_en)
        self.assertIn("100% Free / CC0", math_en)

    def test_homepage_has_updated_metadata_hreflang_and_valid_ld(self):
        home = (REPO / "docs/index.html").read_text(encoding="utf-8")
        self.assertNotIn('data-share-url="https://linghui.github.io/awesome-A4/?lang=en"', home)
        self.assertIn('hreflang="x-default"', home)
        self.assertIn('hreflang="pt-BR"', home)
        graphs = extract_json_ld(home)
        self.assertEqual(len(graphs), 1)
        types = {n["@type"] for n in graphs[0]["@graph"]}
        self.assertEqual(types, {"Organization", "WebSite"})


if __name__ == "__main__":
    unittest.main()
