"""Applies one identity to every page, frame and worker before websites run.

``Target.setAutoAttach`` with ``waitForDebuggerOnStart`` makes Chrome pause each new
target. The configuration is queued first and the target is resumed last, so
there is no race with website scripts. Each target is configured exactly once.
"""

from __future__ import annotations

import json
import threading
from urllib.parse import urlsplit

from .cdp import CdpClient
from .errors import CdpError
from .identity_config import OS_INFO, Identity, build_user_agent, effective_os, overrides_os
from .logs import log_event

# What CDP alone does not cover reliably, defined on the prototypes before any site
# code runs:
# - deviceMemory has no CDP command.
# - platform is ignored by CDP in workers, and in tabs it is lost on navigation when
#   ChromeDriver attached after this connection.
# - cross-site iframes see the real screen size until their first layout.
_OVERRIDE_JS = """((navigatorValues, screenValues) => {
  const define = (proto, values) => {
    for (const [name, value] of Object.entries(values)) {
      if (proto && name in proto)
        Object.defineProperty(proto, name, {get() { return value; }, enumerable: true, configurable: true});
    }
  };
  define((globalThis.Navigator || globalThis.WorkerNavigator || {}).prototype, navigatorValues);
  define((globalThis.Screen || {}).prototype, screenValues);
})(%s, %s);"""

_FRAMES = {"page", "iframe"}
_WORKERS = {"worker", "service_worker", "shared_worker"}


def user_agent_override(identity: Identity, browser_version: str, brands: dict | None) -> dict | None:
    """Parameters for Emulation.setUserAgentOverride, or None when not needed."""
    if not (overrides_os(identity) or identity.user_agent or identity.platform):
        return None
    os_name, major = effective_os(identity), browser_version.split(".")[0]
    info = OS_INFO[os_name]
    override = {
        "userAgent": identity.user_agent or build_user_agent(os_name, int(major)),
        "platform": identity.platform or info.navigator_platform,
    }
    if identity.languages:
        override["acceptLanguage"] = ",".join(identity.languages)
    # Keep the browser's genuine brand list: only the OS part is configured.
    brands = brands or {}
    override["userAgentMetadata"] = {
        "brands": brands.get("brands") or [{"brand": "Chromium", "version": major}],
        "fullVersionList": brands.get("fullVersionList")
        or [{"brand": "Chromium", "version": browser_version}],
        "platform": info.ch_platform,
        "platformVersion": info.ch_platform_version,
        "architecture": info.ch_architecture,
        "bitness": "64", "model": "", "mobile": False, "wow64": False,
    }
    return override


