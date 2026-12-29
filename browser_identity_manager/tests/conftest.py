"""Shared fixtures. Browser tests drive a real Chrome/Chromium in headless mode."""

import http.server
import os
import socket
import struct
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.service import IdentityService  # noqa: E402
from core.settings import Paths  # noqa: E402


def wait_until(condition, timeout=15):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.1)
    return False


@pytest.fixture
def home(tmp_path):
    return Paths(tmp_path.resolve())


@pytest.fixture
def service(home):
    instance = IdentityService(home)
    instance.settings.update(stun_server="")  # tests never contact outside servers
    yield instance
    instance.shutdown()


@pytest.fixture
def site():
    """A website with a stable origin, so that localStorage can be compared."""
    values = ("[navigator.userAgent, navigator.platform, navigator.hardwareConcurrency, "
              "navigator.deviceMemory, Intl.DateTimeFormat().resolvedOptions().timeZone]")
    pages = {
        "/": ("text/html", "<title>site</title>ok"),
        "/worker.js": ("text/javascript", f"postMessage({values})"),
        "/child": ("text/html", f"<script>parent.postMessage({values}.concat(screen.width), '*')</script>"),
        "/contexts": ("text/html", f"""<script>const top_ = {values}, seen = {{}};
            onmessage = e => seen.frame = e.data;
            new Worker('/worker.js').onmessage = e => seen.worker = e.data;
            const f = document.createElement('iframe');
            f.src = location.href.replace('127.0.0.1', 'localhost').replace('contexts', 'child');
            document.documentElement.append(f);</script>"""),
    }

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.requests.append((self.path, dict(self.headers)))
            kind, body = pages.get(self.path, ("text/html", "not found"))
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *_args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.requests = []
    server.url = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def stun():
    """A local STUN server that reports a documentation 'public' address."""
    address = "203.0.113.5"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))

    def serve():
        while True:
            try:
                data, peer = sock.recvfrom(2048)
            except OSError:
                return
            ip = struct.unpack("!I", socket.inet_aton(address))[0] ^ 0x2112A442
            attribute = struct.pack("!HHBBHI", 0x20, 8, 0, 1, 40000 ^ 0x2112, ip)
            sock.sendto(struct.pack("!HHI", 0x101, len(attribute), 0x2112A442) + data[8:20] + attribute, peer)

    threading.Thread(target=serve, daemon=True).start()
    yield f"stun:127.0.0.1:{sock.getsockname()[1]}", address
    sock.close()


@pytest.fixture
def child_env(home):
    return {**os.environ, "BIM_HOME": str(home.root)}
