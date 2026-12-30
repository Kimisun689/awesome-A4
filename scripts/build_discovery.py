"""Build shareable, crawlable GitHub Pages routes from verified catalog entries."""
from datetime import datetime, timezone
import json
import re
import shutil
from html import escape
from page_tools import page_tools
from contributor_credits import load_public_credits
from contributor_recognition import WORDS as RECOGNITION
from build_contribute import write_ranking
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

ORIGIN = "https://linghui.github.io/awesome-A4/"
REPO = "https://github.com/Linghui/awesome-A4/"
ORG_ID = ORIGIN + "#organization"
SITE_ID = ORIGIN + "#website"
LICENSES = {"CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
            "Public Domain / CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/"}
# Map route directory codes to standard BCP 47 hreflang values consistent with build_contribute.py.
HREFLANG = {"pt": "pt-BR"}
# The existing high-stakes health handout remains in the gallery. Do not promote it
# via landing pages until its multilingual health instructions have been reviewed.
HOLD = {"clean-water-and-hygiene-guide"}
WORDS = {
    "en": ["Work details","Plain catalogue","Share","Link copied","Copy this link","Print settings","Source","Licence","Free A4 printables","Browse the gallery","Universal PDF","PDF preview","Portrait","Landscape","Single-sided","Double-sided"],
    "zh": ["作品详情","简明目录","分享","链接已复制","复制此链接","打印设置","原始文件","许可协议","免费 A4 打印作品","浏览画廊","通用 PDF","PDF 预览","竖版","横版","单面","双面"],
    "fr": ["Voir la fiche","Catalogue simple","Partager","Lien copié","Copier ce lien","Réglages d’impression","Source","Licence","Documents A4 gratuits à imprimer","Voir la galerie","PDF universel","Aperçu du PDF","Portrait","Paysage","Recto","Recto verso"],
    "es": ["Ver ficha","Catálogo sencillo","Compartir","Enlace copiado","Copia este enlace","Ajustes de impresión","Fuente","Licencia","Imprimibles A4 gratuitos","Ver la galería","PDF universal","Vista previa del PDF","Vertical","Horizontal","Una cara","Doble cara"],
    "sw": ["Maelezo ya kazi","Orodha rahisi","Shiriki","Kiungo kimenakiliwa","Nakili kiungo hiki","Mipangilio ya kuchapisha","Chanzo","Leseni","Vifaa vya bure vya kuchapisha vya A4","Tazama maktaba","PDF ya matumizi kwa wote","Muhtasari wa PDF","Wima","Mlalo","Upande mmoja","Pande mbili"],
    "pt": ["Ver detalhes","Catálogo simples","Compartilhar","Link copiado","Copie este link","Configurações de impressão","Fonte","Licença","Materiais A4 gratuitos para imprimir","Ver a galeria","PDF universal","Prévia do PDF","Retrato","Paisagem","Um lado","Frente e verso"],
    "ar": ["تفاصيل العمل","الفهرس المبسّط","مشاركة","تم نسخ الرابط","انسخ هذا الرابط","إعدادات الطباعة","المصدر","الترخيص","مواد مجانية للطباعة بحجم A4","تصفّح المعرض","ملف PDF عام","معاينة ملف PDF","عمودي","أفقي","وجه واحد","الوجهان"],
}
READING_CIRCLE_LABEL = {
    "en": "Print a reading circle",
    "zh": "儿童共读：从一张纸开始",
    "fr": "Imprimer une activité de lecture en groupe",
    "es": "Imprimir una actividad de lectura en grupo",
    "sw": "Chapisha shughuli ya kusoma pamoja",
    "pt": "Imprima uma atividade de leitura em grupo",
    "ar": "اطبع نشاطًا للقراءة الجماعية",
}
UI_EXTRA = {
    "en": ("Home", "Categories", "More in this category", "Free low-ink A4 printables in"),
    "zh": ("首页", "分类浏览", "同分类更多作品", "免费省墨 A4 打印分类："),
    "fr": ("Accueil", "Catégories", "Autres fiches dans cette catégorie", "Documents A4 gratuits à imprimer :"),
    "es": ("Inicio", "Categorías", "Más en esta categoría", "Imprimibles A4 gratuitos de"),
    "sw": ("Nyumbani", "Makundi", "Zaidi katika kundi hili", "Vifaa vya bure vya A4 vya"),
    "pt": ("Início", "Categorias", "Mais nesta categoria", "Materiais A4 gratuitos de"),
    "ar": ("الرئيسية", "التصنيفات", "المزيد في هذا التصنيف", "مواد A4 مجانية للطباعة في"),
}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,95}$", re.I)
ISO_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
RTL = {"ar", "fa", "he", "ur"}

