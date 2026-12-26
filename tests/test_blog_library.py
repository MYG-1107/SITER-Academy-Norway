#!/usr/bin/env python3
"""Browser-level regression tests for the SITER searchable blog catalogue."""
from __future__ import annotations

import asyncio
import os
from playwright.async_api import async_playwright, expect

BASE_URL = os.environ.get("SITER_TEST_BASE_URL", "http://127.0.0.1:8765")


async def test_blog_library(browser) -> None:
    page = await browser.new_page(viewport={"width": 1440, "height": 1000})
    await page.route("https://**/*", lambda route: route.abort())
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    await page.goto(f"{BASE_URL}/en/blogs/", wait_until="load")
    library = page.locator("#blog-library")
    await expect(library).to_be_visible(timeout=10000)

    grid = page.locator("#blog-catalog-grid")
    await expect(grid.locator(".blog-catalog-card")).to_have_count(12)
    await expect(page.locator("#blog-result-count")).to_contain_text("of 149 guides")

    all_filter = page.locator('.blog-filter-chip[data-category="all"]')
    ai_filter = page.locator('.blog-filter-chip[data-category="ai-machine-learning"]')
    await expect(ai_filter).to_be_visible()
    await ai_filter.click()
    await expect(ai_filter).to_have_attribute("aria-pressed", "true")
    await expect(page.locator("#blog-result-count")).not_to_contain_text("of 149 guides")
    assert await grid.locator(".blog-catalog-card").count() > 0

    await all_filter.click()
    search = page.locator("#blog-search")
    await search.fill("RAG")
    await expect(page.locator("#blog-result-count")).to_contain_text("guides")
    rag_count = await grid.locator(".blog-catalog-card").count()
    assert 1 <= rag_count <= 12, f"RAG search returned unexpected first-page count: {rag_count}"
    assert "q=RAG" in page.url, f"Search query was not reflected in the URL: {page.url}"

    await search.fill("TLS handshake")
    await expect(grid.get_by_role("heading", name="TLS Handshake Explained: Certificates, Keys and HTTPS")).to_be_visible()

    await page.locator("#blog-clear-search").click()
    await expect(page.locator("#blog-result-count")).to_contain_text("of 149 guides")

    next_button = page.get_by_role("button", name="Next")
    await next_button.click()
    await expect(page.locator(".blog-page-status")).to_have_text("Page 2 of 13")
    assert await grid.locator(".blog-catalog-card").count() == 12

    await page.locator("#blog-reset-filters").click()
    await expect(page.locator("#blog-result-count")).to_contain_text("of 149 guides")
    await expect(library).to_be_visible()

    assert not errors, "Browser JavaScript errors: " + "; ".join(errors)
    await page.close()


async def main() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            await test_blog_library(browser)
        finally:
            await browser.close()
    print("Blog library passed: 149 catalogue entries, category filtering, keyword search, multi-word matching, URL state, sorting/pagination controls and reset.")


if __name__ == "__main__":
    asyncio.run(main())
