# Repository audit: FpBrowser

Inspected: <https://github.com/wyxwyxwxy/FpBrowser>, commit `9759ac1` (26 October 2026), the only commit. Every statement below was read in the source or run, not taken from its README.

## What it is

| Item | Finding |
| --- | --- |
| Size and language | 45 files, about 3,400 lines of Kotlin in `app/src/main/java/com/fpbrowser/app`, one 634-line JavaScript file `res/raw/fp_inject.js` |
| Interface | Jetpack Compose, Material 3. Text is Chinese |
| Data | Room database, one table of profiles |
| Build | Gradle, compileSdk and targetSdk 35, minSdk 26. No release signing is configured |
| **Engine** | **The phone's own Android System WebView.** There is no Chromium source and no engine of its own |
| **Licence** | **None.** Without a licence, the code is all rights reserved, so it cannot be copied into another product |
| Its own test | `node tools/test-inject.mjs`: 34 of 34 pass. It tests the script in Node, not in a browser |

## How its fingerprinting works

`BrowserActivity.kt:329` registers `fp_inject.js` with `addDocumentStartJavaScript`. The script replaces JavaScript getters such as `navigator.platform` and wraps `RTCPeerConnection` (`fp_inject.js:536-580`).

That approach cannot satisfy this specification:

1. **Workers are not covered.** The script contains no handling for Web Workers, shared workers or service workers, so a worker reports the real values while the page reports the invented ones.
2. **It is visible.** The configuration sits in a page-readable global, `window.__FP_CONFIG__`, and replaced getters can be recognised.
3. **It breaks sites.** The desktop switch stores its state in `window.name`, which belongs to websites.
4. **The identities contradict the engine.** Its templates include Safari and iPhone running on Android's Chromium WebView. Engine behaviour gives that away at once.
5. **It repairs silently.** `ProfileSanitizer.kt` replaces invalid values with defaults without telling the user, which this specification forbids.

## Isolation, security and bugs

- Isolation uses eight fixed processes (`:web1` to `:web8`) and `setDataDirectorySuffix`. On Android 8 that call does not exist, so profiles share data.
- Deleting a profile removes its database row only (`ProfileRepository.kt:23`). Its cookies and storage stay on the phone.
- There is no way to clear one profile's data.
- Mixed content is always allowed (`BrowserActivity.kt:314`), and certificate errors can be clicked through (`:463`).
- Every site permission is refused (`:536`), so camera, microphone and location never work.
- Six profiles are created automatically on first start.
- Switching has no confirmation.

## Feature comparison

| Feature | Existing support in FpBrowser | Required modification |
| --- | --- | --- |
| Real browser engine | No, system WebView | Replace the engine |
| Tabs, back, forward, reload | Yes | Rebuild on the new engine |
| Bookmarks, history, private tabs | No | Add |
| Downloads | Partly, Android's download service without the page's session | Use the engine's own response |
| Profiles stored permanently | Yes | Add icons, last used, summary, reset, stricter validation |
| Profiles never made automatically | No, six are seeded | One default profile only |
| Values applied before page scripts | Pages only | Pages, workers and headers |
| User agent, platform, screen, languages, time zone | JavaScript getters | Engine preferences |
| WebGL names | JavaScript wrapper | Engine preference |
| Canvas | JavaScript noise | Engine protection |
| WebRTC | JavaScript wrapper | Engine network policy |
| Device memory | JavaScript getter | Not available in Firefox's engine. Reported as unsupported |
| Location | Coordinates can be faked in JavaScript | Allow or block. Faking is reported as unsupported |
| Consistency check | Repairs silently | Explain, never change |
| Website data isolation | Android 9 and later | All supported versions |
| Keep or clear on switching | No | Add |
| Delete a profile's data with the profile | No | Add |
| Switching with confirmation | No | Add |
| Site permissions | All refused | Ask, allow, block per site |
| Tracker, cookie, HTTPS and pop-up controls | No | Engine settings |
| Proxy per profile | Yes | Not in this specification, left out |

## Decision

The licence rules out reusing the code, and points 1 to 4 come from the engine choice, not from a fixable bug. Two alternatives were considered:

- **Chromium or Kiwi.** Kiwi's repository could not be reached from the build machine (HTTP 403), so it was not inspected. A Chromium fork would need engine patches for each property and rebasing for every security release.
- **GeckoView**, Mozilla's engine library for Android, the engine behind Firefox for Android. It is a full engine shipped inside the app, licensed under MPL-2.0. It already has native controls for almost every property on the list.

Facet Browser is therefore new code on **GeckoView 162**. Nothing was copied from FpBrowser.
