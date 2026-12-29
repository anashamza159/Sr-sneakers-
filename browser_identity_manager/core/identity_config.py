"""Identity model, realistic templates and compatibility validation.

Every optional value uses ``None`` to mean "leave the real browser value alone".
Nothing here is randomised: attributes are picked as one documented environment,
and ``validate_profile`` rejects combinations that cannot exist together.
"""

from __future__ import annotations

import platform as host_platform
import re
import sys
import zoneinfo
from dataclasses import asdict, dataclass, field, fields
from functools import lru_cache

# --------------------------------------------------------------------------- data

OS_CHOICES = ("native", "windows", "macos", "linux")
WEBGL_CHOICES = ("default", "software", "disabled")
WEBRTC_POLICIES = {
    "disable_non_proxied_udp": "Strict - no direct UDP (video calls may be slower or fail)",
    "default_public_interface_only": "Balanced - public route only, hides local addresses",
    "default_public_and_private_interfaces": "Permissive - default route, may show the local address",
    "default": "Chrome default - no extra protection",
}


@dataclass(frozen=True)
class OsInfo:
    label: str
    navigator_platform: str
    ua_token: str            # the frozen token modern Chrome sends
    ch_platform: str         # Sec-CH-UA-Platform
    ch_platform_version: str
    ch_architecture: str


OS_INFO = {
    "windows": OsInfo("Windows", "Win32", "Windows NT 10.0; Win64; x64", "Windows", "15.0.0", "x86"),
    "macos": OsInfo("macOS", "MacIntel", "Macintosh; Intel Mac OS X 10_15_7", "macOS", "15.0.0", "arm"),
    "linux": OsInfo("Linux", "Linux x86_64", "X11; Linux x86_64", "Linux", "", "x86"),
}

# Physical panel sizes; Windows and Linux report these divided by the scale factor.
PANELS = {
    (1280, 720), (1280, 800), (1280, 1024), (1360, 768), (1366, 768), (1440, 900), (1600, 900),
    (1600, 1200), (1680, 1050), (1920, 1080), (1920, 1200), (2160, 1440), (2240, 1400), (2256, 1504),
    (2560, 1080), (2560, 1440), (2560, 1600), (2880, 1800), (2880, 1920), (3000, 2000), (3072, 1920),
    (3440, 1440), (3840, 1600), (3840, 2160), (3840, 2400), (5120, 1440), (5120, 2880),
}
PC_SCALES = (1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0)
# macOS reports logical sizes: the built-in "looks like" modes and common monitors.
MAC_SCREENS = {
    (1280, 800): (1.0, 2.0), (1440, 900): (1.0, 2.0), (1470, 956): (2.0,), (1512, 982): (2.0,),
    (1680, 1050): (1.0, 2.0), (1710, 1107): (2.0,), (1728, 1117): (2.0,), (1792, 1120): (2.0,),
    (1800, 1169): (2.0,), (1920, 1080): (1.0, 2.0), (1920, 1200): (1.0, 2.0), (2056, 1329): (2.0,),
    (2240, 1260): (2.0,), (2560, 1440): (1.0, 2.0), (3008, 1692): (2.0,), (3440, 1440): (1.0,),
    (3840, 2160): (1.0,),
}
CPU_COUNTS = (2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 28, 32, 36, 48, 64, 96, 128)
MAC_CPU_COUNTS = (4, 6, 8, 10, 11, 12, 14, 15, 16, 18, 20, 24, 28, 32)
MEMORY_SIZES = (2, 4, 8, 16, 32)     # the only values desktop Chrome reports (GB)

LOCALES = {
    "ar-EG", "ar-MA", "ar-SA", "bg-BG", "bn-BD", "ca-ES", "cs-CZ", "da-DK", "de-AT", "de-CH", "de-DE",
    "el-GR", "en-AU", "en-CA", "en-GB", "en-IE", "en-IN", "en-NZ", "en-US", "en-ZA", "es-AR", "es-CL",
    "es-CO", "es-ES", "es-MX", "es-US", "et-EE", "fa-IR", "fi-FI", "fil-PH", "fr-BE", "fr-CA", "fr-CH",
    "fr-FR", "fr-MA", "he-IL", "hi-IN", "hr-HR", "hu-HU", "id-ID", "it-CH", "it-IT", "ja-JP", "ko-KR",
    "lt-LT", "lv-LV", "ms-MY", "nb-NO", "nl-BE", "nl-NL", "pl-PL", "pt-BR", "pt-PT", "ro-RO", "ru-RU",
    "sk-SK", "sl-SI", "sr-RS", "sv-SE", "sw-KE", "ta-IN", "th-TH", "tr-TR", "uk-UA", "ur-PK", "vi-VN",
    "zh-CN", "zh-HK", "zh-TW",
}

