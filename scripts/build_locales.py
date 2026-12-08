#!/usr/bin/env python3
"""Generate static, indexable language-prefixed SITER Academy and EJITE routes.

Edit source HTML in the legacy root paths, edit dictionaries in locales/site and
locales/ejite, then run: python scripts/build_locales.py
The generator keeps original unprefixed URLs as noindex compatibility entry
points and creates canonical language-prefixed copies under /en and /ejite/en.
"""
from __future__ import annotations

from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://siteracademynorge.no"
MANIFEST = ROOT / "locales/routes.json"
LANG_DIR = ROOT / "locales"
SWITCHER = "/assets/js/language-switcher.js"
MAIN_LOGO = "/SITER%20Academy%20Norway.png"
MAIN_ICON = "/SITER%20Academy%20Norway%20-Title%20logo.png"
EJITE_LOGO = "/ejite/ejite-logo.png"
EJITE_ICON = "/ejite/ejite-logo%20title.png"

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def read_source(route: str) -> str:
    if route == "/":
        path = ROOT / "index.html"
    else:
        path = ROOT / route.lstrip("/") / "index.html"
    if not path.exists():
        raise FileNotFoundError(f"Source page missing for route {route}: {path}")
    return path.read_text(encoding="utf-8")

def output_file(route: str) -> Path:
    return ROOT / route.lstrip("/") / "index.html"

def localized_route(section: str, code: str, page: str) -> str:
    page = page if page.startswith("/") else "/" + page
    if not page.endswith("/"):
        page += "/"
    if section == "ejite":
        return "/ejite/" + code + ("/" if page == "/" else page)
    return "/" + code + ("/" if page == "/" else page)

def page_file_route(route: str) -> Path:
    if route == "/":
        return ROOT / "index.html"
    return ROOT / route.lstrip("/") / "index.html"

def set_html_language(source: str, code: str, direction: str) -> str:
    match = re.search(r"<html\b([^>]*)>", source, re.I)
    if not match:
        return source
    attrs = re.sub(r"""\s(?:lang|dir)=(?:"[^"]*"|'[^']*')""", "", match.group(1), flags=re.I)
    tag = f'<html{attrs} lang="{code}" dir="{direction}">'
    return source[:match.start()] + tag + source[match.end():]

def set_meta(source: str, attribute: str, key: str, content: str) -> str:
    pattern = re.compile(
        rf'<meta\b(?=[^>]*\b{attribute}=["\']{re.escape(key)}["\'])[^>]*>',
        re.I
    )
    tag = f'<meta {attribute}="{escape(key, quote=True)}" content="{escape(content, quote=True)}">'
    if pattern.search(source):
        return pattern.sub(tag, source, count=1)
    return source.replace("</head>", "  " + tag + "\n</head>", 1)

def set_title(source: str, title: str) -> str:
    tag = f"<title>{escape(title)}</title>"
    if re.search(r"<title\b[^>]*>[\s\S]*?</title>", source, re.I):
        return re.sub(r"<title\b[^>]*>[\s\S]*?</title>", tag, source, count=1, flags=re.I)
    return source.replace("</head>", "  " + tag + "\n</head>", 1)

def set_canonical(source: str, url: str) -> str:
    tag = f'<link rel="canonical" href="{escape(url, quote=True)}">'
    source = re.sub(r'<link\b(?=[^>]*\brel=["\']canonical["\'])[^>]*>\s*', "", source, flags=re.I)
    return source.replace("</head>", "  " + tag + "\n</head>", 1)

def route_alt_tags(section: str, page: str, translated_routes: list[str], languages: list[str]) -> str:
    if page in translated_routes:
        available = languages
    else:
        available = ["en"]
    items = []
    for code in available:
        route = localized_route(section, code, page)
        items.append(f'<link rel="alternate" hreflang="{code}" href="{DOMAIN}{route}">')
    default_route = localized_route(section, "en", page if page in (translated_routes if "en" in languages else []) else "/")
    items.append(f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}{default_route}">')
    return "\n".join(items)

