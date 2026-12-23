# Architecture

Facet Browser is a Kotlin app around GeckoView, which is bundled in the APK. It does not use Android WebView.

## Layers

```mermaid
flowchart TB
  UI["1 Interface<br>ui/"]
  APP["2 Browser application<br>FacetApp.kt, browser/"]
  PM["3 Profile management<br>profile/ProfileManager"]
  PC["4 Privacy configuration<br>profile/Validator, Templates, engine/EngineConfig"]
  ST["5 Storage<br>data/, engine/ProfileStorage"]
  EN["6 Engine integration<br>engine/Engine"]
  NP["7 Network protection<br>Engine.applySettings, browser/Handlers"]
  GV["GeckoView 162<br>content, GPU and network processes"]
  UI --> APP
  APP --> PM
  APP --> NP
  PM --> PC
  PM --> ST
  PC -- "start-up file" --> EN
  ST -- "one directory" --> EN
  NP --> EN
  EN --> GV
```

| Layer | Folder in `app/src/main/java/app/facet/browser` | Responsibility |
| --- | --- | --- |
| Interface | `ui/` | Screens and dialogs |
| Browser application | `FacetApp.kt`, `browser/` | Tabs, navigation, prompts, permissions, downloads |
| Profile management | `profile/ProfileManager.kt` | The only place profiles are created, changed or activated |
| Privacy configuration | `profile/ProfileValidator.kt`, `ProfileTemplates.kt`, `PropertySupport.kt`, `engine/EngineConfig.kt` | Coherence rules, templates, translation to engine preferences |
| Storage | `data/`, `engine/ProfileStorage.kt` | SQLite for profiles, history, bookmarks, tabs. One engine directory per profile |
| Engine integration | `engine/Engine.kt`, `RestartActivity.kt` | One engine per process, orderly shutdown, restart |
| Network protection | `Engine.applySettings`, `browser/Handlers.kt` | Trackers, cookies, HTTPS, DNS, local network, permissions |

## How a profile reaches a page

```mermaid
sequenceDiagram
  participant U as User
  participant P as ProfileManager
  participant R as RestartActivity
  participant E as Engine
  participant W as Page
  U->>P: Continue in the switch dialog
  P->>P: validate, store the choice and the keep or clear answer
  P->>E: shut down, cookies and storage reach the disk
  E->>R: replace the process
  R->>P: new process reads the stored choice
  P->>P: erase this profile's data if Clear was chosen
  P->>E: preferences, languages, screen, time zone, directory
  Note over E: Everything is set before the engine starts
  E->>W: first request and first script see the profile
```

No script is injected. The values come from the engine itself, so pages, workers and request headers agree.

Changing the running engine would leave open pages and workers with a mixture of old and new values. That is why switching replaces the process.

## Profile lifecycle

1. **First start** creates one profile, "Default", with this device's real values and protections on.
2. **Create, edit, duplicate, reset, delete** happen only on a user action. Invalid configurations cannot be saved, and the app names the contradiction instead of correcting it.
3. **Activation** stores the profile id, then restarts the engine.
4. **App start** reads the stored id. Nothing is generated again.
5. **Deleting** removes the profile's settings, website data, bookmarks, history and tabs. The active profile cannot be deleted.

The canvas noise is the one value that is not constant: with **Randomise** (the default), the engine draws a new key for each session and site. Choose **Standard** for a canvas that stays the same.

## Storage isolation

Each profile has a directory, `files/engine/<profile id>`, and a cache folder with the same id. The engine is started with exactly one of them. This separates cookies, localStorage, IndexedDB, Cache Storage, service workers, HTTP cache, certificates and site permissions.

Session storage belongs to a tab. Tabs are stored per profile, so it does not cross profiles.

On switching, the user decides about the profile being **opened**:

- **Keep website data**: open it as it was left.
- **Clear website data**: erase its engine directory, cache and open tabs before the engine starts. If that is interrupted, it is repeated at the next start. Bookmarks and history stay.

Other profiles' directories are never passed to either operation.

Downloaded files go to a shared app folder and are listed per profile. They are not isolated.

## Data at rest

Profiles contain no passwords or keys. The database, settings and engine directories live in the app's private storage, which Android keeps from other apps and encrypts with the device. Backup and device transfer are switched off. A second encryption layer was not added: it would cover the profile list but not the cookies, which the engine must read itself.
