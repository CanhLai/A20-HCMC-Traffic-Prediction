"""Run after build + training. Positive cases use real local HTTP, no intercepted JSON."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mobile_demo.tests.test_model import start
from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai import predictor
from tv2_ai.guards import read_json

OUT = Path(os.getenv("DK_EVIDENCE", ROOT/"reports/private/model-e2e"))


def duration(seconds):
    if seconds == 0:
        return "0 phút"
    if seconds < 60:
        return "<1 phút"
    minutes = int(seconds/60 + .5)
    if minutes < 60:
        return f"{minutes} phút"
    h, m = divmod(minutes, 60)
    return f"{h} giờ" + (f" {m} phút" if m else "")


async def audit(page, url, report):
    queries = []
    page.on("request", lambda r: queries.append(r.post_data_json) if r.url.endswith("/api/compare") else None)
    page.set_default_timeout(30000)
    await page.clock.install(time="2026-12-28T00:00:00Z")
    await page.goto(url, wait_until="domcontentloaded")
    loc = page.locator
    stack = loc(".results-stack")
    btn = lambda name: page.get_by_role("button", name=name, exact=True)
    radio = lambda name: page.get_by_role("radio", name=name, exact=True)
    await loc(".model-scope").wait_for()
    assert (await (await page.request.get(url+"/api/capabilities")).json())["backend"] == "model"

    async def check(action, sid, mode):
        async with page.expect_response("**/api/compare") as info:
            await action
        response = await info.value
        data = await response.json()
        assert response.status == 200, data
        payload = response.request.post_data_json
        assert set(payload) == {"input_type", "mode", "scenario_id", "as_of"}
        assert payload["mode"] == mode and payload["scenario_id"] == sid
        raw = read_json(ROOT/f"sample/generated_10/{sid}.json")
        expected = dk.predict(build_request(raw, mode=mode, as_of=payload["as_of"]))
        assert data["dk72_response"] == expected and expected["source"] == "synthetic"
        assert [r["lead_min"] for r in expected["results"]] == [0, 15, 30]
        await loc(f'.results-stack[data-scenario-id="{sid}"][data-committed-mode="{mode}"][data-source="synthetic"]').wait_for()
        await loc(".update-loading-bar").wait_for(state="hidden")
        assert await loc("#result-scenario-select").input_value() == sid
        assert "synthetic" in await loc(".source-pill").inner_text()
        rows = loc(".compare-row-v2")
        assert await rows.count() == 3
        for i, row in enumerate(expected["results"]):
            item = rows.nth(i)
            assert await item.get_attribute("data-lead-min") == str(row["lead_min"])
            assert (await item.locator(".compare-cell-arrive").inner_text()).startswith(row["arrive_at"][11:16])
            assert await item.locator(".compare-cell-heavy").inner_text() == duration(row["heavy_s"])
            assert await item.locator(":scope > .compare-cell-num").first.inner_text() == duration(row["travel_s"])
        report["cases"].append(dict(request=payload, results=expected["results"]))

    async def depart(hhmm):
        await loc(".toolbar-chip").first.click()
        await btn(hhmm).click()

    async def layout(w, h):
        await page.set_viewport_size({"width": w, "height": h})
        await loc(".sheet-scroll").evaluate("e => e.scrollTop = 0")
        await page.wait_for_timeout(700)
        metrics = await page.evaluate("""() => {
          const rect = s=>document.querySelector(s).getBoundingClientRect();
          const note=rect('.model-scope'), pane=rect('.sheet-scroll');
          return {width:innerWidth, overflow:document.documentElement.scrollWidth>innerWidth+1,
            warning:note.top>=0 && note.bottom<=innerHeight && note.bottom<=pane.top+1,
            visible:[...document.querySelectorAll('.compare-row-v2')].map(e=>{
              const r=e.getBoundingClientRect();return r.top>=pane.top-1 && r.bottom<=pane.bottom+1})}
        }""")
        print("layout", metrics, flush=True)
        assert metrics["warning"] and not metrics["overflow"] and all(metrics["visible"])
        report["layouts"].append(metrics)
        await page.screenshot(path=OUT/f"model-{w}.png")

    await check(loc("#demo-scenario-select").select_option("S01"), "S01", "motorcycle")
    await check(depart("17:00"), "S01", "motorcycle")
    for i in range(1, 11):
        sid = f"S{i:02}"
        if i != 1:
            await check(loc("#result-scenario-select").select_option(sid), sid, "motorcycle")
        await check(radio("Ô tô").click(), sid, "passenger")
        if sid == "S06":
            await loc('[data-lead-min="15"]').click()
            for w, h in [(390, 844), (360, 800), (430, 932), (1366, 768)]:
                await layout(w, h)
            await page.set_viewport_size(dict(width=390, height=844))
        if i < 10:
            await check(radio("Xe máy").click(), sid, "motorcycle")

    # Delay only the delivery of a genuine response, then cancel or replace the request.
    async def race(change, next_action):
        ready, release, done = asyncio.Event(), asyncio.Event(), asyncio.Event()
        async def hold(route):
            actual = await route.fetch()
            ready.set()
            await release.wait()
            try:
                await route.fulfill(response=actual)
            finally:
                done.set()
        await page.route("**/api/compare", hold, times=1)
        await change
        await asyncio.wait_for(ready.wait(), 10)
        try:
            await loc(".update-cancel-btn").wait_for()
            assert await stack.get_attribute("data-scenario-id") == "S10"
            assert await stack.get_attribute("data-committed-mode") == "passenger"
            await next_action
        finally:
            release.set()
        await asyncio.wait_for(done.wait(), 10)
        await page.wait_for_timeout(300)

    await race(radio("Xe máy").click(), loc(".update-cancel-btn").click())
    assert await stack.get_attribute("data-committed-mode") == "passenger"
    await race(loc("#result-scenario-select").select_option("S03"),
               check(loc("#result-scenario-select").select_option("S01"), "S01", "passenger"))
    assert await stack.get_attribute("data-scenario-id") == "S01"
    assert await loc("#result-scenario-select").input_value() == "S01"
    report["races"] = "PASS"
    await check(depart("23:50"), "S01", "passenger")
    n = len(queries)
    await btn("Đặt giờ hẹn đến nơi").click()
    await loc("#deadline-time-input").fill("00:15")
    assert await loc("#deadline-date-input").input_value() == "2026-12-29"
    await btn("Áp dụng giờ hẹn").click()
    await loc('[data-lead-min="30"]').click()
    assert "Trễ" in await loc(".hero-answer").inner_text()
    assert len(queries) == n
    await page.screenshot(path=OUT/"midnight.png")
    report["overnight_deadline"] = "PASS"

    async def fail():
        await loc("#result-scenario-select").select_option("S02")
        await loc(".error-card").wait_for()
        assert await stack.count() == 0
        assert await loc(".compare-row-v2").count() == 0
        return await loc(".error-title").inner_text()

    with TemporaryDirectory() as empty, patch.object(predictor, "ARTIFACTS", Path(empty)):
        report["missing_model"] = await fail()
        assert "mô hình AI" in report["missing_model"]
        await page.screenshot(path=OUT/"missing.png")
    await check(btn("Thử lại").click(), "S02", "passenger")
    for kind in ("no_route", "server500", "disconnected", "wrong_source"):
        async def negative(route):
            if kind == "disconnected":
                await route.abort()
            elif kind == "wrong_source":
                data = await (await route.fetch()).json()
                data["dk72_response"]["source"] = "mock"
                await route.fulfill(json=data)
            else:
                status, code = (422, "NO_ROUTE_FOR_MODE") if kind == "no_route" else (500, "SERVER_ERROR")
                await route.fulfill(status=status, json={"code": code})
        await page.route("**/api/compare", negative, times=1)
        await loc("#result-scenario-select").select_option("S03")
        await loc(".error-card").wait_for()
        assert await stack.count() == 0
        report[kind] = await loc(".error-title").inner_text()
        await btn("Quay lại chọn tuyến mô phỏng").click()
        await check(loc("#demo-scenario-select").select_option("S02"), "S02", queries[-1]["mode"])


async def main():
    if not __debug__ or os.getenv("DK_BACKEND") != "model":
        raise RuntimeError("Require assertions and DK_BACKEND=model")
    OUT.mkdir(parents=True, exist_ok=True)
    metadata = read_json(predictor.ARTIFACTS/"metadata.json")
    report = dict(backend="model", source="synthetic", cases=[], layouts=[],
                  commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  model=metadata["model_version"], sha256=metadata["artifact_sha256"])
    srv, thread, url = start()
    try:
        async with async_playwright() as pw:
            exe = os.getenv("DK_TEST_CHROMIUM")
            browser = await pw.chromium.launch(executable_path=exe, channel=None if exe else "chrome")
            page = await browser.new_page(viewport=dict(width=390, height=844), has_touch=True,
                                          timezone_id="Asia/Ho_Chi_Minh", locale="vi-VN")
            await audit(page, url, report)
            await browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join()
    (OUT/"model-e2e.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PASS DK_BACKEND=model", report["commit"], report["sha256"], len(report["cases"]))


if __name__ == "__main__":
    with patch.object(dk, "mock_predict", side_effect=AssertionError("Mock forbidden")):
        asyncio.run(main())
