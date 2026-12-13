#!/usr/bin/env python3
"""Build SITER and EJITE localized landing routes, route manifest and hreflang sitemap.

Usage:
    python scripts/build_locales.py          # regenerate localized landing routes
    python scripts/build_locales.py --check  # validate locale inputs and generated routes
"""
from __future__ import annotations

import argparse
from html import escape, unescape
import json
import re
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://siteracademynorge.no"
GTM_SNIPPET = """<!-- Google Tag Manager -->
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-PZ63RRCV"></script>
<!-- End Google Tag Manager -->"""
SITEMAP = ROOT / "sitemap.xml"
LEGACY_REDIRECTS = ROOT / "locales" / "legacy-redirects.json"
SEO_METADATA = ROOT / "locales" / "seo-metadata.json"
LANGUAGES = [
    "en", "no", "sv", "da", "fi", "de", "fr", "es", "it", "pt", "nl",
    "pl", "uk", "el", "cs", "ro", "hu", "ar", "hi", "ja", "ko", "zh",
]

SITE_REQUIRED = {
    "navAbout", "navCourses", "navResearch", "navServices", "navInsights",
    "navContact", "skip", "language", "heroTitle", "heroLead", "ctaCourses",
    "ctaContact", "sectionTitle", "sectionLead", "ai", "data", "software",
    "cloud", "researchTitle", "researchLead", "ejiteTitle", "ejiteLead",
    "note", "footer", "code", "name", "nativeName", "dir", "ogLocale", "seoTitle", "seoDescription", "seoKeywords",
}
EJITE_REQUIRED = {
    "navTopics", "navCall", "navGuidelines", "navReview", "navPublications",
    "navEditorial", "navPaperchair", "heroTitle", "tagline", "heroLead",
    "ctaCall", "ctaTopics", "aboutTitle", "aboutText", "peerTitle",
    "peerText", "openTitle", "openText", "note", "footer", "code", "name",
    "nativeName", "dir", "ogLocale", "seoTitle", "seoDescription", "seoKeywords",
}


def read_dictionary(scope: str, lang: str) -> dict:
    path = ROOT / "locales" / scope / f"{lang}.json"
    if not path.exists():
        raise ValueError(f"Missing locale dictionary: {path.relative_to(ROOT)}")
    data = json.loads(path.read_text(encoding="utf-8"))
    seo_catalog = json.loads(SEO_METADATA.read_text(encoding="utf-8"))
    try:
        data.update(seo_catalog[scope][lang])
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Missing SEO metadata for {scope}/{lang} in locales/seo-metadata.json") from exc
    required = SITE_REQUIRED if scope == "site" else EJITE_REQUIRED
    missing = sorted(required - data.keys())
    if missing:
        raise ValueError(f"{path.relative_to(ROOT)} is missing keys: {', '.join(missing)}")
    if data["code"] != lang:
        raise ValueError(f"{path.relative_to(ROOT)} has mismatched language code")
    if data["dir"] not in {"ltr", "rtl"}:
        raise ValueError(f"{path.relative_to(ROOT)} has invalid text direction")
    if not data["seoTitle"].strip() or len(data["seoTitle"]) > 110:
        raise ValueError(f"{path.relative_to(ROOT)} has an invalid SEO title length")
    if not data["seoDescription"].strip() or len(data["seoDescription"]) > 260:
        raise ValueError(f"{path.relative_to(ROOT)} has an invalid SEO description length")
    if len([word for word in data["seoKeywords"].split(",") if word.strip()]) < 5:
        raise ValueError(f"{path.relative_to(ROOT)} must define at least five localized SEO keywords")
    return data


def hreflang_links(scope: str, locale: str) -> str:
    prefix = "" if scope == "site" else "/ejite"
    links = [
        f'<link rel="alternate" hreflang="{lang}" href="{DOMAIN}{prefix}/{lang}/">'
        for lang in LANGUAGES
    ]
    links.append(
        f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}{prefix}/en/">'
    )
    return "\n".join(links)


def organization_jsonld() -> str:
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "EducationalOrganization",
                "name": "SITER Academy Norway",
                "url": f"{DOMAIN}/",
                "logo": f"{DOMAIN}/SITER%20Academy%20Norway.png",
                "email": "siteracademynorge@gmail.com",
                "telephone": "+47 412 86 050",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "Langenesvegen 25",
                    "postalCode": "5258",
                    "addressLocality": "Blomsterdalen, Bergen",
                    "addressCountry": "NO",
                },
            }
        ],
    }
    return json.dumps(graph, ensure_ascii=False)


def site_course_graph(data: dict) -> str:
    provider = {"@type": "EducationalOrganization", "name": "SITER Academy Norway"}
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "EducationalOrganization",
                "name": "SITER Academy Norway",
                "url": f"{DOMAIN}/",
                "logo": f"{DOMAIN}/SITER%20Academy%20Norway.png",
                "email": "siteracademynorge@gmail.com",
                "telephone": "+47 412 86 050",
            },
            *[
                {
                    "@type": "Course",
                    "name": data[key],
                    "description": data["sectionLead"],
                    "provider": provider,
                }
                for key in ("ai", "data", "software", "cloud")
            ],
        ],
    }
    return json.dumps(graph, ensure_ascii=False)


