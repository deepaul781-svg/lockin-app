"""End-to-end test of the flagship invitation guest path (invite.html) against the local stand-in.

Usage: python3 tests/e2e_invite.py http://127.0.0.1:<port>/
"""
import asyncio, sys, json
from playwright.async_api import async_playwright

BASE = sys.argv[1]
results = []
def check(name, ok, detail=""):
    results.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)

PHONE = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
             user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
NO_STORAGE = """(() => { const deny = () => { throw new DOMException('blocked', 'SecurityError'); };
  try { Object.defineProperty(window, 'localStorage', { get: deny }); Object.defineProperty(window, 'sessionStorage', { get: deny }); } catch (e) {} })();"""
DATA = {"names": "Deep & Sam", "title": "Engagement party", "date": "2027-01-26", "time": "16:00", "tz": "Australia/Adelaide", "lang": "en",
        "rsvp": {"phone": False, "email": False, "max_guests": 4, "diet": False, "meals": [], "song": False, "question": "", "note": False},
        "blocks": [{"type": "venue", "on": True, "title": "Where", "name": "Glenelg Pavilion", "address": "Glenelg SA"}], "classic_theme": "classic-blush"}

async def form_state(pg):
    return await pg.evaluate("""() => { const f = document.querySelector('form.rf'); if (!f) return null;
      return { already: !!f.closest('section').querySelector('.msg'), button: f.querySelector('[type=submit]').textContent.trim(),
               name: f.querySelector('[name=name]').value } }""")

async def submit(pg, name, attending=True, n=1):
    await pg.evaluate("""([name, att, n]) => { const f = document.querySelector('form.rf');
      f.querySelector('[name=name]').value = name;
      f.querySelector(`[data-att] [data-v="${att ? 1 : 0}"]`).click();
      const cur = +(f.querySelector('[data-n]')?.textContent || 1); for (let i = cur; i < n; i++) f.querySelector('[data-step="1"]').click();
      f.requestSubmit(); }""", [name, attending, n])
    await pg.wait_for_timeout(800)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        hc = await b.new_context(timezone_id="Australia/Adelaide"); hp = await hc.new_page()
        await hp.goto(BASE + "invite.html"); await hp.wait_for_timeout(300)
        r = await hp.evaluate("d => LK.api.createInvite(d, null)", DATA)
        slug, host = r["slug"], r["host_token"]
        url = BASE + "invite.html?i=" + slug
        async def replies():
            h = await hp.evaluate("([s, t]) => LK.api.host(s, t)", [slug, host])
            rs = h.get("rsvps") or h.get("replies") or []
            return [(x["name"], x["attending"], x["party_size"]) for x in rs]

        # Perth guest, no app
        g = await b.new_context(**PHONE, timezone_id="Australia/Perth", locale="en-AU"); gp = await g.new_page()
        gp.on("pageerror", lambda e: errs.append(str(e)))
        await gp.goto(url); await gp.wait_for_timeout(900)
        check("invitation opens with an RSVP form, no app or login", (await form_state(gp)) is not None)
        venue = await gp.evaluate("() => [...document.querySelectorAll('p')].map(p => p.textContent).find(t => /4:00|1:30/.test(t)) || ''")
        check("Perth guest sees the party's time (4:00 pm ACDT)", "4:00" in venue and "ACDT" in venue, venue)
        await submit(gp, "Mia", True, 2)
        check("RSVP saved (host sees 1 reply, party of 2)", await replies() == [("Mia", True, 2)], str(await replies()))
        await gp.reload(); await gp.wait_for_timeout(900)
        st = await form_state(gp)
        check("reload recognises the earlier reply", st and st["already"] and st["name"] == "Mia", json.dumps(st))
        await submit(gp, "Mia", False)
        check("changing the reply updates it, no duplicate", await replies() == [("Mia", False, 0)], str(await replies()))

        # private link to another device
        link = await gp.evaluate("() => document.querySelector('[data-mylink]')?.dataset.mylink || null")
        check("guest gets a private link to change the reply elsewhere", bool(link) and "#t=" in link)
        g2 = await b.new_context(viewport={"width": 1280, "height": 800}, timezone_id="Australia/Perth"); lp = await g2.new_page()
        lp.on("pageerror", lambda e: errs.append(str(e)))
        await lp.goto(link or url); await lp.wait_for_timeout(900)
        st = await form_state(lp)
        check("second device opens already knowing the reply", st and st["already"] and st["name"] == "Mia", json.dumps(st))
        check("private link removed from the address bar", "#t=" not in lp.url, lp.url)
        await submit(lp, "Mia", True, 3)
        check("edit from second device updates the one reply", await replies() == [("Mia", True, 3)], str(await replies()))

        # calendar file: right instant, no private link inside
        async with gp.expect_download() as dl:
            await gp.evaluate("() => document.querySelector('[data-ics]').click()")
        ics = open(await (await dl.value).path()).read()
        check("calendar file starts 05:30 UTC (= 4:00 pm Adelaide)", "DTSTART:20270126T053000Z" in ics, [l for l in ics.splitlines() if l.startswith("DTSTART")])
        check("calendar file doesn't contain the private link", "#t=" not in ics and "t=" not in ics.split("DESCRIPTION:")[1].split("\r\n")[0])

        # in-app browser without storage
        g3 = await b.new_context(**PHONE, timezone_id="Australia/Adelaide"); await g3.add_init_script(NO_STORAGE); ip = await g3.new_page()
        ip.on("pageerror", lambda e: errs.append("inapp: " + str(e)))
        await ip.goto(url); await ip.wait_for_timeout(900)
        await submit(ip, "Jack", True, 1)
        await ip.reload(); await ip.wait_for_timeout(900)
        st = await form_state(ip)
        check("no-storage browser: reload still recognises the reply", st and st["already"] and st["name"] == "Jack", json.dumps(st))
        await submit(ip, "Jack", False)
        names = [x[0] for x in await replies()]
        check("no-storage browser: editing makes no duplicate", names.count("Jack") == 1, str(names))

        check("no page errors", not errs, "; ".join(errs)[:300])
        await hp.evaluate("([s, t]) => LK.api.remove(s, t)", [slug, host])
        await b.close()
    failed = [n for n, ok in results if not ok]
    print(f"\ninvite: {len(results) - len(failed)}/{len(results)} passed")
    sys.exit(1 if failed else 0)

asyncio.run(main())