class IdentityInjector:
    def __init__(self, debugger_address: str, identity: Identity):
        self.identity = identity
        self.ua_override: dict | None = None
        self.unsupported: dict[str, str] = {}      # CDP method -> reason
        self._sessions: dict[str, dict] = {}       # session id -> target info
        self._mutex = threading.Lock()
        self.client = CdpClient(debugger_address, self._on_event)

    # -------------------------------------------------------------- lifecycle

    def browser_version(self) -> str:
        return self.client.call("Browser.getVersion")["product"].split("/")[-1]

    def start(self, ua_override: dict | None) -> None:
        """Configure the open targets, then every future one."""
        self.ua_override = ua_override
        self.client.call("Target.setAutoAttach", _AUTO_ATTACH)
        self.client.call("Target.setDiscoverTargets", {"discover": True})
        # The initial tab must be ready before anyone navigates it.
        for session in self.sessions("page"):
            self.client.call("Runtime.evaluate", {"expression": "0"}, session)

    def close(self) -> None:
        self.client.close()

    # ----------------------------------------------------------------- events

    def _on_event(self, method: str, params: dict, _session: str | None) -> None:
        if method == "Target.attachedToTarget":
            self._attached(params["sessionId"], params["targetInfo"], params["waitingForDebugger"])
        elif method == "Target.detachedFromTarget":
            with self._mutex:
                gone = self._sessions.pop(params["sessionId"], None)
                rest = list(self._sessions) if gone else []
            # Timezone and locale belong to the renderer process. When one tab of a
            # shared process closes, Chrome drops them for its siblings: set again.
            for other in rest:
                self._send_process_settings(other)
        elif method == "Target.targetInfoChanged":
            info = params["targetInfo"]
            with self._mutex:
                for known in self._sessions.values():
                    if known["targetId"] == info["targetId"]:
                        known.update(url=info["url"])

    def _attached(self, session: str, info: dict, waiting: bool) -> None:
        with self._mutex:
            known = session in self._sessions
            self._sessions[session] = dict(info)
        try:
            if not known:
                self._configure(session, info["type"])
        finally:
            if waiting:
                self.client.send("Runtime.runIfWaitingForDebugger", session=session)

    def _command(self, session: str, method: str, params: dict) -> None:
        def done(future) -> None:
            error = future.exception()
            # Targets that vanish while being configured are normal.
            if error is None or "closed" in str(error) or "not found" in str(error).lower():
                return
            if "already in effect" in str(error):
                return  # same value already set by a sibling tab in this process
            if method not in self.unsupported:
                self.unsupported[method] = str(error)
                log_event("identity_setting_rejected", 30, method=method, error=str(error))
        self.client.send(method, params, session).add_done_callback(done)

    def _send_process_settings(self, session: str) -> None:
        ident = self.identity
        with self._mutex:
            kind = self._sessions.get(session, {}).get("type")
        if kind not in _FRAMES:
            return
        if ident.timezone:
            self._command(session, "Emulation.setTimezoneOverride", {"timezoneId": ident.timezone})
        if ident.locale:
            self._command(session, "Emulation.setLocaleOverride", {"locale": ident.locale})

    def _configure(self, session: str, kind: str) -> None:
        ident = self.identity
        if kind not in _FRAMES | _WORKERS:
            return
        self._command(session, "Target.setAutoAttach", _AUTO_ATTACH)  # nested frames, workers
        if self.ua_override:
            self._command(session, "Emulation.setUserAgentOverride", self.ua_override)
        if ident.hardware_concurrency:
            self._command(session, "Emulation.setHardwareConcurrencyOverride",
                          {"hardwareConcurrency": ident.hardware_concurrency})
        self._send_process_settings(session)
        if kind == "page" and ident.screen_width:
            # Width/height 0 keeps the real window size; only screen.* changes.
            self._command(session, "Emulation.setDeviceMetricsOverride", {
                "width": 0, "height": 0, "mobile": False,
                "deviceScaleFactor": ident.device_scale_factor or 0,
                "screenWidth": ident.screen_width, "screenHeight": ident.screen_height,
            })
        source = self._override_script(kind)
        if source and kind in _FRAMES:
            self._command(session, "Page.enable", {})
            self._command(session, "Page.addScriptToEvaluateOnNewDocument",
                          {"source": source, "runImmediately": True})
        elif source:
            self._command(session, "Runtime.evaluate", {"expression": source})

    def _override_script(self, kind: str) -> str | None:
        ident, navigator_values, screen_values = self.identity, {}, {}
        if ident.device_memory:
            navigator_values["deviceMemory"] = ident.device_memory
        if self.ua_override:
            navigator_values["platform"] = self.ua_override["platform"]
        if kind == "iframe" and ident.screen_width:
            screen_values = {"width": ident.screen_width, "height": ident.screen_height,
                             "availWidth": ident.screen_width, "availHeight": ident.screen_height}
        if not navigator_values and not screen_values:
            return None
        return _OVERRIDE_JS % (json.dumps(navigator_values), json.dumps(screen_values))

    # ------------------------------------------------------------------- tabs

    def sessions(self, kind: str) -> list[str]:
        with self._mutex:
            return [s for s, info in self._sessions.items() if info["type"] == kind]

    def tabs(self) -> list[tuple[str, str]]:
        """(session id, URL) of every open tab."""
        with self._mutex:
            return [(s, i["url"]) for s, i in self._sessions.items() if i["type"] == "page"]

    def session_storage(self, session: str, origin: str) -> list[list[str]]:
        self.client.call("DOMStorage.enable", session=session, timeout=3)
        return self.client.call("DOMStorage.getDOMStorageItems", {
            "storageId": {"securityOrigin": origin, "storageKey": origin + "/", "isLocalStorage": False}},
            session, timeout=3)["entries"]

    def open_tab(self, url: str, storage: list | None = None) -> None:
        """Open a tab, optionally refilling its (empty) sessionStorage first."""
        target = self.client.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = self._wait_for_session(target)
        script = None
        if storage:
            origin = origin_of(url)
            # Without this Chrome accepts the script below but never runs it.
            self.client.call("Page.enable", session=session)
            script = self.client.call("Page.addScriptToEvaluateOnNewDocument", {"source": (
                f"if (top === self && location.origin === {json.dumps(origin)} && !sessionStorage.length)"
                f" for (const [k, v] of {json.dumps(storage)}) sessionStorage.setItem(k, v);")},
                session)["identifier"]
        try:
            # Answers once the navigation committed, i.e. after the script ran.
            self.client.call("Page.navigate", {"url": url}, session, timeout=15)
        except CdpError as exc:
            log_event("tab_restore_slow", 30, url=url, error=str(exc))
        finally:
            if script:
                self.client.send("Page.removeScriptToEvaluateOnNewDocument",
                                 {"identifier": script}, session)

    def _wait_for_session(self, target_id: str) -> str:
        pause = threading.Event()
        for _ in range(100):
            with self._mutex:
                for session, info in self._sessions.items():
                    if info["targetId"] == target_id:
                        return session
            pause.wait(0.05)
        raise CdpError("The new tab did not open.")


_AUTO_ATTACH = {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True}


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"
