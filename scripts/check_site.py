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
LEGACY_REDIRECTS_FILE = ROOT / "locales" / "legacy-redirects.json"
LANGUAGES = ["en", "no", "sv", "da", "fi", "de", "fr", "es", "it", "pt", "nl", "pl", "uk", "el", "cs", "ro", "hu", "ar", "hi", "ja", "ko", "zh"]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.description = ""
        self.keywords = ""
        self.og_title = ""
        self.og_description = ""
        self.robots = ""
        self.canonical = ""
        self.html_lang = ""
        self.html_dir = ""
        self.h1_count = 0
        self.links: list[str] = []
        self.images: list[dict[str, str]] = []
        self.alternates: list[tuple[str, str]] = []
        self.og_image = ""
        self.refresh_target = ""
        self.anchor_links: list[str] = []
        self.heading_levels: list[int] = []
        self.in_head = False
        self.gtm_head_count = 0
        self.gtm_total_count = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "head":
            self.in_head = True
        if tag == "script":
            script_src = values.get("src", "")
            if "googletagmanager.com/gtm.js" in script_src and "id=GTM-PZ63RRCV" in script_src:
                self.gtm_total_count += 1
                if self.in_head:
                    self.gtm_head_count += 1
        if tag == "html":
            self.html_lang = values.get("lang", "")
            self.html_dir = values.get("dir", "")
        elif tag == "title":
            self.in_title = True
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.heading_levels.append(int(tag[1]))
            if tag == "h1":
                self.h1_count += 1
        elif tag == "meta":
            name = (values.get("name") or "").lower()
            if name == "description":
                self.description = values.get("content", "").strip()
            elif name == "keywords":
                self.keywords = values.get("content", "").strip()
            elif name == "robots":
                self.robots = values.get("content", "").lower()
            http_equiv = (values.get("http-equiv") or "").lower()
            if http_equiv == "refresh":
                refresh_content = values.get("content", "")
                refresh_match = re.search(r"(?:^|;)\s*url\s*=\s*([^;]+)", refresh_content, re.I)
                if refresh_match:
                    self.refresh_target = refresh_match.group(1).strip().strip(chr(34) + chr(39))
            property_name = (values.get("property") or "").lower()
            if property_name == "og:image":
                self.og_image = values.get("content", "").strip()
            elif property_name == "og:image:alt":
                self.og_image_alt = values.get("content", "").strip()
            elif property_name == "og:title":
                self.og_title = values.get("content", "").strip()
            elif property_name == "og:description":
                self.og_description = values.get("content", "").strip()
        elif tag == "link":
            rel = (values.get("rel") or "").lower().split()
            href = values.get("href", "").strip()
            if "canonical" in rel:
                self.canonical = href
            if "alternate" in rel and values.get("hreflang") and href:
                self.alternates.append((values["hreflang"], href))
        if tag in {"a", "link"} and values.get("href"):
            self.links.append(values["href"])
        if tag == "a" and values.get("href"):
            self.anchor_links.append(values["href"])
        if tag in {"img", "script"} and values.get("src"):
            self.links.append(values["src"])
        if tag == "img":
            self.images.append(values)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "head":
            self.in_head = False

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


def locale_for_path(relative: str) -> str | None:
    parts = relative.split("/")
    if parts[0] in LANGUAGES:
        return parts[0]
    if parts[0] == "ejite" and len(parts) > 1 and parts[1] in LANGUAGES:
        return parts[1]
    return None


def is_prefixed_canonical_page(relative: str) -> bool:
    return locale_for_path(relative) is not None


def is_indexable_canonical_page(relative: str) -> bool:
    return is_prefixed_canonical_page(relative)


errors: list[str] = []
html_files = sorted(
    file for file in ROOT.rglob("*.html")
    if not re.fullmatch(r"google[a-f0-9]+[.]html", file.name, re.IGNORECASE)
)

# Google Search Console ownership files are plain-text verification assets, not site content pages.
for verification_file in ROOT.glob("google*.html"):
    if re.fullmatch(r"google[a-f0-9]+[.]html", verification_file.name, re.IGNORECASE):
        expected_token = f"google-site-verification: {verification_file.name}"
        if verification_file.read_text(encoding="utf-8").strip() != expected_token:
            errors.append(f"{verification_file.name}: Google site verification token does not match its filename")
