# Facet Browser

An Android browser with separate, permanent privacy profiles and a one-tap switch between them. It is built on GeckoView, Mozilla's Firefox engine, which ships inside the app. It is not a WebView wrapper.

- Each profile has its own identity settings (user agent, platform, screen, languages, time zone, WebGL names, canvas, WebRTC) and its own cookies and website data.
- Values are set in the engine before it starts, so pages, workers and request headers agree.
- The app checks that a profile's settings fit together and names anything the engine cannot do.
- It sends no usage data.

A profile does not change your IP address and does not make you undetectable. Read [docs/LIMITS.md](docs/LIMITS.md).

| Document | Content |
| --- | --- |
| [docs/AUDIT.md](docs/AUDIT.md) | What FpBrowser contains and why it could not be extended |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Modules, data flow, profile lifecycle, isolation |
| [docs/BUILD.md](docs/BUILD.md) | Build, sign, install, update the engine |
| [docs/TESTING.md](docs/TESTING.md) | Tests and their results |
| [docs/LIMITS.md](docs/LIMITS.md) | What a profile cannot change, VPN notes, known gaps |

Requires Android 8.0 or later. Release builds are for ARM64 phones and tablets.
