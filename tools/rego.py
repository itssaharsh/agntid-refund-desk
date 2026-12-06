# Read or replace the Rego of one helpdesk action's baseline policy in the portal (Access Policies -> Advanced (Rego)).
# Env: REGO_ACTION (e.g. helpdesk.get_order), REGO_FILE (path of new Rego to save; if unset, only prints the current Rego).
import os, re
action = os.environ["REGO_ACTION"]; new = os.environ.get("REGO_FILE")
await page.goto("https://app.agntid.ai/policies", wait_until="domcontentloaded")
# The page lists one helpdesk per runtime: take the row under this runtime's heading, once it has rendered.
rt = os.environ["AGNTID_RUNTIME_ID"][:8]
await page.get_by_text("Runtime (" + rt).first.wait_for(timeout=20000)
await page.locator('tr:has-text("helpdesk") >> text=View Policies').last.wait_for(timeout=20000)
await page.wait_for_timeout(500)
i = await page.evaluate('''rt => { const rows = [...document.querySelectorAll("tr")].filter(r => r.innerText.includes("helpdesk") && r.innerText.includes("View Policies"));
  const head = [...document.querySelectorAll("main *")].find(e => e.children.length === 0 && e.textContent.includes("Runtime (" + rt));
  return rows.findIndex(r => head && (head.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING)); }''', rt)
assert i >= 0, "no helpdesk row under runtime " + rt
await page.locator('tr:has-text("helpdesk") >> text=View Policies').nth(i).click()
await page.wait_for_timeout(2500)
await page.get_by_role("button", name=re.compile(re.escape(action))).first.click()
await page.wait_for_timeout(1800)
await page.get_by_role("tab", name="Advanced (Rego)").click()
await page.wait_for_timeout(1200)
ta = page.locator("textarea").first
cur = await ta.input_value()
if not new:
    print(cur)
elif cur.strip() == open(new).read().strip():
    print("after save: ['already saved, nothing to change']")       # the portal keeps Save disabled when nothing changed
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
        await save.click(); await page.wait_for_timeout(1500)
        try:                                              # the portal can take a minute to save; wait until it has
            await page.get_by_role("button", name=re.compile("Saving")).wait_for(state="detached", timeout=60000)
        except Exception:
            print("after save: ['portal still saving after 60 s']")
        await page.wait_for_timeout(800)
        txt = await page.inner_text("body")
        print("after save:", re.findall(r"Runtime sync[^\n]*|Saved[^\n]*|[^\n]*(?:failed|Failed|error|Error)[^\n]*", txt)[:4])
# Leave the rule's conditions on screen (the demo talks over them while the runtime loads the policy):
# measure the wrapped text above them in a hidden copy of the editor, then scroll the panel there.
await ta.evaluate("""t => { const i = t.value.indexOf('rule_r_000 {'); if (i < 0) return;
    const cs = getComputedStyle(t), m = document.createElement('div');
    for (const k of ['fontFamily', 'fontSize', 'lineHeight', 'letterSpacing', 'padding', 'borderWidth', 'borderStyle', 'tabSize']) m.style[k] = cs[k];
    Object.assign(m.style, {boxSizing: 'border-box', width: t.offsetWidth + 'px', whiteSpace: 'pre-wrap', overflowWrap: 'break-word', position: 'absolute', visibility: 'hidden'});
    m.textContent = t.value.slice(0, i); document.body.appendChild(m); const h = m.offsetHeight - parseFloat(cs.paddingBottom || 0); m.remove();
    let p = t.parentElement; while (p && !(p.scrollHeight > p.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(p).overflowY))) p = p.parentElement;
    if (p) p.scrollTop += t.getBoundingClientRect().top - p.getBoundingClientRect().top + h - 24; }""")