def rewrite_local_path(value: str, section: str, manifest: dict) -> str:
    if not value or value.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "//")):
        return value
    parts = urlsplit(value)
    if parts.scheme and parts.netloc:
        if parts.netloc.lower() not in {"siteracademynorge.no", "www.siteracademynorge.no"}:
            return value
        path = parts.path or "/"
    else:
        if parts.scheme:
            return value
        path = parts.path or "/"
    if path.startswith("/assets/") or path.startswith("/ejite/assets/"):
        return value
    site_set = set(manifest["siteSourceRoutes"])
    ejite_set = set(manifest["ejiteSourceRoutes"])
    if path in ejite_set:
        target = localized_route("ejite", "en", path[len("/ejite"):])
    elif path in site_set:
        target = localized_route("site", "en", path)
    else:
        return value
    suffix = ""
    if parts.query:
        suffix += "?" + parts.query
    if parts.fragment:
        suffix += "#" + parts.fragment
    return target + suffix

def rewrite_internal_links(source: str, section: str, manifest: dict) -> str:
    def replace_attr(match):
        attr, quote_char, value = match.group(1), match.group(2), match.group(3)
        new_value = rewrite_local_path(value, section, manifest)
        return f'{attr}={quote_char}{escape(new_value, quote=True)}{quote_char}'
    source = re.sub(r'\b(href|data-path)=(["\'])(.*?)\2', replace_attr, source, flags=re.I)
    def replace_schema(match):
        value = match.group(0)
        path = value[len(DOMAIN):]
        new = rewrite_local_path(path, section, manifest)
        return DOMAIN + new if new != path else value
    source = re.sub(r'https://siteracademynorge\.no(?:/[^"\\\s]*)?', replace_schema, source)
    return source

def ensure_language_script(source: str) -> str:
    if SWITCHER not in source:
        tag = f'<script src="{SWITCHER}" defer></script>'
        if "</body>" in source:
            source = source.replace("</body>", tag + "\n</body>", 1)
        else:
            source += tag
    return source

