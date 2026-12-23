"""Types a marker into every box, clicks every button, and reports whether the page
sent or stored it. Needs: pip install playwright && playwright install chromium
Run from the repository root: python audit/check_privacy.py
Limits: tests this file in one browser, not your extensions, keyboard or the web host."""
import pathlib, re, sys
from playwright.sync_api import sync_playwright

page_file = pathlib.Path(__file__).resolve().parent.parent / "index.html"
src = page_file.read_text(encoding="utf-8")
MARK = "ZZCANARY12345"
patterns = [r"fetch\(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "localStorage",
            "sessionStorage", "indexedDB", r"document\.cookie", "<script[^>]+src=", "<img", "<iframe", "<form"]
static = [p for p in patterns if re.search(p, src)]
requests, errors = [], []
with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context()
    page = context.new_page()
    context.on("request", lambda r: requests.append(r.url))
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_file.as_uri())
    page.evaluate("""() => { for (const d of document.querySelectorAll('details')) d.open = true;
                             for (const e of document.querySelectorAll('[hidden]')) e.hidden = false; }""")
    fill = """m => { const b = [...document.querySelectorAll('textarea, input[type=text], input:not([type])')];
        b.forEach(x => { x.value = m; ['input','change'].forEach(t => x.dispatchEvent(new Event(t, {bubbles:true}))); });
        return b.length; }"""
    filled = page.evaluate(fill, MARK)
    clicked = page.evaluate("""() => { const b = [...document.querySelectorAll('button')];
                                       b.forEach(x => x.click()); return b.length; }""")
    page.evaluate(fill, MARK)          # boxes created or cleared by the first pass
    page.evaluate("() => document.querySelectorAll('button').forEach(x => x.click())")
    record = page.evaluate("""() => { const r = document.getElementById('rec'); if (!r) return false; r.click();
        const t = document.getElementById('rectext'); if (!t) return false; t.nextElementSibling.click(); return true; }""")
    page.wait_for_timeout(1500)
    stored = page.evaluate("() => JSON.stringify([{...localStorage}, {...sessionStorage}, document.cookie, location.href])")
    cookies = context.cookies()
    browser.close()
others = [u for u in requests if u.split("#")[0] != page_file.as_uri()]
print(f"boxes filled: {filled}, buttons clicked: {clicked}")
print("network-capable or storage code found:", static or "none")
print("requests other than the page itself:", others or "none")
print("marker found in storage, cookies or address:", MARK in stored or MARK in str(cookies))
print("record button made and copied:", record)
print("page errors:", errors or "none")
sys.exit(1 if static or others or errors or MARK in stored or MARK in str(cookies) else 0)
