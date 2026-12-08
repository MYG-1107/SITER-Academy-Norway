#!/usr/bin/env python3
"""Static-site metadata, content, asset and navigation validation."""
from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://siteracademynorge.no"
SITEMAP = ROOT / "sitemap.xml"


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.description = ""
        self.robots = ""
        self.canonical = ""
        self.h1_count = 0
        self.links: list[str] = []
        self.images: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta":
            name = (values.get("name") or "").lower()
            if name == "description":
                self.description = values.get("content", "").strip()
            elif name == "robots":
                self.robots = values.get("content", "").lower()
        elif tag == "link" and "canonical" in (values.get("rel") or "").lower().split():
            self.canonical = values.get("href", "").strip()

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
        return None
    raw = unquote(parts.path)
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

for file in html_files:
    relative = file.relative_to(ROOT).as_posix()
    source_text = file.read_text(encoding="utf-8")
    parser = parse_page(file)
    is_noindex = "noindex" in parser.robots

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

    is_ejite_portal = relative.startswith("ejite/")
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
            if "/assets/js/site.js" not in source_text:
                errors.append(f"{relative}: page shell is missing the shared navigation script")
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
        else:
            previous = canonical_owners.get(parser.canonical)
            if previous:
                errors.append(f"{relative}: duplicate canonical also used by {previous}")
            canonical_owners[parser.canonical] = relative
            indexable[parser.canonical] = parser

    for link in parser.links:
        local = resolve_local(link, file)
        if local is None:
            continue
        if not is_inside_root(local):
            errors.append(f"{relative}: local link escapes repository root: {link}")
        elif not local.exists():
            errors.append(f"{relative}: broken internal asset/page link: {link}")

if not SITEMAP.exists():
    errors.append("sitemap.xml is missing")
else:
    try:
        tree = ET.parse(SITEMAP)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locations = [node.text.strip() for node in tree.findall(".//sm:loc", ns) if node.text]
        for duplicate in (url for url, count in Counter(locations).items() if count > 1):
            errors.append(f"sitemap.xml: duplicate URL: {duplicate}")
        sitemap_urls = set(locations)
        for url in locations:
            if not url.startswith(DOMAIN + "/"):
                errors.append(f"sitemap.xml: URL outside canonical host: {url}")
                continue
            target = resolve_local(urlsplit(url).path, SITEMAP)
            if target is None or not target.exists():
                errors.append(f"sitemap.xml: URL does not map to a site page: {url}")
                continue
            page_parser = parse_page(target)
            if "noindex" in page_parser.robots:
                errors.append(f"sitemap.xml: noindex page included: {url}")
            if page_parser.canonical != url:
                errors.append(f"sitemap.xml: canonical mismatch for {url} (found {page_parser.canonical})")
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
if not shared_js.exists():
    errors.append("assets/js/site.js is missing")
else:
    nav_script = shared_js.read_text(encoding="utf-8")
    for required in ("closeOtherDropdowns", "pointermove", "pointerleave", 'document.addEventListener("click"', 'event.key === "Escape"', "currentPageInGroup"):
        if required not in nav_script:
            errors.append(f"assets/js/site.js is missing navigation behaviour: {required}")

    if "(expanded ? ' open' : '')" in nav_script:
        errors.append("assets/js/site.js must not auto-open a dropdown for the current destination page")

    # The shared JavaScript builds navigation links dynamically, so validate
    # those destinations as well as the links present directly in HTML files.
    nav_targets = set(re.findall(r'\["[^"]+",\s*"(/[^"]*)"\]', nav_script))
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

print(f"Static site validation passed: {len(html_files)} HTML files, {len(indexable)} indexable canonical pages, assets, copy and navigation checked.")