_LANG_TAG = re.compile(r"^[a-z]{2,3}(-[A-Z][a-z]{3})?(-([A-Z]{2}|\d{3}))?$")
_CHROME_UA = re.compile(
    r"^Mozilla/5\.0 \((?P<system>[^()]+)\) AppleWebKit/537\.36 \(KHTML, like Gecko\) "
    r"Chrome/(?P<major>\d+)(?:\.\d+){3} Safari/537\.36$"
)
_NOT_ZONES = {"localtime", "posixrules", "Factory"}


# -------------------------------------------------------------------------- model


@dataclass
class Identity:
    template: str = "native"
    os: str = "native"
    user_agent: str | None = None            # None = follows the installed browser
    languages: list[str] | None = None       # navigator.languages, best first
    locale: str | None = None                # Intl formatting locale
    timezone: str | None = None              # IANA identifier
    screen_width: int | None = None          # CSS pixels, as pages see them
    screen_height: int | None = None
    device_scale_factor: float | None = None
    platform: str | None = None              # navigator.platform; None = from os
    hardware_concurrency: int | None = None
    device_memory: int | None = None
    webgl: str = "default"


@dataclass
class Profile:
    id: str
    name: str
    created_at: str
    last_used_at: str | None = None
    status: str = "ready"                    # ready | running | crashed
    browser_version: str | None = None       # last browser that opened the profile
    webrtc_policy: str = "disable_non_proxied_udp"
    identity: Identity = field(default_factory=Identity)

    def to_dict(self) -> dict:
        return {"schema_version": 1, **asdict(self)}

    @classmethod
    def from_dict(cls, raw) -> "Profile":
        """Strict structural check. Raises ValueError naming the bad field."""
        if not isinstance(raw, dict):
            raise ValueError("profile must be a JSON object")
        if raw.get("schema_version") != 1:
            raise ValueError("schema_version: only version 1 is supported")
        body = {k: v for k, v in raw.items() if k not in ("schema_version", "identity")}
        profile = _build(cls, body, _PROFILE_TYPES)
        profile.identity = identity_from_dict(raw.get("identity"))
        return profile


_OPT_STR = (str, type(None))
_OPT_INT = (int, type(None))
_PROFILE_TYPES = {
    "id": str, "name": str, "created_at": str, "last_used_at": _OPT_STR, "status": str,
    "browser_version": _OPT_STR, "webrtc_policy": str,
}
_IDENTITY_TYPES = {
    "template": str, "os": str, "user_agent": _OPT_STR, "languages": (list, type(None)),
    "locale": _OPT_STR, "timezone": _OPT_STR, "screen_width": _OPT_INT, "screen_height": _OPT_INT,
    "device_scale_factor": (int, float, type(None)), "platform": _OPT_STR,
    "hardware_concurrency": _OPT_INT, "device_memory": _OPT_INT, "webgl": str,
}


def _build(cls, raw: dict, types: dict):
    unknown = sorted(set(raw) - set(types))
    if unknown:
        raise ValueError(f"unknown field(s): {', '.join(unknown)}")
    for name, value in raw.items():
        if not isinstance(value, types[name]) or isinstance(value, bool):
            raise ValueError(f"{name}: wrong type ({type(value).__name__})")
    missing = [f.name for f in fields(cls) if f.name in types and f.name not in raw
               and f.name in ("id", "name", "created_at")]
    if missing:
        raise ValueError(f"missing field(s): {', '.join(missing)}")
    return cls(**raw)


def identity_from_dict(raw) -> Identity:
    if not isinstance(raw, dict):
        raise ValueError("identity must be a JSON object")
    identity = _build(Identity, raw, _IDENTITY_TYPES)
    if identity.languages is not None and not all(isinstance(x, str) for x in identity.languages):
        raise ValueError("languages: must be a list of strings")
    return identity


# ---------------------------------------------------------------------- templates