def h(value):
    return escape(str(value), quote=True)

def hreflang_code(lang):
    return HREFLANG.get(lang, lang)

def home_href(up, lang):
    return up if lang == "en" else f"{up}?lang={lang}"

def iso_date_from_file(path):
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        return None

def item_lastmod(root, item):
    for key in ("updated_at", "created_at"):
        val = item.get(key)
        if isinstance(val, str):
            m = ISO_DATE.match(val.strip())
            if m:
                return m.group(1)
    if isinstance(item.get("path"), str):
        meta_path = root / item["path"] / "meta.json"
        if meta_path.is_file():
            return iso_date_from_file(meta_path)
    return None

def asset(root, raw, suffix):
    if not isinstance(raw, str) or not raw.startswith("printables/") or not raw.endswith(suffix):
        return None
    path = Path(raw)
    if path.is_absolute() or ".." in path.parts or not (root/path).is_file():
        return None
    return quote(path.as_posix(), safe="/-._")

def translated(item, lang, locales):
    values = item.get("i18n", {}).get(lang) or item.get("localized", {}).get(lang) or {}
    legacy = locales["items"].get(lang, {}).get(item["id"], ())
    return tuple(values.get(key) or item.get(key+"_"+lang) or
                 (legacy[i] if i < len(legacy) else "")
                 for i, key in enumerate(("title","summary","instructions")))

def alt_links(links):
    out = "".join(f'<link rel="alternate" hreflang="{h(hreflang_code(lang))}" href="{h(ORIGIN+path)}">\n'
                  for lang, path in links.items())
    if "en" in links:
        out += f'<link rel="alternate" hreflang="x-default" href="{h(ORIGIN+links["en"])}">\n'
    return out

def breadcrumb_html(crumbs, label="Breadcrumb"):
    parts = []
    for idx, (text, href) in enumerate(crumbs):
        if href and idx < len(crumbs) - 1:
            parts.append(f'<li><a href="{h(href)}">{h(text)}</a></li>')
        else:
            parts.append(f'<li aria-current="page">{h(text)}</li>')
    return f'<nav class="discovery-breadcrumb" aria-label="{h(label)}"><ol>{"".join(parts)}</ol></nav>'

def breadcrumb_ld(crumbs_abs):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": idx, "name": name, "item": url}
            for idx, (name, url) in enumerate(crumbs_abs, 1)
        ],
    }

def document(lang, path, title, desc, body, links, up, image=None, structured=None, recognition=False, directory_analytics=False, include_credit_styles=False):
    exact = ORIGIN + path
    direction = "rtl" if lang in RTL else "ltr"
    og_locale = hreflang_code(lang).replace("-", "_")
    image_meta = (
        f'<meta property="og:image" content="{h(ORIGIN+image)}">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:image" content="{h(ORIGIN+image)}">\n'
    ) if image else '<meta name="twitter:card" content="summary">\n'
    twitter_meta = (
        '<meta name="twitter:site" content="@a44world">\n'
        f'<meta name="twitter:title" content="{h(title)}">\n'
        f'<meta name="twitter:description" content="{h(desc)}">\n'
    )
    ld = ('<script type="application/ld+json">'+
          json.dumps(structured,ensure_ascii=False).replace("<",r"\u003c")+"</script>") if structured else ""
    script = f'<script src="{up}page-share.js" defer></script>'
    credit_styles = f'<link rel="stylesheet" href="{up}contributor-recognition.css">' if (include_credit_styles or recognition) else ""
    index_policy = '<meta name="robots" content="noindex">' if recognition else ""
    if include_credit_styles or directory_analytics:
        script += f'\n<script src="{up}a4-analytics.js?v=11" defer></script>'
    return f"""<!doctype html>
<html lang="{h(lang)}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · awesome-A4</title>
<meta name="description" content="{h(desc)}">
{index_policy}
<link rel="canonical" href="{h(exact)}">
{alt_links(links)}<meta property="og:type" content="website">
<meta property="og:site_name" content="awesome-A4">
<meta property="og:locale" content="{h(og_locale)}">
<meta property="og:title" content="{h(title)}">
<meta property="og:description" content="{h(desc)}">
<meta property="og:url" content="{h(exact)}">
{image_meta}{twitter_meta}{ld}
<link rel="stylesheet" href="{up}gallery.css">
<link rel="stylesheet" href="{up}discovery.css">
<link rel="stylesheet" href="{up}page-tools.css">
{credit_styles}
{script}
</head><body><main class="shell discovery-shell">
{body}
</main></body></html>
"""

