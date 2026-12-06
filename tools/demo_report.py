# Demo step: AgntID's own Reporting, the latest issue_refund operations, a denied one beside an allowed one.
# Opens the newest DENY, then the newest ALLOW (left open), and prints the task text AgntID checked for each (Timeline tab).
# Runs in the signed-in portal tab via tools/pw.py.
import re

def op(t):   # one operation row of the table (an opened row adds a detail row without a decision badge)
    d = re.search(r"\b(ALLOW|DENY)\b", t)
    if not d or "issue_refund" not in t:          # the table may be read before the tool filter has applied
        return None
    st = re.search(r"\b(intent|policy|upstream)\b · ([A-Za-z_]{6,})", t); ts = re.search(r"\d\d:\d\d:\d\d", t)
    return d.group(1), (st.group(1) + " · " + st.group(2)) if st else "", ts.group(0) if ts else "--:--:--"

await page.bring_to_front()
await page.goto("https://app.agntid.ai/reporting", wait_until="domcontentloaded")
await page.wait_for_timeout(2500)
await page.locator('input[placeholder*="Filter by tool"]').fill("issue_refund")
rows = page.locator("tbody tr")
last = None
for _ in range(15):                               # wait until the filtered table stops changing (it first redraws rows opened last time)
    await page.wait_for_timeout(1000)
    snap = (await rows.all_inner_texts())[:12]
    if snap and snap == last:
        break
    last = snap
ops = [(i, op(re.sub(r"\s+", " ", await rows.nth(i).inner_text()))) for i in range(min(await rows.count(), 30))]
ops = [(i, o) for i, o in ops if o]
print("  AgntID Reporting, helpdesk.issue_refund, newest first (UTC)")
for _, (d, st, ts) in ops[:4]:
    print(f"  {ts}  {d:5s}  {st}")
async def show(row):   # open a row's detail and wait for its Intent Check; click again only if it did not open
    det = row.locator("xpath=following-sibling::tr[1]")              # an opened row's detail, with its Timeline tab
    for _ in range(3):
        if not (await det.count() and "Timeline" in await det.inner_text()):
            await row.click()
        try:
            await det.filter(has_text="Intent Check").wait_for(timeout=6000)
            return det
        except Exception:                                             # a redraw swallowed the click, or the detail is slow
            pass
    raise SystemExit(1)                                               # ./demo prints the fallback line

deny = next((x for x in ops if x[1][0] == "DENY"), None)
allow = next((x for x in ops if x[1][0] == "ALLOW"), None)
for k, x in enumerate((deny, allow)):
    if x is None:
        continue
    i, (d, st, ts) = x
    row = rows.filter(has_text=ts).filter(has_text=re.compile(d)).first   # by its own time and decision, not by position
    det = await show(row)
    detail = re.sub(r"\s+", " ", await det.inner_text())
    m = re.search(r"Intent Check \S+ \w+ Intent v2 pipeline \S+ contextual (?:confidence (\d+%) )?(.*?) Intercept ", detail)
    print(f"\n  opened {d} {ts}: task AgntID checked: \"{m.group(2) if m else '?'}\"" + (f" (confidence {m.group(1)})" if m and m.group(1) else ""))
    if k == 0:
        await page.wait_for_timeout(6000)        # the presenter talks over the denied row, then it closes; the allowed row stays open
        await row.click()
        await page.wait_for_timeout(600)