TEMPLATES: dict[str, tuple[str, dict]] = {
    "native": ("This computer (recommended)", {}),
    "windows-desktop": ("Windows desktop, 1920x1080", dict(
        os="windows", screen_width=1920, screen_height=1080, device_scale_factor=1.0,
        hardware_concurrency=8, device_memory=16)),
    "windows-laptop": ("Windows laptop, 1536x864 at 125%", dict(
        os="windows", screen_width=1536, screen_height=864, device_scale_factor=1.25,
        hardware_concurrency=8, device_memory=8)),
    "macbook-air": ("MacBook Air 13, 1470x956 Retina", dict(
        os="macos", screen_width=1470, screen_height=956, device_scale_factor=2.0,
        hardware_concurrency=8, device_memory=16)),
    "linux-desktop": ("Linux desktop, 1920x1080", dict(
        os="linux", screen_width=1920, screen_height=1080, device_scale_factor=1.0,
        hardware_concurrency=8, device_memory=16)),
}


def identity_from_template(template: str | None) -> Identity:
    key = template or "native"
    if key not in TEMPLATES:
        raise ValueError(f"Unknown template '{key}'. Available: {', '.join(TEMPLATES)}")
    return Identity(template=key, **TEMPLATES[key][1])


def languages_for_locale(locale: str) -> list[str]:
    """The Accept-Language list Chrome normally uses for one preferred locale."""
    base = locale.split("-")[0]
    result = [locale] if base == locale else [locale, base]
    if base != "en":
        result += ["en-US", "en"]
    return result


# ----------------------------------------------------------------- derived values


def host_os() -> str:
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def effective_os(identity: Identity) -> str:
    return host_os() if identity.os == "native" else identity.os


def overrides_os(identity: Identity) -> bool:
    """True when pages are shown another OS than the one really running."""
    return identity.os not in ("native", host_os())


def build_user_agent(os_name: str, chrome_major: int) -> str:
    return (f"Mozilla/5.0 ({OS_INFO[os_name].ua_token}) AppleWebKit/537.36 "
            f"(KHTML, like Gecko) Chrome/{chrome_major}.0.0.0 Safari/537.36")


@lru_cache(maxsize=1)
def available_timezones() -> tuple[str, ...]:
    return tuple(sorted(z for z in zoneinfo.available_timezones() if z not in _NOT_ZONES))


def resolutions_for(os_name: str) -> list[tuple[int, int]]:
    """Screen sizes to offer for an OS (unscaled panels for Windows/Linux)."""
    if os_name == "macos":
        return sorted(MAC_SCREENS)
    return sorted(PANELS | {(1536, 864), (1707, 960)})


def _pc_screen_ok(width: int, height: int, scale: float | None) -> bool:
    for factor in (scale,) if scale else PC_SCALES:
        if any(abs(w / factor - width) <= 1 and abs(h / factor - height) <= 1 for w, h in PANELS):
            return True
    return False


# --------------------------------------------------------------------- validation


@dataclass(frozen=True)
class Issue:
    level: str        # "error" blocks launching, "warning" does not
    field: str
    message: str

    def __str__(self) -> str:
        return f"{self.field}: {self.message}"


