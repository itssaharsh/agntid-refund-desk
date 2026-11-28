# Capture the Reporting rows for batch M (the pinned rule on issue_refund, 08:17:43 to 08:18:11 UTC):
# three refunds on tasks opened by the application (allowed) and three on tasks a model-style caller
# opened itself (denied at policy), then the detail of the restated-task refusal (case M11, 08:18:11).
import re
await page.goto("https://app.agntid.ai/reporting", wait_until="domcontentloaded")
await page.wait_for_timeout(3000)
cdp = await ctx.new_cdp_session(page)
await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1900, "height": 1700, "deviceScaleFactor": 1.5, "mobile": False})
try:
    await page.locator('input[placeholder*="Filter by tool"]').fill("issue_refund")
    rows = page.locator("tbody tr")
    for _ in range(14):
        await page.wait_for_timeout(1500)
        if await rows.count(): break
    n = await rows.count()
    texts = [await rows.nth(i).inner_text() for i in range(n)]
    idx = [i for i, t in enumerate(texts) if re.search(r"08:17:4[3-9]|08:17:5[0-9]|08:18:0[0-9]|08:18:1[0-2]", t)]
    print("rows", n, "match", idx)
    for i in idx: print("  ", " | ".join(x for x in texts[i].split("\n") if x)[:200])
    a, b = rows.nth(idx[0]), rows.nth(idx[-1])
    await a.evaluate("e => e.scrollIntoView({block: 'start'})"); await page.wait_for_timeout(700)
    ba, bb = await a.bounding_box(), await b.bounding_box()
    await page.screenshot(path="evidence/reporting-after-rule-rows.png", clip={"x": ba["x"], "y": ba["y"], "width": ba["width"], "height": bb["y"] + bb["height"] - ba["y"]})
    print("rows shot:", round(ba["width"]), round(bb["y"] + bb["height"] - ba["y"]))
    j = [i for i in idx if re.search(r"08:18:1[0-2]", texts[i])][0]
    r = rows.nth(j)
    await r.click(); await page.wait_for_timeout(2500)
    await r.evaluate("e => e.scrollIntoView({block: 'start'})"); await page.wait_for_timeout(700)
    box = await r.bounding_box()
    await page.screenshot(path="evidence/reporting-after-rule-detail.png", clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": 560})
    txt = await page.inner_text("body")
    k = txt.find("Policy denied")
    print("detail text near 'Policy denied':", txt[max(0, k - 200):k + 300].replace("\n", " | ") if k >= 0 else "NOT FOUND")
    await r.click(); await page.wait_for_timeout(1000)
finally:
    await cdp.send("Emulation.clearDeviceMetricsOverride")
