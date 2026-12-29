# What this application can and cannot do

There are four different layers, and only the first two are configurable here.

| Layer | Example | Controlled here? |
|---|---|---|
| Browser configuration | WebRTC policy, languages, storage folder | Yes, with real Chrome settings |
| Values visible to JavaScript | `navigator.platform`, `screen.width`, time zone | Yes, with DevTools emulation |
| Operating system and hardware | fonts, GPU, audio, real CPU speed | No |
| Network | IP address, TLS, TCP/IP | No |

Changing a JavaScript-visible value does **not** change the computer. A Windows profile on Linux is still
Linux to anything that looks beyond those values.

## Configurable, and how

Each configured value is read back from a page at every launch. The dashboard and the diagnostics page
report values that did not take effect.

| Setting | Mechanism | Notes |
|---|---|---|
| User-Agent, client hints | `Emulation.setUserAgentOverride` | Automatic by default, so it follows browser updates |
| Platform | The same, plus a pre-load script | CDP alone does not cover workers or every navigation |
| Languages | `--accept-lang` | Header and `navigator.languages` |
| Locale, timezone | `Emulation.setLocaleOverride`, `setTimezoneOverride` | |
| Screen size, scale | `Emulation.setDeviceMetricsOverride` | Reported values; the window keeps its real size |
| CPU threads | `Emulation.setHardwareConcurrencyOverride` | Reported number, not performance |
| Device memory | Pre-load script | No CDP command exists; a script can detect the override |
| WebGL | Default, software rendering, or off | Vendor and renderer names are **not** faked |
| WebRTC | `--webrtc-ip-handling-policy` | See below |

## Not configurable

- **TLS fingerprint** (JA3/JA4): produced by Chrome's network library during the handshake.
- **TCP/IP characteristics** (window size, TTL, option order): produced by the operating system.
- **HTTP/2 and HTTP/3 behaviour** (settings, frame and header order): compiled into Chrome.
- **Operating system network characteristics** (DNS, MTU, routing, latency) and your IP address.
- **GPU characteristics**: image output, precision, supported extensions, speed.
- **Browser implementation differences**: this is always Chrome or Chromium; it cannot act as Firefox or Safari.
- **Native fingerprinting surfaces**: canvas, audio, fonts, media devices, speech voices, math results.

JavaScript injection cannot change any of these. Changing them would need a modified browser, another
operating system or network equipment, all outside this project. The closest honest alternative is to run the
profile on a real computer, or in a virtual machine, with the desired system.

## Automation stays visible

`navigator.webdriver` is `true` and Chrome shows its "controlled by automated test software" notice.
This is deliberate. The application does not bypass CAPTCHAs, bot detection, sign-in protection or access
restrictions, and some websites (including Google sign-in) may refuse automated browsers.

## WebRTC and VPNs

- The strict policy stops WebRTC from sending UDP outside a proxy. It protects against WebRTC revealing an
  address; it does not hide the address used for normal page loads, and it does not replace a VPN.
- GREEN means that this test found no exposure at that moment. DNS leaks and VPN dropouts are not tested.
- "Possibly VPN" next to an interface is a guess based on its name.

## Storage

- Cookies with an expiry date, localStorage and IndexedDB persist. **Session cookies** (without an expiry
  date) end when the browser closes, as in a normal browser, so some websites ask you to sign in again.
- sessionStorage and open tabs are restored from a snapshot taken at closing and every 5 seconds. After a
  crash, the last few seconds can be missing. Only the main page's sessionStorage is saved, not that of frames.
- The snapshot is unencrypted in the profile folder, as is Chrome's own website storage. ChromeDriver also
  makes Chrome use basic cookie encryption on Linux and macOS.
- While the browser runs, its debugging port on 127.0.0.1 is open to other programs on the same computer.
  This is inherent to Selenium.

## Small gaps

- A page that opens an empty pop-up can read some real values from it before the pop-up navigates.
- Only top-level tabs, frames and workers that Chrome reports through CDP are configured. Extension pages are not.

## No anonymity, no uniqueness guarantee

Profiles separate stored data. They do not make you anonymous: the IP address, behaviour, signed-in accounts
and the surfaces above can link them. An unusual combination of values can even make a browser *more*
recognisable. "This computer" is therefore the recommended template.

Values are never randomised. A stable, consistent configuration keeps website sessions working and makes test
results reproducible; constantly changing values do neither.