def render_site_home(data: dict) -> str:
    lang = data["code"]
    base = f"{DOMAIN}/{lang}/"
    title = escape(data["seoTitle"])
    description = escape(data["seoDescription"])
    keywords = escape(data["seoKeywords"])
    cards = [
        ("AI", "ai", "/en/ai-engineer/"),
        ("D", "data", "/en/data-engineer/"),
        ("⌘", "software", "/en/full-stack-development/"),
        ("☁", "cloud", "/en/microsoft-cloud-engineer/"),
    ]
    card_html = "".join(
        f'<article class="card"><div class="card-icon">{icon}</div>'
        f'<h3>{escape(data[key])}</h3><p>{escape(data["sectionLead"])}</p>'
        f'<a class="text-link" href="{href}">Explore →</a></article>'
        for icon, key, href in cards
    )
    slide_specs = [
        ("photo-1522071820081-009f0129c71c", data["navCourses"], data["heroTitle"], data["heroLead"],
         data["ctaCourses"], "/en/courses/", data["navAbout"], "/en/about/"),
        ("photo-1551288049-bebda4e38f71", data["navCourses"], data["sectionTitle"], data["sectionLead"],
         data["ctaCourses"], "/en/courses/", data["navContact"], "/en/contact/"),
        ("photo-1451187580459-43490279c0fa", data["navResearch"], data["researchTitle"], data["researchLead"],
         data["navResearch"], "/en/research/", data["ctaContact"], "/en/contact/"),
        ("photo-1518770660439-4636190af475", data["ejiteTitle"], data["ejiteTitle"], data["ejiteLead"],
         data["ejiteTitle"], f"/ejite/{lang}/", data["navContact"], "/en/contact/"),
    ]
    slide_articles = []
    for index, (photo, kicker, heading, lead, primary, primary_href, secondary, secondary_href) in enumerate(slide_specs):
        active = index == 0
        heading_tag = "h1" if active else "h2"
        slide_articles.append(
            f'<article class="hero-slide{" is-active" if active else ""}" data-hero-slide '
            f'data-photo="{photo}" aria-hidden="{str(not active).lower()}">'
            f'<div class="container"><div class="hero-content">'
            f'<span class="eyebrow">{escape(kicker)}</span>'
            f'<{heading_tag}>{escape(heading)}</{heading_tag}>'
            f'<p>{escape(lead)}</p><div class="hero-actions">'
            f'<a class="btn" href="{primary_href}">{escape(primary)} <span aria-hidden="true">↗</span></a>'
            f'<a class="btn btn-outline" href="{secondary_href}">{escape(secondary)}</a>'
            f'</div></div></div></article>'
        )
    slider_controls = (
        f'<div class="hero-slider-ui container" aria-label="{escape(data["language"])} slideshow controls">'
        '<div class="hero-slider-arrows">'
        '<button type="button" data-hero-prev aria-label="Previous slide">←</button>'
        '<button type="button" data-hero-next aria-label="Next slide">→</button></div>'
        '<div class="hero-slider-dots" role="group" aria-label="Choose a slide">'
        + "".join(
            f'<button type="button" data-hero-dot="{index}" aria-label="Show slide {index + 1}" '
            f'aria-pressed="{str(index == 0).lower()}"></button>'
            for index in range(4)
        )
        + '</div><button class="hero-slider-pause" type="button" data-hero-pause '
        'aria-pressed="false" aria-label="Pause slideshow"><span data-hero-pause-label>Pause</span></button></div>'
    )
    slider_html = (
        '<section class="hero hero-slider" data-hero-slider aria-label="Featured SITER Academy learning pathways">'
        + "".join(slide_articles) + slider_controls + '</section>'
    )

    return f'''<!doctype html>
<html lang="{escape(lang)}" dir="{escape(data["dir"])}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{description}">
<meta name="keywords" content="{keywords}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#10243a">
<meta property="og:type" content="website"><meta property="og:site_name" content="SITER Academy Norway">
<meta property="og:locale" content="{escape(data["ogLocale"])}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{description}">
<meta property="og:url" content="{base}">
<meta property="og:image" content="{DOMAIN}/SITER%20Academy%20Norway.png">
<meta property="og:image:alt" content="SITER Academy Norway logo">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{DOMAIN}/SITER%20Academy%20Norway.png">
<link rel="canonical" href="{base}">
{hreflang_links("site", lang)}
<link rel="icon" type="image/png" href="/SITER%20Academy%20Norway%20-Title%20logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="https://images.unsplash.com">
<link rel="stylesheet" href="/assets/css/site.css">
<script type="application/ld+json">{site_course_graph(data)}</script>
<title>{title}</title>
{GTM_SNIPPET}</head>
<body>
<a class="skip-link" href="#main">{escape(data["skip"])}</a>
<header class="site-header"><div class="container nav-wrap">
<a class="brand" href="/{lang}/" aria-label="SITER Academy Norway home">
<img class="brand-mark" src="/SITER%20Academy%20Norway.png" alt="SITER Academy Norway logo">
<span><span class="brand-name">SITER Academy <span>Norway</span></span><span class="brand-sub">Learn · Research · Grow</span></span></a>
<nav id="site-navigation" class="site-nav" aria-label="{escape(data["language"])}">
<a href="/en/about/">{escape(data["navAbout"])}</a><a href="/en/courses/">{escape(data["navCourses"])}</a>
<a href="/en/research/">{escape(data["navResearch"])}</a><a href="/en/career-guidance/">{escape(data["navServices"])}</a>
<a href="/en/insights/">{escape(data["navInsights"])}</a><a href="/en/contact/">{escape(data["navContact"])}</a>
</nav>
<div class="nav-actions"><a class="btn" href="/en/contact/">{escape(data["ctaContact"])} ↗</a>
<button class="menu-toggle" type="button" aria-label="Open navigation menu" aria-expanded="false" aria-controls="site-navigation">☰</button></div>
</div></header>
<main id="main">
{slider_html}
<section class="section section-muted"><div class="container">
<div class="section-heading"><span class="eyebrow">{escape(data["navCourses"])}</span>
<h2>{escape(data["sectionTitle"])}</h2><p>{escape(data["sectionLead"])}</p></div>
<div class="grid-4">{card_html}</div></div></section>
<section class="section"><div class="container split"><div><span class="eyebrow">{escape(data["navResearch"])}</span>
<div class="section-heading"><h2>{escape(data["researchTitle"])}</h2><p>{escape(data["researchLead"])}</p></div>
<a class="btn btn-light" href="/en/research/">{escape(data["navResearch"])} →</a></div>
<div class="panel"><h3>{escape(data["ejiteTitle"])}</h3><p>{escape(data["ejiteLead"])}</p>
<a class="text-link" href="/ejite/{lang}/">{escape(data["ejiteTitle"])} →</a></div></div></section>
<section class="section section-muted"><div class="container"><div class="notice">{escape(data["note"])}</div></div></section>
</main>
<footer class="site-footer"><div class="container"><div class="footer-grid">
<div><a class="brand footer-brand" href="/{lang}/"><img class="brand-mark" src="/SITER%20Academy%20Norway.png" alt="SITER Academy Norway logo">
<span><span class="brand-name" style="color:#fff">SITER Academy Norway</span><span class="brand-sub" style="color:#aebdca">Learn · Research · Grow</span></span></a>
<p class="footer-about">{escape(data["footer"])}</p></div>
<div><h2 class="footer-title">{escape(data["navCourses"])}</h2><div class="footer-links"><a href="/en/courses/">All courses</a><a href="/en/ai-engineer/">AI Engineering</a><a href="/en/data-engineer/">Data Engineering</a></div></div>
<div><h2 class="footer-title">{escape(data["navResearch"])}</h2><div class="footer-links"><a href="/en/research/">Research</a><a href="/ejite/{lang}/">EJITE</a></div></div>
<div><h2 class="footer-title">{escape(data["navContact"])}</h2><div class="footer-links"><a href="/en/contact/">Contact</a><a href="/en/privacy-policy/">Privacy</a></div></div>
</div><div class="footer-bottom"><span>© SITER Academy Norway · {escape(data["footer"])}</span></div></div></footer>
<script src="/assets/js/site.js" defer></script>
</body></html>'''


