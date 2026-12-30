#!/usr/bin/env python3
"""Kit UI MCP wrapper: human picks over stdio JSON-RPC (MCP).

Stdlib only. An MCP-native harness presents the existing Kit UI
picker and blocks for the human pick without shelling to
`kit_ui.py --wait`: present_options / present_pair start the same
loopback Kit UI server (token, CSP, sandboxed HTML pair preview),
announce its URL (logging + progress notifications, and pick_status
while blocked), then reuse kit_ui.wait_for_pick on the same
append-only journal. pick_status is the non-blocking read;
ack_pick records receipt so a restarted agent resumes at the first
unacked event. Timeout/cancel never fabricate a pick and leave the
journal untouched; the human Confirm in Kit UI is still the only
write. Files + journal stay truth (references/kit-ui.md).

Usage:
  kit_ui_mcp.py              # MCP server on stdio (newline JSON-RPC)
  kit_ui_mcp.py --fixtures   # self-test (protocol + roundtrip)
Harness config examples: references/clients.md (MCP section).
"""
import argparse, json, sys, threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_ui

KIT = Path(__file__).resolve().parent.parent
PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
TOOLS = [
    dict(name="present_options",
         description="Open the Kit UI picker for a project (OPTIONS.md/"
                     "CHOICE.md axes as numbered cards, pair actual "
                     "preview) and BLOCK until the human confirms a pick "
                     "or timeout_seconds elapses. The picker URL is sent "
                     "as logging/progress notifications and is readable "
                     "via pick_status while blocked. Returns the journal "
                     "event (picks, action continue/pivot/finish, notes, "
                     "seq) or {status: timeout} — never a fabricated pick. "
                     "Then ack_pick(seq).",
         inputSchema=dict(type="object", required=["project"], properties=dict(
             project=dict(type="string", description="Project dir with OPTIONS.md and/or CHOICE.md (absolute, or relative to server cwd)"),
             timeout_seconds=dict(type="number", minimum=1, maximum=86400, default=1800),
             since_seq=dict(type="integer", minimum=-1, description="Wait for first event with seq > this (default: first unacked)"),
             lang=dict(type="string", enum=["en", "ar"], default="en")))),
    dict(name="present_pair",
         description="Like present_options, but the pair actual preview "
                     "opens on option_a vs the next option in the axis "
                     "(wrap) — real image or sandboxed live HTML "
                     "(allow-scripts, never allow-same-origin), Prefer "
                     "A/B. Preselect is presentation only, not a pick. "
                     "Blocks for the human Confirm or timeout.",
         inputSchema=dict(type="object", required=["project", "axis"], properties=dict(
             project=dict(type="string"),
             axis=dict(type="string", description="Axis slug, e.g. design, colors, or a CHOICE.md generic axis"),
             option_a=dict(type="integer", minimum=1, description="Option number shown as A (default: first row); B is the next row, wrapping"),
             timeout_seconds=dict(type="number", minimum=1, maximum=86400, default=1800),
             since_seq=dict(type="integer", minimum=-1),
             lang=dict(type="string", enum=["en", "ar"], default="en")))),
    dict(name="pick_status",
         description="Non-blocking read: progress, picks, last/acked seq, "
                     "latest journal event, and the active presentation "
                     "(picker URL) if a present_* call is blocked.",
         inputSchema=dict(type="object", required=["project"], properties=dict(
             project=dict(type="string")))),
    dict(name="ack_pick",
         description="Record receipt of journal event seq (ui-ack.json); "
                     "acked picks never replay, unacked redeliver.",
         inputSchema=dict(type="object", required=["project", "seq"], properties=dict(
             project=dict(type="string"), seq=dict(type="integer", minimum=0)))),
]


class ToolError(Exception):
    pass


def _project(args):
    raw = args.get("project")
    if not isinstance(raw, str) or not raw:
        raise ToolError("project (string) required")
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path.cwd() / p
    p = p.resolve()
    if not p.is_dir():
        raise ToolError(f"no project dir: {p}")
    return p


