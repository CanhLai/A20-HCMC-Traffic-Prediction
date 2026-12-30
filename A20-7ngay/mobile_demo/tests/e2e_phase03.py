"""Extra model-mode checks, also run by e2e_model.py in the Linux CI job."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tv2_ai import predictor

VIEWPORTS = [(360, 800), (390, 844), (430, 932), (1366, 768)]

# Bounding boxes alone pass for buttons hidden behind other panels.
MEASURE = """() => {
  const get = s => document.querySelector(s);
  const hit = e => {
    const r = e.getBoundingClientRect();
    return r.left >= 0 && r.top >= 0 && r.right <= innerWidth+1 && r.bottom <= innerHeight+1 &&
      e.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
  };
  const pane = get('.sheet-scroll'), rect = pane.getBoundingClientRect();
  const all = selector => [...document.querySelectorAll(selector)];
  const controls = all('.dk-pin, .map-fab-fit, .map-tile-reload, #result-scenario-select, .toolbar-chip, .toolbar-chip-clear, .quick-toolbar button[role=radio]');
  const rows = all('.compare-row-v2');
  return {width:innerWidth, height:innerHeight,
    overflow:document.documentElement.scrollWidth > innerWidth || pane.scrollWidth > pane.clientWidth+1,
    pins:all('.dk-pin').filter(hit).length,
    blocked:controls.filter(e=>!hit(e)).map(e=>e.className),
    rows:rows.filter(e=>hit(e) && e.getBoundingClientRect().bottom <= rect.bottom+1).length,
    scope:hit(get('.model-scope')), tilesFailed:!!get('.map-tile-notice')};
}"""


async def audit_phase03(page, url, out):
    page.set_default_timeout(15000)
    await page.clock.install(time="2026-12-31T00:00:00Z")
    hits = []
    tiles = []
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: hits.append(r.post_data_json) if r.url.endswith("/api/compare") else None)

    async def no_tiles(route):
        tiles.append(route.request.url)
        await route.abort("failed")

    await page.route("https://fonts.googleapis.com/**", lambda r: r.abort())
    await page.route("https://tile.openstreetmap.org/**", no_tiles)
    loc = page.locator
    button = lambda name: page.get_by_role("button", name=name, exact=True)
    select = loc("#result-scenario-select")
    retry = button("Thử lại")
    stack = loc(".results-stack")
    card = loc(".error-card[role=alert]")
    result = {"layouts": [], "errors": {}}

    async def ready(sid):
        await loc(f'.results-stack[data-scenario-id="{sid}"][data-source="synthetic"]').wait_for()
        await loc(".update-loading-bar").wait_for(state="hidden")
        assert await loc(".compare-row-v2").count() == 3

    async def rejected(tag):
        await card.wait_for()
        assert not await stack.count() and not await loc(".compare-row-v2").count()
        assert not await loc(".leaflet-overlay-pane path").count()
        assert await retry.is_visible() and not await button("Mở tuyến mẫu").count()
        message = await card.inner_text()
        assert "private-sentinel" not in message and "API định tuyến" not in message
        result["errors"][tag] = message.splitlines()[0]

    # No backend inference from an unavailable/partial startup.
    for endpoint in ("capabilities", "demo-routes"):
        await page.route("**/api/" + endpoint, lambda r: r.abort(), times=1)
        await page.goto(url, wait_until="domcontentloaded")
        await card.wait_for()
        assert not await loc("#demo-scenario-select").count() and not hits
        await retry.click()
        await loc(".model-scope").wait_for()
    result["boot_retry"] = True
    await loc(".map-tile-notice").wait_for()
    async with page.expect_request("https://tile.openstreetmap.org/**"):
        await button("Tải lại bản đồ").click()
    await loc(".map-tile-notice").wait_for()
    await loc("#demo-scenario-select").select_option("S06")
    await ready("S06")
    await page.get_by_role("radio", name="Ô tô").click()
    await loc('[data-committed-mode="passenger"]').wait_for()
    clock = loc(".toolbar-chip").first
    count = len(hits)
    await clock.focus()
    await page.keyboard.press("Enter")
    await loc("#dialog-time-input").fill("11:30")
    await page.keyboard.press("Escape")
    await loc("#dialog-time-input").wait_for(state="hidden")
    assert len(hits) == count and await clock.evaluate("e=>document.activeElement===e")
    result["keyboard_escape"] = True
    await clock.click()
    await button("23:50").click()
    await loc('[data-lead-min="30"] .compare-clock').filter(has_text="00:20").wait_for()
    count = len(hits)
    await button("Đặt giờ hẹn đến nơi").click()
    await loc("#deadline-time-input").fill("00:15")
    assert await loc("#deadline-date-input").input_value() == "2027-01-01"
    await button("Áp dụng giờ hẹn").click()
    await loc('[data-lead-min="30"]').click()
    assert "Trễ" in await loc(".hero-answer").inner_text()
    assert len(hits) == count
    for width, height in VIEWPORTS:
        await page.set_viewport_size({"width": width, "height": height})
        await loc(".sheet-scroll").evaluate("e=>e.scrollTop=0")
        await page.wait_for_timeout(550)  # wait through the sheet/Leaflet transitions
        metrics = await page.evaluate(MEASURE)
        assert metrics["scope"] and metrics["tilesFailed"] and not metrics["overflow"], metrics
        assert not metrics["blocked"] and metrics["pins"] == 2 and metrics["rows"] == 3, metrics
        result["layouts"].append(metrics)
        if width == 360:
            await page.screenshot(path=out/"year-end.png")
    assert tiles
    # +25 minutes lies on the same scale as the actual bars, excluding text columns.
    track = await loc(".timeline-track").first.bounding_box()
    line = await loc(".timeline-deadline-line").bounding_box()
    bars = await loc(".timeline-bar").evaluate_all("es=>es.map(e=>e.getBoundingClientRect().right)")
    assert track["x"] < line["x"] < track["x"] + track["width"]
    assert bars[0] < line["x"] < bars[2]
    result["timeline_year_end"] = True
    await button("Sửa điểm đi và điểm đến").click()
    for target in ("đi A", "đến B"):
        await button("Chọn hoặc sửa điểm " + target).click()
        await loc("#place-search-input").wait_for()
        await page.keyboard.press("Escape")
    assert await button("Tuyến mẫu chỉ hỗ trợ một chiều").is_disabled()
    await button("Thu gọn thanh sửa").click()
    await select.select_option("S01")
    await ready("S01")
    await loc('.dk-pin-icon[title*="Chợ Bến Thành"]').wait_for()
    await loc('.dk-pin-icon[title*="Dinh Độc Lập"]').wait_for()
    await button("Xóa giờ hẹn").click()
    result["editor_and_titles"] = True

    for status in (401, 403, 500, 503):
        await page.route("**/api/compare", lambda r: r.fulfill(
            status=status, json={"detail": "private-sentinel"}), times=1)
        await select.select_option("S02")
        await rejected(str(status))
        await retry.click()
        await ready("S02")
        await select.select_option("S01")
        await ready("S01")
    await page.context.set_offline(True)
    try:
        await select.select_option("S06")
        await rejected("offline")
    finally:
        await page.context.set_offline(False)
    await retry.click()
    await ready("S06")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"metadata.json").write_bytes((predictor.ARTIFACTS/"metadata.json").read_bytes())
        (root/"tree.json").write_bytes(b"bad")
        with patch.object(predictor, "ARTIFACTS", root):
            async with page.expect_response("**/api/compare") as response:
                await select.select_option("S03")
            failed = await response.value
            assert failed.status == 503 and (await failed.json())["code"] == "BACKEND_UNAVAILABLE"
            await rejected("corrupt")
    await retry.click()
    await ready("S03")
    # Rejected drag keeps the old snapshot, an accepted one retires the route.
    count = len(hits)
    pin = loc('.dk-pin--a')
    a = await pin.bounding_box()
    b = await loc('.dk-pin--b').bounding_box()
    lat = await pin.get_attribute("data-lat")
    for x, y, notice in [(b["x"], b["y"], "30 m"), (a["x"]-42, a["y"]+20, "Đã dời")]:
        await pin.hover()
        await page.mouse.down()
        await page.mouse.move(x+17, y+17, steps=10)
        await page.mouse.up()
        await loc(".inline-notice").filter(has_text=notice).wait_for()
        if notice == "30 m":
            assert await pin.get_attribute("data-lat") == lat
            await ready("S03")
    assert not await stack.count() and not await loc(".leaflet-overlay-pane path").count()
    assert not await button("So sánh giờ đi").count() and len(hits) == count
    result["custom_pin_no_prediction"] = True
    await page.reload(wait_until="domcontentloaded")
    await loc("#demo-scenario-select").wait_for()
    assert not await loc(".dk-pin, .results-stack, .error-card").count()
    assert all(r["input_type"] == "sample" and "scenario_id" in r for r in hits)
    assert not errors, errors
    result["reload"] = True
    return result
