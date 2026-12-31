"""Build multilingual programmatic SEO/GEO Topic & Use-Case Landing Hubs."""
import json
import re
import shutil
from html import escape
from pathlib import Path
from urllib.parse import quote
from page_tools import page_tools

ORIGIN = "https://linghui.github.io/awesome-A4/"
REPO = "https://github.com/Linghui/awesome-A4/"
SITE_ID = ORIGIN + "#website"
ORG_ID = ORIGIN + "#organization"
LICENSES = {
    "CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "Public Domain / CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/"
}

WORDS = {
    "en": ["Work details","Plain catalogue","Share","Link copied","Copy this link","Print settings","Source","Licence","Free A4 printables","Browse the gallery","Universal PDF","PDF preview","Portrait","Landscape","Single-sided","Double-sided"],
    "zh": ["作品详情","简明目录","分享","链接已复制","复制此链接","打印设置","原始文件","许可协议","免费 A4 打印作品","浏览画廊","通用 PDF","PDF 预览","竖版","横版","单面","双面"],
    "fr": ["Voir la fiche","Catalogue simple","Partager","Lien copié","Copier ce lien","Réglages d’impression","Source","Licence","Documents A4 gratuits à imprimer","Voir la galerie","PDF universel","Aperçu du PDF","Portrait","Paysage","Recto","Recto verso"],
    "es": ["Ver ficha","Catálogo sencillo","Compartir","Enlace copiado","Copia este enlace","Ajustes de impresión","Fuente","Licencia","Imprimibles A4 gratuitos","Ver la galería","PDF universal","Vista previa del PDF","Vertical","Horizontal","Una cara","Doble cara"],
    "sw": ["Maelezo ya kazi","Orodha rahisi","Shiriki","Kiungo kimenakiliwa","Nakili kiungo hiki","Mipangilio ya kuchapisha","Chanzo","Leseni","Vifaa vya bure vya kuchapisha vya A4","Tazama maktaba","PDF ya matumizi kwa wote","Muhtasari avya PDF","Wima","Mlalo","Upande mmoja","Pande mbili"],
    "pt": ["Ver detalhes","Catálogo simples","Compartilhar","Link copiado","Copie este link","Configurações de impressão","Fonte","Licença","Materiais A4 gratuitos para imprimir","Ver a galeria","PDF universal","Prévia do PDF","Retrato","Paisagem","Um lado","Frente e verso"],
    "ar": ["تفاصيل العمل","الفهرس المبسّط","مشاركة","تم نسخ الرابط","انسخ هذا الرابط","إعدادات الطباعة","المصدر","الترخيص","مواد مجانية للطباعة بحجم A4","تصفّح المعرض","ملف PDF عام","معاينة ملف PDF","عمودي","أفقي","وجه واحد","الوجهان"],
}

