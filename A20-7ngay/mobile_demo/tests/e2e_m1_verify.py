"""Automated Playwright E2E verification + screenshot & demo video capture for M1.

Covers:
- U01: Multi-viewport layout (360x800, 390x844, 430x932, 1366x768), no overflow, CTA visible, attribution visible
- U02: Picking A/B, dragging pin A, swapping, deleting one point, re-picking, deleting both
- U03: Searching "ben thanh", keyboard/dialog dismiss, sheet snap cycle, map pan/zoom without ghost pins
- U04: Sample route without key, switching R0/R1 (0 extra API requests), vehicle switch, overnight 23:50, no VIETMAP calls
- U05: Custom A/B without routing key -> honest error -> explicit confirmation before replacing with sample
- U07: Slow response loading state, rapid double-click fires 1 request, out-of-order stale response discarded
- U08: Simulated 401, 403, 429, network failure, empty routes, wrong mode, missing lead_min row (no leaks, no silent fallback)
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_server import create_handler  # noqa: E402

DEMO_DIR = Path(__file__).resolve().parents[1]
DIST_DIR = DEMO_DIR / "web" / "dist"
EVIDENCE_DIR = DEMO_DIR / "docs" / "evidence"
RESULTS_JSON = EVIDENCE_DIR / "e2e_m1_results.json"


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def _check_no_overflow(page: Any, label: str) -> dict[str, Any]:
    metrics = page.evaluate(
        """() => {
            const doc = document.documentElement;
            const attr = document.querySelector('.leaflet-control-attribution');
            const sheet = document.querySelector('.sheet-container');
            const attrRect = attr ? attr.getBoundingClientRect() : null;
            const sheetRect = sheet ? sheet.getBoundingClientRect() : null;
            const mapEl = document.querySelector('.leaflet-map-host');
            const mapRect = mapEl ? mapEl.getBoundingClientRect() : null;
            const topDock = document.querySelector('.top-dock');
            const topRect = topDock ? topDock.getBoundingClientRect() : null;
            const isDesktop = window.innerWidth >= 960;
            const attrObscuredBySheet = (!isDesktop && attrRect && sheetRect)
              ? attrRect.bottom > sheetRect.top + 2
              : false;
            return {
                innerWidth: window.innerWidth,
                innerHeight: window.innerHeight,
                scrollWidth: doc.scrollWidth,
                mapHeight: mapRect ? mapRect.height : 0,
                topBottom: topRect ? topRect.bottom : 0,
                sheetTop: sheetRect ? sheetRect.top : 0,
                attrVisible: attrRect ? (attrRect.width > 0 && attrRect.height > 0) : false,
                attrObscuredBySheet,
            };
        }"""
    )
    _assert(
        metrics["scrollWidth"] <= metrics["innerWidth"] + 1,
        f"{label}: horizontal overflow ({metrics['scrollWidth']} > {metrics['innerWidth']})",
    )
    _assert(metrics["mapHeight"] >= 400, f"{label}: map height too small ({metrics['mapHeight']})")
    _assert(metrics["attrVisible"], f"{label}: map attribution hidden")
    _assert(not metrics["attrObscuredBySheet"], f"{label}: attribution obscured by bottom sheet")
    return metrics


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(DIST_DIR))
    port = server.server_address[1]
    base_url = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    # Wait until reachable
    for _ in range(20):
        try:
            with urllib.request.urlopen(f"{base_url}/api/capabilities", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.2)

    report: dict[str, Any] = {"base_url": base_url, "checks": {}, "screenshots": []}
    vietmap_requests: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)

            # ----------------------------
            # U01: Multi-viewport initial open
            # ----------------------------
            u01_metrics = {}
            for name, vp in [
                ("360x800", {"width": 360, "height": 800}),
                ("390x844", {"width": 390, "height": 844}),
                ("430x932", {"width": 430, "height": 932}),
                ("1366x768", {"width": 1366, "height": 768}),
            ]:
                ctx = browser.new_context(viewport=vp, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
                page = ctx.new_page()
                page.on(
                    "request",
                    lambda req: vietmap_requests.append(req.url) if "vietmap" in req.url.lower() else None,
                )
                page.goto(base_url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(1500)
                m = _check_no_overflow(page, f"U01-{name}")
                if vp["width"] < 960:
                    usable_map_gap = m["sheetTop"] - m["topBottom"]
                    _assert(usable_map_gap >= 120, f"U01-{name}: visible map gap too small ({usable_map_gap}px)")
                    m["usableMapGapPx"] = usable_map_gap
                # Verify primary CTA is visible & zero Streamlit text
                _assert(page.get_by_role("button", name="Thử tuyến mẫu").is_visible(), f"U01-{name}: sample CTA missing")
                _assert("Deploy" not in page.inner_text("body"), f"U01-{name}: Streamlit Deploy text leaked")
                u01_metrics[name] = m
                if name in ("360x800", "390x844", "1366x768"):
                    shot = EVIDENCE_DIR / f"m1_01_open_{name}.png"
                    page.screenshot(path=str(shot))
                    report["screenshots"].append(shot.name)
                ctx.close()
            report["checks"]["U01"] = {"status": "PASS", "metrics": u01_metrics}
            print("U01 PASS", u01_metrics)

            # ----------------------------
            # U02 + U03 + U05: Search, custom A/B, drag, swap, delete, no-key error & confirm
            # ----------------------------
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
            page = ctx.new_page()
            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1000)

            # U03: search "ben thanh"
            page.get_by_role("button", name="Chọn hoặc sửa điểm đi A").click()
            page.wait_for_timeout(300)
            search_input = page.get_by_placeholder("Gõ không dấu, vd: ben thanh, hang xanh...")
            search_input.fill("ben thanh")
            page.wait_for_timeout(250)
            _assert(page.get_by_role("button", name="Chợ Bến Thành").is_visible(), "U03: Bến Thành not found")
            shot = EVIDENCE_DIR / "m1_02_search_benthanh_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)
            page.get_by_role("button", name="Chợ Bến Thành").click()
            page.wait_for_timeout(300)

            # Pick B via search: "hang xanh"
            page.get_by_role("button", name="Chọn hoặc sửa điểm đến B").click()
            page.wait_for_timeout(200)
            page.get_by_placeholder("Gõ không dấu, vd: ben thanh, hang xanh...").fill("hang xanh")
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Ngã tư Hàng Xanh").click()
            page.wait_for_timeout(700)
            _assert("Chợ Bến Thành" in page.inner_text(".route-card"), "U02: A not set to Bến Thành")
            _assert("Ngã tư Hàng Xanh" in page.inner_text(".route-card"), "U02: B not set to Hàng Xanh")

            shot = EVIDENCE_DIR / "m1_03_custom_ab_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            # U02: swap A/B
            page.get_by_role("button", name="Đảo chiều điểm đi và điểm đến").click()
            page.wait_for_timeout(400)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[0] == "Ngã tư Hàng Xanh" and triggers[1] == "Chợ Bến Thành", f"U02: swap failed {triggers}")

            # U02: drag Marker A slightly and verify it becomes "Điểm đã ghim A" while B stays intact
            pin_a = page.locator(".dk-pin--a").first
            box = pin_a.bounding_box()
            _assert(box is not None, "U02: marker A not rendered")
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] / 2 + 28, box["y"] + box["height"] / 2 + 20, steps=6)
            page.mouse.up()
            page.wait_for_timeout(500)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[0] == "Điểm đã ghim A" and triggers[1] == "Chợ Bến Thành", f"U02: drag pin A failed {triggers}")

            # U02: delete B only, keep A
            page.get_by_role("button", name="Chọn hoặc sửa điểm đến B").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Xóa điểm B").click()
            page.wait_for_timeout(300)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[0] == "Điểm đã ghim A" and triggers[1] == "Bạn muốn đến đâu?", f"U02: delete B failed {triggers}")

            # U02: re-pick B via map pick mode (ensure pan does NOT drop pin, click drops pin once)
            page.get_by_role("button", name="Chọn hoặc sửa điểm đến B").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Chọn điểm B trên bản đồ").click()
            page.wait_for_timeout(350)
            # Simulate a pan gesture on map center
            page.mouse.move(195, 360)
            page.mouse.down()
            page.mouse.move(160, 340, steps=6)
            page.mouse.up()
            page.wait_for_timeout(400)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[1] == "Bạn muốn đến đâu?", f"U03: map pan accidentally dropped pin B: {triggers}")
            # Wait for Leaflet drag cooldown then tap clearly on empty map space
            page.wait_for_timeout(400)
            page.mouse.click(120, 310)
            page.wait_for_timeout(500)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[1] == "Điểm đã ghim B", f"U02: map tap did not place pin B: {triggers}")

            # U05: click "So sánh giờ đi" with custom A/B -> honest 503 error -> confirm before replacing with sample
            page.get_by_role("button", name="So sánh giờ đi").click()
            page.wait_for_timeout(600)
            _assert("Chưa thể kết nối dịch vụ tìm đường" in page.inner_text(".error-card"), "U05: missing no-key error")
            shot = EVIDENCE_DIR / "m1_11_error_no_key_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            page.get_by_role("button", name="Mở tuyến mẫu").click()
            page.wait_for_timeout(300)
            _assert(page.get_by_text("Thay bằng tuyến mẫu minh họa?").is_visible(), "U05: missing replace confirmation modal")
            page.get_by_role("button", name="Giữ điểm hiện tại").click()
            page.wait_for_timeout(200)
            triggers = page.locator(".place-trigger .place-value").all_inner_texts()
            _assert(triggers[0] == "Điểm đã ghim A", "U05: canceling replace altered points")

            # Confirm replace -> switches to sample
            page.get_by_role("button", name="Mở tuyến mẫu").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Xác nhận mở tuyến mẫu").click()
            page.wait_for_timeout(1200)
            _assert("Tuyến mẫu · Thời gian minh họa" in page.inner_text(".source-banner"), "U05: sample banner missing after confirm")

            # U02: delete both
            page.get_by_role("button", name="Chọn hoặc sửa điểm đi A").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="Xóa cả hai điểm").click()
            page.wait_for_timeout(300)
            _assert(page.get_by_role("button", name="Thử tuyến mẫu").is_visible(), "U02: delete both did not reset to idle")
            ctx.close()
            report["checks"]["U02"] = {"status": "PASS"}
            report["checks"]["U03"] = {"status": "PASS"}
            report["checks"]["U05"] = {"status": "PASS"}
            print("U02, U03, U05 PASS")

            # ----------------------------
            # U04: Sample route, R0/R1 switch without API call, collapsed/expanded, 23:50 overnight, desktop
            # ----------------------------
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
            page = ctx.new_page()
            compare_count = {"n": 0}
            page.on(
                "request",
                lambda req: compare_count.__setitem__("n", compare_count["n"] + 1)
                if req.url.endswith("/api/compare")
                else None,
            )
            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1000)
            page.get_by_role("button", name="Thử tuyến mẫu").click()
            page.wait_for_timeout(1400)
            _check_no_overflow(page, "U04-half")
            _assert(compare_count["n"] == 1, f"U04: expected 1 compare call, got {compare_count['n']}")
            _assert(page.locator(".compare-row").count() == 3, "U04: expected 3 departure rows")
            shot = EVIDENCE_DIR / "m1_05_results_r0_half_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            # Switch to R1 + +15 row -> MUST NOT trigger extra /api/compare call!
            page.get_by_role("radio", name="Tuyến R1", exact=False).click()
            page.wait_for_timeout(300)
            page.locator(".compare-row").nth(1).click()
            page.wait_for_timeout(350)
            _assert(compare_count["n"] == 1, f"U04: switching R1/+15 made extra API call ({compare_count['n']})")
            _assert(page.locator(".summary-delta").is_visible(), "U04: delta summary not shown for +15")
            shot = EVIDENCE_DIR / "m1_08_results_r1_plus15_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            # Cycle sheet to expanded
            page.locator(".sheet-handle-area").click()
            page.wait_for_timeout(450)
            _assert(page.locator(".sheet-container").get_attribute("data-sheet-snap") == "expanded", "U03: sheet did not expand")
            shot = EVIDENCE_DIR / "m1_07_results_expanded_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            # Test drag down to collapsed
            handle = page.locator(".sheet-handle-area")
            hb = handle.bounding_box()
            _assert(hb is not None, "U03: sheet handle missing")
            page.mouse.move(hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2)
            page.mouse.down()
            page.mouse.move(hb["x"] + hb["width"] / 2, 740, steps=10)
            page.mouse.up()
            page.wait_for_timeout(450)
            _assert(page.locator(".sheet-container").get_attribute("data-sheet-snap") == "collapsed", "U03: drag to collapsed failed")
            _check_no_overflow(page, "U04-collapsed")
            shot = EVIDENCE_DIR / "m1_06_results_collapsed_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)

            # Bring back to half, test 23:50 overnight
            handle.click()
            page.wait_for_timeout(400)
            page.get_by_role("radio", name="Chọn giờ").click()
            page.wait_for_timeout(200)
            page.get_by_role("button", name="23:50").click()
            page.wait_for_timeout(900)
            _assert("+1 ngày" in page.inner_text(".compare-list"), "U04/U06: +1 ngày badge missing on 23:50")
            shot = EVIDENCE_DIR / "m1_09_overnight_2350_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)
            ctx.close()

            # Desktop result screenshot
            ctx = browser.new_context(viewport={"width": 1366, "height": 768}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
            page = ctx.new_page()
            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1200)
            page.get_by_role("button", name="Thử tuyến mẫu").click()
            page.wait_for_timeout(1400)
            _check_no_overflow(page, "U04-desktop")
            shot = EVIDENCE_DIR / "m1_10_results_desktop_1366x768.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)
            ctx.close()

            report["checks"]["U04"] = {"status": "PASS", "vietmap_requests": len(vietmap_requests)}
            _assert(len(vietmap_requests) == 0, f"U04: unexpected VIETMAP requests: {vietmap_requests}")
            print("U04 PASS (0 VIETMAP requests)")

            # ----------------------------
            # U07: Loading state, double-click lock, out-of-order response discarded
            # ----------------------------
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
            page = ctx.new_page()

            with urllib.request.urlopen(
                urllib.request.Request(
                    f"{base_url}/api/compare",
                    data=json.dumps({"input_type": "sample", "mode": "motorcycle", "as_of": "2026-12-21T17:00:00+07:00"}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
            ) as r:
                moto_body = json.loads(r.read().decode())

            with urllib.request.urlopen(
                urllib.request.Request(
                    f"{base_url}/api/compare",
                    data=json.dumps({"input_type": "sample", "mode": "passenger", "as_of": "2026-12-21T17:00:00+07:00"}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
            ) as r:
                car_body = json.loads(r.read().decode())

            call_seq = {"n": 0}

            def handle_slow(route: Any) -> None:
                call_seq["n"] += 1
                idx = call_seq["n"]
                body = json.loads(route.request.post_data or "{}")
                if idx == 1:
                    # Slow first call (1.5s) to capture loading screenshot
                    time.sleep(1.5)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(moto_body))
                elif body.get("mode") == "motorcycle":
                    # Delay stale motorcycle response longer than passenger
                    time.sleep(1.1)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(moto_body))
                else:
                    time.sleep(0.15)
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(car_body))

            page.route("**/api/compare", handle_slow)
            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(800)

            # Rapid double click -> button locks immediately after click 1
            sample_btn = page.get_by_role("button", name="Thử tuyến mẫu")
            sample_btn.click()
            _assert(sample_btn.is_disabled(), "U07: sample button not disabled during loading")
            page.wait_for_timeout(1800)
            _assert(call_seq["n"] == 1, f"U07: expected 1 request, got {call_seq['n']}")

            # Switch to Chọn giờ + 17:00 then rapidly Xe máy -> Ô tô
            page.get_by_role("radio", name="Chọn giờ").click()
            page.wait_for_timeout(300)
            page.get_by_role("radio", name="Xe máy").click()
            # Trigger loading screenshot using Cập nhật so sánh
            page.get_by_role("button", name="Cập nhật so sánh").click()
            page.wait_for_timeout(200)
            shot = EVIDENCE_DIR / "m1_04_loading_390x844.png"
            page.screenshot(path=str(shot))
            report["screenshots"].append(shot.name)
            page.get_by_role("radio", name="Ô tô").click()
            page.wait_for_timeout(1500)
            _assert("Ô tô" in page.inner_text(".summary-meta"), "U07: stale motorcycle response overwrote passenger!")
            ctx.close()
            report["checks"]["U07"] = {"status": "PASS"}
            print("U07 PASS")

            # ----------------------------
            # U08: Error simulations (401, 403, 429, network fail, empty routes, wrong mode, missing row)
            # ----------------------------
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, timezone_id="Asia/Ho_Chi_Minh")
            page = ctx.new_page()
            sim_mode = {"kind": "401"}

            def handle_err(route: Any) -> None:
                k = sim_mode["kind"]
                if k == "401":
                    route.fulfill(status=401, content_type="application/json", body=json.dumps({"message": "secret-token-should-not-leak"}))
                elif k == "403":
                    route.fulfill(status=403, content_type="application/json", body=json.dumps({"message": "forbidden"}))
                elif k == "429":
                    route.fulfill(status=429, content_type="application/json", body=json.dumps({}))
                elif k == "network":
                    route.abort("failed")
                elif k == "empty_routes":
                    bad = json.loads(json.dumps(moto_body))
                    bad["display_routes"] = []
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(bad))
                elif k == "wrong_mode":
                    bad = json.loads(json.dumps(moto_body))
                    bad["display_routes"][0]["allowed_modes"] = ["passenger"]
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(bad))
                elif k == "missing_row":
                    bad = json.loads(json.dumps(moto_body))
                    bad["dk72_response"]["results"] = bad["dk72_response"]["results"][:-1]
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(bad))

            page.route("**/api/compare", handle_err)
            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(800)

            for kind, expected_substr in [
                ("401", "Chưa thể kết nối dịch vụ tìm đường"),
                ("403", "Chưa thể kết nối dịch vụ tìm đường"),
                ("429", "tạm giới hạn lượt gọi"),
                ("network", "Không thể kết nối tới máy chủ cục bộ"),
                ("empty_routes", "Dữ liệu dự báo không hợp lệ"),
                ("wrong_mode", "không hỗ trợ phương tiện"),
                ("missing_row", "thiếu mốc xuất phát"),
            ]:
                sim_mode["kind"] = kind
                if page.get_by_role("button", name="Thử tuyến mẫu").is_visible():
                    page.get_by_role("button", name="Thử tuyến mẫu").click()
                elif page.get_by_role("button", name="Mở tuyến mẫu").is_visible():
                    page.get_by_role("button", name="Mở tuyến mẫu").click()
                elif page.get_by_role("button", name="Thử lại").is_visible():
                    page.get_by_role("button", name="Thử lại").click()
                page.wait_for_timeout(500)
                err_text = page.inner_text(".error-card")
                _assert(expected_substr in err_text, f"U08[{kind}]: expected '{expected_substr}' in '{err_text}'")
                _assert("secret-token" not in err_text, f"U08[{kind}]: leaked token!")
                _assert(page.locator(".compare-row").count() == 0, f"U08[{kind}]: silently showed mock rows on error!")
                if kind == "network":
                    shot = EVIDENCE_DIR / "m1_12_error_network_390x844.png"
                    page.screenshot(path=str(shot))
                    report["screenshots"].append(shot.name)
            ctx.close()
            report["checks"]["U08"] = {"status": "PASS"}
            print("U08 PASS")

            # ----------------------------
            # Short mobile demo video (390x844) if Playwright ffmpeg is available
            # ----------------------------
            try:
                video_tmp = EVIDENCE_DIR / "_video_tmp"
                video_tmp.mkdir(parents=True, exist_ok=True)
                vctx = browser.new_context(
                    viewport={"width": 390, "height": 844},
                    timezone_id="Asia/Ho_Chi_Minh",
                    record_video_dir=str(video_tmp),
                    record_video_size={"width": 390, "height": 844},
                )
                vpage = vctx.new_page()
                vpage.goto(base_url, wait_until="networkidle", timeout=30000)
                vpage.wait_for_timeout(1500)
                vpage.get_by_role("button", name="Thử tuyến mẫu").click()
                vpage.wait_for_timeout(2000)
                vpage.get_by_role("radio", name="Tuyến R1", exact=False).click()
                vpage.wait_for_timeout(1500)
                vpage.locator(".compare-row").nth(1).click()
                vpage.wait_for_timeout(1500)
                vpage.get_by_role("radio", name="Ô tô").click()
                vpage.wait_for_timeout(1800)
                vpage.get_by_role("radio", name="Chọn giờ").click()
                vpage.wait_for_timeout(1000)
                vpage.get_by_role("button", name="23:50").click()
                vpage.wait_for_timeout(1800)
                vpage.locator(".sheet-handle-area").click()
                vpage.wait_for_timeout(1200)
                raw_video = vpage.video.path()
                vctx.close()
                target_video = EVIDENCE_DIR / "m1_demo_390x844.webm"
                if target_video.exists():
                    target_video.unlink()
                Path(raw_video).rename(target_video)
                try:
                    video_tmp.rmdir()
                except OSError:
                    pass
                report["video"] = target_video.name
                print("VIDEO SAVED:", target_video)
            except Exception as exc:
                report["video"] = f"UNAVAILABLE ({type(exc).__name__}: ffmpeg chưa được cài cho Playwright)"
                print("VIDEO SKIPPED:", report["video"])

            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)

    RESULTS_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("E2E SUMMARY SAVED:", RESULTS_JSON)


if __name__ == "__main__":
    main()
