"""Add reviewed crawlable details for two existing paper bridge worksheets.

Only staged Pages files are planned; existing PDFs and unrelated routes are
unchanged. All paths and byte/summary identities fail closed before writes.
"""
import hashlib
import json
import re
from html import escape as h
from xml.etree import ElementTree as ET
from PIL import Image
from stage_partial_details import require, one, path, CORE, LIC, NS, UP
from build_discovery import document, ORIGIN, _PilotLinks
from page_tools import NATIVE, GLOBE
from stage_partial_gallery_locales import pilot_items

WORK = "paper-bridge-lab"
CATEGORY = "04-learning-and-kids"
# Same existing worksheet. Only title and resource navigation labels are new.
TARGETS = {
    "ne": ("नेपाली", "भाषा", "PDF डाउनलोड गर्नुहोस्", "अन्य नेपाली सामग्री", "ठूलो पूर्वावलोकन",
           "कागजको पुल: विज्ञान प्रयोग — निःशुल्क A4 कार्यपत्र", "AI को सहयोगमा अनुवाद; मातृभाषी समीक्षा बाँकी छ।",
           "a77957b4bc90ca294a6ada8cdaa8113bbc2deff63ace2029112d10148bc278a0", "63c9dc91f5f7d771c694bd607b9a30ec52c00641d6b882e9ac44b5e5a3ea17e7"),
    "hi": ("हिन्दी", "भाषा", "PDF डाउनलोड करें", "अन्य हिंदी सामग्री", "बड़ा पूर्वावलोकन",
           "कागज़ का पुल: विज्ञान प्रयोग — मुफ़्त A4 कार्यपत्रक", "AI-सहायता से अनुवाद; मातृभाषी समीक्षा बाकी है।",
           "3c92ff36f0d22d129dd92ea09df5109c33100af53fb1a0bb15f9ee4491ad3b79", "08c2e1e607709353038c29b33bf8343f56c2bb6951b576dcbed9b16be31381ea"),
}
ROUTES = {k: f"works/{WORK}/{k}/" for k in (*CORE, *TARGETS)}

def check_row(row, locale):
    prefix = f"language-gallery/{locale}/{WORK}/"
    require(row["id"] == WORK and row["lang"] == locale and row["category"] == CATEGORY
            and row["pages"] == 1 and row["orientation"] == "portrait", "Wrong bridge identity")
    require(row["pdf"] == f"language-pilots/{locale}/assets/{WORK}.pdf"
            and row["preview"] == prefix + "thumb.webp"
            and row["preview_pages"] == [prefix + "page-01.webp"], "Wrong bridge asset path")
    require(row["title"].strip() and row["summary"].strip() and row["instructions"].strip()
            and "work" not in row and hashlib.sha256(row["summary"].encode()).hexdigest() == TARGETS[locale][-1],
            "Unreviewed or linked bridge row")

def link(k, current):
    name = TARGETS[k][0] if k in TARGETS else NATIVE[k]
    if k == current:
        return f'<span class="page-current" lang="{k}" dir="auto" aria-current="page">{h(name)}</span>'
    return f'<a href="{UP+ROUTES[k]}" lang="{k}" dir="auto">{h(name)}</a>'

def detail(locale, row, tracker):
    name, label, download, back, preview, title, disclosure, _, _ = TARGETS[locale]
    route = ROUTES[locale]; exact = ORIGIN+route; hd = row["preview_pages"][0]
    menu = (f'<details class="page-tool page-lang"><summary>{GLOBE}<span>{h(label)} · '
            f'<bdi lang="{locale}">{h(name)}</bdi></span></summary><nav class="page-tool-panel" '
            f'aria-label="{h(label)}">' + ''.join(link(k,locale) for k in ROUTES) + '</nav></details>')
    body = f"""<header class="discovery-bar"><a class="brand" href="{UP}?lang={locale}">awesome-A4</a><a class="quiet" href="{UP}language-pilots/{locale}/">{h(back)}</a><div class="page-tool-group">{menu}</div></header>
<article><h1>{h(title)}</h1><p class="discovery-lead">{h(row['summary'])}</p><ul class="discovery-facts"><li>{h(row['instructions'])}</li></ul>
<div class="discovery-actions"><a class="primary" href="{UP+row['pdf']}" download>{h(download)} · <bdi>{row['pdf_kb']:.0f} KiB</bdi></a></div>
<figure class="discovery-preview"><a href="{UP+hd}"><img width="311" height="440" src="{UP+row['preview']}" alt="{h(row['title'])}" loading="lazy" decoding="async"></a><figcaption><a href="{UP+hd}">{h(preview)}</a></figcaption></figure>
<p class="discovery-credits">{h(disclosure)} · <a rel="license" href="{LIC}">CC0 1.0</a></p></article>"""
    j = {"@context":"https://schema.org","@type":"CreativeWork","name":title,"description":row["summary"],
         "url":exact,"inLanguage":locale,"isAccessibleForFree":True,"license":LIC,
         "encoding":{"@type":"MediaObject","contentUrl":ORIGIN+row["pdf"],"encodingFormat":"application/pdf"},"image":ORIGIN+hd}
    return one(document(locale,route,title,row["summary"],body,ROUTES,UP,image=hd,structured=j),"a4-analytics.js?v=11",tracker)