def validate_profile(profile: Profile, browser_version: str | None = None) -> list[Issue]:
    """Return every problem found; an empty list means a consistent profile.

    ``browser_version`` is the installed browser. When known, a custom User-Agent
    naming another major version is an error.
    """
    issues: list[Issue] = []
    ident = profile.identity

    def error(name, message):
        issues.append(Issue("error", name, message))

    def warn(name, message):
        issues.append(Issue("warning", name, message))

    if not profile.name.strip():
        error("name", "must not be empty")
    elif len(profile.name) > 60 or not profile.name.isprintable():
        error("name", "must be at most 60 printable characters")
    elif re.fullmatch(r"profile_\d+", profile.name.strip(), re.I):
        error("name", "must not look like a profile ID")
    if profile.webrtc_policy not in WEBRTC_POLICIES:
        error("webrtc_policy", f"unknown policy '{profile.webrtc_policy}'")
    elif profile.webrtc_policy != "disable_non_proxied_udp":
        warn("webrtc_policy", "this policy can reveal your public IP address through WebRTC")
    if ident.webgl not in WEBGL_CHOICES:
        error("webgl", f"must be one of {', '.join(WEBGL_CHOICES)}")

    if ident.os not in OS_CHOICES:
        error("os", f"must be one of {', '.join(OS_CHOICES)}")
        return issues  # everything below is relative to a known OS
    os_name = effective_os(ident)
    info = OS_INFO[os_name]
    if overrides_os(ident):
        warn("os", f"pages will be told '{info.label}', but the real system is "
                   f"{OS_INFO[host_os()].label}; fonts, GPU and network behaviour still reveal it")

    if ident.platform is not None:
        native_linux = ident.os == "native" and os_name == "linux" and ident.platform.startswith("Linux ")
        if ident.platform != info.navigator_platform and not native_linux:
            error("platform", f"'{ident.platform}' does not match {info.label} "
                              f"(expected '{info.navigator_platform}')")

    if ident.user_agent is not None:
        match = _CHROME_UA.match(ident.user_agent)
        if not match:
            error("user_agent", "is not a desktop Chrome User-Agent; leave it empty for automatic")
        else:
            if match["system"] != info.ua_token:
                error("user_agent", f"names '{match['system']}', which does not match {info.label} "
                                    f"('{info.ua_token}')")
            if browser_version and match["major"] != browser_version.split(".")[0]:
                error("user_agent", f"claims Chrome {match['major']} but the installed browser is "
                                    f"{browser_version}; leave it empty to follow updates automatically")

    if ident.languages is not None:
        if not ident.languages:
            error("languages", "must contain at least one language, or be left at the default")
        bad = [tag for tag in ident.languages if not _LANG_TAG.match(tag)]
        if bad:
            error("languages", f"invalid language tag(s): {', '.join(bad)}")
        if len(set(ident.languages)) != len(ident.languages):
            error("languages", "contains duplicates")
    if ident.locale is not None:
        if ident.locale not in LOCALES:
            error("locale", f"'{ident.locale}' is not a supported language-region pair such as en-US")
        elif not ident.languages:
            error("locale", "is set while the browser language is not; set both or neither")
        elif ident.languages[0].split("-")[0] != ident.locale.split("-")[0]:
            error("locale", f"'{ident.locale}' does not match the first browser language "
                            f"'{ident.languages[0]}'")

    if ident.timezone is not None and ident.timezone not in available_timezones():
        error("timezone", f"'{ident.timezone}' is not a valid IANA timezone such as Europe/Paris")

    width, height, scale = ident.screen_width, ident.screen_height, ident.device_scale_factor
    if (width is None) != (height is None):
        error("screen", "width and height must be set together")
    elif width is not None:
        if os_name == "macos":
            scales = MAC_SCREENS.get((width, height))
            if scales is None:
                error("screen", f"{width}x{height} is not a known macOS screen size")
            elif scale is not None and scale not in scales:
                error("device_scale_factor", f"{scale:g} does not occur with {width}x{height} on macOS")
        elif not _pc_screen_ok(width, height, scale):
            at = f" at scale {scale:g}" if scale else ""
            error("screen", f"{width}x{height}{at} does not correspond to a real display")
    elif scale is not None:
        error("device_scale_factor", "needs a screen resolution as well")
    allowed_scales = (1.0, 2.0) if os_name == "macos" else PC_SCALES
    if scale is not None and scale not in allowed_scales:
        error("device_scale_factor", f"must be one of {', '.join(f'{s:g}' for s in allowed_scales)}")

    cores = ident.hardware_concurrency
    if cores is not None and cores not in (MAC_CPU_COUNTS if os_name == "macos" else CPU_COUNTS):
        error("hardware_concurrency", f"{cores} is not a realistic CPU thread count for {info.label}")
    memory = ident.device_memory
    if memory is not None and memory not in MEMORY_SIZES:
        error("device_memory", f"Chrome only reports {', '.join(map(str, MEMORY_SIZES))} GB")
    if os_name == "macos" and memory is not None and memory < 8:
        error("device_memory", "Macs supported by current Chrome have at least 8 GB")
    if cores and memory and cores >= 16 and memory <= 4:
        warn("device_memory", f"{cores} CPU threads with only {memory} GB of memory is unusual")
    return issues


def errors_only(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.level == "error"]


def describe_host() -> str:
    return f"{host_platform.system()} {host_platform.release()} ({host_platform.machine()})"
