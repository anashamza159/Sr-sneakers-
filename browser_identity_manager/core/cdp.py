"""Minimal thread-safe Chrome DevTools Protocol client (browser endpoint).

Selenium's own CDP access only reaches the current tab. This second connection
receives every new tab, frame and worker before it runs any website code.
It uses websocket-client, which Selenium already installs.
"""

from __future__ import annotations

import json
import queue
import threading
import urllib.request
from concurrent.futures import Future, TimeoutError as FutureTimeout
from typing import Callable

import websocket

from .errors import CdpError


class CdpClient:
    def __init__(self, debugger_address: str, on_event: Callable[[str, dict, str | None], None]):
        # The endpoint is on this machine: never send it through a system proxy.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(f"http://{debugger_address}/json/version", timeout=10) as reply:
                url = json.load(reply)["webSocketDebuggerUrl"]
            self._ws = websocket.create_connection(
                url, timeout=10, suppress_origin=True, http_no_proxy=["*"])
        except Exception as exc:
            raise CdpError(f"Could not connect to the browser: {exc}") from exc
        self._ws.settimeout(None)
        self._on_event = on_event
        self._pending: dict[int, Future] = {}
        self._mutex = threading.Lock()
        self._next_id = 0
        self._events: queue.SimpleQueue = queue.SimpleQueue()
        self.closed = threading.Event()
        threading.Thread(target=self._read, name="cdp-reader", daemon=True).start()
        threading.Thread(target=self._dispatch, name="cdp-events", daemon=True).start()

    def send(self, method: str, params: dict | None = None, session: str | None = None) -> Future:
        """Queue a command. Commands of one session run in the order sent."""
        future: Future = Future()
        with self._mutex:
            if self.closed.is_set():
                future.set_exception(CdpError("The browser connection is closed."))
                return future
            self._next_id += 1
            message = {"id": self._next_id, "method": method, "params": params or {}}
            if session:
                message["sessionId"] = session
            self._pending[self._next_id] = future
            try:
                self._ws.send(json.dumps(message))
            except Exception as exc:
                self._pending.pop(self._next_id, None)
                future.set_exception(CdpError(f"{method}: connection lost ({exc})"))
        return future

    def call(self, method: str, params: dict | None = None, session: str | None = None,
             timeout: float = 10) -> dict:
        try:
            return self.send(method, params, session).result(timeout)
        except FutureTimeout:
            raise CdpError(f"{method}: the browser did not answer within {timeout:g} s") from None

    def _read(self) -> None:
        try:
            while True:
                raw = self._ws.recv()
                if not raw:
                    break
                message = json.loads(raw)
                if "id" not in message:
                    self._events.put((message["method"], message.get("params", {}),
                                      message.get("sessionId")))
                    continue
                with self._mutex:
                    future = self._pending.pop(message["id"], None)
                if future is None:
                    continue
                if "error" in message:
                    future.set_exception(CdpError(message["error"].get("message", "unknown CDP error")))
                else:
                    future.set_result(message.get("result", {}))
        except Exception:
            pass  # the socket dies with the browser; "closed" is the signal
        finally:
            with self._mutex:
                self.closed.set()
                pending, self._pending = list(self._pending.values()), {}
            for future in pending:
                future.set_exception(CdpError("The browser connection was closed."))
            self._events.put(None)

    def _dispatch(self) -> None:
        from .logs import log_event
        while (item := self._events.get()) is not None:
            try:
                self._on_event(*item)
            except Exception:
                log_event("cdp_event_handler_failed", 40, exc_info=True, method=item[0])

    def close(self) -> None:
        try:
            self._ws.close(timeout=1)
        except Exception:
            pass
        self.closed.set()
