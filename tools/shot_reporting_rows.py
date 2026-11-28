# Capture the Reporting rows for the refused-then-paid refund (case T20, 06:14:44 and 06:14:49 UTC),
# with the header and the Timestamp column, first collapsed and then with each row's detail open.
import re
await page.goto("https://app.agntid.ai/reporting", wait_until="domcontentloaded")
await page.wait_for_timeout(3000)
cdp = await ctx.new_cdp_session(page)
await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1900, "height": 1500, "deviceScaleFactor": 1.5, "mobile": False})
try:
    await page.locator('input[placeholder*="Filter by tool"]').fill("issue_refund")
    rows = page.locator("tbody tr")
    for _ in range(14):
        await page.wait_for_timeout(1500)
        if await rows.count(): break
    n = await rows.count()
    idx = [i for i in range(n) if re.search(r"06:14:4[0-9]", await rows.nth(i).inner_text())]
    print("rows", n, "match", idx)
    head = page.locator("thead").first
    a, b = rows.nth(idx[0]), rows.nth(idx[-1])
    await a.scroll_into_view_if_needed(); await page.wait_for_timeout(500)
    ba, bb = await a.bounding_box(), await b.bounding_box()
    await page.screenshot(path="evidence/reporting-two-rows.png", clip={"x": ba["x"], "y": ba["y"], "width": ba["width"], "height": bb["y"] + bb["height"] - ba["y"]})
    print("two rows:", round(ba["width"]), round(bb["y"] + bb["height"] - ba["y"]))
    for name, i in (("allow", idx[0]), ("deny", idx[-1])):
        r = rows.nth(i)
        await r.click(); await page.wait_for_timeout(2500)
        await r.evaluate("e => e.scrollIntoView({block: 'start'})"); await page.wait_for_timeout(700)
        box = await r.bounding_box()
        await page.screenshot(path=f"evidence/reporting-{name}-detail.png", clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": 520})
        txt = await page.inner_text("body")
        m = re.search(r"Intent Check\n[^\n]*\n[^\n]*\n[^\n]*\n[^\n]*\n[^\n]*\n(?:[^\n]*\n)?([^\n]{20,})", txt)
        print(name, "detail saved; prompt shown:", m.group(1)[:90] if m else "?")
        await r.click(); await page.wait_for_timeout(1200)
finally:
    await cdp.send("Emulation.clearDeviceMetricsOverride")