def ejite_jsonld(data: dict, canonical: str) -> str:
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Periodical",
                "name": "European Journal of Ingenious Technology and Engineering",
                "alternateName": "EJITE",
                "url": f"{DOMAIN}/ejite/",
                "inLanguage": data["code"],
                "publisher": {
                    "@type": "Organization",
                    "name": "European Journal of Ingenious Technology and Engineering",
                },
            },
            {
                "@type": "Organization",
                "name": "European Journal of Ingenious Technology and Engineering",
                "url": f"{DOMAIN}/ejite/",
                "email": "siteracademynorge@gmail.com",
            },
            {
                "@type": "WebPage",
                "name": data["heroTitle"],
                "description": data["seoDescription"],
                "url": canonical,
                "inLanguage": data["code"],
            },
        ],
    }
    return json.dumps(graph, ensure_ascii=False)


def render_ejite_home(data: dict) -> str:
    lang = data["code"]
    base = f"{DOMAIN}/ejite/{lang}/"
    title = escape(data["seoTitle"])
    description = escape(data["seoDescription"])
    hero_description = escape(data["heroLead"])
    keywords = escape(data["seoKeywords"])
    return f'''<!doctype html>
<html lang="{escape(lang)}" dir="{escape(data["dir"])}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{description}"><meta name="keywords" content="{keywords}"><meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#142d47">
<meta property="og:type" content="website"><meta property="og:site_name" content="EJITE">
<meta property="og:locale" content="{escape(data["ogLocale"])}"><meta property="og:title" content="{title}">
<meta property="og:description" content="{description}"><meta property="og:url" content="{base}">
<meta property="og:image" content="{DOMAIN}/ejite/ejite-logo.png">
<meta property="og:image:alt" content="EJITE journal logo">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}"><meta name="twitter:image" content="{DOMAIN}/ejite/ejite-logo.png">
<link rel="canonical" href="{base}">
{hreflang_links("ejite", lang)}
<link rel="icon" type="image/png" href="/ejite/ejite-logo%20title.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preconnect" href="https://images.unsplash.com">
<link rel="preconnect" href="https://images.pexels.com">
<link rel="preconnect" href="https://cdn.pixabay.com">
<link rel="stylesheet" href="/assets/ejite/ejite.css">
<script type="application/ld+json">{ejite_jsonld(data, base)}</script><title>{title}</title>{GTM_SNIPPET}</head>
<body><a class="ejite-skip" href="#main">Skip to main content</a>
<header class="ejite-header"><div class="ejite-wrap ejite-header-inner">
<a class="ejite-brand" href="/ejite/{lang}/" aria-label="EJITE home"><img src="/ejite/ejite-logo.png" alt="EJITE journal logo"></a>
<button class="ejite-menu-toggle" type="button" aria-expanded="false" aria-controls="ejite-navigation">Menu</button>
<nav id="ejite-navigation" class="ejite-nav" aria-label="EJITE navigation">
<a href="/ejite/en/about/">{escape(data["navEditorial"])}</a><a href="/ejite/en/aims-scope/">{escape(data["navTopics"])}</a>
<a href="/ejite/en/call-for-papers/">{escape(data["navCall"])}</a><a href="/ejite/en/submission-guidelines/">{escape(data["navGuidelines"])}</a>
<a href="/ejite/en/peer-review/">{escape(data["navReview"])}</a><a href="/ejite/en/archives/">{escape(data["navPublications"])}</a>
<a href="/ejite/en/paperchair/">{escape(data["navPaperchair"])}</a></nav></div></header>
<main id="main"><section class="ejite-home-hero"><div class="ejite-wrap"><div class="ejite-home-grid"><div>
<span class="ejite-kicker">{escape(data["tagline"])}</span><h1>{escape(data["heroTitle"])}</h1>
<span class="ejite-one-line">{escape(data["tagline"])}</span><p class="ejite-lead">{hero_description}</p>
<div class="ejite-actions"><a class="ejite-btn" href="/ejite/en/call-for-papers/">{escape(data["ctaCall"])} →</a>
<a class="ejite-btn ejite-btn-outline" href="/ejite/en/aims-scope/">{escape(data["ctaTopics"])}</a></div></div>
<div class="ejite-hero-panel"><h2>{escape(data["aboutTitle"])}</h2><p>{escape(data["aboutText"])}</p>
<div class="ejite-fact-row"><span>{escape(data["peerTitle"])}</span><strong>EJITE</strong></div>
<p class="ejite-note-small">{escape(data["note"])}</p></div></div></div></section>
<section class="ejite-section ejite-section-white"><div class="ejite-wrap"><div class="ejite-section-heading">
<span class="ejite-eyebrow">{escape(data["aboutTitle"])}</span><h2>{escape(data["aboutTitle"])}</h2><p>{escape(data["aboutText"])}</p></div>
<div class="ejite-grid-3"><article class="ejite-card"><h3>{escape(data["peerTitle"])}</h3><p>{escape(data["peerText"])}</p><a href="/ejite/en/peer-review/">{escape(data["navReview"])} →</a></article>
<article class="ejite-card"><h3>{escape(data["openTitle"])}</h3><p>{escape(data["openText"])}</p><a href="/ejite/en/open-access/">{escape(data["openTitle"])} →</a></article>
<article class="ejite-card"><h3>{escape(data["navTopics"])}</h3><p>{description}</p><a href="/ejite/en/aims-scope/">{escape(data["ctaTopics"])} →</a></article></div></div></section>
<section class="ejite-section ejite-section-soft"><div class="ejite-wrap"><div class="ejite-section-heading">
<h2>{escape(data["ctaCall"])}</h2><p>{hero_description}</p><a class="ejite-btn" href="/ejite/en/call-for-papers/">{escape(data["ctaCall"])} →</a>
</div></div></section></main>
<footer class="ejite-footer"><div class="ejite-wrap"><div class="ejite-footer-grid">
<div><a class="ejite-footer-logo-link" href="/ejite/{lang}/"><img class="ejite-footer-logo" src="/ejite/ejite-logo.png" alt="EJITE journal logo"></a>
<p>{escape(data["footer"])}</p><a class="ejite-footer-contact" href="mailto:siteracademynorge@gmail.com">siteracademynorge@gmail.com</a></div>
<div><h2>{escape(data["navEditorial"])}</h2><div class="ejite-footer-links"><a href="/ejite/en/about/">About EJITE</a><a href="/ejite/en/archives/">Publications</a></div></div>
<div><h2>{escape(data["navGuidelines"])}</h2><div class="ejite-footer-links"><a href="/ejite/en/call-for-papers/">Call for Papers</a><a href="/ejite/en/submission-guidelines/">Guidelines</a><a href="/ejite/en/peer-review/">Peer Review</a></div></div>
<div><h2>{escape(data["navTopics"])}</h2><div class="ejite-footer-links"><a href="/ejite/en/aims-scope/">Topics</a><a href="/ejite/en/open-access/">Open Access</a><a href="/ejite/en/contact/">Contact</a><a href="/{lang}/">SITER Academy Norway</a></div></div>
</div><div class="ejite-footer-bottom"><span>© EJITE · {escape(data["footer"])}</span></div></div></footer>
<script src="/assets/ejite/ejite.js" defer></script>
</body></html>'''



