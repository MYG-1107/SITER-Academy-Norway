#!/usr/bin/env python3
"""Lightweight static-site SEO and internal-link validation for GitHub Pages."""
from __future__ import annotations
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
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

for file in html_files:
    relative = file.relative_to(ROOT).as_posix()
    parser = parse_page(file)
    is_noindex = "noindex" in parser.robots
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
            parser = parse_page(target)
            if "noindex" in parser.robots:
                errors.append(f"sitemap.xml: noindex page included: {url}")
            if parser.canonical != url:
                errors.append(f"sitemap.xml: canonical mismatch for {url} (found {parser.canonical})")
        for canonical, relative in indexable.items():
            if canonical not in sitemap_urls:
                errors.append(f"sitemap.xml: indexable page missing from sitemap: {relative}")
        for url in sitemap_urls:
            if url not in indexable:
                errors.append(f"sitemap.xml: URL is not an indexable canonical page: {url}")
    except ET.ParseError as exc:
        errors.append(f"sitemap.xml: invalid XML: {exc}")

# Brand and shared experience assets must remain available for every page.
title_logo = ROOT / "SITER Academy Norway -Title logo.png"
if not title_logo.exists() or title_logo.stat().st_size < 1000:
    errors.append("SITER title logo asset is missing or unexpectedly small")
site_js = ROOT / "assets/js/site.js"
site_css = ROOT / "assets/css/site.css"
if not site_js.exists() or "site-loader" not in site_js.read_text(encoding="utf-8"):
    errors.append("assets/js/site.js must provide the branded loading screen")
if not site_css.exists() or ".site-loader" not in site_css.read_text(encoding="utf-8"):
    errors.append("assets/css/site.css must style the branded loading screen")
for file in html_files:
    source = file.read_text(encoding="utf-8")
    if '<nav id="site-navigation"' in source and '/assets/js/site.js' not in source:
        errors.append(f"{file.relative_to(ROOT).as_posix()}: shared navigation script is missing")

robots = ROOT / "robots.txt"
if not robots.exists() or "Sitemap: https://siteracademynorge.no/sitemap.xml" not in robots.read_text(encoding="utf-8"):
    errors.append("robots.txt must declare the absolute XML sitemap URL")

if errors:
    print("Static site validation failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)
print(f"Static site validation passed: {len(html_files)} HTML files, {len(indexable)} indexable canonical pages, sitemap and internal links checked.")