indexable: dict[str, PageParser] = {}
canonical_owners: dict[str, str] = {}
sitemap_urls: set[str] = set()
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

for file in html_files:
    relative = file.relative_to(ROOT).as_posix()
    source_text = file.read_text(encoding="utf-8")
    parser = parse_page(file)
    is_noindex = "noindex" in parser.robots
    is_legacy_redirect = bool(parser.refresh_target) and parser.refresh_target == parser.canonical
    if not is_legacy_redirect:
        if parser.gtm_head_count == 0:
            errors.append(f"{relative}: Google Tag Manager container GTM-PZ63RRCV is missing from the document head")
        elif parser.gtm_head_count > 1:
            errors.append(f"{relative}: duplicate Google Tag Manager container loaders in the document head")
        if parser.gtm_total_count != parser.gtm_head_count:
            errors.append(f"{relative}: Google Tag Manager container loader must appear only in the document head")
    is_ejite_portal = relative.startswith("ejite/")
    prefixed_page = is_prefixed_canonical_page(relative)

    for image in parser.images:
        if "alt" not in image:
            errors.append(f"{relative}: image is missing an alt attribute")
        if not image.get("src", "").strip():
            errors.append(f"{relative}: image is missing a source")
        if re.search(r"\.(?:png|jpe?g|webp|svg)$", image.get("alt", "").strip(), re.I):
            errors.append(f"{relative}: image alt text looks like a filename")

    if re.search(r"\*\*[^*\n]+\*\*", source_text):
        errors.append(f"{relative}: raw Markdown bold markers are present")
    if "https://siteracademynorge.no/en/SITER%20Academy%20Norway.png" in source_text:
        errors.append(f"{relative}: JSON-LD logo URL has an invalid /en/ prefix")
    if "https://siteracademynorge.no/en/ejite/en/" in source_text or "https://siteracademynorge.no/ejite/en//" in source_text:
        errors.append(f"{relative}: EJITE structured-data URL is malformed")
    if "{{" in source_text and "}}" in source_text:
        errors.append(f"{relative}: unresolved template placeholder is present")
    for pattern, label in copy_checks:
        if re.search(pattern, source_text, re.IGNORECASE):
            errors.append(f"{relative}: copy review required for {label}")

    for block in re.findall(r'<script\s+type=["\']application/ld\+json["\']>([\s\S]*?)</script>', source_text, re.I):
        try:
            json.loads(block)
        except ValueError as exc:
            errors.append(f"{relative}: invalid JSON-LD: {exc}")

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

    if is_ejite_portal and not is_noindex and not is_legacy_redirect:
        main_match = re.search(r"<main\b[\s\S]*?</main>", source_text, re.IGNORECASE)
        main_html = main_match.group(0) if main_match else ""
        if not parser.keywords or len([item for item in parser.keywords.split(",") if item.strip()]) < 5:
            errors.append(f"{relative}: EJITE page must include at least five page-specific SEO keywords")
        if not parser.og_image.startswith("https://images.unsplash.com/"):
            errors.append(f"{relative}: EJITE social preview must use its contextual image, not the journal logo")
        if not parser.og_image_alt:
            errors.append(f"{relative}: missing Open Graph image alt text")
        if not re.search(r'<img\b[^>]*src=["\']https://(?:images\.unsplash\.com|images\.pexels\.com|cdn\.pixabay\.com)/', main_html, re.IGNORECASE):
            errors.append(f"{relative}: EJITE page is missing a contextual image in its main content")
        if parser.og_title != parser.title.strip():
            errors.append(f"{relative}: EJITE Open Graph title must match the page title")
        if parser.og_description != parser.description:
            errors.append(f"{relative}: EJITE Open Graph description must match the meta description")

    if relative != "404.html" and not is_noindex and not is_legacy_redirect:
        if not parser.title.strip():
            errors.append(f"{relative}: missing <title>")
        if not parser.description:
            errors.append(f"{relative}: missing meta description")
        if parser.h1_count != 1:
            errors.append(f"{relative}: expected exactly one H1, found {parser.h1_count}")
        if not parser.canonical.startswith(DOMAIN + "/"):
            errors.append(f"{relative}: missing or invalid absolute canonical URL")
        if not parser.og_image.startswith("https://"):
            errors.append(f"{relative}: missing or non-HTTPS Open Graph image")
        if parser.heading_levels and parser.heading_levels[0] != 1:
            errors.append(f"{relative}: the first content heading must be H1")
        if is_indexable_canonical_page(relative) and parser.canonical.startswith(DOMAIN + "/"):
            previous = canonical_owners.get(parser.canonical)
            if previous:
                errors.append(f"{relative}: duplicate canonical also used by {previous}")
            canonical_owners[parser.canonical] = relative
            indexable[parser.canonical] = parser

        if prefixed_page:
            if locale_for_path(relative) != "en":
                if not parser.keywords:
                    errors.append(f"{relative}: missing localized SEO keywords")
                elif len([word for word in parser.keywords.split(",") if word.strip()]) < 5:
                    errors.append(f"{relative}: expected at least five localized SEO keywords")
                if parser.og_title != parser.title.strip():
                    errors.append(f"{relative}: Open Graph title must match the localized page title")
                if parser.og_description != parser.description:
                    errors.append(f"{relative}: Open Graph description must match the localized meta description")
            if not parser.html_lang:
                errors.append(f"{relative}: missing html lang attribute")
            if parser.html_dir not in {"ltr", "rtl"}:
                errors.append(f"{relative}: html dir must be ltr or rtl")
            if locale_for_path(relative) == "ar" and parser.html_dir != "rtl":
                errors.append(f"{relative}: Arabic pages must use RTL direction")
            if locale_for_path(relative) != "ar" and parser.html_dir != "ltr":
                errors.append(f"{relative}: non-Arabic pages must use LTR direction")
            if parser.html_lang != locale_for_path(relative):
                errors.append(f"{relative}: html lang does not match the language route")
            codes = {lang for lang, _ in parser.alternates}
            alternate_map = dict(parser.alternates)
            if "x-default" not in codes:
                errors.append(f"{relative}: missing x-default hreflang")
            if not parser.alternates:
                errors.append(f"{relative}: missing hreflang alternates")
            localized_home = relative in {
                f"{locale_for_path(relative)}/index.html",
                f"ejite/{locale_for_path(relative)}/index.html",
            }
            if localized_home:
                scope_prefix = "/ejite" if is_ejite_portal else ""
                for language in LANGUAGES:
                    expected = f"{DOMAIN}{scope_prefix}/{language}/"
                    if alternate_map.get(language) != expected:
                        errors.append(
                            f"{relative}: hreflang {language} must target its localized home page"
                        )
                expected_default = f"{DOMAIN}{scope_prefix}/en/"
                if alternate_map.get("x-default") != expected_default:
                    errors.append(
                        f"{relative}: x-default must target the English home page"
                    )
            else:
                if alternate_map.get("en") != parser.canonical:
                    errors.append(
                        f"{relative}: English-only content must point hreflang en to its canonical URL"
                    )
                if alternate_map.get("x-default") != parser.canonical:
                    errors.append(
                        f"{relative}: English-only content must point x-default to its canonical URL"
                    )
            if not re.search(r'<meta\s+property=["\']og:locale["\']', source_text, re.I):
                errors.append(f"{relative}: missing og:locale")
            for hreflang, href in parser.alternates:
                if not href.startswith(DOMAIN + "/"):
                    errors.append(f"{relative}: hreflang URL must use the canonical host: {href}")
                    continue
                alternate_path = resolve_local(href, file)
                if alternate_path is None or not is_inside_root(alternate_path) or not alternate_path.exists():
                    errors.append(f"{relative}: hreflang target does not resolve: {href}")

    for link in parser.links:
        link_parts = urlsplit(link)
        if link_parts.scheme == "http" and link_parts.netloc.lower() in {
            "siteracademynorge.no", "www.siteracademynorge.no"
        }:
            errors.append(f"{relative}: first-party HTTP link must use HTTPS: {link}")
        local = resolve_local(link, file)
        if local is None:
            continue
        if not is_inside_root(local):
            errors.append(f"{relative}: local link escapes repository root: {link}")
        elif not local.exists():
            errors.append(f"{relative}: broken internal asset/page link: {link}")

