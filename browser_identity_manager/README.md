# Browser Identity Manager

A desktop application (plus command line) that keeps several browser profiles completely
separate: each has its own cookies, storage, history and settings. It drives an ordinary Chrome or
Chromium through Selenium 4. There is no custom browser to build.

It is meant for keeping accounts and projects apart, for privacy (WebRTC leak protection), and for
testing how websites behave in another language, timezone or screen size. It is **not** an anonymity
tool and does not hide that the browser is automated. Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Install on Windows (PowerShell)

1. Install Python 3.11 or newer and Google Chrome (skip what you already have), then open a **new**
   PowerShell window:

   ```powershell
   winget install --id Python.Python.3.12 -e
   winget install --id Google.Chrome -e
   ```

2. Go to this folder, create a virtual environment and install the dependencies:

   ```powershell
   cd path\to\browser_identity_manager
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Start the application:

   ```powershell
   .\.venv\Scripts\python.exe main.py
   ```

Calling `.venv\Scripts\python.exe` directly avoids PowerShell's script execution policy. If you
prefer `.\.venv\Scripts\Activate.ps1`, you can then simply type `python main.py`.

**ChromeDriver** needs no manual step: Selenium Manager downloads the version matching your browser
on the first launch, which needs internet access once per browser version. If Chrome is missing, it
also downloads "Chrome for Testing".

### Linux and macOS

```bash
sudo apt install python3-tk python3-venv      # Debian/Ubuntu; macOS with Homebrew: brew install python-tk
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

On Linux on ARM, install `chromium` and its driver from your distribution and set `driver_path` in
`config/settings.json`. Do not run the application as root: Chrome's sandbox is then unavailable.

## First steps

1. The first start creates a profile named *Default*. Press **Launch browser**.
2. **Profiles > New profile**: enter a name. Keep "This computer" unless you are testing another
   environment.
3. **Edit** sets language, timezone, screen and so on. Impossible combinations are explained and
   cannot be saved. Changes apply at the next launch.
4. **Switch to** asks what to do with the data of the profile you are *opening*:

   | Choice | Effect |
   |---|---|
   | Switch and preserve existing data | You stay signed in |
   | Switch and clear cookies | Signed out; other website data stays |
   | Switch and clear cookies and website storage | Also removes localStorage, databases, offline data |
   | Cancel | Nothing happens |

The profile you leave always keeps its data. Closing the application closes the browser and saves
everything; the next start selects the same profile and reopens its tabs.

## Command line

In PowerShell, replace `python` with `.\.venv\Scripts\python.exe` unless the environment is active.

```text
python main.py                                   desktop interface
python main.py --create-profile "Profile A"      add --template windows-laptop for a template
python main.py --profile "Profile A"             open the browser; Ctrl+C closes it
python main.py --list-profiles
python main.py --delete-profile "Profile A"      asks first; --yes skips the question
python main.py --export "Profile A"              --output PATH chooses file or folder
python main.py --import profile.json             always creates a new profile
python main.py --clear-cookies "Profile A"
python main.py --diagnostics                     writes JSON and TXT to reports/
```

Templates: `native`, `windows-desktop`, `windows-laptop`, `macbook-air`, `linux-desktop`.
The exit code is 0 on success, 1 on failure and 2 for invalid arguments.

## Python API

```python
from core.service import (create_profile, load_profile, save_profile, switch_profile, delete_profile,
                          list_profiles, export_profile, import_profile)

profile = create_profile("Profile A", template="windows-laptop")
load_profile(profile.id).identity.timezone = "Europe/Paris"
save_profile(profile.id)                          # raises ProfileValidationError if inconsistent
switch_profile(profile.id, clear_cookies=False, clear_storage=False)
```

`delete_profile` and the clear options act immediately; asking the user is the caller's job.
`core.service.service().browser.driver` is the Selenium driver, `.close()` ends the browser.

## Network privacy status

| Status | Meaning |
|---|---|
| GREEN | The strict policy is active and WebRTC offered no address |
| YELLOW | Not tested, inconclusive, or a policy that permits direct connections |
| RED | WebRTC exposed a local address, or a public one not known to be your normal address |

The default policy is *Strict*. It can slow down or break video calls; choose *Balanced* for profiles
used for calls. Each launch runs a check that contacts nobody. **Open diagnostics** additionally asks
a STUN server (Google's by default; change or empty it in Settings). VPN connections are never changed.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest                                 # about 75 seconds; use a real desktop or xvfb-run
```

The tests use a real headless browser, a local website and a local STUN server, in temporary folders.
They cover isolation, persistence, selective clearing, killed browser and killed application, WebRTC
policy and the interface. See also the [example diagnostics report](docs/example_diagnostics.txt).

## Files

```text
main.py                    entry point and command line
core/service.py            facade and public Python functions
core/identity_config.py    identity model, templates, validate_profile()
core/profile_manager.py    profile folders, backups, import and export
core/browser_manager.py    launch, verification, crash detection, recovery
core/injection.py, cdp.py  applies the identity to every tab, frame and worker
core/network_privacy.py    WebRTC policy and verdict
core/storage_manager.py    clearing data, remembering tabs
core/local_pages.py        start page and diagnostics page (127.0.0.1 only)
core/diagnostics.py        13-point self-test and reports
gui/                       desktop interface
config/ profiles/ logs/ reports/   created at run time, ignored by git
```

Set the `BIM_HOME` environment variable to keep the run-time folders somewhere else.

**Treat `profiles/` like a password store.** Anyone who can copy it may be able to use your sessions.
Exports contain settings only. Open these folders only with this application.

## Problems

| Message | What to do |
|---|---|
| "The browser could not be started" | Install or update Chrome. Offline, set `driver_path` in `config/settings.json` |
| "... is in use by a running browser" | Close the other window or copy of the application |
| "Damaged configuration" | Both `identity.json` and its backup are invalid: correct the file or delete the profile |
| Anything else | See `logs/app.log`: one JSON object per line, without passwords, cookies or full URLs |
