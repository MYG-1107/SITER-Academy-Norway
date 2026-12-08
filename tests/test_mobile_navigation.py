#!/usr/bin/env python3
"""Real Chromium smoke tests for the SITER and EJITE mobile navigation drawers."""
from __future__ import annotations

import asyncio
import os
from playwright.async_api import async_playwright, expect

BASE_URL = os.environ.get("SITER_TEST_BASE_URL", "http://127.0.0.1:8765")
VIEWPORTS = [
    {"width": 320, "height": 640},
    {"width": 375, "height": 812},
    {"width": 768, "height": 1024},
    {"width": 980, "height": 900},
]


async def assert_drawer_fits(page, selector: str, width: int, height: int) -> None:
    drawer = page.locator(selector)
    await expect(drawer).to_be_visible()
    box = await drawer.bounding_box()
    assert box is not None, f"{selector} has no layout box"
    assert box["x"] >= 0, f"{selector} overflows left at {width}px: {box}"
    assert box["x"] + box["width"] <= width + 1, (
        f"{selector} overflows right at {width}px: {box}"
    )
    details = await drawer.evaluate(
        """el => ({
          maxHeight: parseFloat(getComputedStyle(el).maxHeight),
          overflowY: getComputedStyle(el).overflowY,
          clientHeight: el.clientHeight,
          scrollHeight: el.scrollHeight
        })"""
    )
    assert details["overflowY"] in ("auto", "scroll"), (
        f"{selector} must scroll internally on mobile: {details}"
    )
    assert details["maxHeight"] <= height, (
        f"{selector} max-height exceeds viewport at {width}px: {details}"
    )


async def test_siter(browser) -> None:
    for viewport in VIEWPORTS:
        page = await browser.new_page(viewport=viewport)
        await page.route("https://**/*", lambda route: route.abort())
        await page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        toggle = page.locator(".menu-toggle")
        nav = page.locator(".site-nav")
        header = page.locator(".site-header")
        await expect(toggle).to_be_visible()
        await expect(nav).to_be_hidden()

        # Hide on downward scroll and reveal on upward scroll.
        await page.evaluate("window.scrollTo(0, 420)")
        await page.wait_for_function("() => document.querySelector('.site-header').classList.contains('is-scroll-hidden')")
        await page.evaluate("window.scrollTo(0, 300)")
        await page.wait_for_function("() => !document.querySelector('.site-header').classList.contains('is-scroll-hidden')")
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_function("() => !document.querySelector('.site-header').classList.contains('is-scroll-hidden')")

        toggle_box = await toggle.bounding_box()
        assert toggle_box and toggle_box["width"] >= 44 and toggle_box["height"] >= 44, (
            f"SITER hamburger target is too small at {viewport}: {toggle_box}"
        )

        await toggle.click()
        await expect(toggle).to_have_attribute("aria-expanded", "true")
        await assert_drawer_fits(page, ".site-nav", viewport["width"], viewport["height"])
        body_has_lock = await page.locator("body").evaluate(
            "el => el.classList.contains('mobile-menu-open')"
        )
        assert body_has_lock, "SITER page scroll should lock while the menu is open"

        programs = nav.locator(".nav-dropdown").filter(has_text="Programs").first
        await programs.locator("summary").click()
        await expect(programs).to_have_attribute("open", "")
        await expect(programs.locator(".dropdown-menu")).to_be_visible()

        await page.keyboard.press("Escape")
        await expect(nav).to_be_hidden()
        await expect(toggle).to_have_attribute("aria-expanded", "false")
        await expect(toggle).to_be_focused()
        body_has_lock = await page.locator("body").evaluate(
            "el => el.classList.contains('mobile-menu-open')"
        )
        assert not body_has_lock, "SITER page scroll lock was not released"

        await toggle.click()
        await expect(nav).to_be_visible()
        await page.evaluate(
            "() => document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, pointerType:'touch'}))"
        )
        await expect(nav).to_be_hidden()
        await page.close()


async def test_ejite(browser) -> None:
    for viewport in VIEWPORTS:
        page = await browser.new_page(viewport=viewport)
        await page.route("https://**/*", lambda route: route.abort())
        await page.goto(f"{BASE_URL}/ejite/", wait_until="domcontentloaded")
        toggle = page.locator(".ejite-menu-toggle")
        nav = page.locator(".ejite-nav")
        header = page.locator(".ejite-header")
        await expect(toggle).to_be_visible()
        await expect(nav).to_be_hidden()

        # Hide on downward scroll and reveal on upward scroll.
        await page.evaluate("window.scrollTo(0, 420)")
        await page.wait_for_function("() => document.querySelector('.ejite-header').classList.contains('is-scroll-hidden')")
        await page.evaluate("window.scrollTo(0, 300)")
        await page.wait_for_function("() => !document.querySelector('.ejite-header').classList.contains('is-scroll-hidden')")
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_function("() => !document.querySelector('.ejite-header').classList.contains('is-scroll-hidden')")

        toggle_box = await toggle.bounding_box()
        assert toggle_box and toggle_box["width"] >= 44 and toggle_box["height"] >= 44, (
            f"EJITE hamburger target is too small at {viewport}: {toggle_box}"
        )

        await toggle.click()
        await expect(toggle).to_have_attribute("aria-expanded", "true")
        await expect(toggle).to_have_attribute("aria-label", "Close journal navigation")
        await assert_drawer_fits(page, ".ejite-nav", viewport["width"], viewport["height"])
        body_has_lock = await page.locator("body").evaluate(
            "el => el.classList.contains('ejite-mobile-menu-open')"
        )
        assert body_has_lock, "EJITE page scroll should lock while the menu is open"

        locale_trigger = page.locator(".ejite-nav .locale-trigger")
        await expect(locale_trigger).to_be_visible(timeout=5000)
        await locale_trigger.click()
        locale_menu = page.locator(".ejite-nav .locale-menu")
        await expect(locale_menu).to_be_visible()
        locale_box = await locale_menu.bounding_box()
        assert locale_box and locale_box["x"] >= 0 and locale_box["x"] + locale_box["width"] <= viewport["width"] + 1, (
            f"EJITE language menu overflows viewport at {viewport}: {locale_box}"
        )

        await page.keyboard.press("Escape")
        await expect(locale_menu).to_be_hidden()
        await expect(nav).to_be_visible()

        await page.keyboard.press("Escape")
        await expect(nav).to_be_hidden()
        await expect(toggle).to_have_attribute("aria-expanded", "false")
        await expect(toggle).to_be_focused()
        body_has_lock = await page.locator("body").evaluate(
            "el => el.classList.contains('ejite-mobile-menu-open')"
        )
        assert not body_has_lock, "EJITE page scroll lock was not released"

        await toggle.click()
        await expect(nav).to_be_visible()
        await page.evaluate(
            "() => document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, pointerType:'touch'}))"
        )
        await expect(nav).to_be_hidden()
        await page.close()


async def main() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            await test_siter(browser)
            await test_ejite(browser)
        finally:
            await browser.close()
    print("Mobile navigation tests passed for SITER and EJITE at 320, 375, 768 and 980 CSS pixels.")


if __name__ == "__main__":
    asyncio.run(main())