def _timeout(args):
    t = args.get("timeout_seconds", 1800)
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not 1 <= t <= 86400:
        raise ToolError("timeout_seconds must be a number in [1, 86400]")
    return float(t)


def _since(args):
    s = args.get("since_seq")
    if s is not None and (isinstance(s, bool) or not isinstance(s, int) or s < -1):
        raise ToolError("since_seq must be an integer >= -1")
    return s


class Server:
    def __init__(self, out):
        self.out, self.lock = out, threading.Lock()
        self.cancels = {}          # request id -> threading.Event
        self.active = {}           # project str -> presentation dict
        self.initialized = False

    def send(self, obj):
        with self.lock:
            self.out.write(json.dumps(obj, ensure_ascii=False) + "\n")
            self.out.flush()

    def notify(self, method, params):
        self.send(dict(jsonrpc="2.0", method=method, params=params))

    def result(self, rid, value):
        self.send(dict(jsonrpc="2.0", id=rid, result=value))

    def error(self, rid, code, message):
        self.send(dict(jsonrpc="2.0", id=rid,
                       error=dict(code=code, message=message)))

    # -- tools -----------------------------------------------------
    def present(self, args, pair, cancel, progress_token):
        project = _project(args)
        axes, _ = kit_ui.project_axes(project)
        if not axes:
            raise ToolError("no pickable axes: author OPTIONS.md or "
                            "CHOICE.md with numbered option rows first")
        if kit_ui.stale():
            raise ToolError("stale kit session — restart the harness in "
                            "the kit folder, then present again")
        preselect, pair_info = None, None
        if pair:
            axis = args.get("axis")
            meta = next((a for a in axes if a["axis"] == axis), None)
            if meta is None:
                raise ToolError(f"unknown axis {axis!r}; axes: "
                                + ", ".join(a["axis"] for a in axes))
            rows = meta["rows"]
            if len(rows) < 2:
                raise ToolError(f"axis {axis} has {len(rows)} option(s); "
                                "a pair needs at least 2")
            a_n = args.get("option_a", rows[0]["n"])
            idx = next((i for i, r in enumerate(rows) if r["n"] == a_n), None)
            if idx is None:
                raise ToolError(f"option_a {a_n!r} not in axis {axis} "
                                f"(options: {[r['n'] for r in rows]})")
            b = rows[(idx + 1) % len(rows)]
            preselect = (axis, a_n)
            pair_info = dict(axis=axis, a=dict(n=a_n, name=rows[idx]["name"]),
                             b=dict(n=b["n"], name=b["name"]))
        lang = args.get("lang", "en")
        if lang not in ("en", "ar"):
            raise ToolError("lang must be 'en' or 'ar'")
        timeout, since = _timeout(args), _since(args)
        srv = kit_ui.serve(project, idle=int(timeout) + 120, quiet=True,
                           preselect=preselect, lease=int(timeout) + 120)
        url = srv.url + (f"&lang={lang}" if lang == "ar" else "")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        info = dict(project=str(project), url=url, pair=pair_info,
                     axes=[a["axis"] for a in axes])
        self.active[str(project)] = info
        try:
            self.notify("notifications/message", dict(
                level="info", logger="kit-ui",
                data=f"Kit UI picker waiting for the human pick: {url}"))
            if progress_token is not None:
                self.notify("notifications/progress", dict(
                    progressToken=progress_token, progress=0,
                    message=f"Kit UI picker: {url}"))
            ev, code = kit_ui.wait_for_pick(project, timeout=timeout,
                                            since=since, cancel=cancel)
        finally:
            self.active.pop(str(project), None)
            srv.revoke()  # token dies with the wait window
        if code == 4:
            return None  # cancelled: MCP says send no response
        if code == 3:
            return dict(status="timeout", url=url, pair=pair_info,
                        since=ev.get("since"), last_seq=ev.get("last_seq"),
                        note="no pick recorded; re-present or pick_status, "
                             "chat only as recorded chat-fallback")
        return dict(status="picked", url=url, pair=pair_info, event=ev,
                    next=f"ack_pick seq {ev['seq']}, record kit-ui-event, "
                         "run the gate, act on event.action")

    def call_tool(self, name, args, cancel, progress_token):
        if not isinstance(args, dict):
            raise ToolError("arguments must be an object")
        if name == "present_options":
            return self.present(args, pair=False, cancel=cancel,
                                progress_token=progress_token)
        if name == "present_pair":
            return self.present(args, pair=True, cancel=cancel,
                                progress_token=progress_token)
        if name == "pick_status":
            project = _project(args)
            report = kit_ui.status_report(project)
            report["active_presentation"] = self.active.get(str(project))
            return report
        if name == "ack_pick":
            seq = args.get("seq")
            if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
                raise ToolError("seq must be an integer >= 0")
            return kit_ui.ack(_project(args), seq)
        raise ToolError(f"unknown tool: {name}")

    # -- protocol --------------------------------------------------
    def handle(self, msg):
        """Returns True if msg was a tools/call dispatched to a worker
        (response sent asynchronously); False if fully handled here."""
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" \
                or not isinstance(msg.get("method"), str):
            self.error(msg.get("id") if isinstance(msg, dict) else None,
                       -32600, "invalid request")
            return False
        method, rid, params = msg["method"], msg.get("id"), msg.get("params") or {}
        if not isinstance(params, dict):
            if rid is not None:
                self.error(rid, -32602, "params must be an object")
            return False
        if method == "notifications/cancelled":
            ev = self.cancels.get(params.get("requestId"))
            if ev:
                ev.set()
            return False
        if rid is None:  # other notifications: no response
            if method == "notifications/initialized":
                self.initialized = True
            return False
        if method == "initialize":
            want = params.get("protocolVersion")
            version = want if want in PROTOCOLS else PROTOCOLS[-2]
            self.result(rid, dict(
                protocolVersion=version,
                capabilities=dict(tools=dict(listChanged=False),
                                  logging={}),
                serverInfo=dict(name="pick-shown-kit-ui",
                                version=(KIT / "VERSION").read_text().strip()
                                if (KIT / "VERSION").exists() else "?"),
                instructions="Human picks via Kit UI: present_options / "
                             "present_pair block for the human Confirm in "
                             "the loopback picker (URL via logging/progress "
                             "and pick_status); ack_pick after acting. "
                             "Timeout/cancel never fabricate a pick."))
        elif method == "ping":
            self.result(rid, {})
        elif method == "tools/list":
            self.result(rid, dict(tools=TOOLS))
        elif method == "tools/call":
            cancel = threading.Event()
            self.cancels[rid] = cancel
            meta = params.get("_meta") or {}
            def work():
                try:
                    value = self.call_tool(params.get("name"),
                                           params.get("arguments") or {},
                                           cancel, meta.get("progressToken"))
                except ToolError as e:
                    value = dict(status="error", error=str(e))
                    self.result(rid, dict(isError=True, content=[
                        dict(type="text", text=json.dumps(value))],
                        structuredContent=value))
                except Exception as e:  # never crash the protocol loop
                    value = dict(status="error", error=f"{type(e).__name__}: {e}")
                    self.result(rid, dict(isError=True, content=[
                        dict(type="text", text=json.dumps(value))],
                        structuredContent=value))
                else:
                    if value is not None:  # None = cancelled, stay silent
                        self.result(rid, dict(isError=False, content=[
                            dict(type="text",
                                 text=json.dumps(value, ensure_ascii=False))],
                            structuredContent=value))
                finally:
                    self.cancels.pop(rid, None)
            threading.Thread(target=work, daemon=True).start()
            return True
        else:
            self.error(rid, -32601, f"method not found: {method}")
        return False

    def serve_stdio(self, inp):
        for line in inp:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                self.error(None, -32700, "parse error")
                continue
            self.handle(msg)


