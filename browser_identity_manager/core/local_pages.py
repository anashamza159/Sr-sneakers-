"""Loopback web server for the start page and the diagnostics page.

A random path token and the Host check keep websites from finding or reading it.
"""

from __future__ import annotations

import html
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from .logs import log_event
from .network_privacy import PROBE_JS

_STYLE = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#0d0d0f;color:#e9e7e2;font:15px/1.55 system-ui,'Segoe UI',sans-serif}
main{max-width:920px;margin:0 auto;padding:40px 20px}h1{font-size:26px;margin:0 0 4px}
h2{font-size:17px;margin:0 0 12px}.muted{color:#a09c94}section{background:#19191c;border:1px solid #2b2b30;
border-radius:14px;padding:20px;margin:18px 0;overflow-x:auto}table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid #2b2b30;vertical-align:top;overflow-wrap:anywhere}
th{color:#a09c94;font-weight:500}a{color:#e0b455}.GREEN,.ok{color:#5cc98a}.YELLOW,.unsupported{color:#e8c04f}
.RED,.mismatch{color:#ef6f6c}.status{font-size:20px;font-weight:600}ul{padding-left:20px;margin:10px 0 0}
"""

_START = """<!doctype html><html lang="en"><meta charset="utf-8"><title>{name}</title><style>{style}</style>
<main><h1>{name}</h1><p class="muted">{profile_id} &middot; this window uses its own cookies and storage.</p>
<section><h2>Ready to browse</h2><p>Type an address above. Tabs you leave open are reopened next time.</p>
<p><a href="diagnostics">Open diagnostics</a></p></section></main></html>"""

_DIAGNOSTICS = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Browser diagnostics</title>
<style>{style}</style><main><h1>Browser diagnostics</h1>
<p class="muted">Profile: {name} ({profile_id})</p>
<section><h2>Network privacy</h2><div id="status" class="status" role="status">Testing WebRTC&hellip;</div>
<ul id="messages"></ul></section>
<section><h2>WebRTC candidates offered to websites</h2><table id="candidates"></table></section>
<section><h2>Network interfaces on this computer</h2><p class="muted">Read by the application; websites cannot see this list.</p><table id="interfaces"></table></section>
<section><h2>Configured identity, as pages see it</h2><table id="identity"></table>
<p class="muted">These are JavaScript-visible values. TLS, TCP/IP, HTTP/2 and GPU characteristics stay those of the real browser and computer.</p></section>
</main><script>{probe}
const data = {data};
function table(id, head, rows, empty) {{
  const t = document.getElementById(id); t.textContent = '';
  const add = (cells, tag, cls) => {{ const r = t.insertRow(); cells.forEach((c, i) => {{
    const e = document.createElement(tag); e.textContent = c; if (cls && i === cells.length - 1) e.className = cls; r.append(e); }}); }};
  if (!rows.length) return add([empty], 'td');
  add(head, 'th'); rows.forEach(r => add(r.cells, 'td', r.cls));
}}
table('identity', ['Property', 'Expected', 'Reported', 'Result'],
  data.checks.map(c => ({{cells: [c.name, c.expected, c.actual, c.status], cls: c.status}})), 'Not verified yet');
webrtcProbe(data.stun, 8000)
  .then(result => fetch('webrtc-result', {{method: 'POST', body: JSON.stringify(result)}}))
  .then(r => r.json()).then(report => {{
    const s = document.getElementById('status'); s.className = 'status ' + report.status;
    s.textContent = report.status + ' - ' + report.summary;
    for (const m of report.messages) {{ const li = document.createElement('li'); li.textContent = m;
      document.getElementById('messages').append(li); }}
    table('candidates', ['Type', 'Protocol', 'Address', 'Visibility'],
      report.candidates.map(c => ({{cells: [c.type, c.protocol, c.address, c.scope]}})), 'None');
    table('interfaces', ['Name', 'State', 'Addresses', 'Kind'],
      report.interfaces.map(i => ({{cells: [i.name, i.up ? 'up' : 'down', i.addresses.join(', '),
        i.looks_like_vpn ? 'possibly VPN' : '']}})), 'None found');
  }}).catch(e => {{ document.getElementById('status').textContent = 'The test could not be completed: ' + e; }});
</script></html>"""


class LocalPages:
    """``info()`` supplies page data; ``on_probe(result)`` returns the analysed report."""

    def __init__(self, info: Callable[[], dict], on_probe: Callable[[dict], dict]):
        token = secrets.token_urlsafe(16)
        pages = self

        class Handler(BaseHTTPRequestHandler):
            def _route(self) -> str | None:
                if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                    return None
                prefix = f"/{token}/"
                return self.path[len(prefix):] if self.path.startswith(prefix) else None

            def _reply(self, status: int, body: str, kind: str = "text/html") -> None:
                payload = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", f"{kind}; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self) -> None:
                page = pages._render(self._route())
                self._reply(200 if page else 404, page or "Not found")

            def do_POST(self) -> None:
                size = int(self.headers.get("Content-Length") or 0)
                if self._route() != "webrtc-result" or not 0 < size < 100_000:
                    return self._reply(404, "Not found")
                try:
                    result = json.loads(self.rfile.read(size))
                    if not isinstance(result, dict) or not isinstance(result.get("candidates"), list):
                        raise ValueError("unexpected probe result")
                    self._reply(200, json.dumps(on_probe(result)), "application/json")
                except ValueError as exc:
                    self._reply(400, str(exc), "text/plain")

            def log_message(self, *_args) -> None:
                pass

        self._info = info
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.origin = f"http://127.0.0.1:{self._server.server_port}"
        self.start_url = f"{self.origin}/{token}/start"
        self.blank_url = f"{self.origin}/{token}/blank"
        self.diagnostics_url = f"{self.origin}/{token}/diagnostics"
        threading.Thread(target=self._server.serve_forever, name="local-pages", daemon=True).start()

    def _render(self, route: str | None) -> str | None:
        if route == "blank":
            return "<!doctype html><title>Checking configuration</title>"
        if route not in ("start", "diagnostics"):
            return None
        info = self._info()
        common = {"style": _STYLE, "name": html.escape(info["name"]), "profile_id": info["id"]}
        if route == "start":
            return _START.format(**common)
        data = json.dumps({"stun": info["stun"], "checks": info["checks"]}).replace("<", "\\u003c")
        return _DIAGNOSTICS.format(**common, probe=PROBE_JS, data=data)

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        log_event("local_pages_closed")
