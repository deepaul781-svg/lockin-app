"""Database tests for the guest path, run as the public `anon` role against a local Postgres.

Usage: python3 tests/db_test.py "<postgres dsn>"
"""
import json, sys, psycopg
from datetime import datetime, timezone

DSN = sys.argv[1]
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""), flush=True)


def call(fn, **args):
    sql = f"select public.{fn}(" + ", ".join(f"{k} => %s" for k in args) + ")"
    vals = [json.dumps(v) if isinstance(v, (dict, list)) else v for v in args.values()]
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("set role anon")
        return c.execute(sql, vals).fetchone()[0]


def fails(fn, **args):
    try:
        call(fn, **args)
        return None
    except psycopg.Error as e:
        return e.diag.message_primary


ev = call("create_event", p={"title": "Arvo BBQ", "host_name": "Deep", "starts_at": "2027-01-26T05:30:00Z",
                             "tz": "Australia/Adelaide", "items": ["Ice", "Snags"]})
slug, host = ev["slug"], ev["host_token"]
host_guest = "host-" + host

e = call("get_event", p_slug=slug, p_host_token=host, p_guest_token=host_guest)
check("event keeps its time zone", e["tz"] == "Australia/Adelaide", e["tz"])
check("host counted once and recognised from the host link on any device",
      e["counts"]["going"] == 1 and e["me"] and e["me"]["status"] == "going", json.dumps(e["counts"]))

bad = call("create_event", p={"title": "X", "host_name": "Y", "starts_at": "2027-01-26T05:30:00Z", "tz": "Mars/Olympus"})
check("unknown time zone is ignored, not stored", call("get_event", p_slug=bad["slug"])["tz"] is None)
call("delete_event", p_slug=bad["slug"], p_host_token=bad["host_token"])

G = "guest-token-aaaaaaaaaaaa"
call("rsvp", p_slug=slug, p_guest_token=G, p_name="Sam", p_status="going", p_plus_ones=2)
call("rsvp", p_slug=slug, p_guest_token=G, p_name="Sam", p_status="maybe", p_plus_ones=0)
call("rsvp", p_slug=slug, p_guest_token=G, p_name="Sammy", p_status="going", p_plus_ones=1)
e = call("get_event", p_slug=slug, p_guest_token=G)
names = [g["name"] for g in e["guests"]]
check("re-answering with the same token updates one reply (no duplicates)", names.count("Sammy") == 1 and "Sam" not in names, str(names))
check("counts follow the latest answer (host 1 + Sammy 1 + 1 guest = 3)", e["counts"] == {"going": 3, "maybe": 0, "no": 0}, json.dumps(e["counts"]))
check("guest sees their own reply", e["me"] == {"name": "Sammy", "status": "going", "plus_ones": 1})

check("plus-ones are capped at 5", call("rsvp", p_slug=slug, p_guest_token=G, p_name="Sammy", p_status="going", p_plus_ones=99)["me"]["plus_ones"] == 5)
check("short or missing token refused", fails("rsvp", p_slug=slug, p_guest_token="short", p_name="X", p_status="going", p_plus_ones=0) == "Bad guest token")
check("bad status refused", fails("rsvp", p_slug=slug, p_guest_token=G, p_name="X", p_status="yes", p_plus_ones=0) == "Bad status")

public = json.dumps(call("get_event", p_slug=slug))
check("public view has no tokens or hashes", "token" not in public and "hash" not in public)
check("public view shows no 'me' to strangers", call("get_event", p_slug=slug, p_guest_token="someone-else-0000000")["me"] is None)
check("host flag only with the real host token", not call("get_event", p_slug=slug, p_host_token="nope")["is_host"])

upd = call("update_event", p_slug=slug, p_host_token=host, p={"starts_at": "2027-01-26T06:00:00Z", "tz": "Australia/Melbourne"})
check("host can move the time and zone", datetime.fromisoformat(upd["starts_at"]) == datetime(2027, 1, 26, 6, 0, tzinfo=timezone.utc) and upd["tz"] == "Australia/Melbourne", f'{upd["starts_at"]} {upd["tz"]}')
check("a bad zone on update keeps the old one", call("update_event", p_slug=slug, p_host_token=host, p={"tz": "Nowhere"})["tz"] == "Australia/Melbourne")

with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("set role anon")
    try:
        c.execute("select * from public.rsvps")
        check("tables stay locked to the public", False)
    except psycopg.Error:
        check("tables stay locked to the public", True)
with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("set role anon")
    try:
        c.execute("select public._tz('Australia/Perth')")
        check("internal helpers are not callable by the public", False)
    except psycopg.Error:
        check("internal helpers are not callable by the public", True)

call("delete_event", p_slug=slug, p_host_token=host)
print(f"db: {sum(results)}/{len(results)} passed")
if not all(results):
    sys.exit(1)
