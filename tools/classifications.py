# Dump the Action Classifications table (Access Control -> Advanced) as JSON rows.
import json, os, sys
RUNTIME = os.environ["AGNTID_RUNTIME_ID"]   # the runtime's ID, from the portal's Runtimes page
await page.goto("https://app.agntid.ai/advanced?runtimeId=" + RUNTIME + "&mcpTab=discovered", wait_until="domcontentloaded")
await page.wait_for_timeout(3000)
await page.get_by_role("button", name="Refresh", exact=True).click()
await page.wait_for_timeout(2500)
for name in ("HELPDESK Service", "demo 6 actions", "INTENTDEMO Service"):
    b = page.get_by_role("button", name=name)
    if await b.count():
        await b.first.click(); await page.wait_for_timeout(900)
rows = await page.evaluate("""() => Array.from(document.querySelectorAll('table')).flatMap(t => {
  const head = Array.from(t.querySelectorAll('thead th')).map(h => h.innerText.trim());
  // the nearest preceding group button names the server
  let server = ''; let el = t; while (el && !server) { el = el.previousElementSibling || el.parentElement; if (el && el.querySelector && el.matches('button, div') ) { const b = el.matches('button') ? el : el.querySelector(':scope > button'); if (b && /actions/.test(b.innerText)) server = b.innerText.split('\\n')[0]; } if (el === document.body) break; }
  return Array.from(t.querySelectorAll('tbody tr')).map(r => {
    const c = Array.from(r.querySelectorAll('td')).map(d => Array.from(d.querySelectorAll('span,div,button')).filter(x => x.children.length === 0 && x.innerText.trim()).map(x => x.innerText.trim()));
    const flat = Array.from(r.querySelectorAll('td')).map(d => d.innerText.trim());
    const o = {server}; head.forEach((h, i) => { o[h || ('col' + i)] = (h === 'Effects' && c[i] && c[i].length) ? c[i] : flat[i]; });
    return o;
  });
})""")

rows = [{k: v for k, v in r.items() if k not in ("Select", "View Details", "col0")} for r in rows if r.get("Action")]
print(json.dumps(rows, indent=1))
