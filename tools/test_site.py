import asyncio, json, subprocess, sys, time, urllib.parse
from playwright.async_api import async_playwright

PORT = 8811
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(__import__("pathlib").Path(__file__).resolve().parent.parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []

def check(cond, label):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond: fails.append(label)

async def page_for(br, locale, geo=True):
    ctx = await br.new_context(locale=locale, viewport={"width": 390, "height": 844},
                               geolocation={"latitude": -3.6168, "longitude": -38.7303, "accuracy": 9} if geo else None,
                               permissions=["geolocation"] if geo else [])
    pings = []
    async def on_ntfy(route):
        r = route.request
        q = urllib.parse.parse_qs(urllib.parse.urlparse(r.url).query)
        pings.append({"title": q.get("title", [""])[0], "click": q.get("click", [""])[0], "body": r.post_data})
        await route.fulfill(status=200, body="{}", headers={"Access-Control-Allow-Origin": "*"})
    await ctx.route("https://ntfy.sh/**", on_ntfy)
    await ctx.route("https://wa.me/**", lambda route: route.fulfill(status=200, body="wa"))
    p = await ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    return ctx, p, pings, errs

async def main():
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        # 1. B2 in Portuguese, WhatsApp with location
        ctx, p, pings, errs = await page_for(br, "pt-BR")
        await p.goto(f"http://localhost:{PORT}/B2/")
        await p.wait_for_timeout(400)
        check((await p.text_content("#h1")) == "Você achou minha prancha", "PT heading on B2")
        check("Soar SLS" in (await p.text_content("#item")), "B2 shows board name")
        check(any(x["title"] == "B2 scanned" for x in pings), "scan alert sent on open")
        await p.screenshot(path="shot-B2-pt.png", full_page=True)
        async with p.expect_navigation():
            await p.click("#btnWa")
        check(p.url.startswith("https://wa.me/13363378532?text="), "WhatsApp opens with message")
        txt = urllib.parse.unquote(p.url.split("text=")[1])
        check("-3.61680,-38.73030" in txt and "Soar SLS" in txt, "WhatsApp message has board + map link")
        check(any("shared location" in x["title"] and "maps.google.com" in x["click"] for x in pings), "location alert with map click link")
        check(not errs, "no page errors (B2)")
        await ctx.close()
        # 2. Reload within 10 min does not re-alert
        ctx, p, pings, errs = await page_for(br, "en-US")
        await p.goto(f"http://localhost:{PORT}/B1/"); await p.wait_for_timeout(300)
        await p.reload(); await p.wait_for_timeout(300)
        check(sum(1 for x in pings if x["title"] == "B1 scanned") == 1, "one scan alert per visit, not per reload")
        check((await p.text_content("#h1")) == "You found my board", "EN heading")
        # 3. Anonymous message form with location
        await p.fill("#msg", "Found it at the north end of the beach")
        await p.fill("#reply", "Instagram @finder")
        await p.check("#withLoc")
        await p.click("#btnSend"); await p.wait_for_timeout(600)
        m = [x for x in pings if "message from finder" in x["title"]]
        check(len(m) == 1 and "north end" in m[0]["body"] and "@finder" in m[0]["body"] and "maps.google.com" in m[0]["body"], "message form delivers text, reply contact and location")
        check("Sent" in (await p.text_content("#sent")), "finder sees confirmation")
        # alert service refuses (quota) -> finder must be told to use WhatsApp/SMS, message kept
        await ctx.unroute("https://ntfy.sh/**")
        await ctx.route("https://ntfy.sh/**", lambda route: route.fulfill(status=429, body='{"error":"limit reached"}', headers={"Access-Control-Allow-Origin": "*"}))
        await p.fill("#msg", "second try")
        await p.click("#btnSend"); await p.wait_for_timeout(600)
        check("WhatsApp" in (await p.text_content("#sent")) and (await p.input_value("#msg")) == "second try", "quota error shown honestly, message kept")
        # 4. SMS without location permission
        await ctx.close()
        ctx, p, pings, errs = await page_for(br, "es-AR", geo=False)
        await p.goto(f"http://localhost:{PORT}/B4/"); await p.wait_for_timeout(300)
        check((await p.text_content("#h1")) == "Encontraste mi tabla", "Spanish auto-selected; lowercase path works")
        await p.evaluate("() => { window.__nav = []; }")
        await p.click("#btnSms"); await p.wait_for_timeout(16500)
        last = await p.evaluate("window.__lastUrl")
        check(last and last.startswith("sms:+13363378532?body=") and "Estoy en" in urllib.parse.unquote(last), "Android SMS link uses ?body= and falls back to typed location")
        await ctx.close()
        ctx = await br.new_context(user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1", locale="pt-BR")
        await ctx.route("https://ntfy.sh/**", lambda r: r.fulfill(status=200, body="{}", headers={"Access-Control-Allow-Origin": "*"}))
        p = await ctx.new_page(); await p.goto(f"http://localhost:{PORT}/B2/"); await p.wait_for_timeout(300)
        check("pagamento" in (await p.text_content("#trust")), "trust line shown (PT)")
        await p.click("#btnSms"); await p.wait_for_timeout(16500)
        last = await p.evaluate("window.__lastUrl")
        check(last and last.startswith("sms:+13363378532&body="), "iPhone SMS link uses &body=")
        await ctx.close()
        # 5. Gear page, root page, unknown path
        ctx, p, pings, errs = await page_for(br, "en-US")
        await p.goto(f"http://localhost:{PORT}/G1/"); await p.wait_for_timeout(300)
        check((await p.text_content("#h1")) == "You found my kite gear", "G1 gear wording")
        await p.goto(f"http://localhost:{PORT}/"); await p.wait_for_timeout(300)
        check((await p.text_content("#h1")) == "You found my gear", "root page works")
        await p.click("button[data-l=pt]")
        check((await p.text_content("#h1")) == "Você achou meu equipamento", "language switch")
        await p.screenshot(path="shot-root-pt.png", full_page=True)
        check(not errs, "no page errors")
        await ctx.close()
        await br.close()
    srv.terminate()
    print("FAILURES:", fails if fails else "none")

asyncio.run(main())