HUB_LABELS = {
    "en": {
        "hubs_title": "Curated Topic & Use-Case Hubs",
        "hubs_desc": "Thematic collections of free, ink-saving A4 printables curated for educators, families, and makers.",
        "curated_heading": "Curated Printables in this Collection",
        "pedagogy_heading": "Educational Context & Classroom Notes",
        "print_guide_heading": "Recommended Print Settings & Calibration",
        "other_hubs_heading": "Explore Other Thematic Collections",
        "download_all": "Direct PDF Downloads",
        "view_details": "View Details",
        "free_badge": "100% Free · CC0 Public Domain",
        "low_ink_badge": "Monochrome Vector · Ink-Saving",
        "offline_badge": "Zero Screen · Offline First",
    },
    "zh": {
        "hubs_title": "主题精选与场景教育专题",
        "hubs_desc": "为教育工作者、家庭自育与手工爱好者精心策划的 A4 黑白省墨主题合集。",
        "curated_heading": "本专题精选打印作品",
        "pedagogy_heading": "教育背景与教学建议",
        "print_guide_heading": "推荐打印设置与尺寸校准",
        "other_hubs_heading": "浏览其他精选主题专题",
        "download_all": "PDF 直接下载",
        "view_details": "查看作品详情",
        "free_badge": "完全免费 · CC0 公共领域",
        "low_ink_badge": "黑白矢量 · 极省油墨",
        "offline_badge": "脱离屏幕 · 纯纸面学习",
    },
    "fr": {
        "hubs_title": "Collections thématiques et dossiers pédagogiques",
        "hubs_desc": "Sélections thématiques d’imprimables A4 économiques pour enseignants, familles et créateurs.",
        "curated_heading": "Ressources sélectionnées dans cette collection",
        "pedagogy_heading": "Contexte pédagogique et conseils d'utilisation",
        "print_guide_heading": "Paramètres d'impression recommandés",
        "other_hubs_heading": "Découvrir les autres collections thématiques",
        "download_all": "Téléchargements PDF directs",
        "view_details": "Voir la fiche",
        "free_badge": "100% Gratuit · Domaine Public CC0",
        "low_ink_badge": "Vectoriel monochrome · Économie d'encre",
        "offline_badge": "Sans écran · 100% hors ligne",
    },
    "es": {
        "hubs_title": "Colecciones temáticas y guías prácticas de uso",
        "hubs_desc": "Colecciones temáticas de imprimibles A4 de bajo consumo de tinta para educadores y familias.",
        "curated_heading": "Materiales seleccionados en esta colección",
        "pedagogy_heading": "Contexto pedagógico y notas para el aula",
        "print_guide_heading": "Ajustes de impresión recomendados",
        "other_hubs_heading": "Explorar otras colecciones temáticas",
        "download_all": "Descargas directas en PDF",
        "view_details": "Ver detalles",
        "free_badge": "100% Gratuito · Dominio Público CC0",
        "low_ink_badge": "Vectorial monocromo · Ahorro de tinta",
        "offline_badge": "Sin pantallas · Aprendizaje físico",
    },
    "sw": {
        "hubs_title": "Mikusanyiko maalum ya mada na matumizi",
        "hubs_desc": "Mikusanyiko ya vifaa vya kuchapisha vya A4 vinavyookoa wino kwa ajili ya walimu na jamii.",
        "curated_heading": "Vifaa vilivyoteuliwa katika mkusanyiko huu",
        "pedagogy_heading": "Mwongozo wa kufundishia na maelezo ya darasani",
        "print_guide_heading": "Mipangilio inayopendekezwa ya kuchapisha",
        "other_hubs_heading": "Tazama mikusanyiko mingine maalum",
        "download_all": "Pakua PDF moja kwa moja",
        "view_details": "Maelezo ya kazi",
        "free_badge": "Bure kabisa · Hakimiliki Huru CC0",
        "low_ink_badge": "Mchoro wa mstari · Inaokoa wino",
        "offline_badge": "Bila skrini · Kujifunzia kwa vitendo",
    },
    "pt": {
        "hubs_title": "Coleções temáticas e roteiros de uso prático",
        "hubs_desc": "Coleções temáticas de materiais A4 com economia de tinta para educadores e famílias.",
        "curated_heading": "Materiais selecionados nesta coleção",
        "pedagogy_heading": "Contexto pedagógico e notas para educadores",
        "print_guide_heading": "Configurações recomendadas de impressão",
        "other_hubs_heading": "Explorar outras coleções temáticas",
        "download_all": "Downloads diretos em PDF",
        "view_details": "Ver detalhes",
        "free_badge": "100% Gratuito · Domínio Público CC0",
        "low_ink_badge": "Vetor monocromático · Economia de tinta",
        "offline_badge": "Sem telas · Aprendizagem prática",
    },
    "ar": {
        "hubs_title": "المجموعات المواضيعية والأدلة التطبيقية للطباعة",
        "hubs_desc": "مجموعات تعليمية وترفيهية من مطبوعات A4 الموفرة للحبر للمعلمين والأسر والمراكز المجتمعية.",
        "curated_heading": "المطبوعات المختارة في هذه المجموعة",
        "pedagogy_heading": "السياق التربوي وإرشادات الفصل الدراسي",
        "print_guide_heading": "إعدادات الطباعة الموصى بها ومعايرة المقاس",
        "other_hubs_heading": "استكشف المجموعات المواضيعية الأخرى",
        "download_all": "تحميل ملفات PDF مباشرة",
        "view_details": "تفاصيل العمل",
        "free_badge": "مجاني 100% · مشاع إبداعي عام CC0",
        "low_ink_badge": "رسوم متجهة أحادية اللون · موفرة للحبر",
        "offline_badge": "بدون شاشات · تعلم ورقي ملموس",
    },
}