# Verify reciprocal hreflang links between all published canonical pages.
for canonical, page in indexable.items():
    current_relative = canonical.replace(DOMAIN, "")
    current_locale = locale_for_path(current_relative.lstrip("/"))
    if not current_locale:
        continue
    for hreflang, href in page.alternates:
        if hreflang == "x-default":
            continue
        target_page = indexable.get(href)
        if target_page and current_locale not in {code for code, _ in target_page.alternates}:
            errors.append(f"{current_relative}: hreflang {hreflang} target does not link back to {current_locale}")

# Validate route manifest and all 44 locale dictionaries.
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
                    root = ROOT / (code if scope == "site" else f"ejite/{code}")
                    target = root / (route.strip("/") + "/index.html" if route != "/" else "index.html")
                    if not target.exists():
                        errors.append(f"route manifest points to missing page: {scope}/{code}{route}")
    except (ValueError, OSError) as exc:
        errors.append(f"route manifest is invalid: {exc}")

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

# Validate the localized SEO metadata catalog used by the SITER and EJITE generators.
seo_catalog_path = ROOT / "locales" / "seo-metadata.json"
if not seo_catalog_path.exists():
    errors.append("locales/seo-metadata.json is missing")
else:
    try:
        seo_catalog = json.loads(seo_catalog_path.read_text(encoding="utf-8"))
        catalog_codes = seo_catalog.get("supportedLanguages", [])
        if catalog_codes != LANGUAGES:
            errors.append("SEO metadata catalog must contain all 22 supported languages in order")
        for scope in ("site", "ejite"):
            for code in LANGUAGES:
                entry = seo_catalog.get(scope, {}).get(code, {})
                for field in ("seoTitle", "seoDescription", "seoKeywords"):
                    if not isinstance(entry.get(field), str) or not entry[field].strip():
                        errors.append(f"SEO metadata missing {scope}/{code}/{field}")
    except (ValueError, OSError) as exc:
        errors.append(f"SEO metadata catalog is invalid: {exc}")