def load_legacy_redirects() -> dict[str, str]:
    if not LEGACY_REDIRECTS.exists():
        raise ValueError("locales/legacy-redirects.json is missing")
    data = json.loads(LEGACY_REDIRECTS.read_text(encoding="utf-8"))
    redirects = data.get("redirects")
    if not isinstance(redirects, dict) or not redirects:
        raise ValueError("legacy redirect catalogue is empty or invalid")
    return redirects


def legacy_route_file(route: str) -> Path:
    clean = route.strip("/")
    return ROOT / (Path(*clean.split("/")) / "index.html" if clean else "index.html")


def render_legacy_redirect(target: str) -> str:
    destination = escape(DOMAIN + target, quote=True)
    return f'''<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={destination}">
<link rel="canonical" href="{destination}">
<meta name="description" content="This page has moved to the canonical SITER Academy Norway website address.">
<meta property="og:type" content="website">
<meta property="og:site_name" content="SITER Academy Norway">
<meta property="og:title" content="Page moved | SITER Academy Norway">
<meta property="og:description" content="Continue to the current SITER Academy Norway page.">
<meta property="og:image" content="{DOMAIN}/SITER%20Academy%20Norway.png">
<meta property="og:image:alt" content="SITER Academy Norway logo">
<title>Page moved | SITER Academy Norway</title>
</head>
<body>
<main>
<h1>Page moved</h1>
<p>This page has a new address. You are being redirected automatically.</p>
<p><a href="{destination}">Continue to the current page</a></p>
</main>
</body>
</html>
'''


def redirect_legacy_aliases() -> int:
    """Convert unprefixed duplicate URLs into instant permanent-style redirects."""
    redirects = load_legacy_redirects()
    changed = 0
    for source, target in redirects.items():
        source_file = legacy_route_file(source)
        target_file = legacy_route_file(target)
        if not source_file.exists():
            raise ValueError(f"Legacy redirect source does not exist: {source}")
        if not target_file.exists():
            raise ValueError(f"Legacy redirect target does not exist: {target}")
        if source_file == target_file:
            raise ValueError(f"Legacy redirect loops to itself: {source}")
        desired = render_legacy_redirect(target)
        current = source_file.read_text(encoding="utf-8")
        if current != desired:
            source_file.write_text(desired, encoding="utf-8")
            changed += 1
    return changed


