# Browser profiles for automated checks

Needs Chrome, Python 3.12 and Selenium 4 (Selenium Manager fetches ChromeDriver).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install "selenium>=4.20"

python browser_manager.py create desktop-fr --lang fr-FR --timezone Europe/Paris --ua-suffix "SRChecks/1.0"
python browser_manager.py use desktop-fr
python browser_manager.py launch
python attach_example.py https://example.com
python browser_manager.py stop
```

## Starting Chrome by hand

```powershell
$dir = "$env:LOCALAPPDATA\browser-checks\profiles\desktop-fr"
& "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" `
  "--user-data-dir=$dir" `
  "--remote-debugging-port=0" `
  "--lang=fr-FR" `
  "--window-size=1366,768" `
  "--no-first-run" `
  "--no-default-browser-check"
Get-Content "$dir\DevToolsActivePort"   # first line is the port
```

| Flag | Purpose |
| --- | --- |
| `--user-data-dir` | Separate cookies, storage and cache. Since Chrome 136, debugging is ignored on your default Chrome folder, so this is required. |
| `--remote-debugging-port=0` | Turns on CDP on a free port, which Chrome writes to `DevToolsActivePort`. |
| `--lang` | Browser interface language. |
| `--window-size` | Outer window size; the exact viewport is set through CDP. |
| `--no-first-run`, `--no-default-browser-check` | Skip the startup prompts. |

Quote each flag, start the path with `&`, and leave nothing after a line-ending backtick.

Any program on the PC can control Chrome through the debugging port. It listens
on localhost only: do not expose it, and do not sign in to personal accounts there.

## Settings

Viewport, timezone, locale and User-Agent label are saved per profile in
`%LOCALAPPDATA%\browser-checks\profiles.json` and applied by `attach()`. They cover
one tab for the length of one connection. After opening a new tab, call
`apply_settings(driver, cfg)` again, with `cfg` from `resolve()`.