def validate_dir(text, locale, row):
    parsed = _PilotLinks(text)
    require(parsed.lang == locale and not parsed.noindex and parsed.canonicals == [ORIGIN+f"language-pilots/{locale}/"],"Wrong or hidden bridge directory")
    chunks = [m for m in re.finditer(r"<article>(.*?)</article>",text,re.S) if f'href="assets/{WORK}.pdf"' in m.group()]
    require(len(chunks)==1,"Missing/duplicate bridge directory article")
    m=chunks[0]; anchor=f'<h2>{h(row["title"])}</h2>'
    update=one(m.group(),anchor,f'<h2><a href="../../{ROUTES[locale]}">{h(row["title"])}</a></h2>')
    return text[:m.start()]+update+text[m.end():]

def link_core(page, locale):
    parsed=_PilotLinks(page)
    require(parsed.lang==locale and not parsed.noindex and parsed.canonicals==[ORIGIN+ROUTES[locale]],"Wrong or hidden core bridge page")
    old=re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">',page)
    require(len(old)==len(CORE) and set(old)=={(k,ORIGIN+ROUTES[k]) for k in CORE},"Core bridge alternates changed")
    anchor='<meta property="og:type" content="website">'
    page=one(page,anchor,''.join(f'<link rel="alternate" hreflang="{k}" href="{ORIGIN+ROUTES[k]}">\n' for k in TARGETS)+anchor)
    anchor='</nav></details><details class="page-tool page-share"'
    return one(page,anchor,''.join(link(k,locale) for k in TARGETS)+anchor)

def extend(site, earlier):
    """Return a validated combined plan for the existing atomic staging runner."""
    require(site.name=="_site","Only operate on staged Pages artifact")
    catalog=json.loads(path(site,"catalog.json").read_text(encoding="utf-8"))
    w=[x for x in catalog["items"] if x["id"]==WORK]
    require(len(w)==1 and w[0].get("license")=="CC0-1.0" and w[0].get("category")==CATEGORY and w[0].get("pages")==1 and w[0].get("orientation")=="portrait","Missing/changed original paper bridge")
    changes=dict(earlier); touched=set()
    def pending(f): return changes[f] if f in changes else f.read_bytes()
    def put(f,b):
        require(f not in touched,"Duplicate bridge output")
        touched.add(f);changes[f]=b
    home=path(site,"index.html").read_text(encoding="utf-8")
    tracker,=re.findall(r'src="(a4-analytics\.js\?v=[1-9][0-9]*)"',home)
    sitemap=path(site,"sitemap.xml"); root=ET.fromstring(pending(sitemap))
    require(root.tag==f"{{{NS}}}urlset","Wrong bridge sitemap")
    urls=[e.text for e in root.findall(f"./{{{NS}}}url/{{{NS}}}loc")]
    require(len(urls)==len(set(urls)) and all(ORIGIN+ROUTES[k] in urls for k in CORE),"Missing original bridge routes")
    for locale in TARGETS:
        shard=path(site,f"gallery-data-v1/{locale}.json");data=json.loads(pending(shard))
        require(data["schema"]==1 and data["locale"]==locale and data["universal"] is False,"Wrong bridge shard")
        rows=[r for r in data["items"] if r["id"]==WORK]
        require(len(rows)==1,"Missing/duplicate bridge row");row=rows[0];check_row(row,locale)
        directory=path(site,f"language-pilots/{locale}/index.html")
        legacy=[r for r in pilot_items(site,locale) if r["id"]==WORK]
        require(len(legacy)==1 and (row["title"],row["summary"])==(legacy[0]["h2"],legacy[0]["p"]),"Bridge directory/shard mismatch")
        b=path(site,row["pdf"]).read_bytes()
        require(b[:5]==b"%PDF-" and hashlib.sha256(b).hexdigest()==TARGETS[locale][-2] and abs(row["pdf_kb"]-round(len(b)/1024,2))<.0051,"Reviewed bridge PDF changed")
        for rel,sz in ((row["preview"],(311,440)),(row["preview_pages"][0],(1240,1754))):
            with Image.open(path(site,rel)) as im:
                require(im.format=="WEBP" and im.size==sz,"Wrong bridge preview size/format");im.load()
        out=site/ROUTES[locale]/"index.html"
        require(out.resolve().is_relative_to(site) and not out.parent.exists() and not out.parent.is_symlink() and not out.parent.parent.is_symlink() and out not in changes and ORIGIN+ROUTES[locale] not in urls,"Unexpected bridge detail")
        put(out,detail(locale,row,tracker).encode());row["work"]=ROUTES[locale]
        put(shard,json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode())
        put(directory,validate_dir(pending(directory).decode(),locale,row).encode());urls.append(ORIGIN+ROUTES[locale])
    for locale in CORE:
        f=path(site,ROUTES[locale]+"index.html");require(f not in changes,"Core bridge already in earlier plan");put(f,link_core(f.read_text(encoding="utf-8"),locale).encode())
    ET.register_namespace("",NS)
    for locale in TARGETS: ET.SubElement(ET.SubElement(root,f"{{{NS}}}url"),f"{{{NS}}}loc").text=ORIGIN+ROUTES[locale]
    put(sitemap,ET.tostring(root,encoding="utf-8",xml_declaration=True))
    expected={site/ROUTES[l]/"index.html" for l in ROUTES}|{site/f"gallery-data-v1/{l}.json" for l in TARGETS}|{site/f"language-pilots/{l}/index.html" for l in TARGETS}|{sitemap}
    require(touched==expected and len(touched)==14 and (not earlier or set(earlier)&touched=={sitemap}),"Unexpected bridge paths or overlap")
    return changes
