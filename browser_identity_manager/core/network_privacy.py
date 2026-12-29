"""WebRTC exposure analysis and the network privacy status indicator.

This module only observes. It never changes VPN, proxy or adapter settings.
"""

from __future__ import annotations

import ipaddress
import urllib.request
from dataclasses import asdict, dataclass, field

import psutil

from .identity_config import WEBRTC_POLICIES
from .logs import log_event

GREEN, YELLOW, RED = "GREEN", "YELLOW", "RED"
STRICT = "disable_non_proxied_udp"
_VPN_HINTS = ("tun", "tap", "wg", "ppp", "vpn", "wireguard", "nordlynx", "proton", "tailscale",
              "zerotier", "mullvad")

# Gathers ICE candidates exactly as a website would, without camera permission.
PROBE_JS = """function webrtcProbe(stun, limitMs) {
  return new Promise(resolve => {
    const found = [];
    if (typeof RTCPeerConnection === 'undefined') return resolve({candidates: found, error: 'WebRTC is unavailable'});
    let pc;
    const finish = (error, timedOut) => {
      try { pc && pc.close(); } catch (e) {}
      resolve({candidates: found, error: error || null, timedOut: !!timedOut});
    };
    try {
      pc = new RTCPeerConnection({iceServers: stun ? [{urls: stun}] : []});
      pc.createDataChannel('probe');
      pc.onicecandidate = e => e.candidate ? (e.candidate.candidate && found.push(e.candidate.candidate)) : finish();
      pc.createOffer().then(o => pc.setLocalDescription(o)).catch(e => finish(String(e)));
      setTimeout(() => finish(null, true), limitMs || 8000);
    } catch (e) { finish(String(e)); }
  });
}"""


@dataclass
class PrivacyReport:
    status: str
    summary: str
    messages: list[str] = field(default_factory=list)
    policy: str = ""
    stun_tested: bool = False
    candidates: list[dict] = field(default_factory=list)
    interfaces: list[dict] = field(default_factory=list)
    public_ip: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def not_tested(policy: str = "") -> PrivacyReport:
    return PrivacyReport(YELLOW, "Not tested yet", ["Launch the browser to test WebRTC."], policy)


def launch_flags(policy: str) -> list[str]:
    # The older --force-webrtc-ip-handling-policy spelling is silently ignored by
    # current Chrome; this one is effective (covered by the test suite).
    return [] if policy == "default" else [f"--webrtc-ip-handling-policy={policy}"]


def network_interfaces() -> list[dict]:
    stats, result = psutil.net_if_stats(), []
    for name, addresses in psutil.net_if_addrs().items():
        ips = []
        for item in addresses:
            try:
                ips.append(str(ipaddress.ip_address(item.address.split("%")[0])))
            except ValueError:
                continue  # MAC address
        if ips:
            result.append({
                "name": name, "up": bool(name in stats and stats[name].isup), "addresses": ips,
                "looks_like_vpn": any(hint in name.lower() for hint in _VPN_HINTS),
            })
    return result


def parse_candidate(line: str) -> dict | None:
    """'candidate:<id> <comp> <proto> <prio> <address> <port> typ <type> ...'"""
    parts = line.split()
    if len(parts) < 8 or parts[6] != "typ":
        return None
    address, scope = parts[4], "hidden"
    if not address.endswith(".local"):
        try:
            ip = ipaddress.ip_address(address)
            scope = "public" if ip.is_global else "local"
        except ValueError:
            scope = "unknown"
    return {"protocol": parts[2].lower(), "address": address, "type": parts[7], "scope": scope}


def lookup_public_ip(url: str) -> str | None:
    """Ask the optional echo service configured by the user (https only)."""
    if not url.startswith("https://"):
        return None
    try:
        with urllib.request.urlopen(url, timeout=5) as reply:
            return str(ipaddress.ip_address(reply.read(100).decode("ascii").strip()))
    except (OSError, ValueError) as exc:
        log_event("public_ip_lookup_failed", 30, error=str(exc))
        return None


def analyse(probe: dict, policy: str, stun_tested: bool, public_ip: str | None = None,
            interfaces: list[dict] | None = None) -> PrivacyReport:
    """Turn a raw probe into a verdict. Prefers false alarms over false safety."""
    parsed = [c for line in probe.get("candidates", []) if (c := parse_candidate(str(line)))]
    interfaces = network_interfaces() if interfaces is None else interfaces
    report = PrivacyReport(GREEN, "", [], policy, stun_tested, parsed, interfaces, public_ip)
    # Server-reflexive addresses are what the outside world saw, whatever their range.
    local = sorted({c["address"] for c in parsed
                    if c["scope"] in ("local", "unknown") and c["type"] == "host"
                    and c["address"] not in ("0.0.0.0", "::", "127.0.0.1", "::1")})
    outside = sorted({c["address"] for c in parsed
                      if c["scope"] != "hidden"
                      and (c["type"] in ("srflx", "prflx") or c["scope"] == "public")})
    notes = report.messages

    if local:
        report.status = RED
        notes.append(f"WebRTC exposes local network address(es): {', '.join(local)}.")
    for address in outside:
        if public_ip and address == public_ip:
            notes.append(f"WebRTC reveals {address}, the same address websites already see.")
            if report.status == GREEN:
                report.status = YELLOW
        else:
            report.status = RED
            notes.append(f"WebRTC reveals the public address {address}"
                         + (f", which differs from your normal address {public_ip}: a VPN or proxy "
                            "is being bypassed." if public_ip else
                            ". If you use a VPN or proxy, check that this is its address."))
    if report.status == GREEN:
        if probe.get("error"):
            report.status = YELLOW
            notes.append(f"The WebRTC test could not run: {probe['error']}.")
        elif probe.get("timedOut"):
            report.status = YELLOW
            notes.append("The WebRTC test did not finish in time, so the result is inconclusive.")
        elif policy != STRICT:
            report.status = YELLOW
            notes.append("No exposure was detected, but the selected WebRTC policy allows direct "
                         "connections" + (" and the STUN server did not answer." if stun_tested else
                                          ". Open diagnostics for the full test."))
    report.summary = {
        GREEN: "No WebRTC IP exposure detected",
        YELLOW: "Configuration requires attention",
        RED: "Potential IP leak detected",
    }[report.status]
    if report.status == GREEN:
        notes.append("The strict policy is active: WebRTC offered no address to websites.")
    if report.status == RED and policy != STRICT:
        notes.append("Set the profile's WebRTC policy to 'Strict' and restart the browser.")
    notes.append("This covers WebRTC only. Websites always see the address your connection uses; "
                 "only a correctly configured VPN or proxy changes that.")
    log_event("webrtc_result", status=report.status, policy=policy, stun=stun_tested,
              candidates=len(parsed))
    return report


def describe_policy(policy: str) -> str:
    return WEBRTC_POLICIES.get(policy, policy)