def write_page(docs, lang, path, title, desc, body, links, up, **extra):
    file = docs/path/"index.html"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(document(lang,path,title,desc,body,links,up,**extra),encoding="utf-8")

def write_llms_files(docs, cat_order, cat_names_en, cat_records_en, pilot_langs, total_works):
    lines = [
        "# awesome-A4",
        "",
        "> Free, open-source, CC0-1.0 public-domain library of low-ink black-and-white A4 printable PDFs for offline learning, games, paper crafts, pocket books, and practical tools.",
        "",
        "## Core Facts",
        f"- Live site: {ORIGIN}",
        f"- Source repository: {REPO}",
        f"- Verified printables in current build: {total_works}",
        f"- Core languages (7): en, zh, fr, es, sw, pt (pt-BR), ar",
        f"- Additional language pilots ({len(pilot_langs)}): {', '.join(pilot_langs) if pilot_langs else 'none'}",
        "- License: Content CC0-1.0 (Public Domain); Code MIT",
        "- Print format: Standard ISO A4 (210 x 297 mm), monochrome ink-saving vector PDFs; compatible with US Letter via Fit to Page (except 1:1 rulers/protractors).",
        "- Official X: https://x.com/a44world",
        "",
        "## Key Entry Points",
        f"- [Interactive Gallery]({ORIGIN})",
        f"- [Plain Low-Data Catalogue (English)]({ORIGIN}browse/en/)",
        f"- [Plain Low-Data Catalogue (Chinese)]({ORIGIN}browse/zh/)",
        f"- [Reading Circle Starter Pack]({ORIGIN}reading-circle/en/)",
        f"- [Volunteer Printing Pilot]({ORIGIN}community-print/en/)",
        f"- [Contributor Programme]({ORIGIN}contribute/en/)",
        f"- [Complete Catalog Markdown]({ORIGIN}llms-full.txt)",
        f"- [XML Sitemap]({ORIGIN}sitemap.xml)",
        "",
        "## Categories (English)",
    ]
    for cid in cat_order:
        items = cat_records_en.get(cid, [])
        if items:
            cname = cat_names_en.get(cid, cid)
            noun = "printable" if len(items) == 1 else "printables"
            lines.append(f"- [{cname} ({len(items)} {noun})]({ORIGIN}category/{cid}/en/)")
    if pilot_langs:
        lines.append("")
        lines.append("## Language Pilots")
        for pl in pilot_langs:
            lines.append(f"- [{pl}]({ORIGIN}language-pilots/{pl}/)")
    (docs / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    full_lines = [
        "# awesome-A4 — Full English Printable Catalog",
        "",
        f"Source: {ORIGIN} | Repository: {REPO} | License: CC0-1.0",
        "",
    ]
    for cid in cat_order:
        items = cat_records_en.get(cid, [])
        if not items:
            continue
        cname = cat_names_en.get(cid, cid)
        full_lines.append(f"## {cname} ({len(items)})")
        full_lines.append("")
        for v in items:
            full_lines.append(
                f"- **{v['title']}** ({v['size']}): {v['desc']} — [Details]({ORIGIN}{v['path']}) | [PDF]({ORIGIN}{v['pdf']})"
            )
        full_lines.append("")
    (docs / "llms-full.txt").write_text("\n".join(full_lines), encoding="utf-8")

def build_discovery(root, catalog):
    docs = root/"docs"
    locale_source = (docs/"gallery-locales.js").read_text(encoding="utf-8")
    match = re.search(r"window\.A4_LOCALES\s*=\s*(\{.*\})\s*;",locale_source,re.S)
    if not match:
        raise ValueError("Gallery locale catalogue is not available")
    locales=json.loads(match[1])
    public_credits=load_public_credits(root)
    cat_meta_file = root / "scripts" / "categories.json"
    cat_order = [c["id"] for c in json.loads(cat_meta_file.read_text(encoding="utf-8"))] if cat_meta_file.is_file() else []
    records={lang:[] for lang in WORDS}
    cat_records={}
    works={}
    work_books=[]
    sitemap_entries={}

    def add_sitemap(url, lastmod=None):
        prev = sitemap_entries.get(url)
        if prev is None or (lastmod and (prev == "" or lastmod > prev)):
            sitemap_entries[url] = lastmod or ""

    add_sitemap(ORIGIN, iso_date_from_file(docs / "index.html") if (docs / "index.html").is_file() else None)

    for item in catalog["items"]:
        slug=item["id"]
        if slug in HOLD or not SLUG.fullmatch(slug) or item.get("license") not in LICENSES:
            continue
        category = item.get("category") if isinstance(item.get("category"), str) and SLUG.fullmatch(item.get("category")) else ""
        lastmod = item_lastmod(root, item)
        book={}
        for lang,words in WORDS.items():
            editions=item.get("editions",{})
            ed=editions.get(lang) or editions.get("universal")
            if not ed:
                continue
            universal=ed is editions.get("universal")
            title,summary,instructions=translated(item,lang,locales)
            pdf=asset(root,ed.get("pdf"),".pdf")
            if not all((title,summary,pdf)):
                continue
            image=asset(root,ed.get("preview"),".png")
            source=asset(root,item["path"]+"/sources.md",".md")
            entry = dict(slug=slug,category=category,path=f"works/{slug}/{lang}/",title=title,desc=summary,
                         instructions=instructions,pdf=pdf,image=image,universal=universal,lastmod=lastmod,
                         size=f"{max(1, round((root / pdf).stat().st_size / 1024))} KiB",
                         source=REPO+"blob/main/"+source if source else REPO+"tree/main/"+quote(item["path"],safe="/-._"))
            book[lang]=entry
        paths={lang:v["path"] for lang,v in book.items()}
        for lang,v in book.items():
            records[lang].append(v)
            if category:
                cat_records.setdefault(category, {l: [] for l in WORDS})[lang].append(v)
        if paths:
            works[slug]=paths
            work_books.append((item, slug, category, book, paths))
            # Clear the generated slug (only paths owned by this generator).
            work_dir=docs/"works"/slug
            if work_dir.exists():
                shutil.rmtree(work_dir)

    # Order categories consistently using categories.json plus any extra valid category keys.
    all_cats = [c for c in cat_order if c in cat_records] + sorted(c for c in cat_records if c not in cat_order)
    cat_paths_map = {
        cid: {lang: f"category/{cid}/{lang}/" for lang in WORDS if cat_records[cid][lang]}
        for cid in all_cats
    }

    # Render individual work pages with breadcrumbs, descriptive image alt, related links, and JSON-LD @graph.
    for item, slug, category, book, paths in work_books:
        for lang, v in book.items():
            w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, _, more_lbl, _ = UI_EXTRA[lang]
            exact=ORIGIN+v["path"]; up="../../../"
            cat_name = locales.get("categories", {}).get(lang, {}).get(category, "") if category else ""
            cat_rel = f"category/{category}/{lang}/" if (category and lang in cat_paths_map.get(category, {})) else ""
            crumbs_rel = [(home_lbl, home_href(up, lang)), (w[1], f"{up}browse/{lang}/")]
            crumbs_abs = [(home_lbl, ORIGIN), (w[1], f"{ORIGIN}browse/{lang}/")]
            if cat_name and cat_rel:
                crumbs_rel.append((cat_name, up + cat_rel))
                crumbs_abs.append((cat_name, ORIGIN + cat_rel))
            crumbs_rel.append((v["title"], None))
            crumbs_abs.append((v["title"], exact))

            fact = ["A4 · 210 × 297 mm", f'{item["pages"]} {ui["page"] if item["pages"]==1 else ui["pages"]}']
            if item.get("orientation") in ("portrait","landscape"):
                fact.append(w[12] if item["orientation"]=="portrait" else w[13])
            if item.get("print_mode") in ("single-sided","double-sided"):
                fact.append(w[14] if item["print_mode"]=="single-sided" else w[15])
            if v["universal"]:
                fact.append(w[10])
            facts="".join(f"<li>{h(term)}</li>" for term in fact)
            text=(f'<section><h2>{h(w[5])}</h2><p>{h(v["instructions"])}</p></section>' if v["instructions"] else "")
            alt_text = f'{v["title"]} — {w[11]} (A4)'
            preview=(f'<figure class="discovery-preview"><img src="{up}{h(v["image"])}" alt="{h(alt_text)}" loading="lazy" decoding="async"></figure>' if v["image"] else "")
            tools = page_tools(paths,lang,up,exact,v["title"])
            display_name=public_credits.get(slug)
            credit=(f'<p class="work-contributor"><span>{h(RECOGNITION[lang][0])}</span> '
                    f'<bdi dir="auto">{h(display_name)}</bdi></p>') if display_name else ""

            related_html = ""
            if category and len(cat_records.get(category, {}).get(lang, [])) > 1:
                peers = cat_records[category][lang]
                idx = next((i for i, p in enumerate(peers) if p["slug"] == slug), 0)
                picks = []
                for offset in range(1, min(7, len(peers))):
                    picks.append(peers[(idx + offset) % len(peers)])
                rel_items = "".join(
                    f'<li><a href="{up}{h(p["path"])}">{h(p["title"])}</a></li>'
                    for p in picks
                )
                cat_heading = f'{more_lbl}: {cat_name}' if cat_name else more_lbl
                related_html = f'<section class="discovery-related"><h2>{h(cat_heading)}</h2><ul>{rel_items}</ul></section>'

            body=f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>{tools}</header>
{breadcrumb_html(crumbs_rel)}
<article><h1>{h(v['title'])}</h1>{credit}<p class="discovery-lead">{h(v['desc'])}</p><ul class="discovery-facts">{facts}</ul>
<div class="discovery-actions"><a class="primary" href="{up}{h(v['pdf'])}" download>{h(ui['download'])} · <bdi>{h(v['size'])}</bdi></a>
</div>
<details class="discovery-copy"><summary>{h(w[4])}</summary><input readonly aria-label="{h(w[4])}" value="{h(exact)}"></details>
{preview}{text}
<p class="discovery-credits"><a href="{h(v['source'])}">{h(w[6])}</a> · <a rel="license" href="{h(LICENSES[item['license']])}">{h(w[7])}: <bdi>{h(item['license'])}</bdi></a></p>
{related_html}
</article>"""
            work_entity = {
                "@type": "CreativeWork",
                "@id": exact + "#work",
                "name": v["title"],
                "description": v["desc"],
                "url": exact,
                "inLanguage": hreflang_code(lang),
                "isAccessibleForFree": True,
                "license": LICENSES[item["license"]],
                "publisher": {"@id": ORG_ID},
                "isPartOf": {"@id": SITE_ID},
                "encoding": {"@type": "MediaObject", "contentUrl": ORIGIN+v["pdf"], "encodingFormat": "application/pdf"},
            }
            if v["image"]:
                work_entity["image"] = ORIGIN + v["image"]
            structured = {"@context": "https://schema.org", "@graph": [work_entity, breadcrumb_ld(crumbs_abs)]}
            write_page(docs,lang,v["path"],v["title"],v["desc"],body,paths,up,image=v["image"],structured=structured,include_credit_styles=True)
            add_sitemap(exact, v["lastmod"])

    # Render static multilingual category hub pages (/category/<cat>/<lang>/).
    cat_root = docs / "category"
    if cat_root.exists():
        shutil.rmtree(cat_root)
    cat_count = 0
    for cid in all_cats:
        cpaths = cat_paths_map[cid]
        for lang, path in cpaths.items():
            w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, cats_lbl, _, desc_prefix = UI_EXTRA[lang]
            up = "../../../"
            exact = ORIGIN + path
            cat_name = locales.get("categories", {}).get(lang, {}).get(cid, cid)
            items = cat_records[cid][lang]
            cat_desc = f"{desc_prefix} {cat_name} ({len(items)}). {ui['intro']}"
            if len(cat_desc) > 155:
                cat_desc = f"{desc_prefix} {cat_name} ({len(items)})."
            crumbs_rel = [(home_lbl, home_href(up, lang)), (w[1], f"{up}browse/{lang}/"), (cat_name, None)]
            crumbs_abs = [(home_lbl, ORIGIN), (w[1], f"{ORIGIN}browse/{lang}/"), (cat_name, exact)]
            sibling_nav = "".join(
                f'<span class="discovery-cat-current" aria-current="page">{h(locales.get("categories",{}).get(lang,{}).get(c,c))}</span>'
                if c == cid else
                f'<a href="{up}category/{h(c)}/{lang}/">{h(locales.get("categories",{}).get(lang,{}).get(c,c))}</a>'
                for c in all_cats if lang in cat_paths_map.get(c, {})
            )
            entries = "".join(
                f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                for v in items
            )
            tools = page_tools(cpaths, lang, up, exact, cat_name)
            body = f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>{tools}</header>
{breadcrumb_html(crumbs_rel)}
<h1>{h(cat_name)}</h1>
<p class="discovery-lead">{h(cat_desc)}</p>
<nav class="discovery-cats" aria-label="{h(cats_lbl)}">{sibling_nav}</nav>
<ul class="discovery-list">{entries}</ul>"""
            item_list = {
                "@type": "ItemList",
                "numberOfItems": len(items),
                "itemListElement": [
                    {"@type": "ListItem", "position": idx, "name": v["title"], "url": ORIGIN + v["path"]}
                    for idx, v in enumerate(items, 1)
                ],
            }
            structured = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "CollectionPage",
                        "@id": exact + "#collection",
                        "name": cat_name,
                        "description": cat_desc,
                        "url": exact,
                        "inLanguage": hreflang_code(lang),
                        "isPartOf": {"@id": SITE_ID},
                        "publisher": {"@id": ORG_ID},
                        "mainEntity": item_list,
                    },
                    breadcrumb_ld(crumbs_abs),
                ],
            }
            first_img = next((v["image"] for v in items if v["image"]), None)
            write_page(docs, lang, path, f"{cat_name} · {w[8]}", cat_desc, body, cpaths, up,
                       image=first_img, structured=structured, directory_analytics=True)
            cat_lastmod = max((v["lastmod"] for v in items if v["lastmod"]), default=None)
            add_sitemap(exact, cat_lastmod)
            cat_count += 1

    reading_circle = {
        lang: f"reading-circle/{lang}/"
        for lang in WORDS
        if (docs / "reading-circle" / lang / "index.html").is_file()
    }
    for path in reading_circle.values():
        add_sitemap(ORIGIN + path, iso_date_from_file(docs / path / "index.html"))

    dirs={lang:f"browse/{lang}/" for lang in WORDS if records[lang]}
    for lang,path in dirs.items():
        w=WORDS[lang]; ui=locales["chrome"][lang]; home_lbl, cats_lbl, _, _ = UI_EXTRA[lang]; up="../../"
        exact = ORIGIN + path
        cat_links_html = ""
        cat_list_ld = []
        sections_html = ""
        lang_cats = [c for c in all_cats if cat_records.get(c, {}).get(lang)]
        if lang_cats:
            cat_links_html = (
                f'<nav class="discovery-cats" aria-label="{h(cats_lbl)}">'
                + "".join(
                    f'<a href="{up}category/{h(c)}/{lang}/">{h(locales.get("categories",{}).get(lang,{}).get(c,c))} ({len(cat_records[c][lang])})</a>'
                    for c in lang_cats
                )
                + "</nav>"
            )
            for pos, c in enumerate(lang_cats, 1):
                cname = locales.get("categories", {}).get(lang, {}).get(c, c)
                cat_list_ld.append({"@type": "ListItem", "position": pos, "name": cname, "url": f"{ORIGIN}category/{c}/{lang}/"})
                c_entries = "".join(
                    f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                    for v in cat_records[c][lang]
                )
                sections_html += f'<section class="discovery-group"><h2><a href="{up}category/{h(c)}/{lang}/">{h(cname)}</a></h2><ul class="discovery-list">{c_entries}</ul></section>'
            uncat = [v for v in records[lang] if not v["category"]]
            if uncat:
                u_entries = "".join(
                    f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                    for v in uncat
                )
                sections_html += f'<ul class="discovery-list">{u_entries}</ul>'
        else:
            entries="".join(
                f'<li><a href="{up}{h(v["path"])}">{h(v["title"])}</a> · <a href="{up}{h(v["pdf"])}" download>{h(ui["download"])} · <bdi>{h(v["size"])}</bdi></a><p>{h(v["desc"])}</p></li>'
                for v in records[lang])
            sections_html = f'<ul class="discovery-list">{entries}</ul>'

        tools = page_tools(dirs,lang,up,exact,w[8])
        reading_link = (
            f'<p><a href="{up}{h(reading_circle[lang])}">{h(READING_CIRCLE_LABEL[lang])}</a></p>'
            if lang in reading_circle else ""
        )
        crumbs_abs = [(home_lbl, ORIGIN), (w[8], exact)]
        collection_entity = {
            "@type": "CollectionPage",
            "@id": exact + "#collection",
            "name": w[8],
            "description": ui["intro"],
            "url": exact,
            "inLanguage": hreflang_code(lang),
            "isPartOf": {"@id": SITE_ID},
            "publisher": {"@id": ORG_ID},
        }
        if cat_list_ld:
            collection_entity["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(cat_list_ld), "itemListElement": cat_list_ld}
        structured = {"@context": "https://schema.org", "@graph": [collection_entity, breadcrumb_ld(crumbs_abs)]}
        body=f"""<header class="discovery-bar"><a class="brand" href="{home_href(up, lang)}">awesome-A4</a><a class="quiet" href="{home_href(up, lang)}">{h(w[9])}</a>{tools}</header>
<h1>{h(w[8])}</h1>{reading_link}{cat_links_html}{sections_html}"""
        write_page(docs,lang,path,w[8],ui["intro"],body,dirs,up,structured=structured,directory_analytics=True)
        browse_lastmod = max((v["lastmod"] for v in records[lang] if v["lastmod"]), default=None)
        add_sitemap(exact, browse_lastmod)

    rankings={lang:f"recognition/{lang}/" for lang in RECOGNITION}
    for lang in rankings:
        write_ranking(docs, lang)
    manifest={"works":works,"directories":dirs,"categories":cat_paths_map,"strings":{lang:w[:2] for lang,w in WORDS.items()},
              "recognition":{lang:{"path":path,"label":RECOGNITION[lang][1],"byline":RECOGNITION[lang][0]}
                             for lang,path in rankings.items()}}
    (docs/"discovery-data.js").write_text("window.A4_DISCOVERY = "+json.dumps(manifest,ensure_ascii=False)+";\n",encoding="utf-8")

    for lang in WORDS:
        pilot_path = f"community-print/{lang}/"
        if (docs / pilot_path / "index.html").is_file():
            add_sitemap(ORIGIN + pilot_path, iso_date_from_file(docs / pilot_path / "index.html"))
    for lang in WORDS:
        path = f"contribute/{lang}/"
        if (docs / path / "index.html").is_file():
            add_sitemap(ORIGIN + path, iso_date_from_file(docs / path / "index.html"))

    pilot_langs = []
    pilots_dir = docs / "language-pilots"
    if pilots_dir.is_dir():
        for pilot_index in sorted(pilots_dir.glob("*/index.html")):
            pl = pilot_index.parent.name
            if SLUG.fullmatch(pl):
                pilot_langs.append(pl)
                add_sitemap(f"{ORIGIN}language-pilots/{pl}/", iso_date_from_file(pilot_index))

    write_llms_files(
        docs,
        all_cats,
        locales.get("categories", {}).get("en", {}),
        {c: cat_records[c]["en"] for c in all_cats},
        pilot_langs,
        len(works),
    )

    ns="http://www.sitemaps.org/schemas/sitemap/0.9"; ET.register_namespace("",ns)
    tag=lambda s:"{"+ns+"}"+s
    xml=ET.Element(tag("urlset"))
    for url in sorted(sitemap_entries):
        node = ET.SubElement(xml, tag("url"))
        ET.SubElement(node, tag("loc")).text = url
        if sitemap_entries[url]:
            ET.SubElement(node, tag("lastmod")).text = sitemap_entries[url]
    ET.ElementTree(xml).write(docs/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    print(f"Discovery: {sum(map(len,works.values()))} work pages, {cat_count} category pages, {len(dirs)} directory pages, {len(pilot_langs)} pilot routes.")
    return manifest


if __name__=="__main__":
    root=Path(__file__).resolve().parent.parent
    build_discovery(root,json.loads((root/"docs/catalog.json").read_text(encoding="utf-8")))