# Sitemap and public crawling configuration.
html_sitemap_page = ROOT / "en" / "sitemap" / "index.html"
if html_sitemap_page.exists():
    html_sitemap_source = html_sitemap_page.read_text(encoding="utf-8")
    if 'href="/sitemap.xml"' not in html_sitemap_source:
        errors.append("Canonical HTML sitemap page must link visitors and crawlers to /sitemap.xml")
    if "HTML Sitemap" not in html_sitemap_source:
        errors.append("The /en/sitemap/ canonical route must be clearly identified as the human-facing HTML directory")

# Validate sitemap URL coverage and hreflang targets.
# /sitemap/ is the human-facing HTML directory; search engines must use /sitemap.xml.
if not SITEMAP.exists():
    errors.append("sitemap.xml is missing")
else:
    try:
        sitemap_source = SITEMAP.read_text(encoding="utf-8")
        if not sitemap_source.startswith('<?xml version="1.0" encoding="UTF-8"?>'):
            errors.append("sitemap.xml must begin with the UTF-8 XML declaration")
        if "<!doctype html" in sitemap_source[:512].lower():
            errors.append("sitemap.xml must be XML, not an HTML fallback document")
        sitemap_tree = ET.parse(SITEMAP)
        ns = {
            "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
            "xhtml": "http://www.w3.org/1999/xhtml",
        }
        locations = [node.text.strip() for node in sitemap_tree.findall(".//sm:loc", ns) if node.text]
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
            url_node = next((n for n in sitemap_tree.findall(".//sm:url", ns) if (n.findtext("sm:loc", namespaces=ns) or "").strip() == url), None)
            alternates = {} if url_node is None else {
                node.attrib.get("hreflang"): node.attrib.get("href")
                for node in url_node.findall("xhtml:link", ns)
            }
            if not alternates:
                errors.append(f"sitemap.xml: missing xhtml hreflang links for {url}")
            for href in alternates.values():
                if not href or not href.startswith(DOMAIN + "/"):
                    errors.append(f"sitemap.xml: invalid hreflang URL for {url}")
                    continue
                target_alt = resolve_local(href, SITEMAP)
                if target_alt is None or not target_alt.exists():
                    errors.append(f"sitemap.xml: hreflang target does not resolve for {url}: {href}")
        for canonical, relative in indexable.items():
            if canonical not in sitemap_urls:
                errors.append(f"sitemap.xml: canonical page missing from sitemap: {relative}")
        for url in sitemap_urls:
            if url not in indexable:
                errors.append(f"sitemap.xml: URL is not an indexable canonical page: {url}")
    except ET.ParseError as exc:
        errors.append(f"sitemap.xml: invalid XML: {exc}")

