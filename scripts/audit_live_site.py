#!/usr/bin/env python3
"""Live-crawl the canonical sitemap and legacy aliases to expose crawler-specific HTTP errors."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

DOMAIN = "https://siteracademynorge.no"
ROOT = Path(__file__).resolve().parents[1]
SITEMAP_URL = f"{DOMAIN}/sitemap.xml"
ROBOTS_URL = f"{DOMAIN}/robots.txt"
LEGACY_REDIRECTS_FILE = ROOT / "locales" / "legacy-redirects.json"
GOOGLEBOT_UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


class SEOPageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.canonical = ""
        self.robots = ""
        self.refresh_target = ""
        self.title = ""
        self.in_title = False

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "link" and "canonical" in (values.get("rel") or "").lower().split():
            self.canonical = values.get("href", "").strip()
        if tag == "meta":
            if (values.get("name") or "").lower() == "robots":
                self.robots = values.get("content", "").lower()
            if (values.get("http-equiv") or "").lower() == "refresh":
                match = re.search(r"(?:^|;)\s*url\s*=\s*([^;]+)", values.get("content", ""), re.I)
                if match:
                    self.refresh_target = match.group(1).strip().strip(chr(34) + chr(39))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data.strip()


def fetch(url: str, user_agent: str, timeout: int) -> tuple[int | None, str, str, str]:
    request = Request(url, headers={"User-Agent": user_agent, "Accept": "text/html,application/xml;q=0.9,*/*;q=0.8"})
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read(2_000_000).decode("utf-8", errors="replace")
            return response.status, response.geturl(), body, response.headers.get("Content-Type", "")
    except HTTPError as error:
        body = error.read(500_000).decode("utf-8", errors="replace")
        return error.code, error.geturl(), body, error.headers.get("Content-Type", "")
    except (URLError, TimeoutError, OSError) as error:
        return None, url, str(error), ""


def parse_page(body: str) -> SEOPageParser:
    parser = SEOPageParser()
    parser.feed(body)
    return parser


def probe_crawlable_url(url: str, timeout: int) -> list[str]:
    errors: list[str] = []
    status, final_url, body, content_type = fetch(url, GOOGLEBOT_UA, timeout)
    if status == 403:
        browser_status, browser_final, _, _ = fetch(url, BROWSER_UA, timeout)
        if browser_status == 200:
            errors.append(
                f"[403 Googlebot-UA only] {url} (browser UA returns 200; investigate bot/WAF rules)"
            )
        else:
            errors.append(
                f"[403] {url} (Googlebot UA and browser UA both return {browser_status})"
            )
        return errors
    if status != 200:
        errors.append(f"[HTTP {status}] {url} (final URL: {final_url})")
        return errors
    if final_url.rstrip("/") != url.rstrip("/"):
        errors.append(f"[Redirect] sitemap URL {url} resolves to {final_url}; submit the final canonical URL")
    if "html" not in content_type.lower() and "<html" not in body[:1000].lower():
        errors.append(f"[Not HTML] {url} returned {content_type or 'unknown content type'}")
        return errors
    page = parse_page(body)
    if not page.title.strip():
        errors.append(f"[Missing title] {url}")
    if page.canonical != url:
        errors.append(f"[Canonical mismatch] {url} declares {page.canonical or '(missing)'}")
    if "noindex" in page.robots:
        errors.append(f"[Noindex in sitemap] {url}")
    if page.refresh_target:
        errors.append(f"[Redirect in sitemap] {url} refreshes to {page.refresh_target}")
    return errors


def probe_legacy_redirect(source_path: str, target_path: str, timeout: int) -> list[str]:
    source_url = DOMAIN + source_path
    target_url = DOMAIN + target_path
    errors: list[str] = []
    status, final_url, body, _ = fetch(source_url, GOOGLEBOT_UA, timeout)
    if status == 403:
        browser_status, _, _, _ = fetch(source_url, BROWSER_UA, timeout)
        if browser_status == 200:
            errors.append(f"[403 Googlebot-UA only] legacy URL {source_url} (browser UA returns 200)")
        else:
            errors.append(f"[403] legacy URL {source_url} (browser UA returns {browser_status})")
        return errors
    if status != 200:
        errors.append(f"[HTTP {status}] legacy URL {source_url} (final URL: {final_url})")
        return errors
    if final_url.rstrip("/") == target_url.rstrip("/"):
        return errors  # A real HTTP redirect is even stronger than the static meta-refresh fallback.
    page = parse_page(body)
    if page.refresh_target != target_url:
        errors.append(f"[Missing redirect] {source_url} does not immediately redirect to {target_url}")
    if page.canonical != target_url:
        errors.append(f"[Wrong canonical] legacy URL {source_url} declares {page.canonical or '(missing)'}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=int, default=25)
    args = parser.parse_args()

    robots_status, _, robots_body, _ = fetch(ROBOTS_URL, BROWSER_UA, args.timeout)
    errors: list[str] = []
    if robots_status != 200:
        errors.append(f"[HTTP {robots_status}] {ROBOTS_URL}")
    elif "User-agent: *" not in robots_body or "Allow: /" not in robots_body:
        errors.append("[Robots policy] robots.txt must allow crawling of public pages")
    elif "Disallow: /" in robots_body:
        errors.append("[Robots policy] robots.txt must not block the whole site")

    sitemap_status, _, sitemap_body, _ = fetch(SITEMAP_URL, BROWSER_UA, args.timeout)
    if sitemap_status != 200:
        errors.append(f"[HTTP {sitemap_status}] {SITEMAP_URL}")
        print("\n".join(errors))
        return 1

    try:
        xml_root = ET.fromstring(sitemap_body)
    except ET.ParseError as error:
        print(f"[Invalid sitemap XML] {error}")
        return 1

    namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap_urls = [
        node.text.strip()
        for node in xml_root.findall(".//sm:loc", namespace)
        if node.text and node.text.strip()
    ]
    if not sitemap_urls:
        errors.append("[Empty sitemap] sitemap.xml contains no <loc> URLs")

    if not LEGACY_REDIRECTS_FILE.exists():
        errors.append("[Missing file] locales/legacy-redirects.json")
        legacy_redirects = {}
    else:
        legacy_redirects = json.loads(LEGACY_REDIRECTS_FILE.read_text(encoding="utf-8")).get("redirects", {})

    jobs = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for url in sitemap_urls:
            jobs.append(pool.submit(probe_crawlable_url, url, args.timeout))
        for source_path, target_path in legacy_redirects.items():
            jobs.append(pool.submit(probe_legacy_redirect, source_path, target_path, args.timeout))
        for job in as_completed(jobs):
            try:
                errors.extend(job.result())
            except Exception as error:  # Keep the report useful when one URL unexpectedly fails.
                errors.append(f"[Audit error] {type(error).__name__}: {error}")

    print(
        f"Live audit checked {len(sitemap_urls)} canonical sitemap URLs and "
        f"{len(legacy_redirects)} legacy redirects."
    )
    if errors:
        print(f"Found {len(errors)} issue(s):")
        for error in sorted(errors):
            print(f" - {error}")
        return 1

    print("All tested URLs are publicly crawlable, self-canonical and free of noindex directives.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
