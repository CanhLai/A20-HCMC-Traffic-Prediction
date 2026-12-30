"""Offline Playwright E2E verifying M1.1.1 UI <-> LIVE_ROUTE_PROBE proxy contract.

NOTE: Uses mocked upstream route payloads injected into the Python server.
This proves the UI/proxy integration and error handling OFFLINE, NOT live VIETMAP
routing evidence.
"""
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
from shared.contract import VERSION  # noqa: E402

DIST_DIR = Path(__file__).resolve().parents[1] / "web" / "dist"
OUT_JSON = Path(__file__).resolve().parents[1] / "docs" / "evidence" / "e2e_gate01_proxy_results.json"

PROBE_COORDS = [
    [106.6980, 10.7725],
    [106.7015, 10.7790],
    [106.7050, 10.7850],
]


def _make_probe_payload(mode: str, as_of: str) -> dict:
    return {
        "schema": VERSION,
        "source_kind": "probe",
        "source_name": "VIETMAP Route API v4 (OFFLINE MOCKED FOR E2E)",
        "network_version": "vietmap-route-v4-probe",
        "as_of": as_of,
        "mode": mode,
        "reference": "R0",
        "routes": [
            {
                "route_id": "R0",
                "allowed_modes": [mode],
                "access_verified": False,
                "geometry": {"type": "LineString", "coordinates": PROBE_COORDS},
            }
        ],
    }


def _start_server(route_fetcher=None, caps_provider=None) -> tuple[ThreadingHTTPServer, threading.Thread, str]:
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        create_handler(DIST_DIR, route_fetcher=route_fetcher, capabilities_provider=caps_provider),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{server.server_address[1]}"


async def _pick_two_landmarks(page) -> None:
    await page.get_by_role("button", name="Chọn hoặc sửa điểm đi A").click()
    await page.locator(".landmark-btn").first.click()
    await page.get_by_role("button", name="Chọn hoặc sửa điểm đến B").click()
    await page.locator(".landmark-btn").nth(1).click()


