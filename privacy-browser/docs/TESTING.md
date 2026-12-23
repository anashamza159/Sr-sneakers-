# Tests

All tests ran on the signed, shrunk release build for x86_64, on two Android emulators: Android 11 and Android 14. The ARM64 APK comes from the same sources. **It was built and its signature checked, but it has not been run on a real phone**, because none was available.

The acceptance tests passed on both versions. Of the other controls, the WebRTC modes, private tabs and per-site JavaScript were tested on Android 14 only, and the check page for the templates, error pages, themes and profile management on Android 11 only. Fixes were made between runs: the last two (stable Standard canvas, one WebGL name) were followed by tests of the parts they touch, not by a second full run.

## Run them

```bash
./gradlew :app:testX64DebugUnitTest :app:lintX64Release

cd e2e
node server.mjs &                    # local test site and STUN responder
adb reverse tcp:8099 tcp:8099
python3 scenarios.py all             # acceptance tests
python3 controls.py all              # other controls
```

`error_pages` also needs a self-signed certificate: start the server with `TLS_KEY=key.pem TLS_CERT=cert.pem`. With several devices attached, set `ANDROID_SERIAL`.

The scripts use the app as a person would: they read the screen, tap, and compare what a web page, a worker and the web server each see.

## Results

| Test in the specification | What was checked | Result |
| --- | --- | --- |
| 1. Initial installation | Fresh install opens with the Default profile and loads pages | Pass |
| 2. Profile persistence | Every value the page reports is the same after a forced stop. Canvas is left out, because "Randomise" changes it on purpose | Pass |
| 3. Profile switching | Exact dialog text. Cancel changes nothing. Continue applies user agent, platform, screen, languages, time zone, touch and pointer. Workers and request headers agree | Pass |
| 4. Storage isolation | Cookies, localStorage, IndexedDB, Cache Storage and service workers across three profiles. Keep keeps. Clear erases only the profile being opened | Pass |
| 5. WebRTC | Standard shows masked `.local` names, Hide local network only the public address, Relay only nothing, Off removes the feature | Pass with a local STUN responder. **Independent leak-test sites were not reachable from the test machine** |
| 6. Application restart | The active profile and its website data are still there | Pass |
| 7. Configuration consistency | 14 unit tests of the rules, and the built-in check page for the templates | Pass |

| Control | Result |
| --- | --- |
| Pop-up blocking and "Always allow here" | Pass |
| Confirm dialogs, drop-down lists, location request with Block | Pass |
| Downloads: asks first, complete file, a page cannot choose the folder | Pass |
| Bookmarks, history, private tabs leave no history and vanish on restart | Pass |
| Find in page, with match count | Pass |
| JavaScript off for one site | Pass |
| Unknown address page, certificate warning | Pass |
| Duplicate, rename and delete a profile | Pass |
| Reset the active profile, light theme | Pass |
| Canvas: Standard is stable, Randomise and Block hide the real picture | Pass |

## Found and fixed by these tests

- After a switch, the app sometimes closed without reopening, because the engine ended the process first.
- The engine replaced a graphics name it did not know with "Generic Renderer".
- The engine rounds pixel ratios. Templates now use exact values, and the editor warns about others.
- A desktop page on a narrow phone reported a window taller than its screen.
- Find in page did not count matches.
- A "Standard" canvas still had noise from a second protection layer in the engine, so it changed after a restart.

## Check on your phone

1. Install the ARM64 APK and create a profile.
2. Open Menu, Settings, "Check what pages see". It should say "The profile is applied".
3. With your VPN on, open <https://browserleaks.com/webrtc> and <https://ipleak.net>. Only the VPN's address may appear.
4. Repeat step 3 after switching profile.

Not tested: HTTPS-only page, camera and microphone, protected video, very large downloads, battery use, and long sessions.
