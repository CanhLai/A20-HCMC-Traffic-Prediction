"""Playwright E2E verification for the 10 synthetic demo routes (S01..S10) in M1.1.1 UI."""
from __future__ import annotations

import asyncio
import os
import json
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_server import create_handler  # noqa: E402

DIST_DIR = Path(__file__).resolve().parents[1] / "web" / "dist"
EV_DIR = Path(__file__).resolve().parents[1] / "docs" / "evidence" / "demo_10"
OUT_JSON = Path(__file__).resolve().parents[1] / "docs" / "evidence" / "e2e_synthetic_10_results.json"
EXPECTED_WARNING = (
    "Đây là tuyến hình học giả định, không phải đường thật. "
    "ETA/ùn tắc chỉ minh họa, không dùng dẫn đường."
)


async def _wait_tiles(page) -> None:
    try:
        await page.wait_for_function(
            "() => document.querySelectorAll('.leaflet-tile-loaded').length >= 2",
            timeout=5000,
        )
    except Exception:
        pass
    await page.wait_for_timeout(300)


async def _run() -> dict:
    EV_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(DIST_DIR))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"

    sent_payloads: list[dict] = []
    report: dict = {"scope": "SYNTHETIC_10_DEMO_ROUTES_FIXTURE_ONLY", "scenarios_checked": [], "screenshots": []}

    try:
        async with async_playwright() as p:
            exe = os.getenv("DK_TEST_CHROMIUM")
            browser = await p.chromium.launch(executable_path=exe, channel=None if exe else "chrome", headless=True)
            try:
                ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
                page = await ctx.new_page()

                def on_request(req) -> None:
                    if "/api/compare" in req.url and req.method == "POST":
                        try:
                            sent_payloads.append(json.loads(req.post_data or "{}"))
                        except ValueError:
                            pass

                page.on("request", on_request)
                await page.goto(base_url, wait_until="networkidle", timeout=30000)
                idle_select = page.locator("#demo-scenario-select")
                await idle_select.wait_for(state="visible", timeout=5000)
                options = await idle_select.locator("option").all_inner_texts()
                assert len(options) == 11, f"Expected placeholder + 10 options, got {len(options)}: {options}"
                idle_warn = await page.locator(".synthetic-warning-banner").inner_text()
                assert EXPECTED_WARNING in idle_warn, idle_warn
                await _wait_tiles(page)
                await page.screenshot(path=str(EV_DIR / "s00_idle_dropdown_390x844.png"))
                report["screenshots"].append("s00_idle_dropdown_390x844.png")

                # Select S01 from idle dropdown
                await idle_select.select_option("S01")
                await page.locator("#result-scenario-select").wait_for(state="visible", timeout=5000)
                await page.wait_for_function("document.querySelector('.results-stack')?.getAttribute('data-scenario-id') === 'S01'", timeout=5000)
                await _wait_tiles(page)

                warn_box = await page.locator(".synthetic-warning-banner").bounding_box()
                assert warn_box is not None and warn_box["y"] + warn_box["height"] <= 844, f"Warning clipped: {warn_box}"
                await page.screenshot(path=str(EV_DIR / "s01_benthanh_dinhdoclap_390x844.png"))
                report["screenshots"].append("s01_benthanh_dinhdoclap_390x844.png")

                # Sweep ALL 10 scenarios S01..S10
                for idx in range(1, 11):
                    sid = f"S{idx:02d}"
                    if sid != "S01":
                        await page.locator("#result-scenario-select").select_option(sid)
                        await page.wait_for_function(
                            f"document.querySelector('.results-stack')?.getAttribute('data-scenario-id') === '{sid}'",
                            timeout=5000,
                        )
                    await page.wait_for_timeout(120)
                    row_count = await page.locator(".compare-row-v2").count()
                    assert row_count == 3, f"{sid}: expected 3 rows, got {row_count}"
                    warn_text = await page.locator(".synthetic-warning-banner").inner_text()
                    assert EXPECTED_WARNING in warn_text, f"{sid}: missing warning"
                    overflow = await page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
                    assert overflow, f"{sid}: horizontal overflow at 390x844"
                    hero_text = await page.locator(".hero-metrics").inner_text()
                    report["scenarios_checked"].append({"id": sid, "hero_moto": hero_text})

                # Switch to S06 and toggle to Ô tô -> verify scenario_id preserved
                await page.locator("#result-scenario-select").select_option("S06")
                await page.wait_for_function("document.querySelector('.results-stack')?.getAttribute('data-scenario-id') === 'S06'", timeout=5000)
                await page.get_by_role("radio", name="Ô tô").click()
                await page.wait_for_function("document.querySelector('.results-stack')?.getAttribute('data-committed-mode') === 'passenger'", timeout=5000)
                assert await page.locator(".results-stack").get_attribute("data-scenario-id") == "S06"
                await _wait_tiles(page)
                await page.screenshot(path=str(EV_DIR / "s06_bachkhoa_tansonnhat_car_390x844.png"))
                report["screenshots"].append("s06_bachkhoa_tansonnhat_car_390x844.png")
                await ctx.close()

                # Verify S10 on compact 360x800 viewport
                ctx360 = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
                p360 = await ctx360.new_page()
                await p360.goto(base_url, wait_until="networkidle", timeout=30000)
                await p360.locator("#demo-scenario-select").select_option("S10")
                await p360.wait_for_function("document.querySelector('.results-stack')?.getAttribute('data-scenario-id') === 'S10'", timeout=5000)
                await _wait_tiles(p360)
                overflow360 = await p360.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
                assert overflow360, "S10 horizontal overflow at 360x800"
                w360 = await p360.locator(".synthetic-warning-banner").inner_text()
                assert EXPECTED_WARNING in w360
                await p360.screenshot(path=str(EV_DIR / "s10_tansonnhat_miendong_360x800.png"))
                report["screenshots"].append("s10_tansonnhat_miendong_360x800.png")
                await ctx360.close()
            finally:
                await browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)

    # Confirm browser NEVER sent raw geometry/coords/paths for synthetic scenarios
    assert len(sent_payloads) >= 11, f"Expected >= 11 compare calls, got {len(sent_payloads)}"
    for payload in sent_payloads:
        assert "geometry" not in payload and "coordinates" not in payload and "path" not in payload, payload
        assert payload.get("input_type") == "sample"
        assert payload.get("scenario_id") in {f"S{i:02d}" for i in range(1, 11)}

    report["sent_requests_count"] = len(sent_payloads)
    report["browser_sent_only_scenario_id"] = True
    report["all_passed"] = True
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    result = asyncio.run(_run())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result.get("all_passed") else 1)