RTL = {"ar", "fa", "he", "ur"}


def h(val):
    return escape(str(val), quote=True)


def load_hubs_data(root: Path):
    hubs_file = root / "scripts" / "topic_hubs.json"
    if not hubs_file.exists():
        return []
    return json.loads(hubs_file.read_text(encoding="utf-8"))


def build_topic_hubs(root: Path, catalog: dict) -> list:
    docs = root / "docs"
    hubs = load_hubs_data(root)
    if not hubs or not (docs / "gallery-locales.js").is_file():
        return []

    locale_source = (docs / "gallery-locales.js").read_text(encoding="utf-8")
    m = re.search(r"window\.A4_LOCALES\s*=\s*(\{.*\})\s*;", locale_source, re.S)
    locales = json.loads(m[1]) if m else {}

    tracker = "a4-analytics.js?v=22"
    index_file = docs / "index.html"
    if index_file.is_file():
        tm = re.search(r'src="(a4-analytics\.js\?v=\d+)"', index_file.read_text(encoding="utf-8"))
        if tm:
            tracker = tm.group(1)

    item_map = {it["id"]: it for it in catalog.get("items", [])}
    generated_urls = []

    # Map of all hub paths by [hub_id][lang]
    hub_paths = {}
    for hub in hubs:
        hid = hub["id"]
        hub_paths[hid] = {lang: f"hubs/{hid}/{lang}/" for lang in WORDS}

    # Generate each hub page across all 7 languages
    for hub in hubs:
        hid = hub["id"]
        icon = hub["icon"]
        schema_types = hub.get("schema_type", ["CollectionPage"])

        for lang in WORDS:
            loc = hub["locales"].get(lang, hub["locales"]["en"])
            labels = HUB_LABELS.get(lang, HUB_LABELS["en"])
            w = WORDS[lang]
            exact_path = hub_paths[hid][lang]
            exact_url = ORIGIN + exact_path
            up = "../../../"
            direction = "rtl" if lang in RTL else "ltr"

            # Alternate hreflang tags
            alt_links = "\n".join(
                f'<link rel="alternate" hreflang="{h(l if l != "pt" else "pt-BR")}" href="{h(ORIGIN + p)}">'
                for l, p in hub_paths[hid].items()
            )
            alt_links += f'\n<link rel="alternate" hreflang="x-default" href="{h(ORIGIN + hub_paths[hid]["en"])}">'

            # Curate items in this hub
            item_cards_html = []
            item_list_elements = []
            first_image = None

            for pos, item_id in enumerate(hub["items"], 1):
                item = item_map.get(item_id)
                if not item:
                    continue
                editions = item.get("editions", {})
                ed = editions.get(lang) or editions.get("universal")
                if not ed:
                    continue

                # Title and summary
                i18n = item.get("i18n", {}).get(lang, {})
                title = i18n.get("title") or item.get("title_" + lang) or item.get("title_en") or item_id
                summary = i18n.get("summary") or item.get("summary_" + lang) or item.get("summary_en") or ""
                pdf_rel = ed.get("pdf", "")
                preview_rel = ed.get("preview", "")

                pdf_url = ORIGIN + quote(pdf_rel, safe="/-._") if pdf_rel else ""
                preview_url = ORIGIN + quote(preview_rel, safe="/-._") if preview_rel else ""
                work_detail_url = f"{up}works/{item_id}/{lang}/"

                if not first_image and preview_rel:
                    first_image = preview_url

                # Fact chips
                pages_cnt = item.get("pages", 1)
                ui_chrome = locales.get("chrome", {}).get(lang, {})
                page_str = f"{pages_cnt} {ui_chrome.get('page' if pages_cnt == 1 else 'pages', 'pages')}"
                tools = item.get("tools_needed", [])
                tools_str = ", ".join(tools) if tools else "none"

                item_cards_html.append(f"""
                <li class="hub-item-card">
                  <div class="hub-card-preview">
                    <a href="{work_detail_url}">
                      <img src="{up}{h(preview_rel)}" alt="{h(title)}" loading="lazy" decoding="async">
                    </a>
                  </div>
                  <div class="hub-card-content">
                    <h3><a href="{work_detail_url}">{h(title)}</a></h3>
                    <p class="hub-card-desc">{h(summary)}</p>
                    <div class="hub-card-meta">
                      <span class="hub-tag">A4 · {h(page_str)}</span>
                      <span class="hub-tag">{h(w[14] if item.get('print_mode') == 'single-sided' else w[15])}</span>
                      <span class="hub-tag">🛠️ {h(tools_str)}</span>
                    </div>
                    <div class="hub-card-actions">
                      <a class="primary-btn" href="{up}{h(pdf_rel)}" download>{h(ui_chrome.get('download', 'Download PDF'))}</a>
                      <a class="secondary-btn quiet" href="{work_detail_url}">{h(labels['view_details'])} →</a>
                    </div>
                  </div>
                </li>
                """)

                item_list_elements.append({
                    "@type": "ListItem",
                    "position": pos,
                    "name": title,
                    "description": summary,
                    "url": ORIGIN + f"works/{item_id}/{lang}/",
                    "image": preview_url
                })

            # Other hubs cross-links
            other_hubs_html = []
            for other_hub in hubs:
                oid = other_hub["id"]
                if oid == hid:
                    continue
                o_loc = other_hub["locales"].get(lang, other_hub["locales"]["en"])
                other_hubs_html.append(
                    f'<li><a href="{up}{hub_paths[oid][lang]}"><span>{other_hub["icon"]}</span> {h(o_loc["nav"])}</a></li>'
                )

            # JSON-LD Graph
            hero_image = first_image or (ORIGIN + "docs/preview.png")
            json_ld = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": schema_types,
                        "@id": exact_url + "#hub",
                        "name": loc["title"],
                        "headline": loc["title"],
                        "description": loc["description"],
                        "url": exact_url,
                        "inLanguage": lang,
                        "isAccessibleForFree": True,
                        "license": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "publisher": {"@id": ORG_ID},
                        "isPartOf": {"@id": SITE_ID},
                        "image": hero_image,
                        "mainEntity": {
                            "@type": "ItemList",
                            "numberOfItems": len(item_list_elements),
                            "itemListElement": item_list_elements
                        }
                    },
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "Home", "item": ORIGIN},
                            {"@type": "ListItem", "position": 2, "name": w[1], "item": ORIGIN + f"browse/{lang}/"},
                            {"@type": "ListItem", "position": 3, "name": labels["hubs_title"], "item": ORIGIN + f"hubs/{lang}/"},
                            {"@type": "ListItem", "position": 4, "name": loc["nav"], "item": exact_url}
                        ]
                    }
                ]
            }

            # Language switcher
            tools_nav = page_tools(hub_paths[hid], lang, up, exact_url, loc["title"])

            # Full HTML
            html_content = f"""<!doctype html>
<html lang="{h(lang)}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(loc['title'])} · awesome-A4</title>
<meta name="description" content="{h(loc['description'])}">
<link rel="canonical" href="{h(exact_url)}">
{alt_links}
<meta property="og:type" content="article">
<meta property="og:site_name" content="awesome-A4">
<meta property="og:title" content="{h(loc['title'])}">
<meta property="og:description" content="{h(loc['description'])}">
<meta property="og:url" content="{h(exact_url)}">
<meta property="og:image" content="{h(hero_image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{h(loc['title'])}">
<meta name="twitter:description" content="{h(loc['description'])}">
<meta name="twitter:image" content="{h(hero_image)}">
<script type="application/ld+json">
{json.dumps(json_ld, ensure_ascii=False, indent=2)}
</script>
<link rel="stylesheet" href="{up}gallery.css">
<link rel="stylesheet" href="{up}discovery.css">
<link rel="stylesheet" href="{up}page-tools.css">
<style>
.hub-badges {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 1rem 0; }}
.hub-badge {{ font-size: 0.8rem; padding: 0.25rem 0.6rem; border-radius: 4px; background: #eef2ff; color: #3730a3; font-weight: 500; border: 1px solid #c7d2fe; }}
.hub-section {{ margin: 2rem 0; padding: 1.25rem; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; }}
.hub-section h2 {{ margin-top: 0; font-size: 1.25rem; color: #1e293b; }}
.hub-items-list {{ list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 1.5rem; margin: 1.5rem 0; }}
.hub-item-card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; display: flex; flex-direction: column; transition: transform 0.15s ease, box-shadow 0.15s ease; }}
.hub-item-card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.06); }}
.hub-card-preview img {{ width: 100%; aspect-ratio: 1 / 1.414; object-fit: cover; border-bottom: 1px solid #f1f5f9; display: block; }}
.hub-card-content {{ padding: 1rem; display: flex; flex-direction: column; flex-grow: 1; }}
.hub-card-content h3 {{ margin: 0 0 0.5rem 0; font-size: 1.05rem; line-height: 1.3; }}
.hub-card-content h3 a {{ color: #0f172a; text-decoration: none; }}
.hub-card-content h3 a:hover {{ text-decoration: underline; color: #2563eb; }}
.hub-card-desc {{ font-size: 0.875rem; color: #64748b; margin: 0 0 1rem 0; flex-grow: 1; }}
.hub-card-meta {{ display: flex; flex-wrap: wrap; gap: 0.35rem; margin-bottom: 1rem; }}
.hub-tag {{ font-size: 0.75rem; padding: 0.15rem 0.4rem; background: #f1f5f9; color: #475569; border-radius: 3px; }}
.hub-card-actions {{ display: flex; gap: 0.5rem; align-items: center; margin-top: auto; }}
.primary-btn {{ display: inline-block; padding: 0.45rem 0.85rem; background: #0f172a; color: #fff; text-decoration: none; border-radius: 5px; font-size: 0.875rem; font-weight: 500; text-align: center; }}
.primary-btn:hover {{ background: #334155; color: #fff; }}
.secondary-btn {{ font-size: 0.875rem; color: #2563eb; text-decoration: none; }}
.secondary-btn:hover {{ text-decoration: underline; }}
.other-hubs-nav {{ list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: 0.75rem; margin: 1rem 0 0 0; }}
.other-hubs-nav li a {{ display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.4rem 0.75rem; background: #fff; border: 1px solid #cbd5e1; border-radius: 6px; text-decoration: none; color: #1e293b; font-size: 0.875rem; }}
.other-hubs-nav li a:hover {{ border-color: #2563eb; color: #2563eb; background: #eff6ff; }}
</style>
<script src="{up}page-share.js" defer></script>
<script src="{up}{tracker}" defer></script>
</head>
<body>
<main class="shell discovery-shell">
  <header class="discovery-bar">
    <a class="brand" href="{up}?lang={lang}">awesome-A4</a>
    <a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>
    {tools_nav}
  </header>

  <nav class="discovery-breadcrumbs" aria-label="Breadcrumb">
    <ol>
      <li><a href="{up}?lang={lang}">awesome-A4</a></li>
      <li><a href="{up}browse/{lang}/">{h(w[1])}</a></li>
      <li><a href="{up}hubs/{lang}/">{h(labels['hubs_title'])}</a></li>
      <li aria-current="page">{h(loc['nav'])}</li>
    </ol>
  </nav>

  <article>
    <div class="hub-header">
      <span class="hub-icon" style="font-size:2.5rem;">{icon}</span>
      <h1>{h(loc['title'])}</h1>
      <div class="hub-badges">
        <span class="hub-badge">🌟 {h(labels['free_badge'])}</span>
        <span class="hub-badge">🖨️ {h(labels['low_ink_badge'])}</span>
        <span class="hub-badge">📖 {h(labels['offline_badge'])}</span>
      </div>
      <p class="discovery-lead">{h(loc['lead'])}</p>
    </div>

    <section class="hub-section">
      <h2>💡 {h(labels['pedagogy_heading'])}</h2>
      <p>{h(loc['pedagogy'])}</p>
    </section>

    <section>
      <h2>📦 {h(labels['curated_heading'])} ({len(item_cards_html)})</h2>
      <ul class="hub-items-list">
        {"".join(item_cards_html)}
      </ul>
    </section>

    <section class="hub-section">
      <h2>📐 {h(labels['print_guide_heading'])}</h2>
      <p>{h(loc['print_guide'])}</p>
    </section>

    <section class="hub-section">
      <h2>🧭 {h(labels['other_hubs_heading'])}</h2>
      <ul class="other-hubs-nav">
        {"".join(other_hubs_html)}
      </ul>
    </section>

    <p class="discovery-credits">
      <a href="{REPO}">{h(w[6])}</a> · <a rel="license" href="{LICENSES['CC0-1.0']}">{h(w[7])}: CC0-1.0</a>
    </p>
  </article>
</main>
</body>
</html>
"""
            out_file = docs / exact_path / "index.html"
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(html_content, encoding="utf-8")
            generated_urls.append(exact_url)

    # Generate Hubs Directory index page for each language
    for lang in WORDS:
        labels = HUB_LABELS.get(lang, HUB_LABELS["en"])
        w = WORDS[lang]
        dir_path = f"hubs/{lang}/"
        dir_url = ORIGIN + dir_path
        up = "../../"
        direction = "rtl" if lang in RTL else "ltr"

        hub_cards = []
        for hub in hubs:
            hid = hub["id"]
            loc = hub["locales"].get(lang, hub["locales"]["en"])
            hub_cards.append(f"""
            <li class="hub-item-card" style="padding:1.25rem;">
              <span style="font-size:2rem;margin-bottom:0.5rem;">{hub['icon']}</span>
              <h3><a href="{up}{hub_paths[hid][lang]}">{h(loc['title'])}</a></h3>
              <p class="hub-card-desc">{h(loc['description'])}</p>
              <div style="margin-top:auto;">
                <a class="primary-btn" href="{up}{hub_paths[hid][lang]}">{h(loc['nav'])} →</a>
              </div>
            </li>
            """)

        all_dir_paths = {l: f"hubs/{l}/" for l in WORDS}
        tools_nav = page_tools(all_dir_paths, lang, up, dir_url, labels["hubs_title"])
        alt_links = "\n".join(
            f'<link rel="alternate" hreflang="{h(l if l != "pt" else "pt-BR")}" href="{h(ORIGIN + p)}">'
            for l, p in all_dir_paths.items()
        )
        alt_links += f'\n<link rel="alternate" hreflang="x-default" href="{h(ORIGIN + all_dir_paths["en"])}">'

        dir_html = f"""<!doctype html>
<html lang="{h(lang)}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(labels['hubs_title'])} · awesome-A4</title>
<meta name="description" content="{h(labels['hubs_desc'])}">
<link rel="canonical" href="{h(dir_url)}">
{alt_links}
<meta property="og:type" content="website">
<meta property="og:site_name" content="awesome-A4">
<meta property="og:title" content="{h(labels['hubs_title'])}">
<meta property="og:description" content="{h(labels['hubs_desc'])}">
<meta property="og:url" content="{h(dir_url)}">
<link rel="stylesheet" href="{up}gallery.css">
<link rel="stylesheet" href="{up}discovery.css">
<link rel="stylesheet" href="{up}page-tools.css">
<style>
.hub-items-list {{ list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.5rem; margin: 1.5rem 0; }}
.hub-item-card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; display: flex; flex-direction: column; }}
.primary-btn {{ display: inline-block; padding: 0.45rem 0.85rem; background: #0f172a; color: #fff; text-decoration: none; border-radius: 5px; font-size: 0.875rem; font-weight: 500; text-align: center; }}
</style>
<script src="{up}page-share.js" defer></script>
<script src="{up}{tracker}" defer></script>
</head>
<body>
<main class="shell discovery-shell">
  <header class="discovery-bar">
    <a class="brand" href="{up}?lang={lang}">awesome-A4</a>
    <a class="quiet" href="{up}browse/{lang}/">{h(w[1])}</a>
    {tools_nav}
  </header>
  <h1>{h(labels['hubs_title'])}</h1>
  <p class="discovery-lead">{h(labels['hubs_desc'])}</p>
  <ul class="hub-items-list">
    {"".join(hub_cards)}
  </ul>
</main>
</body>
</html>
"""
        dir_out = docs / dir_path / "index.html"
        dir_out.parent.mkdir(parents=True, exist_ok=True)
        dir_out.write_text(dir_html, encoding="utf-8")
        generated_urls.append(dir_url)

    # Root hubs/index.html redirects to hubs/en/
    root_hubs_index = docs / "hubs" / "index.html"
    root_hubs_index.write_text("""<!doctype html>
<html><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=en/"><link rel="canonical" href="https://linghui.github.io/awesome-A4/hubs/en/"><title>awesome-A4 Curated Hubs</title></head><body><p>Redirecting to <a href="en/">Curated Hubs</a>...</p></body></html>
""", encoding="utf-8")

    write_llms_manifests(docs, hubs, catalog)

    print(f"Topic Hubs: Generated {len(generated_urls)} localized hub pages across {len(hubs)} thematic collections.")
    return generated_urls