# Verify every legacy duplicate route is an immediate redirect to a live canonical page.
if not LEGACY_REDIRECTS_FILE.exists():
    errors.append("locales/legacy-redirects.json is missing")
else:
    try:
        legacy_redirects = json.loads(LEGACY_REDIRECTS_FILE.read_text(encoding="utf-8")).get("redirects", {})
        for source_url, target_path in legacy_redirects.items():
            source_route = source_url.strip("/")
            target_route = target_path.strip("/")
            source_file = ROOT / (Path(*source_route.split("/")) / "index.html" if source_route else "index.html")
            target_file = ROOT / (Path(*target_route.split("/")) / "index.html" if target_route else "index.html")
            if not source_file.exists():
                errors.append(f"legacy redirect source does not exist: {source_url}")
                continue
            if not target_file.exists():
                errors.append(f"legacy redirect target does not exist: {target_path}")
                continue
            page = parse_page(source_file)
            target_url = DOMAIN + target_path
            if page.refresh_target != target_url:
                errors.append(f"{source_url}: must use an immediate meta-refresh redirect to {target_url}")
            if page.canonical != target_url:
                errors.append(f"{source_url}: canonical must point directly to {target_url}")
            if "noindex" in page.robots:
                errors.append(f"{source_url}: do not combine a permanent redirect with noindex")
            if target_url not in sitemap_urls:
                errors.append(f"{source_url}: redirect target is not included in sitemap.xml")
            if DOMAIN + source_url in sitemap_urls:
                errors.append(f"{source_url}: redirected legacy URL must not be in sitemap.xml")
    except (ValueError, OSError, TypeError) as exc:
        errors.append(f"legacy redirect catalogue is invalid: {exc}")

# JavaScript and route generation safeguards.
switcher_js = ROOT / "assets/js/locale-switcher.js"
if not switcher_js.exists():
    errors.append("assets/js/locale-switcher.js is missing")
else:
    switcher = switcher_js.read_text(encoding="utf-8")
    for required in ("localStorage", "route-manifest.json", "document.documentElement.dir", "buildSwitcher", "window.location.replace"):
        if required not in switcher:
            errors.append(f"locale switcher is missing required behaviour: {required}")

for js_path in ("assets/js/site.js", "assets/ejite/ejite.js"):
    if not (ROOT / js_path).exists():
        errors.append(f"required JavaScript asset is missing: {js_path}")

shared_css = ROOT / "assets/css/site.css"
if not shared_css.exists() or ".locale-switcher" not in shared_css.read_text(encoding="utf-8"):
    errors.append("assets/css/site.css must style the main-site language selector")
ejite_css = ROOT / "assets/ejite/ejite.css"
if not ejite_css.exists() or ".locale-switcher" not in ejite_css.read_text(encoding="utf-8"):
    errors.append("assets/ejite/ejite.css must style the EJITE language selector")

robots = ROOT / "robots.txt"
if not robots.exists():
    errors.append("robots.txt is missing")
else:
    robots_content = robots.read_text(encoding="utf-8")
    if "User-agent: *" not in robots_content or "Allow: /" not in robots_content:
        errors.append("robots.txt must allow crawling of public pages")
    if "Sitemap: https://siteracademynorge.no/sitemap.xml" not in robots_content:
        errors.append("robots.txt must declare the absolute XML sitemap URL")
    if "Disallow: /" in robots_content:
        errors.append("robots.txt must not block the entire site")

if errors:
    print("Multilingual static-site validation failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print(f"Multilingual validation passed: {len(html_files)} HTML files, {len(indexable)} canonical localized pages, 22 locales, hreflang, sitemap, metadata and assets checked.")
