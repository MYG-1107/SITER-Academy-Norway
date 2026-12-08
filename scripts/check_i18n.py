#!/usr/bin/env python3
"""Validate the SITER Academy and EJITE multilingual static-site architecture."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://siteracademynorge.no"
MANIFEST = json.loads((ROOT / "locales/routes.json").read_text(encoding="utf-8"))
LANGS = MANIFEST["languages"]
LANG_META = json.loads((ROOT / "locales/languages.json").read_text(encoding="utf-8"))
LANG_DIRS = {item["code"]: item["dir"] for item in LANG_META}
SITE_TRANSLATED = MANIFEST["siteTranslatedRoutes"]
EJITE_TRANSLATED = MANIFEST["ejiteTranslatedRoutes"]
ERRORS: list[str] = []


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.direction = ""
        self.title = ""
        self.in_title = False
        self.description = ""
        self.og_locale = ""
        self.canonical = ""
        self.robots = ""
        self.hreflang: dict[str, str] = {}
        self.links: list[str] = []
        self.assets: list[str] = []
        self.jsonld: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "")
            self.direction = a.get("dir", "")
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            name = (a.get("name") or "").lower()
            prop = (a.get("property") or "").lower()
            if name == "description":
                self.description = a.get("content", "")
            elif name == "robots":
                self.robots = a.get("content", "").lower()
            elif prop == "og:locale":
                self.og_locale = a.get("content", "")
        if tag == "link":
            rel = (a.get("rel") or "").lower().split()
            if "canonical" in rel:
                self.canonical = a.get("href", "")
            if "alternate" in rel and a.get("hreflang") and a.get("href"):
                self.hreflang[a["hreflang"]] = a["href"]
            if a.get("href"):
                self.links.append(a["href"])
                if any(a["href"].lower().split("?")[0].endswith(x) for x in (".css", ".js")):
                    self.assets.append(a["href"])
        if tag in {"a"} and a.get("href"):
            self.links.append(a["href"])
        if tag in {"script", "img", "iframe"} and a.get("src"):
            self.assets.append(a["src"])
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.jsonld.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data.strip()


def route_file(route: str) -> Path:
    if route == "/":
        return ROOT / "index.html"
    return ROOT / route.lstrip("/") / "index.html"


def localized_route(section: str, code: str, page: str) -> str:
    return ("/ejite/" if section == "ejite" else "/") + code + ("/" if page == "/" else page)


def expected_alternates(section: str, page: str) -> dict[str, str]:
    translated = SITE_TRANSLATED if section == "site" else EJITE_TRANSLATED
    codes = LANGS if page in translated else ["en"]
    result = {code: DOMAIN + localized_route(section, code, page) for code in codes}
    default_page = page if page in translated else "/"
    result["x-default"] = DOMAIN + localized_route(section, "en", default_page)
    return result


def is_inside(path: Path) -> bool:
    try:
        path.relative_to(ROOT.resolve())
        return True
    except ValueError:
        return False


def check_local_asset(value: str, source: Path) -> None:
    parts = urlsplit(value)
    if parts.scheme or parts.netloc or value.startswith("#"):
        return
    raw = unquote(parts.path)
    if not raw or raw.startswith("data:"):
        return
    candidate = ROOT / raw.lstrip("/") if raw.startswith("/") else source.parent / raw
    if candidate.is_dir() or raw.endswith("/"):
        candidate = candidate / "index.html"
    candidate = candidate.resolve()
    if not is_inside(candidate):
        ERRORS.append(f"{source.relative_to(ROOT)}: asset path escapes repository: {value}")
    elif not candidate.exists():
        ERRORS.append(f"{source.relative_to(ROOT)}: missing asset: {value}")


def check_page(section: str, code: str, page: str) -> str | None:
    route = localized_route(section, code, page)
    path = route_file(route)
    if not path.exists():
        ERRORS.append(f"Missing generated route: {route}")
        return None

    html = path.read_text(encoding="utf-8")
    parsed = Page()
    parsed.feed(html)
    expected_url = DOMAIN + route
    expected_dir = LANG_DIRS.get(code, "ltr")
    if parsed.lang != code:
        ERRORS.append(f"{route}: html lang is {parsed.lang!r}, expected {code!r}")
    if parsed.direction != expected_dir:
        ERRORS.append(f"{route}: html dir is {parsed.direction!r}, expected {expected_dir!r}")
    if not parsed.title.strip():
        ERRORS.append(f"{route}: missing title")
    if not parsed.description.strip():
        ERRORS.append(f"{route}: missing meta description")
    if parsed.canonical != expected_url:
        ERRORS.append(f"{route}: canonical mismatch: {parsed.canonical!r}")
    if "noindex" in parsed.robots:
        ERRORS.append(f"{route}: generated locale page must be indexable")
    if not parsed.og_locale:
        ERRORS.append(f"{route}: missing og:locale")

    expected = expected_alternates(section, page)
    if parsed.hreflang != expected:
        missing = sorted(set(expected) - set(parsed.hreflang))
        extra = sorted(set(parsed.hreflang) - set(expected))
        wrong = {key: (expected[key], parsed.hreflang.get(key)) for key in expected if parsed.hreflang.get(key) != expected[key]}
        ERRORS.append(f"{route}: hreflang set mismatch; missing={missing}, extra={extra}, wrong={wrong}")

    for target in parsed.links:
        if target.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "data:", "#")):
            continue
        check_local_asset(target, path)
    for target in parsed.assets:
        check_local_asset(target, path)

    if section == "site":
        if '"EducationalOrganization"' not in html:
            ERRORS.append(f"{route}: missing EducationalOrganization JSON-LD")
        if page == "/courses/" and '"Course"' not in html:
            ERRORS.append(f"{route}: missing Course JSON-LD")
    else:
        if '"Periodical"' not in html or '"Organization"' not in html:
            ERRORS.append(f"{route}: missing EJITE Periodical/Organization JSON-LD")
        if page == "/proceedings/iciteb-2024/" and code == "en" and '"ScholarlyArticle"' not in html:
            ERRORS.append(f"{route}: missing ScholarlyArticle JSON-LD")

    return route


def main() -> None:
    generated_routes: set[str] = set()
    groups = [
        ("site", MANIFEST["siteSourceRoutes"], SITE_TRANSLATED),
        ("ejite", MANIFEST["ejiteSourceRoutes"], EJITE_TRANSLATED)
    ]

    for section, source_routes, translated_routes in groups:
        for source_route in source_routes:
            page = source_route if section == "site" else ("/" if source_route == "/ejite/" else source_route[len("/ejite"):])
            route = check_page(section, "en", page)
            if route:
                generated_routes.add(route)
        for code in LANGS:
            if code == "en":
                continue
            for page in translated_routes:
                route = check_page(section, code, page)
                if route:
                    generated_routes.add(route)

    # Source paths remain compatibility aliases and must not compete with the
    # canonical language-prefixed versions in the index.
    for section, routes in (("site", MANIFEST["siteSourceRoutes"]), ("ejite", MANIFEST["ejiteSourceRoutes"])):
        for original in routes:
            path = route_file(original)
            if not path.exists():
                ERRORS.append(f"Missing legacy compatibility route: {original}")
                continue
            html = path.read_text(encoding="utf-8")
            parser = Page()
            parser.feed(html)
            target_page = original if section == "site" else ("/" if original == "/ejite/" else original[len("/ejite"):])
            expected = DOMAIN + localized_route(section, "en", target_page)
            if "noindex" not in parser.robots:
                ERRORS.append(f"{original}: legacy source route should be noindex after locale migration")
            if parser.canonical != expected:
                ERRORS.append(f"{original}: legacy route canonical should point to {expected}")
            if "/assets/js/language-switcher.js" not in html:
                ERRORS.append(f"{original}: legacy route does not load the language router")

    # Confirm that all language dictionaries are valid and direction metadata
    # matches the language index.
    for code in LANGS:
        for section in ("site", "ejite"):
            path = ROOT / "locales" / section / f"{code}.json"
            if not path.exists():
                ERRORS.append(f"Missing locale dictionary: {path.relative_to(ROOT)}")
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if data.get("code") != code or data.get("dir") != LANG_DIRS.get(code):
                    ERRORS.append(f"{path.relative_to(ROOT)}: locale code/direction mismatch")
            except json.JSONDecodeError as exc:
                ERRORS.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")

    sitemap = ROOT / "sitemap.xml"
    if not sitemap.exists():
        ERRORS.append("sitemap.xml is missing")
    else:
        try:
            tree = ET.parse(sitemap)
            ns = {"sm":"http://www.sitemaps.org/schemas/sitemap/0.9","xhtml":"http://www.w3.org/1999/xhtml"}
            entries = {}
            for node in tree.findall(".//sm:url", ns):
                loc = node.findtext("sm:loc", namespaces=ns)
                if not loc:
                    continue
                alts = {}
                for item in node.findall("xhtml:link", ns):
                    alts[item.attrib.get("hreflang","")] = item.attrib.get("href","")
                entries[loc] = alts
            if set(entries) != {DOMAIN + route for route in generated_routes}:
                missing = sorted({DOMAIN + r for r in generated_routes} - set(entries))
                extra = sorted(set(entries) - {DOMAIN + r for r in generated_routes})
                ERRORS.append(f"sitemap mismatch; missing={missing[:12]}, extra={extra[:12]}")
            for loc, alts in entries.items():
                path = loc.replace(DOMAIN,"")
                is_ejite = path.startswith("/ejite/")
                parts = path.strip("/").split("/")
                code = parts[1] if is_ejite and len(parts)>1 else (parts[0] if parts else "")
                page = "/" + "/".join(parts[2:]) + "/" if is_ejite and len(parts)>2 else ("/" if is_ejite else ("/" + "/".join(parts[1:]) + "/" if len(parts)>1 else "/"))
                expected = expected_alternates("ejite" if is_ejite else "site", code if code in LANGS else "en", page)
                if alts != expected:
                    ERRORS.append(f"{path}: sitemap hreflang entries do not match page alternates")
        except ET.ParseError as exc:
            ERRORS.append(f"sitemap.xml: invalid XML: {exc}")

    robots = ROOT / "robots.txt"
    if not robots.exists() or "Allow: /" not in robots.read_text(encoding="utf-8") or f"Sitemap: {DOMAIN}/sitemap.xml" not in robots.read_text(encoding="utf-8"):
        ERRORS.append("robots.txt must allow crawling and reference the multilingual sitemap")

    if ERRORS:
        print("International SEO validation failed:")
        for error in ERRORS[:200]:
            print(" - " + error)
        sys.exit(1)
    print(f"International SEO validation passed: {len(generated_routes)} localized canonical routes, 22 languages, reciprocal hreflang, JSON-LD, assets and sitemap.")


if __name__ == "__main__":
    main()
