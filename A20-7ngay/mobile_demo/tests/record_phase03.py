"""Record the actual web app in Chromium after demo.py setup. No replacement forecasts."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mobile_demo.tests.test_model import start
from shared import contract
from tv2_ai import predictor

OUT = Path(os.getenv("DK_EVIDENCE", ROOT / "reports/private/tv3-recording"))
SIZE = {"width": 390, "height": 844}


def record(page, url):
    events = []
    page.set_default_timeout(30000)
    page.clock.install(time="2026-12-28T00:00:00Z")
    page.goto(url, wait_until="domcontentloaded", timeout=90000)
    assert page.request.get(url + "/api/capabilities").json()["backend"] == "model"
    loc = page.locator
    loc("#demo-scenario-select").wait_for()
    page.evaluate("document.fonts.ready")
    # Wait until tiles have actually faded in, or the app displays its retry action.
    page.wait_for_function("""() => document.querySelector('.map-tile-notice') ||
      (document.querySelectorAll('img.leaflet-tile-loaded').length &&
       [...document.querySelectorAll('.leaflet-tile')].every(i=>i.naturalWidth && +getComputedStyle(i).opacity>.98))""")
    base = monotonic()

    def pause(label, seconds):
        events.append([round(monotonic() - base, 1), label])
        print(events[-1], flush=True)
        page.wait_for_timeout(seconds * 1000)

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def compare(action, scenario, mode, hhmm=None):
        with page.expect_response("**/api/compare") as hit:
            action()
        response = hit.value
        data = response.json()
        assert response.ok and data["scenario_id"] == scenario and data["mode"] == mode
        rows = data["dk72_response"]["results"]
        assert data["dk72_response"]["source"] == "synthetic"
        assert [r["lead_min"] for r in rows] == [0, 15, 30]
        if hhmm:
            assert rows[0]["depart_at"] == f"2026-12-28T{hhmm}:00+07:00"
        loc(f'[data-scenario-id="{scenario}"][data-committed-mode="{mode}"]').wait_for()
        loc(".update-loading-bar").wait_for(state="hidden")
        assert loc(".compare-row-v2").count() == 3

    time = loc(".toolbar-chip").first
    pause("Chọn một trong 10 tuyến mô phỏng", 6)
    compare(lambda: loc("#demo-scenario-select").select_option("S06"), "S06", "motorcycle")
    pause("Ghim A/B và tuyến S06", 8)
    compare(page.get_by_role("radio", name="Ô tô").click, "S06", "passenger")
    pause("Đổi phương tiện", 5)
    time.click()
    pause("Chọn giờ TP.HCM", 4)
    compare(button("17:00").click, "S06", "passenger", "17:00")
    pause("Mốc gốc 17:00", 8)
    loc('[data-lead-min="15"]').click()
    pause("Đi lúc 17:15", 9)
    loc('[data-lead-min="30"]').click()
    pause("Đi lúc 17:30", 7)
    button("Đặt giờ hẹn đến nơi").click()
    loc("#deadline-time-input").fill("18:00")
    pause("Hẹn 18:00", 5)
    button("Áp dụng giờ hẹn").click()
    pause("So sánh sớm và trễ", 8)
    loc(".sheet-handle-area").click()
    pause("Dòng thời gian", 6)
    loc(".sheet-handle-area").click()
    button("Xóa giờ hẹn").click()
    time.click()
    compare(button("23:50").click, "S06", "passenger", "23:50")
    pause("Qua nửa đêm", 6)
    button("Đặt giờ hẹn đến nơi").click()
    loc("#deadline-time-input").fill("00:15")
    assert loc("#deadline-date-input").input_value() == "2026-12-29"
    pause("Hẹn ngày hôm sau", 4)
    button("Áp dụng giờ hẹn").click()
    pause("Mốc +30 và cảnh báo trễ", 7)
    button("Xóa giờ hẹn").click()
    time.click()
    compare(button("17:00").click, "S06", "passenger", "17:00")
    pause("Trở lại 17:00", 4)
    # Use a separate empty directory. Never delete or edit the trained artifact.
    with TemporaryDirectory() as tmp, patch.object(predictor, "ARTIFACTS", Path(tmp)):
        with page.expect_response("**/api/compare") as hit:
            page.get_by_role("radio", name="Xe máy").click()
        assert hit.value.status == 503 and hit.value.json()["code"] == "BACKEND_UNAVAILABLE"
        loc(".error-card").wait_for()
        assert loc(".compare-row-v2").count() == 0
        pause("Thiếu model, API trả 503", 7)
        page.screenshot(path=OUT/"model-503.png")
    compare(button("Thử lại").click, "S06", "motorcycle", "17:00")
    pause("Khôi phục model và thử lại", 7)
    page.screenshot(path=OUT/"retry.png")
    compare(page.get_by_role("radio", name="Ô tô").click, "S06", "passenger", "17:00")
    loc('[data-lead-min="15"]').click()
    pause("Kết quả mô phỏng S06", 6)
    return events, round(monotonic() - base, 1)


def main():
    if not __debug__ or os.getenv("DK_BACKEND") != "model":
        raise RuntimeError("Require assertions and DK_BACKEND=model")
    OUT.mkdir(parents=True, exist_ok=True)
    server, thread, url = start()
    try:
        with sync_playwright() as pw:
            exe = os.getenv("DK_TEST_CHROMIUM")
            browser = pw.chromium.launch(executable_path=exe, channel=None if exe else "chrome")
            ctx = browser.new_context(viewport=SIZE, locale="vi-VN", has_touch=True,
                                      timezone_id="Asia/Ho_Chi_Minh",
                                      record_video_dir=OUT, record_video_size=SIZE)
            page = ctx.new_page()
            video = page.video
            events, duration = record(page, url)
            ctx.close()
            video.save_as(OUT/"demo.webm")
            video.delete()
            browser.close()
            info = {"events_s": events, "walkthrough_s": duration, "browser": browser.version,
                    "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    "model": predictor.VERSION, "viewport": SIZE, "source": "synthetic"}
            (OUT/"recording.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    with patch.object(contract, "mock_predict", side_effect=AssertionError("Mock forbidden")):
        main()