async def _run_all() -> dict:
    results: dict = {"scope": "OFFLINE_MOCKED_PROXY_E2E_NOT_LIVE_VIETMAP", "checks": {}}

    async with async_playwright() as p:
        exe = os.getenv("DK_TEST_CHROMIUM")
        browser = await p.chromium.launch(executable_path=exe, channel=None if exe else "chrome", headless=True)
        try:
            # 1. No-key custom A/B -> 503 error card, no silent fallback
            srv1, thr1, url1 = _start_server()
            try:
                ctx1 = await browser.new_context(viewport={"width": 390, "height": 844})
                page1 = await ctx1.new_page()
                await page1.goto(url1, wait_until="domcontentloaded")
                await page1.get_by_role("button", name="Thử tuyến mẫu").wait_for()
                await _pick_two_landmarks(page1)
                await page1.get_by_role("button", name="So sánh giờ đi").click()
                alert = page1.locator(".error-card[role='alert']")
                await alert.wait_for(timeout=5000)
                alert_text = await alert.inner_text()
                assert "Chưa thể kết nối dịch vụ tìm đường" in alert_text, alert_text
                assert await page1.locator(".results-stack").count() == 0
                results["checks"]["no_key_custom_no_fallback"] = {"status": "PASS", "title": alert_text.splitlines()[0]}
                await ctx1.close()
            finally:
                srv1.shutdown()
                srv1.server_close()
                thr1.join(timeout=3)

            # 2. Simulated LIVE_ROUTE_PROBE + P0.1 cancel on vehicle switch + passenger switch + overnight
            def caps_live() -> dict:
                return {
                    "stage": "PHASE01_LIVE_ROUTE_PROBE",
                    "mode_availability": {"sample": True, "live_route_probe": True},
                    "sample_available": True,
                    "live_routing_enabled": True,
                    "routing_configured": True,
                    "route_provider": "VIETMAP Route API v4",
                    "backend": "mock",
                    "schema": VERSION,
                    "feature_profile": "geometry_core",
                    "timezone": "Asia/Ho_Chi_Minh",
                }

            srv2, thr2, url2 = _start_server(
                route_fetcher=lambda _o, _d, *, mode, as_of: _make_probe_payload(mode, as_of),
                caps_provider=caps_live,
            )
            try:
                ctx2 = await browser.new_context(viewport={"width": 390, "height": 844})
                page2 = await ctx2.new_page()
                await page2.goto(url2, wait_until="domcontentloaded")
                await page2.get_by_text("Hỗ trợ tìm tuyến thật (probe)").wait_for(timeout=5000)
                await _pick_two_landmarks(page2)
                await page2.get_by_role("button", name="So sánh giờ đi").click()
                stack = page2.locator(".results-stack")
                await stack.wait_for(timeout=5000)
                assert await stack.get_attribute("data-app-mode") == "LIVE_ROUTE_PROBE"
                assert await stack.get_attribute("data-committed-mode") == "motorcycle"
                pill_text = await page2.locator(".source-pill").inner_text()
                assert "probe" in pill_text.lower(), pill_text
                disclaimer = await page2.locator("[role='note']").inner_text()
                assert "LIVE_ROUTE_PROBE" in disclaimer and "mock" in disclaimer.lower(), disclaimer

                # Delay passenger request to verify P0.1 cancel keeps motorcycle atomically
                gate = asyncio.Event()

                async def delayed_route(route):
                    req_body = json.loads(route.request.post_data or "{}")
                    if req_body.get("mode") == "passenger":
                        await gate.wait()
                    await route.continue_()

                await page2.route("**/api/compare", delayed_route)
                await page2.get_by_role("radio", name="Ô tô").click()
                await page2.locator(".update-loading-bar").wait_for(timeout=3000)
                await page2.get_by_role("button", name="Hủy").click()
                gate.set()
                assert await stack.get_attribute("data-committed-mode") == "motorcycle"
                await page2.unroute("**/api/compare", delayed_route)

                # Switch cleanly to passenger
                await page2.get_by_role("radio", name="Ô tô").click()
                await page2.wait_for_function(
                    "document.querySelector('.results-stack')?.getAttribute('data-committed-mode') === 'passenger'",
                    timeout=5000,
                )

                # Open time picker and select overnight 23:50
                await page2.locator(".toolbar-chip").first.click()
                await page2.get_by_role("button", name="23:50").click()
                await page2.locator("dialog.dk-dialog[open]").wait_for(state="hidden", timeout=3000)
                await page2.wait_for_timeout(400)
                rows_text = await page2.locator(".compare-list-v2").inner_text()
                assert "00:05" in rows_text and "00:20" in rows_text, rows_text

                results["checks"]["live_probe_ui_p01_overnight"] = {
                    "status": "PASS",
                    "pill": pill_text,
                    "disclaimer": disclaimer,
                }

                # 3. Error codes via Playwright interception -> explicit error cards, no silent sample fallback
                error_scenarios = [
                    (502, "AUTH_ERROR", "Chưa thể xác thực"),
                    (429, "RATE_LIMITED", "giới hạn"),
                    (502, "UPSTREAM_ERROR", "tìm đường"),
                    (422, "NO_ROUTE_FOR_MODE", "Không tìm thấy tuyến"),
                    (502, "INVALID_ROUTE_GEOMETRY", "không hợp lệ"),
                ]
                for status_code, err_code, needle in error_scenarios:
                    def _make_err_handler(sc: int, ec: str):
                        async def _handler(route):
                            await route.fulfill(
                                status=sc,
                                content_type="application/json",
                                body=json.dumps({"code": ec, "can_use_sample": True}),
                            )
                        return _handler

                    err_handler = _make_err_handler(status_code, err_code)
                    await page2.route("**/api/compare", err_handler)
                    await page2.get_by_role("radio", name="Xe máy").click()
                    err_card = page2.locator(".error-card[role='alert']")
                    await err_card.wait_for(timeout=4000)
                    txt = await err_card.inner_text()
                    assert needle.lower() in txt.lower(), f"{err_code}: {txt}"
                    assert await page2.locator(".results-stack").count() == 0
                    await page2.unroute("**/api/compare", err_handler)
                    # Recover to probe mode for next iteration
                    if await page2.get_by_role("button", name="Thử lại").count() > 0:
                        await page2.get_by_role("button", name="Thử lại").click()
                    else:
                        await page2.get_by_role("button", name="So sánh giờ đi").click()
                    await page2.locator(".results-stack").wait_for(timeout=4000)
                    # Reset back to passenger so next iteration clicking Xe máy triggers a request
                    if await page2.locator(".results-stack").get_attribute("data-committed-mode") == "motorcycle":
                        await page2.get_by_role("radio", name="Ô tô").click()
                        await page2.wait_for_function(
                            "document.querySelector('.results-stack')?.getAttribute('data-committed-mode') === 'passenger'",
                            timeout=5000,
                        )

                results["checks"]["proxy_error_cards_no_fallback"] = {
                    "status": "PASS",
                    "scenarios": [s[1] for s in error_scenarios],
                }
                await ctx2.close()
            finally:
                srv2.shutdown()
                srv2.server_close()
                thr2.join(timeout=3)
        finally:
            await browser.close()

    results["all_passed"] = all(v["status"] == "PASS" for v in results["checks"].values())
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    summary = asyncio.run(_run_all())
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    raise SystemExit(0 if summary["all_passed"] else 1)
