"""Local stand-in for Supabase, for tests only (no network, no live data).

Serves web/ as static files and answers POST /rest/v1/rpc/<fn> by calling the
real SQL functions in a local Postgres as the `anon` role, the same way PostgREST does.
Usage: python3 tests/local_api.py <port> <web dir> <postgres dsn>
"""
import json, sys, os, http.server, functools, psycopg

PORT, WEB, DSN = int(sys.argv[1]), sys.argv[2], sys.argv[3]
ALLOWED = {"create_event", "get_event", "rsvp", "claim_item", "add_comment", "update_event", "draw_sweep", "delete_event",
           "list_themes", "get_theme", "create_invite", "update_invite", "get_invite", "invite_rsvp", "host_invite", "delete_invite"}

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def do_POST(self):
        fn = self.path.split("/rpc/")[-1].split("?")[0]
        if not self.path.startswith("/rest/v1/rpc/") or fn not in ALLOWED:
            return self._send(404, {"message": "not found"})
        args = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        names = list(args.keys())
        sql = f"select public.{fn}(" + ", ".join(f"{n} => %s" for n in names) + ")"
        vals = [json.dumps(v) if isinstance(v, (dict, list)) else v for v in args.values()]
        try:
            with psycopg.connect(DSN, autocommit=True) as c:
                c.execute("set role anon")
                row = c.execute(sql, vals).fetchone()
            self._send(200, row[0])
        except psycopg.Error as e:
            msg = (e.diag.message_primary if e.diag else str(e)) or "error"
            self._send(400, {"message": msg})
    def _send(self, code, body):
        b = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=WEB)).serve_forever()