def normalize_legacy_internal_links() -> int:
    """Point internal anchors directly at canonical URLs rather than duplicate aliases."""
    redirects = load_legacy_redirects()
    replacements = []
    for source, target in redirects.items():
        old_paths = {source}
        if source != "/" and source.endswith("/"):
            old_paths.add(source[:-1])
        for old_path in old_paths:
            replacements.append((old_path, target))
            replacements.append((DOMAIN + old_path, target))

    changed = 0
    for page in ROOT.rglob("*.html"):
        source = page.read_text(encoding="utf-8")
        normalized = source
        for old_path, target in replacements:
            pattern = re.compile(
                r'(?P<prefix>\\bhref\\s*=\\s*["\\'])'
                + re.escape(old_path)
                + r'(?P<suffix>[?#][^"\\']*)?(?P<quote>["\\'])',
                re.IGNORECASE,
            )
            normalized = pattern.sub(
                lambda match: match.group("prefix") + target
                + (match.group("suffix") or "") + match.group("quote"),
                normalized,
            )
        if normalized != source:
            page.write_text(normalized, encoding="utf-8")
            changed += 1
    return changed


def git_lastmod_for_url(url: str) -> str | None:
    """Return the real last content-commit date for a sitemap URL, when Git history exists."""
    page = legacy_route_file(url)
    if not page.exists():
        return None
    relative = page.relative_to(ROOT).as_posix()
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", relative],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = result.stdout.strip()
    return value if re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", value) else None


def route_list(root: Path) -> list[str]:
    routes = ["/"]
    if root.exists():
        for page in sorted(root.rglob("index.html")):
            rel = page.parent.relative_to(root).as_posix()
            if rel != ".":
                routes.append("/" + rel + "/")
    return routes


def build_manifest() -> dict:
    languages = []
    site_routes = route_list(ROOT / "en")
    ejite_routes = route_list(ROOT / "ejite" / "en")
    manifest = {
        "version": 1,
        "languages": languages,
        "site": {},
        "ejite": {},
        "translationCoverage": {
            "site": {"en": "full", "others": "landing-page"},
            "ejite": {"en": "full", "others": "landing-page"},
        },
    }
    for lang in LANGUAGES:
        site = read_dictionary("site", lang)
        journal = read_dictionary("ejite", lang)
        languages.append({
            "code": lang,
            "name": site["name"],
            "native": site["nativeName"],
            "dir": site["dir"],
            "ogLocale": site["ogLocale"],
            "label": f"{lang.upper()} · {site['nativeName']}",
        })
        manifest["site"][lang] = site_routes if lang == "en" else ["/"]
        manifest["ejite"][lang] = ejite_routes if lang == "en" else ["/"]
    return manifest


def build_sitemap(manifest: dict) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    def add(url: str, alternates: list[tuple[str, str]], image: tuple[str, str] | None = None) -> None:
        lines.extend(["  <url>", f"    <loc>{DOMAIN}{url}</loc>"])
        lastmod = git_lastmod_for_url(url)
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        if image:
            lines.extend([
                "    <image:image>",
                f"      <image:loc>{image[0]}</image:loc>",
                f"      <image:title>{image[1]}</image:title>",
                "    </image:image>",
            ])
        for language, href in alternates:
            lines.append(
                f'    <xhtml:link rel="alternate" hreflang="{language}" href="{DOMAIN}{href}" />'
            )
        lines.append("  </url>")

    site_root_alts = [(lang, f"/{lang}/") for lang in LANGUAGES]
    site_root_alts.append(("x-default", "/en/"))
    for lang in LANGUAGES:
        add(f"/{lang}/", site_root_alts)
    blog_images = {
        "/blogs/what-is-nipah-virus/": (
            "https://images.unsplash.com/photo-1572610865009-ac1ddf0189f5?auto=format&amp;fit=crop&amp;w=1600&amp;q=80",
            "Fruit bat, a natural host of Nipah virus",
        ),
        "/blogs/how-computers-work/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer circuit board and electronic components",
        ),
        "/blogs/it-vs-computer-science-vs-software-engineering/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Person working at a laptop in a technology workspace",
        ),
        "/blogs/cybersecurity-for-beginners/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital security concept with a glowing lock",
        ),
        "/blogs/what-is-artificial-intelligence/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence digital network",
        ),
        "/blogs/what-is-machine-learning/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Software developer writing code on a laptop",
        ),
        "/blogs/what-is-deep-learning/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/blogs/what-is-natural-language-processing/": (
            "https://images.unsplash.com/photo-1455390582262-044cdead277a?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Notebook and laptop used for writing and language work",
        ),
        "/blogs/what-is-data-engineering/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/blogs/data-analytics-vs-data-science-vs-data-engineering/": (
            "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer screen showing an analytics dashboard",
        ),
        "/blogs/generative-ai-and-large-language-models/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence and digital technology illustration",
        ),
        "/blogs/computer-networking-explained/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer network hardware and electronic circuit components",
        ),
        "/blogs/cloud-computing-for-beginners/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a modern cloud data centre",
        ),
        "/blogs/build-an-it-portfolio-that-gets-interviews/": (
            "https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Laptop displaying a code editor on a developer desk",
        ),
        "/blogs/how-to-get-an-it-job-in-the-united-states/": (
            "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Technology colleagues collaborating around a laptop",
        ),
        "/blogs/how-to-get-an-it-job-in-canada/": (
            "https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Software and IT colleagues working together",
        ),
        "/blogs/how-to-get-an-it-job-in-australia/": (
            "https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Modern technology office prepared for a team meeting",
        ),
        "/blogs/how-to-get-an-it-job-in-norway/": (
            "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Modern office architecture in a Nordic city",
        ),
        "/blogs/how-to-get-an-it-job-in-germany/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working on a laptop in a technology office",
        ),
        "/blogs/how-to-get-an-it-job-in-the-united-kingdom/": (
            "https://images.unsplash.com/photo-1553877522-43269d4ea984?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Technology professionals discussing a project",
        ),
        "/blogs/how-to-get-an-it-job-in-ireland/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital network concept showing connected technology services",
        ),
        "/blogs/how-to-get-an-it-job-in-the-netherlands/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data and technology dashboard used by a software team",
        ),
        "/blogs/how-to-get-an-it-job-in-new-zealand/": (
            "https://images.unsplash.com/photo-1542744173-8e7e53415bb0?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Colleagues collaborating at a technology company",
        ),
        "/blogs/how-to-get-an-it-job-in-singapore/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital network and cybersecurity technology concept",
        ),
        "/blogs/how-to-get-an-it-job-in-the-uae/": (
            "https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Modern professional office space with collaborative workstations",
        ),
        "/blogs/how-to-get-an-it-job-in-sweden/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital network visual representing connected technology services",
        ),
        "/blogs/ai-agents-explained-guide/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence visual represented by a glowing digital network",
        ),
        "/blogs/ai-agents-vs-ai-assistants/": (
            "https://images.unsplash.com/photo-1485827404703-89b55fcc595e?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Small white robot representing an artificial intelligence assistant",
        ),
        "/blogs/model-context-protocol-mcp-explained/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Close-up of a computer circuit board representing connected software systems",
        ),
        "/blogs/retrieval-augmented-generation-rag-explained/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Laptop showing source code and technical work in a software development workspace",
        ),
        "/blogs/rag-vs-fine-tuning/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence and digital technology illustration",
        ),
        "/blogs/prompt-injection-and-llm-security/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital cybersecurity illustration with glowing security symbols and network lines",
        ),
        "/blogs/ai-coding-agents-vibe-coding-guide/": (
            "https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Laptop with a code editor on a developer's desk",
        ),
        "/blogs/how-to-build-an-ai-agent/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract AI technology visual representing an intelligent software system",
        ),
        "/blogs/ai-evaluation-llm-evals-guide/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Analytics dashboard with charts used to review application performance",
        ),
        "/blogs/run-local-llms-on-your-computer/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of illuminated servers in a modern computing data centre",
        ),
        "/blogs/ai-automation-workflows-for-small-business/": (
            "https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Team collaborating around computers in a modern office workspace",
        ),
        "/blogs/responsible-ai-governance-guide/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Professional working at a laptop while reviewing digital information",
        ),
        "/blogs/ai-engineer-roadmap-2027/": (
            "https://images.unsplash.com/photo-1504639725590-34d0984388bd?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer workspace with computer screens used for programming",
        ),
        "/blogs/cybersecurity-career-roadmap-2027/": (
            "https://images.unsplash.com/photo-1526378722484-bd91ca387e72?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital cybersecurity visual with glowing network connections",
        ),
        "/blogs/passkeys-vs-passwords-mfa-guide/": (
            "https://images.unsplash.com/photo-1510511459019-5dda7724fd87?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Smartphone used for secure digital sign-in and account authentication",
        ),
        "/blogs/zero-trust-security-explained/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Network and data visualisation representing protected digital infrastructure",
        ),
        "/blogs/docker-containers-for-beginners/": (
            "https://images.unsplash.com/photo-1487058792275-0ad4aaf24ca7?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer screen showing software code in a development environment",
        ),
        "/blogs/kubernetes-for-beginners/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre representing a cloud-native cluster",
        ),
        "/blogs/devops-roadmap-ci-cd-github-actions/": (
            "https://images.unsplash.com/photo-1518779578993-ec3579fee39f?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer hardware and circuit components representing software infrastructure",
        ),
        "/blogs/data-analyst-roadmap-sql-python-power-bi/": (
            "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Business analytics dashboard and charts displayed on a computer screen",
        ),
        "/best-it-academy/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating around computers in a technology workspace",
        ),
        "/best-full-stack-development-academy/": (
            "https://images.unsplash.com/photo-1555949963-ff9fe0c870eb?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Code displayed on a computer screen during software development",
        ),
        "/best-ai-courses/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation on a digital display",
        ),
        "/best-data-courses/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data dashboards and analytics charts on a computer screen",
        ),
        "/best-it-fundamentals-courses/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer hardware and electronic components on a workbench",
        ),
        "/online-it-academy/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Student studying a technology lesson on a laptop",
        ),
        "/it-courses-for-beginners/": (
            "https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Laptop showing a code editor on a desk",
        ),
        "/it-academy-in-norway/": (
            "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Colleagues collaborating at a table in a modern workplace",
        ),
        "/full-stack-development-courses/": (
            "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Software developer working with code on a desktop monitor",
        ),
        "/web-development-academy/": (
            "https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Web developer workspace with a laptop and programming tools",
        ),
        "/frontend-development-courses/": (
            "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Frontend development code editor visible on a computer screen",
        ),
        "/backend-development-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of server infrastructure in a data centre",
        ),
        "/python-programming-courses/": (
            "https://images.unsplash.com/photo-1526379095098-d400fd0bf935?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Programming code displayed on a laptop screen",
        ),
        "/ai-courses-for-beginners/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Artificial intelligence concept represented by connected digital nodes",
        ),
        "/generative-ai-courses/": (
            "https://images.unsplash.com/photo-1675557009875-436f3e0a1c3b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract generative AI visualisation on a computer display",
        ),
        "/machine-learning-courses/": (
            "https://images.unsplash.com/photo-1555949963-ff9fe0c870eb?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code for a machine learning project",
        ),
        "/data-analytics-courses/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Analytics dashboard with charts and data visualisations",
        ),
        "/data-engineering-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Server racks representing data infrastructure and platform operations",
        ),
        "/sql-database-courses/": (
            "https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Database visualisation shown on a computer monitor",
        ),
        "/cloud-computing-courses/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital globe representing connected cloud infrastructure",
        ),
        "/cybersecurity-courses/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Cybersecurity themed digital lock and network visualisation",
        ),
        "/networking-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Network and server infrastructure inside a data centre",
        ),
        "/devops-training-courses/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer hardware and development workstation components",
        ),
        "/software-testing-courses/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer screen used for software testing and development",
        ),
        "/technology-career-training/": (
            "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Professionals discussing technology career development in a team meeting",
        ),
        "/it-training-for-working-professionals/": (
            "https://images.unsplash.com/photo-1521737711867-e3b97375f902?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Working professionals collaborating in an office environment",
        ),
        "/technology-learning-pathways/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating around computers in a technology workspace",
        ),
        "/best-computer-courses/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer circuit board and electronic components",
        ),
        "/computer-basics-for-adults/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/digital-skills-training/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/it-support-specialist-training/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer circuit board and electronic components",
        ),
        "/computer-hardware-courses/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer circuit board and electronic components",
        ),
        "/linux-and-windows-fundamentals/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/programming-basics-course/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/it-courses-for-career-changers/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/javascript-development-courses/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/react-js-training/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/node-js-backend-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/java-programming-training/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/python-developer-training/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/api-development-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/software-engineering-fundamentals/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/responsive-web-design-training/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/software-projects-for-beginners/": (
            "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Developer working with code on a laptop",
        ),
        "/web-developer-career-path/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/ai-engineering-roadmap/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/prompt-engineering-courses/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/generative-ai-for-business/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital technology and innovation concept",
        ),
        "/large-language-model-development/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/deep-learning-courses/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/natural-language-processing-training/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/computer-vision-courses/": (
            "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Abstract artificial intelligence network visualisation",
        ),
        "/applied-machine-learning-projects/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/responsible-ai-training/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital technology and innovation concept",
        ),
        "/ai-automation-training/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital technology and innovation concept",
        ),
        "/data-science-courses/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/business-intelligence-training/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/power-bi-training-courses/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/python-for-data-analysis/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/data-visualization-courses/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/big-data-engineering-courses/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/data-warehouse-training/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/data-analyst-career-path/": (
            "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Data analytics dashboard with charts",
        ),
        "/azure-cloud-training/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Global cloud connectivity concept",
        ),
        "/aws-cloud-training/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Global cloud connectivity concept",
        ),
        "/cloud-architecture-courses/": (
            "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Global cloud connectivity concept",
        ),
        "/docker-kubernetes-training/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/linux-administration-training/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/network-administration-courses/": (
            "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Computer circuit board and electronic components",
        ),
        "/information-security-foundations/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Cybersecurity concept with a digital lock",
        ),
        "/ethical-hacking-foundations/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Cybersecurity concept with a digital lock",
        ),
        "/cloud-security-training/": (
            "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Cybersecurity concept with a digital lock",
        ),
        "/devops-engineering-roadmap/": (
            "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Rows of servers in a data centre",
        ),
        "/tech-portfolio-projects/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/it-job-interview-preparation/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/it-certification-preparation/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital technology and innovation concept",
        ),
        "/tech-career-change-guide/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/project-based-it-learning/": (
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Learners collaborating in a technology workspace",
        ),
        "/it-training-for-managers/": (
            "https://images.unsplash.com/photo-1535378620166-273708d44e4c?auto=format&amp;fit=crop&amp;w=1600&amp;q=82",
            "Digital technology and innovation concept",
        ),
    }
    for route in manifest["site"]["en"]:
        if route != "/":
            path = "/en" + route
            image = blog_images.get(route)
            add(path, [("en", path), ("x-default", path)], image=image)

    ejite_root_alts = [(lang, f"/ejite/{lang}/") for lang in LANGUAGES]
    ejite_root_alts.append(("x-default", "/ejite/en/"))
    for lang in LANGUAGES:
        add(f"/ejite/{lang}/", ejite_root_alts)
    for route in manifest["ejite"]["en"]:
        if route != "/":
            path = "/ejite/en" + route
            add(path, [("en", path), ("x-default", path)])

    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def check_existing(manifest: dict) -> None:
    failures = []
    for source, target in load_legacy_redirects().items():
        source_file = legacy_route_file(source)
        target_file = legacy_route_file(target)
        if not source_file.exists():
            failures.append(f"Missing legacy redirect source: {source}")
            continue
        if not target_file.exists():
            failures.append(f"Missing legacy redirect target: {target}")
            continue
        redirect_html = source_file.read_text(encoding="utf-8")
        if f'http-equiv="refresh" content="0; url="{DOMAIN}{target}"' in redirect_html:
            pass
        elif f'content="0; url={DOMAIN}{target}"' not in redirect_html:
            failures.append(f"Legacy URL is not an instant redirect to its canonical target: {source}")
        if f'<link rel="canonical" href="{DOMAIN}{target}">' not in redirect_html:
            failures.append(f"Legacy URL has an incorrect canonical destination: {source}")

    for lang in LANGUAGES:
        site_page = ROOT / lang / "index.html"
        ejite_page = ROOT / "ejite" / lang / "index.html"
        if not site_page.exists():
            failures.append(f"Missing generated landing page: {site_page.relative_to(ROOT)}")
        if not ejite_page.exists():
            failures.append(f"Missing generated EJITE landing page: {ejite_page.relative_to(ROOT)}")
    for lang in LANGUAGES:
        for route in manifest["site"][lang]:
            target = ROOT / lang / (route.strip("/") + "/index.html" if route != "/" else "index.html")
            if not target.exists():
                failures.append(f"Missing site route: /{lang}{route}")
        for route in manifest["ejite"][lang]:
            target = ROOT / "ejite" / lang / (route.strip("/") + "/index.html" if route != "/" else "index.html")
            if not target.exists():
                failures.append(f"Missing EJITE route: /ejite/{lang}{route}")
    if failures:
        raise ValueError("\n".join(failures))


