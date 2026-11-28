# Read or replace the Rego of one helpdesk action's baseline policy in the portal (Access Policies -> Advanced (Rego)).
# Env: REGO_ACTION (e.g. helpdesk.get_order), REGO_FILE (path of new Rego to save; if unset, only prints the current Rego).
import os, re
action = os.environ["REGO_ACTION"]; new = os.environ.get("REGO_FILE")
await page.goto("https://app.agntid.ai/policies", wait_until="domcontentloaded")
await page.wait_for_timeout(2500)
await page.locator('tr:has-text("helpdesk") >> text=View Policies').first.click()
await page.wait_for_timeout(2500)
await page.get_by_role("button", name=re.compile(re.escape(action))).first.click()
await page.wait_for_timeout(1800)
await page.get_by_role("tab", name="Advanced (Rego)").click()
await page.wait_for_timeout(1200)
ta = page.locator("textarea").first
cur = await ta.input_value()
if not new:
    print(cur)
else:
    os.makedirs(os.environ.get("REGO_BACKUP_DIR", "private/config"), exist_ok=True)   # the policy being replaced is kept, outside git
    open(os.path.join(os.environ.get("REGO_BACKUP_DIR", "private/config"), f"rego-backup-{action}.rego"), "a").write("\n# ---- backup ----\n" + cur)
    await ta.fill(open(new).read())
    await page.wait_for_timeout(600)
    v = page.get_by_role("button", name="Validate")
    if await v.count():
        await v.first.click(); await page.wait_for_timeout(1800)
    txt = await page.inner_text("body")
    print("validate:", re.findall(r"Rego code is valid|[^\n]*(?:invalid|error|Error|rego_[a-z_]+)[^\n]*", txt)[:4])
    save = page.get_by_role("button", name="Save", exact=True)
    print("save enabled:", await save.is_enabled())
    if await save.is_enabled():
        await save.click(); await page.wait_for_timeout(4500)
        txt = await page.inner_text("body")
        print("after save:", re.findall(r"Runtime sync[^\n]*|Saved[^\n]*|[^\n]*(?:failed|Failed|error|Error)[^\n]*", txt)[:4])
