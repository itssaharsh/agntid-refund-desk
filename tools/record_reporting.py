# Record AgntID's Reporting page while the refused call and then the allowed call are opened.
# Frames are clipped to the main content, so the sidebar with the account name is never captured.
import json, re, time
OUT = "video/work/rec"
await page.goto("https://app.agntid.ai/reporting", wait_until="domcontentloaded")
await page.wait_for_timeout(2500)
cdp = await ctx.new_cdp_session(page)
await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1856, "height": 1000, "deviceScaleFactor": 1, "mobile": False})
frames = []
state = {"t0": None}
async def shoot(seconds):
    end = time.time() + seconds
    while time.time() < end:
        name = f"{OUT}/f{len(frames):04d}.png"
        await page.screenshot(path=name, clip=CLIP)
        now = time.time()
        if state["t0"] is None: state["t0"] = now
        frames.append((name, now - state["t0"]))
try:
    await page.locator('input[placeholder*="Filter by tool"]').fill("issue_refund")
    rows = page.locator("tbody tr")
    for _ in range(14):
        await page.wait_for_timeout(1500)
        if await rows.count(): break
    n = await rows.count()
    idx = [i for i in range(n) if re.search(r"06:14:4[0-9]", await rows.nth(i).inner_text())]
    print("rows", n, "match", idx)
    allow, deny = rows.nth(idx[0]), rows.nth(idx[-1])
    await allow.evaluate("e => e.scrollIntoView({block: 'start'})"); await page.wait_for_timeout(800)
    await page.evaluate("window.scrollBy(0, -70)"); await page.wait_for_timeout(500)
    mb = await page.locator("main").first.bounding_box()
    CLIP = {"x": mb["x"], "y": 0, "width": min(mb["width"], 1856 - mb["x"]), "height": 1000}
    print("clip", CLIP)
    await shoot(2.0)
    await deny.click(); await shoot(4.5)          # the refused call: its task is shown under Intent Check
    await deny.click(); await shoot(0.8)
    await allow.click(); await shoot(5.5)         # the allowed call: the task the caller wrote
    await allow.click(); await page.wait_for_timeout(500)
finally:
    await cdp.send("Emulation.clearDeviceMetricsOverride")
json.dump({"clip": CLIP, "frames": frames}, open(f"{OUT}/frames.json", "w"))
print(len(frames), "frames over", round(frames[-1][1], 1), "s")