def normalize_legacy_ejite_urls() -> None:
    malformed_url = f"{DOMAIN}/en/ejite/en/"
    canonical_url = f"{DOMAIN}/ejite/en/"
    for path in ROOT.rglob("*.html"):
        content = path.read_text(encoding="utf-8")
        normalized = content.replace(malformed_url, canonical_url)
        if normalized != content:
            path.write_text(normalized, encoding="utf-8")



def _matching_div_close(source: str, opening: re.Match[str]) -> int | None:
    """Return the closing position for a previously matched opening div."""
    depth = 1
    tail = source[opening.end():]
    for token in re.finditer(r"</?div\b[^>]*>", tail, re.IGNORECASE):
        value = token.group(0)
        if value.lower().startswith("</"):
            depth -= 1
            if depth == 0:
                return opening.end() + token.start()
        elif not value.rstrip().endswith("/>"):
            depth += 1
    return None


def _ejite_photo_markup(image_url: str, alt: str, hero: bool = False) -> str:
    figure_class = "ejite-page-hero-media" if hero else "ejite-feature-image"
    loading = "eager" if hero else "lazy"
    priority = ' fetchpriority="high"' if hero else ""
    return (
        f'<figure class="{figure_class}">'
        f'<img src="{escape(image_url)}" alt="{escape(alt)}" loading="{loading}" '
        f'decoding="async" width="1600" height="900"{priority}>'
        '<figcaption>Illustrative editorial photograph · '
        '<a href="https://unsplash.com/license" target="_blank" rel="noopener noreferrer">Unsplash free image licence</a>'
        '</figcaption></figure>'
    )