def fixtures():
    import io, tempfile, time, urllib.request, urllib.error
    from urllib.parse import urlencode
    checks = []
    def check(name, cond):
        checks.append(name); assert cond, name
    kit_ui.stale = lambda: False  # independent of live session stamp

    class Pipe:
        """In-process client: feeds lines, collects responses."""
        def __init__(self):
            self.buf = io.StringIO(); self.server = Server(self.buf)
        def send(self, obj):
            self.server.handle(obj)
        def raw(self, line):
            self.server.serve_stdio(io.StringIO(line + "\n"))
        def messages(self):
            out = [json.loads(l) for l in self.buf.getvalue().splitlines()]
            self.buf.truncate(0); self.buf.seek(0)
            return out
        def wait_for(self, rid, timeout=10):
            deadline = time.time() + timeout; seen = []
            while time.time() < deadline:
                seen += self.messages()
                hit = [m for m in seen if m.get("id") == rid]
                if hit:
                    return hit[0], seen
                time.sleep(0.05)
            raise AssertionError(f"no response id={rid}; saw {seen}")

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "proj"; (p / "design").mkdir(parents=True)
        (p / "design" / "a.html").write_text("<h1>A</h1><script>1</script>")
        (p / "design" / "b.html").write_text("<h1>B</h1>")
        (p / "CHOICE.md").write_text(
            "status: awaiting-pick\n\n## Axis: direction — Direction / الاتجاه\n"
            "| # | name | preview |\n|---|---|---|\n"
            "| 1 | Alpha | design/a.html |\n| 2 | Beta | design/b.html |\n"
            "| 3 | Gamma | design/a.html |\n")
        c = Pipe()
        c.send(dict(jsonrpc="2.0", id=1, method="initialize", params=dict(
            protocolVersion="2025-06-18", capabilities={},
            clientInfo=dict(name="fixture", version="0"))))
        init = c.messages()[0]["result"]
        check("handshake echoes protocol + serverInfo",
              init["protocolVersion"] == "2025-06-18"
              and init["serverInfo"]["name"] == "pick-shown-kit-ui"
              and "tools" in init["capabilities"])
        c.send(dict(jsonrpc="2.0", method="notifications/initialized"))
        c.send(dict(jsonrpc="2.0", id=2, method="tools/list"))
        names = [t["name"] for t in c.messages()[0]["result"]["tools"]]
        check("tools/list four tools with schemas",
              names == ["present_options", "present_pair", "pick_status",
                        "ack_pick"])
        c.raw("{not json")
        check("malformed JSON -> -32700",
              c.messages()[0]["error"]["code"] == -32700)
        c.send(dict(jsonrpc="2.0", id=3, method="nope/nope"))
        check("unknown method -> -32601",
              c.messages()[0]["error"]["code"] == -32601)
        c.send(dict(jsonrpc="2.0", id=4, method="tools/call", params=dict(
            name="present_pair",
            arguments=dict(project=str(p), axis="nope"))))
        bad, _ = c.wait_for(4)
        check("bad axis -> isError, no journal write",
              bad["result"]["isError"] and not (p / "ui-events.jsonl").exists())

        # present_pair roundtrip: URL via logging, human picks via HTTP
        c.send(dict(jsonrpc="2.0", id=5, method="tools/call", params=dict(
            name="present_pair",
            arguments=dict(project=str(p), axis="direction", option_a=2,
                           timeout_seconds=30),
            _meta=dict(progressToken="tok-1"))))
        url, deadline = None, time.time() + 10
        while url is None and time.time() < deadline:
            for m in c.messages():
                data = str((m.get("params") or {}).get("data", ""))
                if "http://127.0.0.1:" in data:
                    url = data.split("http://", 1)[1]
                    url = "http://" + url.split()[0]
            time.sleep(0.05)
        check("picker URL announced via logging notification", bool(url))
        c.send(dict(jsonrpc="2.0", id=6, method="tools/call", params=dict(
            name="pick_status", arguments=dict(project=str(p)))))
        st, _ = c.wait_for(6)
        active = st["result"]["structuredContent"]["active_presentation"]
        check("pick_status while blocked shows active URL + pair B=next",
              active and active["url"] == url
              and active["pair"]["a"]["n"] == 2
              and active["pair"]["b"]["n"] == 3)
        page = urllib.request.urlopen(url, timeout=5).read().decode()
        check("pair preselects A=2, sandboxed HTML iframes, no same-origin",
              'name="direction" value="2" checked' in page
              and 'sandbox="allow-scripts"' in page
              and "allow-same-origin" not in page)
        import re
        sha = re.search(r'name="options_sha" value="([0-9a-f]+)"', page).group(1)
        sid = re.search(r'name="submit_id" value="([0-9a-f]+)"', page).group(1)
        base, _, query = url.partition("?")
        req = urllib.request.Request(
            base.rstrip("/") + "/pick?" + query,
            data=urlencode(dict(direction="3", action="continue",
                                notes="B please", options_sha=sha,
                                submit_id=sid)).encode())
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k): return None
        try:
            urllib.request.build_opener(NoRedirect).open(req, timeout=5)
            code = 200
        except urllib.error.HTTPError as e:
            code = e.code
        check("human Confirm POST 303", code == 303)
        resp, _ = c.wait_for(5)
        val = resp["result"]["structuredContent"]
        check("present_pair returns journal event (pick 3, continue)",
              val["status"] == "picked" and val["event"]["picks"] == {"direction": "3"}
              and val["event"]["action"] == "continue" and val["event"]["seq"] == 1)
        c.send(dict(jsonrpc="2.0", id=7, method="tools/call", params=dict(
            name="ack_pick", arguments=dict(project=str(p), seq=1))))
        ack, _ = c.wait_for(7)
        check("ack_pick records acked_seq",
              ack["result"]["structuredContent"]["acked_seq"] == 1)

        # timeout: no fabricated pick, journal unchanged
        c.send(dict(jsonrpc="2.0", id=8, method="tools/call", params=dict(
            name="present_options",
            arguments=dict(project=str(p), timeout_seconds=1))))
        resp, _ = c.wait_for(8)
        val = resp["result"]["structuredContent"]
        check("timeout returns status timeout, journal still 1 event",
              val["status"] == "timeout" and len(kit_ui.events(p)) == 1)

        # cancel: no response for that id, journal unchanged, server alive
        c.send(dict(jsonrpc="2.0", id=9, method="tools/call", params=dict(
            name="present_options",
            arguments=dict(project=str(p), timeout_seconds=30))))
        time.sleep(0.5); c.messages()
        c.send(dict(jsonrpc="2.0", method="notifications/cancelled",
                    params=dict(requestId=9, reason="fixture")))
        time.sleep(1.0)
        check("cancelled call sends no response, journal unchanged",
              all(m.get("id") != 9 for m in c.messages())
              and len(kit_ui.events(p)) == 1)
        c.send(dict(jsonrpc="2.0", id=10, method="ping"))
        check("server alive after cancel", c.wait_for(10)[0]["result"] == {})
    # real stdio subprocess: stdout carries protocol only
    import subprocess
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve())],
        input='{"jsonrpc":"2.0","id":1,"method":"initialize","params":'
              '{"protocolVersion":"2025-03-26"}}\n'
              '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
              '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n',
        capture_output=True, text=True, timeout=20)
    lines = [json.loads(l) for l in proc.stdout.splitlines()]
    check("stdio subprocess handshake + tools/list, clean stdout",
          proc.returncode == 0 and len(lines) == 2
          and lines[1]["result"]["tools"][0]["name"] == "present_options")
    print(f"kit_ui_mcp fixtures: {len(checks)}/{len(checks)} PASS")
    for name in checks:
        print(f"  ok {name}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixtures", action="store_true",
                    help="run protocol + roundtrip self-test and exit")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    Server(sys.stdout).serve_stdio(sys.stdin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