def ensure_json_ld(source: str, section: str, canonical: str, code: str, heading: str = "") -> str:
    if section == "site":
        data = {
            "@context": "https://schema.org",
            "@type": "EducationalOrganization",
            "name": "SITER Academy Norway",
            "url": DOMAIN + "/en/",
            "description": heading or "Professional technology education, research and learner support.",
            "inLanguage": code,
            "logo": DOMAIN + MAIN_LOGO,
            "email": "siteracademynorge@gmail.com",
            "telephone": "+47 412 86 050",
            "address": {"@type":"PostalAddress","streetAddress":"Langenesvegen 25","postalCode":"5258","addressLocality":"Blomsterdalen, Bergen","addressCountry":"NO"}
        }
        if canonical.endswith("/courses/"):
            data = {
                "@context":"https://schema.org",
                "@graph":[
                    {"@type":"EducationalOrganization","name":"SITER Academy Norway","url":DOMAIN+"/en/","logo":DOMAIN+MAIN_LOGO,"email":"siteracademynorge@gmail.com","inLanguage":code},
                    {"@type":"Course","name":"Artificial Intelligence learning pathway","description":"Professional learning in artificial intelligence and applied AI.","provider":{"@type":"Organization","name":"SITER Academy Norway"}},
                    {"@type":"Course","name":"Data Engineering learning pathway","description":"Professional learning in data engineering and analytics.","provider":{"@type":"Organization","name":"SITER Academy Norway"}},
                    {"@type":"Course","name":"Software and Cloud learning pathway","description":"Professional learning in software development and cloud technologies.","provider":{"@type":"Organization","name":"SITER Academy Norway"}}
                ]
            }
    else:
        data = {
            "@context":"https://schema.org",
            "@graph":[
                {"@type":"Periodical","name":"European Journal of Ingenious Technology and Engineering","alternateName":"EJITE","url":DOMAIN+"/ejite/en/","inLanguage":code,"isAccessibleForFree":True,"publisher":{"@type":"Organization","name":"European Journal of Ingenious Technology and Engineering","url":DOMAIN+"/ejite/en/"}},
                {"@type":"Organization","name":"European Journal of Ingenious Technology and Engineering","url":DOMAIN+"/ejite/en/","email":"siteracademynorge@gmail.com","telephone":"+47 412 86 050"}
            ]
        }
    tag = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",",":")) + "</script>"
    source = re.sub(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>[\s\S]*?</script>\s*', "", source, flags=re.I)
    return source.replace("</head>", tag + "\n</head>", 1)

def prepare_english_copy(source: str, section: str, page: str, manifest: dict) -> str:
    route = localized_route(section, "en", page)
    canonical = DOMAIN + route
    source = set_html_language(source, "en", "ltr")
    source = set_canonical(source, canonical)
    source = set_meta(source, "name", "robots", "index,follow,max-image-preview:large")
    source = set_meta(source, "property", "og:url", canonical)
    source = set_meta(source, "property", "og:locale", "en_GB")
    source = set_meta(source, "name", "twitter:card", "summary_large_image")
    for line in route_alt_tags(section, page, manifest["siteTranslatedRoutes"] if section=="site" else manifest["ejiteTranslatedRoutes"], manifest["languages"]).splitlines():
        if line not in source:
            source = source.replace("</head>", line + "\n</head>", 1)
    source = rewrite_internal_links(source, section, manifest)
    source = ensure_json_ld(source, section, canonical, "en", "")
    source = ensure_language_script(source)
    if section == "ejite" and page.endswith("/proceedings/iciteb-2024/"):
        article = {
            "@context":"https://schema.org","@type":"ScholarlyArticle",
            "headline":"Prototype Design and Development of IoT and Machine Learning Based Flood Monitoring, Alerting and Forecasting System",
            "datePublished":"2024-10-04","isPartOf":{"@type":"Periodical","name":"European Journal of Ingenious Technology and Engineering"},
            "publisher":{"@type":"Organization","name":"European Journal of Ingenious Technology and Engineering"}
        }
        source = source.replace("</head>", '<script type="application/ld+json">'+json.dumps(article,ensure_ascii=False)+"</script>\n</head>",1)
    return source

def main_page_template(code: str, lang: dict, page: str, manifest: dict) -> str:
    home = lang["home"]
    ui = lang["ui"]
    ui_common = load_json(LANG_DIR / "ui-common.json")[code]
    direction = lang["dir"]
    base = f"/{code}"
    if page == "/":
        title = f"SITER Academy Norway | {home['h1']}"
        description = home["lead"]
        eyebrow = home["tagline"]
        heading = home["h1"]
        intro = home["lead"]
        content = f"""
<section class="section"><div class="container split"><div><span class="eyebrow">{escape(eyebrow)}</span><div class="section-heading"><h2>{escape(home['about'])}</h2><p>{escape(home['aboutText'])}</p></div><a class="btn btn-light" href="{base}/about/">{escape(ui['readMore'])}</a></div><div class="panel"><h3>{escape(home['courses'])}</h3><p>{escape(home['coursesText'])}</p><ul class="check-list"><li>{escape(home['ai'])}</li><li>{escape(home['data'])}</li><li>{escape(home['software'])}</li></ul></div></div></section>
<section class="section section-muted"><div class="container"><div class="section-heading"><h2>{escape(home['courses'])}</h2><p>{escape(home['coursesText'])}</p></div><div class="grid-3"><article class="card"><div class="card-icon">AI</div><h3>{escape(home['ai'])}</h3><p>{escape(home['aiText'])}</p></article><article class="card"><div class="card-icon">D</div><h3>{escape(home['data'])}</h3><p>{escape(home['dataText'])}</p></article><article class="card"><div class="card-icon">☁</div><h3>{escape(home['software'])}</h3><p>{escape(home['softwareText'])}</p></article></div></div></section>
<section class="section"><div class="container"><div class="callout"><h2>{escape(home['contact'])}</h2><p>{escape(home['contactText'])}</p><a class="btn" href="{base}/contact/">{escape(ui['getInTouch'])}</a><a class="btn btn-outline" href="/ejite/{code}/">{escape(ui['journal'])}</a></div></div></section>"""
    elif page == "/about/":
        title = f"SITER Academy Norway | {home['about']}"
        description = home["aboutText"]
        eyebrow, heading, intro = home["tagline"], home["about"], home["aboutText"]
        content = f'<section class="section"><div class="container"><div class="article-body"><p class="lead">{escape(intro)}</p><p>{escape(home["coursesText"])}</p><p><a href="{base}/courses/">{escape(ui["courses"])}</a></p></div></div></section>'
    elif page == "/courses/":
        title = f"SITER Academy Norway | {home['courses']}"
        description = home["coursesText"]
        eyebrow, heading, intro = home["tagline"], home["courses"], home["coursesText"]
        content = f'<section class="section"><div class="container"><div class="grid-3"><article class="card"><h2>{escape(home["ai"])}</h2><p>{escape(home["aiText"])}</p></article><article class="card"><h2>{escape(home["data"])}</h2><p>{escape(home["dataText"])}</p></article><article class="card"><h2>{escape(home["software"])}</h2><p>{escape(home["softwareText"])}</p></article></div><p class="notice" style="margin-top:24px">{escape(home["coursesText"])}</p></div></section>'
    else:
        title = f"SITER Academy Norway | {home['contact']}"
        description = home["contactText"]
        eyebrow, heading, intro = home["tagline"], home["contact"], home["contactText"]
        content = f'<section class="section"><div class="container split"><div class="article-body"><p class="lead">{escape(intro)}</p><p><a href="mailto:siteracademynorge@gmail.com">siteracademynorge@gmail.com</a></p><p>+47 412 86 050</p></div><div class="panel"><h2>{escape(ui["getInTouch"])}</h2><p>{escape(home["contactText"])}</p></div></div></section>'
    canonical = DOMAIN + localized_route("site", code, page)
    alternate = alternates_for("site", page, manifest)
    schema = {
        "@context":"https://schema.org","@type":"EducationalOrganization",
        "name":"SITER Academy Norway","url":DOMAIN+f"/{code}/",
        "description":description,"inLanguage":code,"logo":DOMAIN+MAIN_LOGO,
        "email":"siteracademynorge@gmail.com","telephone":"+47 412 86 050",
        "address":{"@type":"PostalAddress","streetAddress":"Langenesvegen 25","postalCode":"5258","addressLocality":"Blomsterdalen, Bergen","addressCountry":"NO"}
    }
    if page == "/courses/":
        schema = {"@context":"https://schema.org","@graph":[schema,
            {"@type":"Course","name":home["ai"],"description":home["aiText"],"provider":{"@type":"Organization","name":"SITER Academy Norway"}},
            {"@type":"Course","name":home["data"],"description":home["dataText"],"provider":{"@type":"Organization","name":"SITER Academy Norway"}},
            {"@type":"Course","name":home["software"],"description":home["softwareText"],"provider":{"@type":"Organization","name":"SITER Academy Norway"}}
        ]}
    nav = f'<a href="{base}/">{escape(ui["home"])}</a><a href="{base}/about/">{escape(ui["about"])}</a><a href="{base}/courses/">{escape(ui["courses"])}</a><a href="/ejite/{code}/">{escape(ui["journal"])}</a><a href="{base}/contact/">{escape(ui["contact"])}</a>'
    return f"""<!doctype html>
<html lang="{code}" dir="{direction}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{escape(description,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#10243a"><meta property="og:type" content="website"><meta property="og:site_name" content="SITER Academy Norway">
<meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(description,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:locale" content="{lang['ogLocale']}">
<meta name="twitter:card" content="summary_large_image"><meta property="og:image" content="{DOMAIN+MAIN_LOGO}"><meta name="twitter:image" content="{DOMAIN+MAIN_LOGO}">
<link rel="canonical" href="{canonical}">{alternate}
<link rel="icon" type="image/png" href="{MAIN_ICON}"><link rel="apple-touch-icon" href="{MAIN_ICON}">
<link rel="stylesheet" href="/assets/css/site.css">
<script type="application/ld+json">{json.dumps(schema,ensure_ascii=False,separators=(",",":"))}</script>
<title>{escape(title)}</title></head>
<body><a class="skip-link" href="#main">{escape(ui_common['skip'])}</a>
<header class="site-header"><div class="container nav-wrap"><a class="brand" href="{base}/" aria-label="SITER Academy Norway home"><img class="brand-mark" src="{MAIN_LOGO}" alt="SITER Academy Norway logo"><span><span class="brand-name">SITER Academy <span>Norway</span></span><span class="brand-sub">{escape(home['tagline'])}</span></span></a><nav id="site-navigation" class="site-nav" aria-label="Main navigation">{nav}</nav><div class="nav-actions"><a class="btn" href="{base}/contact/">{escape(ui['getInTouch'])}</a><button class="menu-toggle" type="button" aria-label="{escape(ui_common['menu'],quote=True)}" aria-expanded="false" aria-controls="site-navigation">☰</button></div></div></header>
<main id="main"><section class="page-hero"><div class="container"><div class="breadcrumb"><a href="{base}/">{escape(ui['home'])}</a></div><span class="eyebrow">{escape(eyebrow)}</span><h1>{escape(heading)}</h1><p>{escape(intro)}</p></div></section>{content}</main>
<footer class="site-footer"><div class="container"><div class="footer-grid"><div><a class="brand footer-brand" href="{base}/"><img class="brand-mark" src="{MAIN_LOGO}" alt="SITER Academy Norway logo"><span><span class="brand-name" style="color:#fff">SITER Academy Norway</span><span class="brand-sub" style="color:#aebdca">{escape(home['tagline'])}</span></span></a><p class="footer-about">{escape(home['aboutText'])}</p></div><div><h2 class="footer-title">{escape(ui['programs'])}</h2><div class="footer-links"><a href="{base}/courses/">{escape(ui['courses'])}</a><a href="{base}/about/">{escape(ui['about'])}</a><a href="/ejite/{code}/">{escape(ui['journal'])}</a></div></div><div><h2 class="footer-title">{escape(ui['contact'])}</h2><div class="footer-links"><a href="{base}/contact/">{escape(ui['getInTouch'])}</a><a href="mailto:siteracademynorge@gmail.com">siteracademynorge@gmail.com</a></div></div></div><div class="footer-bottom"><span>© {date.today().year} SITER Academy Norway · {escape(ui_common['allRights'])}</span></div></div></footer>
<script src="/assets/js/site.js" defer></script><script src="{SWITCHER}" defer></script></body></html>"""

def ejite_page_template(code: str, lang: dict, page: str, manifest: dict) -> str:
    home = lang["home"]
    ui = lang["ui"]
    ui_common = load_json(LANG_DIR / "ui-common.json")[code]
    base = f"/ejite/{code}"
    canonical = DOMAIN + localized_route("ejite", code, page)
    if page == "/":
        heading, intro, title = home["h1"], home["lead"], f"EJITE | {home['h1']}"
        eyebrow = home["kicker"]
        content = f'<section class="ejite-section ejite-section-white"><div class="ejite-wrap"><div class="ejite-section-heading"><span class="ejite-eyebrow">{escape(home["about"])}</span><h2>{escape(home["about"])}</h2><p>{escape(home["aboutText"])}</p></div><div class="ejite-grid-3"><article class="ejite-card"><h3>{escape(home["topics"])}</h3><p>{escape(home["topicsText"])}</p><a href="{base}/aims-scope/">{escape(ui["readMore"])}</a></article><article class="ejite-card"><h3>{escape(home["authors"])}</h3><p>{escape(home["authorsText"])}</p><a href="{base}/call-for-papers/">{escape(ui["readMore"])}</a></article><article class="ejite-card"><h3>{escape(home["peer"])}</h3><p>{escape(home["peerText"])}</p><a href="{base}/peer-review/">{escape(ui["readMore"])}</a></article></div></div></section><section class="ejite-section ejite-section-soft"><div class="ejite-wrap"><div class="ejite-section-heading"><h2>{escape(home["contact"])}</h2><p>{escape(home["contactText"])}</p><a class="ejite-btn" href="{base}/contact/">{escape(ui["contact"])}</a></div></div></section>'
    else:
        page_map = {
            "/about/": ("about","aboutText"),
            "/aims-scope/": ("topics","topicsText"),
            "/call-for-papers/": ("authors","authorsText"),
            "/submission-guidelines/": ("submit","submitText"),
            "/peer-review/": ("peer","peerText"),
            "/contact/": ("contact","contactText")
        }
        title_key, text_key = page_map[page]
        heading, intro = home[title_key], home[text_key]
        title = f"EJITE | {heading}"
        eyebrow = home["kicker"]
        english_target = "/ejite/en" + page
        content = f'<section class="ejite-section ejite-section-white"><div class="ejite-wrap"><div class="ejite-content"><p class="ejite-lead">{escape(intro)}</p><p>{escape(home["lead"])}</p><div class="ejite-notice">{escape(ui_common['translationNote'])} {escape(ui["fullEnglish"])}: <a href="{english_target}">{escape(heading)} — English</a></div></div></div></section>'
    schema = {
        "@context":"https://schema.org",
        "@graph":[
            {"@type":"Periodical","name":"European Journal of Ingenious Technology and Engineering","alternateName":"EJITE","url":DOMAIN+f"/ejite/{code}/","inLanguage":code,"isAccessibleForFree":True,"publisher":{"@type":"Organization","name":"European Journal of Ingenious Technology and Engineering","url":DOMAIN+f"/ejite/{code}/"}},
            {"@type":"Organization","name":"European Journal of Ingenious Technology and Engineering","url":DOMAIN+f"/ejite/{code}/","email":"siteracademynorge@gmail.com"}
        ]
    }
    alternate = alternates_for("ejite", page, manifest)
    nav = f'<a href="{base}/">{escape(ui["home"])}</a><a href="{base}/about/">{escape(ui["about"])}</a><a href="{base}/aims-scope/">{escape(home["topics"])}</a><a href="{base}/call-for-papers/">{escape(home["authors"])}</a><a href="{base}/submission-guidelines/">{escape(home["submit"])}</a><a href="{base}/peer-review/">{escape(home["peer"])}</a><a href="{base}/contact/">{escape(ui["contact"])}</a>'
    return f"""<!doctype html>
<html lang="{code}" dir="{lang['dir']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{escape(intro,quote=True)}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#132d43">
<meta property="og:type" content="website"><meta property="og:site_name" content="EJITE"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(intro,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:locale" content="{lang['ogLocale']}">
<meta property="og:image" content="{DOMAIN+EJITE_ICON}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{DOMAIN+EJITE_ICON}">
<link rel="canonical" href="{canonical}">{alternate}<link rel="icon" type="image/png" href="{EJITE_ICON}"><link rel="apple-touch-icon" href="{EJITE_ICON}">
<link rel="stylesheet" href="/assets/ejite/ejite.css"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False,separators=(",",":"))}</script><title>{escape(title)}</title></head>
<body><a class="ejite-skip" href="#main">{escape(ui_common['skip'])}</a><header class="ejite-header"><div class="ejite-wrap ejite-header-inner"><a class="ejite-brand" href="{base}/" aria-label="EJITE journal home"><img src="{EJITE_LOGO}" alt="EJITE journal logo"></a><button class="ejite-menu-toggle" type="button" aria-expanded="false" aria-controls="ejite-navigation">{escape(ui_common['menu'])}</button><nav id="ejite-navigation" class="ejite-nav" aria-label="EJITE journal navigation">{nav}</nav></div></header>
<section class="ejite-page-hero"><div class="ejite-wrap"><div class="ejite-breadcrumb"><a href="{base}/">{escape(ui['home'])}</a></div><span class="ejite-eyebrow">{escape(eyebrow)}</span><h1>{escape(heading)}</h1><p>{escape(intro)}</p></div></section><main id="main">{content}</main>
<footer class="ejite-footer"><div class="ejite-wrap"><div class="ejite-footer-grid"><div><a class="ejite-footer-logo-link" href="{base}/"><img class="ejite-footer-logo" src="{EJITE_LOGO}" alt="EJITE journal logo"></a><p>{escape(home['lead'])}</p><a class="ejite-footer-contact" href="mailto:siteracademynorge@gmail.com">siteracademynorge@gmail.com</a></div><div><h2>{escape(ui['journal'])}</h2><div class="ejite-footer-links"><a href="{base}/about/">{escape(ui['about'])}</a><a href="{base}/aims-scope/">{escape(home['topics'])}</a><a href="{base}/contact/">{escape(ui['contact'])}</a></div></div><div><h2>{escape(home['authors'])}</h2><div class="ejite-footer-links"><a href="{base}/call-for-papers/">{escape(home['authors'])}</a><a href="{base}/submission-guidelines/">{escape(home['submit'])}</a><a href="{base}/peer-review/">{escape(home['peer'])}</a></div></div></div><div class="ejite-footer-bottom"><span>© {date.today().year} EJITE</span><span>Journal management support by SITER Academy Norway</span></div></div></footer>
<script src="/assets/ejite/ejite.js" defer></script><script src="{SWITCHER}" defer></script></body></html>"""

def alternates_for(section: str, page: str, manifest: dict) -> str:
    translated = manifest["siteTranslatedRoutes"] if section == "site" else manifest["ejiteTranslatedRoutes"]
    codes = manifest["languages"] if page in translated else ["en"]
    links = []
    for code in codes:
        route = localized_route(section, code, page)
        links.append(f'<link rel="alternate" hreflang="{code}" href="{DOMAIN}{route}">')
    default_page = page if page in translated else "/"
    links.append(f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}{localized_route(section, "en", default_page)}">')
    return "\n".join(links)

def prepare_legacy_source(source: str, section: str, page: str, manifest: dict) -> str:
    canonical = DOMAIN + localized_route(section, "en", page)
    source = set_html_language(source, "en", "ltr")
    source = set_canonical(source, canonical)
    source = set_meta(source, "name", "robots", "noindex,follow")
    source = set_meta(source, "property", "og:url", canonical)
    source = set_meta(source, "property", "og:locale", "en_GB")
    alternates = route_alt_tags(section, page, manifest["siteTranslatedRoutes"] if section=="site" else manifest["ejiteTranslatedRoutes"], manifest["languages"])
    for line in alternates.splitlines():
        if line not in source:
            source = source.replace("</head>", line + "\n</head>", 1)
    source = ensure_language_script(source)
    if "<noscript>" not in source.lower():
        target = localized_route(section, "en", page)
        note = f'<noscript><p><a href="{target}">Continue to the English version</a></p></noscript>'
        source = source.replace("</body>", note + "\n</body>", 1)
    return source

def output_generated(path: str, content: str) -> None:
    target = output_file(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

def main():
    manifest = load_json(MANIFEST)
    languages = manifest["languages"]
    site_routes = manifest["siteSourceRoutes"]
    ejite_routes = manifest["ejiteSourceRoutes"]
    generated = []
    sitemap_entries = []

    # Preserve existing legacy content as the source catalogue and generate
    # full English routes for every indexable academy and journal page.
    for route in site_routes:
        source = read_source(route)
        page = route
        content = prepare_english_copy(source, "site", page, manifest)
        target = localized_route("site", "en", page)
        output_generated(target, content)
        prepare_legacy_source(source, "site", page, manifest)
        page_source = prepare_legacy_source(source, "site", page, manifest)
        page_file_route(route).write_text(page_source, encoding="utf-8")
        generated.append(("site", "en", page, target))
    for route in ejite_routes:
        page = "/" if route == "/ejite/" else route[len("/ejite"):]
        source = read_source(route)
        content = prepare_english_copy(source, "ejite", page, manifest)
        target = localized_route("ejite", "en", page)
        output_generated(target, content)
        page_source = prepare_legacy_source(source, "ejite", page, manifest)
        page_file_route(route).write_text(page_source, encoding="utf-8")
        generated.append(("ejite", "en", page, target))

    # Generate genuinely translated landing and key pages from JSON dictionaries.
    site_translated = manifest["siteTranslatedRoutes"]
    ejite_translated = manifest["ejiteTranslatedRoutes"]
    for code in languages:
        site_lang = load_json(LANG_DIR / "site" / f"{code}.json")
        ejite_lang = load_json(LANG_DIR / "ejite" / f"{code}.json")
        if code == "en":
            continue
        for page in site_translated:
            target = localized_route("site", code, page)
            output_generated(target, main_page_template(code, site_lang, page, manifest))
            generated.append(("site", code, page, target))
        for page in ejite_translated:
            target = localized_route("ejite", code, page)
            output_generated(target, ejite_page_template(code, ejite_lang, page, manifest))
            generated.append(("ejite", code, page, target))

    # Build a single XML sitemap with reciprocal XHTML hreflang annotations.
    ns_sm = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ns_xhtml = "http://www.w3.org/1999/xhtml"
    ET.register_namespace("", ns_sm)
    ET.register_namespace("xhtml", ns_xhtml)
    root = ET.Element(f"{{{ns_sm}}}urlset")
    generated_by_key = {(section, code, page): route for section,code,page,route in generated}
    for section, code, page, route in generated:
        node = ET.SubElement(root, f"{{{ns_sm}}}url")
        ET.SubElement(node, f"{{{ns_sm}}}loc").text = DOMAIN + route
        ET.SubElement(node, f"{{{ns_sm}}}lastmod").text = date.today().isoformat()
        translated_routes = site_translated if section == "site" else ejite_translated
        codes = languages if page in translated_routes else ["en"]
        for alt_code in codes:
            alt_route = generated_by_key.get((section, alt_code, page))
            if alt_route:
                link = ET.SubElement(node, f"{{{ns_xhtml}}}link")
                link.set("rel","alternate")
                link.set("hreflang",alt_code)
                link.set("href",DOMAIN+alt_route)
        default_page = page if page in translated_routes else "/"
        default_route = generated_by_key.get((section,"en",default_page))
        if default_route:
            link = ET.SubElement(node, f"{{{ns_xhtml}}}link")
            link.set("rel","alternate")
            link.set("hreflang","x-default")
            link.set("href",DOMAIN+default_route)
    ET.ElementTree(root).write(ROOT/"sitemap.xml", encoding="utf-8", xml_declaration=True)

    robots = ROOT / "robots.txt"
    robots.write_text(
        "User-agent: *\nAllow: /\n\n"
        "Sitemap: https://siteracademynorge.no/sitemap.xml\n",
        encoding="utf-8"
    )
    print(f"Generated {len(generated)} localized routes: {len(site_routes)} full English main pages, {len(ejite_routes)} full English EJITE pages, {len(site_translated)*(len(languages)-1)} translated main pages and {len(ejite_translated)*(len(languages)-1)} translated EJITE pages.")
if __name__ == "__main__":
    main()