def _ejite_route_and_language(path: Path) -> tuple[str, str]:
    relative = path.relative_to(ROOT).as_posix().split("/")
    parts = relative[1:-1]
    language = "en"
    if parts and parts[0] in LANGUAGES:
        language = parts.pop(0)
    route = "/".join(parts) or "home"
    return route, language


def enhance_ejite_page(path: Path, catalog: dict) -> bool:
    """Add a relevant free image and complete page-level SEO metadata to an EJITE page."""
    source = path.read_text(encoding="utf-8")
    route, language = _ejite_route_and_language(path)
    page_data = catalog.get("pages", {}).get(route, {})
    image_key = page_data.get("image", "collaboration" if route == "home" else "research")
    image_data = catalog.get("images", {}).get(image_key) or catalog["images"]["research"]
    image_url = (
        f'https://images.unsplash.com/{image_data["id"]}?{catalog["imageParameters"]}'
    )
    alt = (
        catalog.get("localizedHomeAlt", {}).get(language, image_data["alt"])
        if route == "home" else image_data["alt"]
    )
    keywords = ", ".join(page_data.get("keywords", []))
    if route != "home" and not keywords:
        title_match = re.search(r"<title[^>]*>([\s\S]*?)</title>", source, re.IGNORECASE)
        description_match = re.search(
            r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']',
            source, re.IGNORECASE,
        )
        title_text = re.sub(r"<[^>]+>", "", unescape(title_match.group(1))).strip() if title_match else "EJITE"
        description_text = unescape(description_match.group(1)).strip() if description_match else "Engineering and technology research."
        keywords = ", ".join([
            "EJITE journal", title_text, description_text[:90],
            "open access journal", "engineering research", "technology research",
            "academic publishing",
        ])

    # Insert a visible editorial image into the main content when the page does not already have one.
    main_match = re.search(r"<main\b[^>]*>", source, re.IGNORECASE)
    if main_match:
        main_end = main_match.end()
        main_close = source.lower().find("</main>", main_end)
        main_content = source[main_end:main_close] if main_close >= 0 else source[main_end:]
        has_external_photo = bool(re.search(
            r'<img\b[^>]*src=["\']https://(?:images\.unsplash\.com|images\.pexels\.com|cdn\.pixabay\.com)/',
            main_content, re.IGNORECASE,
        ))
        if not has_external_photo:
            figure = _ejite_photo_markup(image_url, alt, hero=False)
            hero_match = re.search(
                r'<section\b[^>]*class=["\'][^"\']*ejite-page-hero[^"\']*["\'][^>]*>',
                source[main_end:main_close if main_close >= 0 else None],
                re.IGNORECASE,
            )
            if hero_match:
                hero_start = main_end + hero_match.start()
                hero_end = source.lower().find("</section>", hero_start)
                section = source[hero_start:hero_end + len("</section>")]
                section = re.sub(
                    r'(class=["\'][^"\']*ejite-page-hero)(["\'])',
                    r'\1 ejite-page-hero-has-image\2',
                    section, count=1, flags=re.IGNORECASE,
                )
                wrap_match = re.search(r'<div\b[^>]*class=["\'][^"\']*ejite-wrap[^"\']*["\'][^>]*>', section, re.IGNORECASE)
                if wrap_match:
                    wrapper_close = _matching_div_close(section, wrap_match)
                    if wrapper_close is not None:
                        section = (
                            section[:wrap_match.end()]
                            + '<div class="ejite-page-hero-copy">'
                            + section[wrap_match.end():wrapper_close]
                            + '</div>'
                            + _ejite_photo_markup(image_url, alt, hero=True)
                            + section[wrapper_close:]
                        )
                        source = source[:hero_start] + section + source[hero_end + len("</section>"):]
                    else:
                        source = source[:hero_end + len("</section>")] + figure + source[hero_end + len("</section>"):]
                else:
                    source = source[:hero_end + len("</section>")] + figure + source[hero_end + len("</section>"):]
            elif route == "home":
                first_section_end = source.lower().find("</section>", main_end, main_close if main_close >= 0 else len(source))
                if first_section_end >= 0:
                    insert_at = first_section_end + len("</section>")
                    source = source[:insert_at] + figure + source[insert_at:]
                else:
                    source = source[:main_end] + figure + source[main_end:]
            else:
                source = source[:main_end] + figure + source[main_end:]

    # Use the same page title and description in search and social previews.
    title_match = re.search(r"<title[^>]*>([\s\S]*?)</title>", source, re.IGNORECASE)
    description_match = re.search(
        r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']',
        source, re.IGNORECASE,
    )
    title_text = re.sub(r"<[^>]+>", "", title_match.group(1)).strip() if title_match else "EJITE | Research Journal"
    description_text = description_match.group(1).strip() if description_match else "Explore EJITE journal information and research guidance."
    image_alt = escape(alt)
    meta_updates = [
        (r'<meta\s+property=["\']og:title["\'][^>]*>', f'<meta property="og:title" content="{title_text}">'),
        (r'<meta\s+property=["\']og:description["\'][^>]*>', f'<meta property="og:description" content="{description_text}">'),
        (r'<meta\s+property=["\']og:image["\'][^>]*>', f'<meta property="og:image" content="{image_url}">'),
        (r'<meta\s+name=["\']twitter:title["\'][^>]*>', f'<meta name="twitter:title" content="{title_text}">'),
        (r'<meta\s+name=["\']twitter:description["\'][^>]*>', f'<meta name="twitter:description" content="{description_text}">'),
        (r'<meta\s+name=["\']twitter:image["\'][^>]*>', f'<meta name="twitter:image" content="{image_url}">'),
        (r'<meta\s+name=["\']twitter:card["\'][^>]*>', '<meta name="twitter:card" content="summary_large_image">'),
    ]
    for pattern, replacement in meta_updates:
        if re.search(pattern, source, re.IGNORECASE):
            source = re.sub(pattern, lambda _: replacement, source, count=1, flags=re.IGNORECASE)
        else:
            source = source.replace("</head>", replacement + "\n</head>", 1)

    # Always expose an image description and dimensions to social crawlers.
    for name, value in [
        ("og:image:alt", image_alt),
        ("og:image:width", "1600"),
        ("og:image:height", "900"),
    ]:
        pattern = rf'<meta\s+property=["\']{re.escape(name)}["\'][^>]*>'
        replacement = f'<meta property="{name}" content="{value}">'
        if re.search(pattern, source, re.IGNORECASE):
            source = re.sub(pattern, lambda _: replacement, source, count=1, flags=re.IGNORECASE)
        else:
            source = source.replace("</head>", replacement + "\n</head>", 1)

    twitter_alt = f'<meta name="twitter:image:alt" content="{image_alt}">'
    if re.search(r'<meta\s+name=["\']twitter:image:alt["\']', source, re.IGNORECASE):
        source = re.sub(r'<meta\s+name=["\']twitter:image:alt["\'][^>]*>', lambda _: twitter_alt, source, count=1, flags=re.IGNORECASE)
    else:
        source = source.replace("</head>", twitter_alt + "\n</head>", 1)

    if keywords and not re.search(r'<meta\s+name=["\']keywords["\']', source, re.IGNORECASE):
        keyword_meta = f'<meta name="keywords" content="{escape(keywords)}">'
        source = re.sub(
            r'(<meta\s+name=["\']description["\'][^>]*>)',
            lambda match: match.group(1) + "\n" + keyword_meta,
            source, count=1, flags=re.IGNORECASE,
        )
    elif keywords:
        source = re.sub(
            r'<meta\s+name=["\']keywords["\'][^>]*>',
            lambda _: f'<meta name="keywords" content="{escape(keywords)}">',
            source, count=1, flags=re.IGNORECASE,
        )

    if source != path.read_text(encoding="utf-8"):
        path.write_text(source, encoding="utf-8")
        return True
    return False