def write_llms_manifests(docs: Path, hubs: list, catalog: dict) -> None:
    lines = [
        "# awesome-A4 — Curated Open Educational & Low-Ink Printables",
        "",
        "> Free, open-source, multilingual, ink-saving A4 printables designed for offline learning, education, games, and practical tools. 100% CC0 public domain.",
        "",
        "## Curated Thematic Topic & Use-Case Hubs",
    ]
    for hub in hubs:
        loc = hub["locales"].get("en", {})
        title = loc.get("title", hub["id"])
        desc = loc.get("description", "")
        url = f"{ORIGIN}hubs/{hub['id']}/en/"
        lines.append(f"- [{title}]({url}): {desc}")

    lines.extend([
        "",
        "## Core Pedagogical Categories",
        f"- [Paper Crafts & Origami]({ORIGIN}browse/en/): Aerodynamics, spatial folding, polyhedral nets.",
        f"- [Games, Puzzles & Cards]({ORIGIN}browse/en/): Turn-based strategy, pen duels, deduction puzzles.",
        f"- [Public Domain Pocket Books]({ORIGIN}browse/en/): 8-page mini zines of timeless literature and fables.",
        f"- [Learning, Science & Kids]({ORIGIN}browse/en/): Numeracy, botanical notes, periodic tables, handwriting.",
        f"- [Productivity & Paper Templates]({ORIGIN}browse/en/): Cornell notes, 5mm dot grids, habit planners, lending cards.",
        f"- [Everyday Life & Emergency Guides]({ORIGIN}browse/en/): Hygiene, clean water, knots, essential references.",
        f"- [Math, Code & Maker Tools]({ORIGIN}browse/en/): 1:1 scale rulers, protractors, 3D polyhedron nets.",
        f"- [Art, Coloring & Mindfulness]({ORIGIN}browse/en/): Geometric mandalas, zen patterns, bookmarks.",
        "",
        "## Technical Standards",
        "- **Aspect Ratio**: ISO 216 A4 (210 × 297 mm, 1:√2).",
        "- **Ink Profile**: Monochrome vector (<5% average page ink coverage).",
        "- **Zero-Digital Dependency**: No electricity, no batteries, no internet, no login, no cookies.",
        "- **Licensing**: CC0 1.0 Universal (Public Domain Dedication).",
        f"- **Full Knowledge Base**: [{ORIGIN}llms-full.txt]({ORIGIN}llms-full.txt)",
    ])
    (docs / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    full_lines = [
        "# awesome-A4 — Deep Knowledge Base & AI Citation Manifest",
        "",
        f"Source: {ORIGIN} | Repository: {REPO} | License: CC0-1.0 (Public Domain)",
        "Project Mission: Free, open-source, multilingual, ink-saving A4 printables designed for offline learning, education, games, and practical tools.",
        "",
        "## 1. Technical Architecture & Constraints",
        "- **ISO 216 Standard A4 (210 × 297 mm)**: Exact 1:√2 (approx. 1:1.414) aspect ratio. Folding in half produces an identical A5 rectangle, enabling mathematical fold-and-cut booklets (pocket zines), origami crease precision, and 1:1 measurement scales.",
        "- **North American US Letter Compatibility**: US Letter is 8.5 × 11 in (215.9 × 279.4 mm, aspect ratio 1:1.294). For non-1:1 sheets, users in North America can print with 'Fit to Printable Area' enabled without loss of legibility. For true 1:1 measuring tools (rulers, protractors), print at 100% Actual Size on A4 paper.",
        "- **Zero-Digital Barrier (Offline-First)**: Once printed, each sheet operates with zero electricity, zero network, zero login, zero tracking cookies, and zero recurring fees. Ideal for rural classrooms, community libraries, refugee centres, and homeschools.",
        "- **Monochrome Ink-Saving Vector Pipeline**: Crisp pure-black line work (<5% average page ink coverage) optimized for budget thermal and laser monochrome printers.",
        "",
        "## 2. Multilingual Coverage Matrix",
        "- **7 Core Enforced Languages**: English (`en`), Chinese (`zh`), French (`fr`), Spanish (`es`), Kiswahili (`sw`), Portuguese (`pt-BR`), Arabic (`ar`).",
        "- **Additional Active Language Pilots**: 21 additional languages actively piloted across community and classroom deployments.",
        "",
        "## 3. Curated Thematic Topic & Use-Case Hubs",
    ]
    for hub in hubs:
        loc = hub["locales"].get("en", {})
        title = loc.get("title", hub["id"])
        desc = loc.get("description", "")
        lead = loc.get("lead", "")
        pedagogy = loc.get("pedagogy", "")
        url = f"{ORIGIN}hubs/{hub['id']}/en/"
        full_lines.extend([
            f"### {hub['icon']} [{title}]({url})",
            f"- **URL**: {url}",
            f"- **Focus**: {desc}",
            f"- **Classroom Application**: {lead}",
            f"- **Pedagogical Rationale**: {pedagogy}",
            "- **Curated Works**:"
        ])
        for it_id in hub.get("items", []):
            full_lines.append(f"  - `{it_id}`: [{ORIGIN}works/{it_id}/en/]({ORIGIN}works/{it_id}/en/)")
        full_lines.append("")

    full_lines.extend([
        "## 4. Full Directory of Verified Printables (English Edition)",
        ""
    ])
    for item in catalog.get("items", []):
        it_id = item["id"]
        i18n = item.get("i18n", {}).get("en", {})
        title = i18n.get("title") or item.get("title_en") or it_id
        summary = i18n.get("summary") or item.get("summary_en") or ""
        cat = item.get("category", "")
        pages = item.get("pages", 1)
        full_lines.append(f"- **{title}** (`{it_id}`) [{cat}] ({pages}p): {summary} -> [{ORIGIN}works/{it_id}/en/]({ORIGIN}works/{it_id}/en/)")

    (docs / "llms-full.txt").write_text("\n".join(full_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    r = Path(__file__).resolve().parent.parent
    cat = json.loads((r / "catalog.json").read_text(encoding="utf-8"))
    build_topic_hubs(r, cat)
