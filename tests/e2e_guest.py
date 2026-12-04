"""End-to-end test of the no-app guest path against the local stand-in (tests/local_api.py).

Each scenario prints PASS/FAIL. Exit code 1 if anything fails.
Usage: python3 tests/e2e_guest.py http://127.0.0.1:<port>/
"""
import asyncio, sys, re, json
from playwright.async_api import async_playwright

BASE = sys.argv[1]
results = []
def check(name, ok, detail=""):
    results.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)

PHONE = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
             user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
# In-app browsers (Instagram, some WhatsApp/Messenger views) can block web storage.
NO_STORAGE = """(() => { const deny = () => { throw new DOMException('blocked', 'SecurityError'); };
  try { Object.defineProperty(window, 'localStorage', { get: deny }); Object.defineProperty(window, 'sessionStorage', { get: deny }); } catch (e) {} })();"""

async def text(pg): return await pg.inner_text("main")
async def host_counts(pg):
    return await pg.evaluate("async () => { const s = new URLSearchParams(location.search).get('s'); const h = new URLSearchParams(location.hash.slice(1)).get('host') || LK.hostEvents.find(s)?.host_token; return (await LK.api.getEvent(s, h)).counts }")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # ---- host creates an event in Adelaide at 4:00 pm ----
        host = await b.new_context(**PHONE, timezone_id="Australia/Adelaide", locale="en-AU")
        hp = await host.new_page(); errs = []; hp.on("pageerror", lambda e: errs.append(str(e)))
        await hp.goto(BASE); await hp.wait_for_timeout(300)
        check("demo mode is off (talks to the database)", not await hp.evaluate("LK.DEMO"))
        await hp.fill("#title", "Arvo BBQ"); await hp.fill("#host", "Deep"); await hp.fill("#location", "Glenelg SA")
        await hp.fill("#date", "2027-01-26"); await hp.fill("#time", "16:00")
        await hp.click("#go"); await hp.wait_for_url("**/e.html*"); await hp.wait_for_timeout(600)
        slug = re.search(r"s=([a-z0-9]+)", hp.url).group(1)
        guest_url = BASE + "e.html?s=" + slug
        check("host page shows 4:00 pm for an Adelaide host", "4:00" in (await text(hp)).split("Hosted by")[0], (await text(hp))[:120].replace("\n", " | "))
        c0 = await host_counts(hp)
        check("host is counted as going once", c0["going"] == 1, json.dumps(c0))

        # ---- guest on Android, no app, in Perth (2.5 h behind Adelaide in January) ----
        g1 = await b.new_context(**PHONE, timezone_id="Australia/Perth", locale="en-AU")
        gp = await g1.new_page(); gp.on("pageerror", lambda e: errs.append(str(e)))
        await gp.goto(guest_url); await gp.wait_for_timeout(600)
        t = await text(gp)
        check("guest sees the RSVP form with no app or login", "Are you in?" in t)
        check("Perth guest sees the party's local time (4:00 pm), not 1:30 pm", "4:00" in t.split("Hosted by")[0], t.split("Hosted by")[0].replace("\n", " | ")[-90:])
        await gp.fill("#rname", "Sam"); await gp.click('[data-act="plusone"]'); await gp.click('[data-act="plusone"]')
        await gp.click('[data-s="going"]'); await gp.wait_for_timeout(700)
        check("guest RSVP confirmed on the page", "locked in" in (await text(gp)).lower())
        c1 = await host_counts(hp)
        check("host count updates after guest RSVP (1 + Sam + 2 = 4)", c1["going"] == 4, json.dumps(c1))

        # ---- guest edits the same reply on the same phone ----
        await gp.reload(); await gp.wait_for_timeout(600)
        await gp.click('[data-act="edit"]'); await gp.wait_for_timeout(200)
        await gp.click('[data-s="maybe"]'); await gp.wait_for_timeout(700)
        c2 = await host_counts(hp)
        guests = await hp.evaluate("async () => { const s = new URLSearchParams(location.search).get('s'); return (await LK.api.getEvent(s)).guests.map(g => g.name) }")
        check("editing on the same phone updates, no duplicate", guests.count("Sam") == 1 and c2["going"] == 1 and c2["maybe"] == 1, f"{guests} {c2}")

        # ---- the host's open page picks up the change without a manual refresh ----
        await hp.reload(); await hp.wait_for_timeout(300)
        await hp.evaluate("document.activeElement && document.activeElement.blur()")
        badge0 = await hp.inner_text(".badge") if await hp.locator(".badge").count() else ""
        await gp.click('[data-act="edit"]'); await gp.wait_for_timeout(200); await gp.click('[data-s="going"]'); await gp.wait_for_timeout(600)
        await hp.wait_for_timeout(21000)
        badge1 = await hp.inner_text(".badge") if await hp.locator(".badge").count() else ""
        check("host's open page refreshes the count by itself (within 20 s)", badge0 != badge1 and "4" in badge1, f"{badge0!r} -> {badge1!r}")

        # ---- guest opens the same link later on a second device (e.g. laptop) ----
        my_link = await gp.evaluate("(() => { const a = document.querySelector('[data-mylink]'); return a ? a.dataset.mylink : null })()")
        g2 = await b.new_context(viewport={"width": 1280, "height": 800}, timezone_id="Australia/Perth", locale="en-AU")
        lp = await g2.new_page(); lp.on("pageerror", lambda e: errs.append(str(e)))
        await lp.goto(my_link or guest_url); await lp.wait_for_timeout(700)
        t2 = await text(lp)
        check("guest has a private link to change their reply on another device", bool(my_link))
        check("second device opens straight to 'You're locked in' (no duplicate RSVP needed)", "locked in" in t2.lower() and "Are you in?" not in t2)
        if my_link:
            check("private link is removed from the address bar after opening", "#g=" not in lp.url, lp.url)
            if "Change RSVP" in t2:
                await lp.click('[data-act="edit"]'); await lp.wait_for_timeout(200); await lp.click('[data-s="no"]'); await lp.wait_for_timeout(700)
                guests = await hp.evaluate("async () => (await LK.api.getEvent(new URLSearchParams(location.search).get('s'))).guests.map(g => g.name + ':' + g.status)")
                check("edit from second device updates the one reply", guests.count("Sam:no") == 1 and not any(g.startswith("Sam:") and g != "Sam:no" for g in guests), str(guests))

        # ---- in-app browser that blocks storage ----
        g3 = await b.new_context(**PHONE, timezone_id="Australia/Adelaide", locale="en-AU")
        await g3.add_init_script(NO_STORAGE)
        ip = await g3.new_page(); ip.on("pageerror", lambda e: errs.append("inapp: " + str(e)))
        await ip.goto(guest_url); await ip.wait_for_timeout(700)
        await ip.fill("#rname", "Mia"); await ip.click('[data-s="going"]'); await ip.wait_for_timeout(800)
        t3 = await text(ip)
        check("in-app browser without storage: RSVP shows as confirmed", "locked in" in t3.lower() and "Are you in?" not in t3)
        await ip.reload(); await ip.wait_for_timeout(700)
        t3b = await text(ip)
        check("in-app browser without storage: reloading still recognises the guest", "locked in" in t3b.lower() and "Are you in?" not in t3b)
        if await ip.locator('[data-act="edit"]').count():
            await ip.click('[data-act="edit"]'); await ip.wait_for_timeout(200)
        else:
            await ip.fill("#rname", "Mia")
        await ip.click('[data-s="maybe"]'); await ip.wait_for_timeout(700)
        guests = await hp.evaluate("async () => (await LK.api.getEvent(new URLSearchParams(location.search).get('s'))).guests.map(g => g.name)")
        check("in-app browser without storage: editing makes no duplicate", guests.count("Mia") == 1, str(guests))

        # ---- host opens their private host link on a different device ----
        host_link = await hp.evaluate("location.href")
        h2 = await b.new_context(viewport={"width": 1280, "height": 800}, timezone_id="Australia/Adelaide", locale="en-AU")
        h2p = await h2.new_page(); await h2p.goto(host_link); await h2p.wait_for_timeout(700)
        t4 = await text(h2p)
        check("host link on another device: host shown as going, not asked to RSVP again", "Host tools" in t4 and "Are you in?" not in t4)

        # ---- someone who replied before per-invite tokens keeps their reply ----
        g4 = await b.new_context(**PHONE, timezone_id="Australia/Sydney", locale="en-AU")
        await g4.add_init_script("localStorage.setItem('lk_guest', JSON.stringify('0123456789abcdef0123456789abcdef'))")
        op = await g4.new_page(); op.on("pageerror", lambda e: errs.append("legacy: " + str(e)))
        await op.goto(BASE); await op.wait_for_timeout(300)
        await op.evaluate(f"LK.api.rsvp('{slug}', '0123456789abcdef0123456789abcdef', 'Old Mate', 'going', 0)")
        await op.goto(guest_url); await op.wait_for_timeout(700)
        t5 = await text(op)
        check("earlier reply (saved before this update) is still recognised", "locked in" in t5.lower() and "Are you in?" not in t5)
        await op.click('[data-act="edit"]'); await op.wait_for_timeout(200); await op.click('[data-s="maybe"]'); await op.wait_for_timeout(700)
        guests = await hp.evaluate("async () => (await LK.api.getEvent(new URLSearchParams(location.search).get('s'))).guests.map(g => g.name)")
        check("editing an earlier reply makes no duplicate", guests.count("Old Mate") == 1, str(guests))

        # ---- calendar export keeps the right instant ----
        ics = await gp.evaluate("async () => { const ev = await LK.api.getEvent(new URLSearchParams(location.search).get('s')); const u = LK.icsFile(ev); return await (await fetch(u)).text() }")
        check("calendar file starts at 05:30 UTC (= 4:00 pm Adelaide, 26 Jan)", "DTSTART:20270126T053000Z" in ics, re.search(r"DTSTART:\S+", ics).group(0) if "DTSTART" in ics else "")
        gcal = await gp.evaluate("async () => LK.googleCalUrl(await LK.api.getEvent(new URLSearchParams(location.search).get('s')))")
        check("Google Calendar link carries the event's time zone", "ctz=Australia%2FAdelaide" in gcal)

        check("no page errors", not errs, "; ".join(errs)[:300])
        # clean up: delete the test event
        await hp.evaluate("async () => { const s = new URLSearchParams(location.search).get('s'); const h = new URLSearchParams(location.hash.slice(1)).get('host') || LK.hostEvents.find(s).host_token; return LK.api.deleteEvent(s, h) }")
        # ---- "type it, we'll make it" fills the form (no network, no AI) ----
        await hp.goto(BASE); await hp.wait_for_timeout(300)
        await hp.fill("#quick", "Sam's 30th at the Royal Hotel on 26/1 7:30pm, $20 each"); await hp.click("#quickGo")
        got = await hp.evaluate("['title','date','time','location','chip'].map(i => document.getElementById(i).value)")
        check("quick create fills the form from one line", got == ["Sam's 30th", "2027-01-26", "19:30", "the Royal Hotel", "$20 each"], str(got))

        await b.close()
    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    sys.exit(1 if failed else 0)

asyncio.run(main())