def enhance_ejite_pages() -> int:
    """Apply page imagery and SEO metadata to every EJITE HTML route and legacy alias."""
    catalog_path = ROOT / "locales" / "ejite" / "page-images-seo.json"
    if not catalog_path.exists():
        raise ValueError("Missing EJITE page SEO/image catalog: locales/ejite/page-images-seo.json")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    updated = 0
    for page in sorted((ROOT / "ejite").rglob("index.html")):
        if enhance_ejite_page(page, catalog):
            updated += 1
    return updated


def build() -> None:
    normalize_legacy_ejite_urls()
    for lang in LANGUAGES:
        if lang == "en":
            continue  # The full English page trees are copied from the original site.
        site = read_dictionary("site", lang)
        ejite = read_dictionary("ejite", lang)
        site_path = ROOT / lang / "index.html"
        ejite_path = ROOT / "ejite" / lang / "index.html"
        site_path.parent.mkdir(parents=True, exist_ok=True)
        ejite_path.parent.mkdir(parents=True, exist_ok=True)
        site_path.write_text(render_site_home(site), encoding="utf-8")
        ejite_path.write_text(render_ejite_home(ejite), encoding="utf-8")

    enhanced_ejite_pages = enhance_ejite_pages()
    redirected_aliases = redirect_legacy_aliases()
    normalized_link_pages = normalize_legacy_internal_links()
    manifest = build_manifest()
    (ROOT / "locales" / "route-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (ROOT / "sitemap.xml").write_text(build_sitemap(manifest), encoding="utf-8")
    print(
        f"Generated localized landing pages for {len(LANGUAGES)} languages, enhanced "
        f"{enhanced_ejite_pages} EJITE pages, redirected {redirected_aliases} legacy URLs, "
        f"normalized internal links on {normalized_link_pages} pages, and updated the sitemap."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate dictionaries and generated routes without writing files")
    args = parser.parse_args()
    try:
        manifest = build_manifest()
        if args.check:
            check_existing(manifest)
            ET.parse(SITEMAP)
            print("Locale generation check passed: all dictionaries, landing routes and route manifest are present.")
        else:
            build()
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"Locale build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
