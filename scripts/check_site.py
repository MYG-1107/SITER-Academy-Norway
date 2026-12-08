#!/usr/bin/env python3
"""Validate multilingual SITER and EJITE routes, metadata, sitemap and assets."""
from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://siteracademynorge.no"
SITEMAP = ROOT / "sitemap.xml"
LANGUAGES = ["en", "no", "sv", "da", "fi", "de", "fr", "es", "it", "pt", "nl", "pl", "uk", "el", "cs", "ro", "hu", "ar", "hi", "ja", "ko", "zh"]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.description = ""
        self.robots = ""
        self.canonical = ""
        self.html_lang = ""
        self.html_dir = ""
        self.h1_count = 0
        self.links: list[str] = []
        self.images: list[dict[str, str]] = []
        self.alternates: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "html":
            self.html_lang = values.get("lang", "")
            self.html_dir = values.get("dir", "")
        elif tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta":
            name = (values.get("name") or "").lower()
            if name == "description":
                self.description = values.get("content", "").strip()
            elif name == "robots":
                self.robots = values.get("content", "").lower()
        elif tag == "link":
            rel = (values.get("rel") or "").lower().split()
            href = values.get("href", "").strip()
            if "canonical" in rel:
                self.canonical = href
            if "alternate" in rel and values.get("hreflang") and href:
                self.alternates.append((values["hreflang"], href))

        if tag in {"a", "link"} and values.get("href"):
            self.links.append(values["href"])
        if tag in {"img", "script"} and values.get("src"):
            self.links.append(values["src"])
        if tag == "img":
            self.images.append(values)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data.strip()


