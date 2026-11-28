# prints a compact view of the current portal page: url, visible text, clickable controls
import re
await page.wait_for_load_state("domcontentloaded")
await page.wait_for_timeout(1200)
print("URL:", page.url)
txt = await page.inner_text("body")
txt = re.sub(r"\n\s*\n+", "\n", txt)
txt = re.sub(r"achr_bt_[A-Za-z0-9]+", "[token]", txt)
print(txt[:5000])
btns = await page.eval_on_selector_all("button, [role=button], [role=tab], a[href]", """els => els.filter(e => e.offsetParent !== null).map(e => (e.tagName==='A' ? 'A:' : 'B:') + (e.innerText||e.getAttribute('aria-label')||e.title||'').trim().replace(/\\s+/g,' ').slice(0,50) + (e.tagName==='A' ? ' -> ' + e.getAttribute('href') : '')).filter(s => s.length > 3)""")
print("CONTROLS:", " | ".join(dict.fromkeys(btns))[:3000])
