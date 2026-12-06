# Switch the runtime's protection profile in the portal: PROFILE is one of "Broad access" (Low),
# "Read and lower-risk writes" (Medium), "Read-only" (High). Reads the target from tools/.profile.
import os, re, pathlib
RUNTIME = os.environ["AGNTID_RUNTIME_ID"]   # the runtime's ID, from the portal's Runtimes page
target, reason = pathlib.Path("tools/.profile").read_text().strip().split("|", 1)
await page.goto("https://app.agntid.ai/runtimes/" + RUNTIME + "", wait_until="domcontentloaded")
await page.wait_for_timeout(2500)
await page.get_by_role("button", name=re.compile("Protection Profile")).first.click()
await page.wait_for_timeout(1500)
await page.locator("[role=dialog]").get_by_text({"Broad access": "Low", "Read and lower-risk writes": "Medium", "Read-only": "High"}[target], exact=True).click()   # the radio itself does not take clicks
await page.wait_for_timeout(700)
await page.locator("textarea").first.fill(reason)
await page.get_by_role("button", name="Apply and Mark Reviewed").click()
await page.wait_for_timeout(7000)
txt = await page.inner_text("body")
print(re.findall(r"Current: (?:Low|Medium|High)", txt)[:1], re.findall(r"Current access[^\n]*", txt)[:1])