def parse_page(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def resolve_local(target: str, source: Path) -> Path | None:
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or target.startswith("#"):
        if parts.scheme in {"http", "https"} and parts.netloc == "siteracademynorge.no":
            target = parts.path
        else:
            return None
    raw = unquote(urlsplit(target).path)
    if not raw:
        return None
    candidate = ROOT / raw.lstrip("/") if raw.startswith("/") else source.parent / raw
    if candidate.is_dir() or raw.endswith("/"):
        candidate = candidate / "index.html"
    elif not candidate.suffix:
        candidate = candidate / "index.html" if candidate.is_dir() else candidate.with_suffix(".html")
    return candidate.resolve()


def is_inside_root(path: Path) -> bool:
    try:
        path.relative_to(ROOT.resolve())
        return True
    except ValueError:
        return False


def is_prefixed_canonical_page(relative: str) -> bool:
    first = relative.split("/", 1)[0]
    if first in LANGUAGES:
        return True
    if first == "ejite" and len(relative.split("/")) > 1 and relative.split("/")[1] in LANGUAGES:
        return True
    return False


errors: list[str] = []
html_files = sorted(ROOT.rglob("*.html"))
indexable: dict[str, PageParser] = {}
canonical_owners: dict[str, str] = {}
copy_checks = [
    (r"\bDemonstratble\b", "Demonstratble spelling"),
    (r"Lean how to work productively", "Learn wording typo"),
    (r"SITER Alumni's", "SITER Alumni possessive wording"),
    (r"guarantee a placement", "unsupported placement guarantee"),
    (r"accredited by Cisco\s+Norway\s+region", "unverified Cisco accreditation claim"),
    (r"\b(?:AZ900|AI900)\b", "non-standard Microsoft certification code"),
    (r"Click here to Apply", "generic application link wording"),
    (r"Visit this Link", "generic link wording"),
]
seen_hreflang: dict[str, set[str]] = {}

for file in html_files:
    relative = file.relative_to(ROOT).as_posix()
    source_text = file.read_text(encoding="utf-8")
    parser = parse_page(file)
    is_noindex = "noindex" in parser.robots
    is_ejite_portal = relative.startswith("ejite/")
    prefixed_page = is_prefixed_canonical_page(relative)

    for image in parser.images:
        if "alt" not in image:
            errors.append(f"{relative}: image is missing an alt attribute")
        if not image.get("src", "").strip():
            errors.append(f"{relative}: image is missing a source")

    if re.search(r"\*\*[^*\n]+\*\*", source_text):
        errors.append(f"{relative}: raw Markdown bold markers are present")
    for pattern, label in copy_checks:
        if re.search(pattern, source_text, re.IGNORECASE):
            errors.append(f"{relative}: copy review required for {label}")

    header = re.search(r"<header\b[\s\S]*?</header>", source_text, re.IGNORECASE)
    if header:
        if is_ejite_portal:
            if "/assets/ejite/ejite.css" not in source_text:
                errors.append(f"{relative}: EJITE page is missing its dedicated stylesheet")
            if "/assets/ejite/ejite.js" not in source_text:
                errors.append(f"{relative}: EJITE page is missing its dedicated navigation script")
        else:
            if "/SITER%20Academy%20Norway.png" not in header.group(0):
                errors.append(f"{relative}: header must use the horizontal SITER logo")
            if "/assets/css/site.css" not in source_text:
                errors.append(f"{relative}: page shell is missing the shared legacy stylesheet")
            if prefixed_page and "/assets/js/site.js" not in source_text and "/assets/js/locale-switcher.js" not in source_text:
                errors.append(f"{relative}: main page is missing its shared navigation/language script")

    footer = re.search(r"<footer\b[\s\S]*?</footer>", source_text, re.IGNORECASE)
    if footer and not is_ejite_portal and "/SITER%20Academy%20Norway.png" not in footer.group(0):
        errors.append(f"{relative}: footer must use the horizontal SITER logo")

    if relative != "404.html" and not is_noindex:
        if not parser.title.strip():
            errors.append(f"{relative}: missing <title>")
        if not parser.description:
            errors.append(f"{relative}: missing meta description")
        if parser.h1_count != 1:
            errors.append(f"{relative}: expected exactly one H1, found {parser.h1_count}")
        if not parser.canonical.startswith(DOMAIN + "/"):
            errors.append(f"{relative}: missing or invalid absolute canonical URL")
        elif prefixed_page:
            previous = canonical_owners.get(parser.canonical)
            if previous:
                errors.append(f"{relative}: duplicate canonical also used by {previous}")
            canonical_owners[parser.canonical] = relative
            indexable[parser.canonical] = parser
        if prefixed_page:
            if not parser.html_lang:
                errors.append(f"{relative}: missing html lang attribute")
            if parser.html_dir not in {"ltr", "rtl"}:
                errors.append(f"{relative}: html dir must be ltr or rtl")
            codes = {lang for lang, _ in parser.alternates}
            if "x-default" not in codes:
                errors.append(f"{relative}: missing x-default hreflang")
            if not parser.alternates:
                errors.append(f"{relative}: missing hreflang alternates")
            seen_hreflang[parser.canonical] = codes
            for hreflang, href in parser.alternates:
                if not href.startswith(DOMAIN + "/"):
                    errors.append(f"{relative}: hreflang URL must use the canonical host: {href}")
                    continue
                alternate_path = resolve_local(href, file)
                if alternate_path is None or not is_inside_root(alternate_path) or not alternate_path.exists():
                    errors.append(f"{relative}: hreflang target does not resolve: {href}")

    for link in parser.links:
        local = resolve_local(link, file)
        if local is None:
            continue
        if not is_inside_root(local):
            errors.append(f"{relative}: local link escapes repository root: {link}")
        elif not local.exists():
            errors.append(f"{relative}: broken internal asset/page link: {link}")

# Route manifest must expose the supported locales and only claim published routes.
manifest_path = ROOT / "locales/route-manifest.json"
if not manifest_path.exists():
    errors.append("locales/route-manifest.json is missing")
else:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        codes = [item.get("code") for item in manifest.get("languages", [])]
        if codes != LANGUAGES:
            errors.append("route manifest must list all 22 supported locales in the required order")
        for code in LANGUAGES:
            for scope in ("site", "ejite"):
                routes = manifest.get(scope, {}).get(code, [])
                if not routes:
                    errors.append(f"route manifest missing {scope} route list for {code}")
                for route in routes:
                    base = ROOT / (f"{code}" if scope == "site" else f"ejite/{code}") / (route.lstrip("/").strip("/") + "/index.html" if route != "/" else "index.html")
                    if not base.exists():
                        errors.append(f"route manifest points to missing page: {scope}/{code}{route}")
    except (ValueError, OSError) as exc:
        errors.append(f"route manifest is invalid: {exc}")

# Validate locale dictionary coverage and basic JSON shape.
for scope in ("site", "ejite"):
    for code in LANGUAGES:
        dictionary = ROOT / f"locales/{scope}/{code}.json"
        if not dictionary.exists():
            errors.append(f"locale dictionary is missing: {dictionary.relative_to(ROOT)}")
        else:
            try:
                data = json.loads(dictionary.read_text(encoding="utf-8"))
                if data.get("code") != code or not data.get("name") or not data.get("nativeName"):
                    errors.append(f"locale dictionary metadata incomplete: {dictionary.relative_to(ROOT)}")
            except (ValueError, OSError) as exc:
                errors.append(f"locale dictionary invalid: {dictionary.relative_to(ROOT)}: {exc}")

if not SITEMAP.exists():
    errors.append("sitemap.xml is missing")
else:
    try:
        tree = ET.parse(SITEMAP)
        ns = {
            "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "xhtml": "http://www.w3.org/1999/xhtml",
        }
        locations = [node.text.strip() for node in tree.findall(".//sm:loc", ns) if node.text]
        for duplicate in (url for url, count in Counter(locations).items() if count > 1):
            errors.append(f"sitemap.xml: duplicate URL: {duplicate}")
        sitemap_urls = set(locations)
        for url in locations:
            if not url.startswith(DOMAIN + "/"):
                errors.append(f"sitemap.xml: URL outside canonical host: {url}")
                continue
            target = resolve_local(url, SITEMAP)
            if target is None or not target.exists():
                errors.append(f"sitemap.xml: URL does not map to a site page: {url}")
                continue
            page_parser = parse_page(target)
            if "noindex" in page_parser.robots:
                errors.append(f"sitemap.xml: noindex page included: {url}")
            if page_parser.canonical != url:
                errors.append(f"sitemap.xml: canonical mismatch for {url} (found {page_parser.canonical})")
            url_node = next((n for n in tree.findall(".//sm:url", ns) if (n.findtext("sm:loc", namespaces=ns) or "").strip() == url), None)
            if url_node is None:
                continue
            sitemap_alternates = {
                node.attrib.get("hreflang"): node.attrib.get("href")
                for node in url_node.findall("xhtml:link", ns)
            }
            if not sitemap_alternates:
                errors.append(f"sitemap.xml: missing xhtml hreflang links for {url}")
            for lang, href in sitemap_alternates.items():
                if not href or not href.startswith(DOMAIN + "/"):
                    errors.append(f"sitemap.xml: invalid hreflang URL for {url}")
                    continue
                target_alt = resolve_local(href, SITEMAP)
                if target_alt is None or not target_alt.exists():
                    errors.append(f"sitemap.xml: hreflang target does not resolve for {url}: {href}")
        for canonical, relative in indexable.items():
            if canonical not in sitemap_urls:
                errors.append(f"sitemap.xml: indexable page missing from sitemap: {relative}")
        for url in sitemap_urls:
            if url not in indexable:
                errors.append(f"sitemap.xml: URL is not an indexable canonical page: {url}")
    except ET.ParseError as exc:
        errors.append(f"sitemap.xml: invalid XML: {exc}")

shared_js = ROOT / "assets/js/site.js"
shared_css = ROOT / "assets/css/site.css"
switcher_js = ROOT / "assets/js/locale-switcher.js"
if not switcher_js.exists():
    errors.append("assets/js/locale-switcher.js is missing")
else:
    switcher_script = switcher_js.read_text(encoding="utf-8")
    for required in ("localStorage", "hreflang", "route-manifest.json", "setAttribute(\"dir\""):
        if required not in switcher_script:
            errors.append(f"locale switcher is missing required behaviour: {required}")
if not shared_js.exists():
    errors.append("assets/js/site.js is missing")
else:
    nav_script = shared_js.read_text(encoding="utf-8")
    for required in ("closeOtherDropdowns", "pointermove", "pointerleave", 'document.addEventListener("click"', 'event.key === "Escape"', "currentPageInGroup"):
        if required not in nav_script:
            errors.append(f"assets/js/site.js is missing navigation behaviour: {required}")
    if "(expanded ? ' open' : '')" in nav_script:
        errors.append("assets/js/site.js must not auto-open a dropdown for the current destination page")
    nav_targets = set(re.findall(r'\["[^"]+",\s*"(/[^"]*)"/g', nav_script))
    for target in nav_targets:
        local = resolve_local(target, shared_js)
        if local is None or not is_inside_root(local) or not local.exists():
            errors.append(f"assets/js/site.js contains a broken navigation destination: {target}")
if not shared_css.exists() or ".nav-dropdown .dropdown-menu" not in shared_css.read_text(encoding="utf-8"):
    errors.append("assets/css/site.css must provide dropdown and responsive navigation styles")

robots = ROOT / "robots.txt"
if not robots.exists() or "Sitemap: https://siteracademynorge.no/sitemap.xml" not in robots.read_text(encoding="utf-8"):
    errors.append("robots.txt must declare the absolute XML sitemap URL")

if errors:
    print("Static site validation failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print(f"Static site validation passed: {len(html_files)} HTML files, {len(indexable)} canonical localized pages, route manifest, dictionaries, sitemap hreflang and internal links checked.")
