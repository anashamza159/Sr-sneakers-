# Tests

## What was tested

| File | SHA-256 | How it was tested |
| --- | --- | --- |
| ARM64 release APK, 95,493,067 bytes | `58ec26f9405531172a115e9460730601ecb495d90066d4232d34bbc3f3cc7ee6` | Signature verified. Installed on Android 11 and its interface opened. **Loading web pages was not confirmed**, see below |
| x86_64 release APK, same sources | not published | Every test in the tables below |

The devices were software emulators with Android 11 and Android 14. **No real phone was used.**

### ARM64

An x86 emulator that translates ARM code installed the APK as `arm64-v8a` and showed the home screen. When the engine started, the translator stopped with `Undefined instruction 0x7ee1b800`. That is `fcvtzu d0, d0`, a basic instruction that every 64-bit ARM processor has. Mozilla's official Firefox 162.0 for ARM64 stopped on the same emulator at the same instruction, so this is a gap in the translator and not evidence of a fault in the app. It also means that a page on ARM still has to be tried on a real phone.

## Acceptance tests, final build, Android 11

| Test in the specification | What was checked | Result |
| --- | --- | --- |
| 1. Initial installation | Fresh install opens with the Default profile and loads pages | Pass |
| 2. Profile persistence | Every value the page reports is the same after a forced stop. Canvas is left out, because "Randomise" changes it on purpose | Pass |
| 3. Profile switching | Exact dialog text. Cancel changes nothing. Continue applies user agent, platform, screen, languages, time zone, touch and WebGL names. Workers and request headers agree | Pass |
| 4. Storage isolation | Cookies, localStorage, IndexedDB, Cache Storage and service workers across three profiles. Keep keeps. Clear erases only the profile being opened | Pass |
| 5. WebRTC | Four modes, see below | Pass with a local STUN responder. **Incomplete: the specification asks for independent leak-test sites, which could not be used from the test machine** |
| 6. Application restart | The active profile and its website data are still there | Pass |
| 7. Configuration consistency | 14 unit tests of the rules, and the built-in check page for four templates (compact phone, tablet, Mac, Linux). Phone and Windows are covered by test 3 | Pass |

An earlier build passed the same acceptance tests on Android 14.

### Profile switching at the level of the system

Read from the device as root after each step:

- Every switch starts a new process.
- Each profile has its own folder, `files/engine/<profile id>`. The browser process had files open in the active profile's folder only.
- The cookie database of the first profile kept the same checksum while the two others were used.

## Controls, final build

| Control | Device | Result |
| --- | --- | --- |
| Canvas: Standard is the same after a restart, Randomise changes, Block hides the picture | Android 11 | Pass |
| WebGL names of the phone and Windows templates | Android 11 | Pass |
| Check page for the compact phone, tablet, Mac and Linux templates | Android 11 | Pass |
| Reset the active profile | Android 11 | Pass |
| Light theme | Android 11 | Pass |
| Duplicate, rename and delete a profile | Android 11 | Pass |
| Unknown address page, certificate warning, HTTPS only | Android 11 | Pass |
| WebRTC Relay only and Off | Android 14 | Pass |
| WebRTC Standard and Hide local network | Android 11 | Pass |
| Find in page, with match count | Android 14 | Pass |
| Pop-up blocking and "Always allow here" | Android 14 | Pass |
| Confirm dialogs, drop-down lists, location request with Block | Android 14 | Pass |
| Downloads: complete file, a page cannot choose the folder | Android 14 | Pass |
| Bookmarks and history | Android 14 | Pass |
| Private tabs leave no history and vanish on restart | Android 14 | Pass |
| JavaScript off for one site | Android 14 | Pass |

Some steps failed first because of the test set-up and passed when repeated: the emulator started without the option that hides Android's button bar, a wrong port on the second device, and a WebRTC step that chose the value already active. The app was not changed in between.

## Not tested

- Any real phone, and loading pages on ARM64
- Independent WebRTC leak-test sites, and any VPN
- Camera and microphone, protected video, very large downloads
- Battery use, long sessions, many tabs

## Found and fixed by these tests

- After a switch, the app sometimes closed without reopening, because the engine ended the process first.
- The engine replaced a graphics name it did not know with "Generic Renderer".
- The engine rounds pixel ratios. Templates now use exact values, and the editor warns about others.
- A desktop page on a narrow phone reported a window taller than its screen.
- Find in page did not count matches.
- A "Standard" canvas still had noise from a second protection layer in the engine, so it changed after a restart.

## Run them

```bash
./gradlew :app:testX64DebugUnitTest :app:lintX64Release

cd e2e
node server.mjs &                    # local test site and STUN responder
adb reverse tcp:8099 tcp:8099
python3 scenarios.py all             # acceptance tests
python3 controls.py all              # other controls
```

Start the emulator with `-prop qemu.hw.mainkeys=1`, otherwise the scripts cannot read the bottom bar. `error_pages` also needs a self-signed certificate: start the server with `TLS_KEY=key.pem TLS_CERT=cert.pem`. `https_only` needs `adb root`. With several devices attached, set `ANDROID_SERIAL`, and `PORT` for a second server.

## Check on your phone

1. Install the ARM64 APK and open any website.
2. Create a profile, switch to it, then open Menu, Settings, "Check what pages see". It should say "The profile is applied".
3. With your VPN on, open <https://browserleaks.com/webrtc> and <https://ipleak.net>. Only the VPN's address may appear.
4. Repeat step 3 after switching profile.
