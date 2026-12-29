"""Browser Identity Manager: desktop interface (no arguments) or command line."""

from __future__ import annotations

import argparse
import signal
import sys
import time

if sys.version_info < (3, 11):
    sys.exit("Browser Identity Manager needs Python 3.11 or newer.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description="Manage isolated, persistent browser profiles. "
                    "Without arguments the desktop interface opens.",
        epilog="Profiles can be given by name or by ID, for example \"Profile A\" or profile_002.")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--profile", metavar="NAME", help="open the browser with this profile")
    action.add_argument("--create-profile", metavar="NAME", help="create a profile")
    action.add_argument("--list-profiles", action="store_true", help="list all profiles")
    action.add_argument("--delete-profile", metavar="NAME", help="delete a profile and its browsing data")
    action.add_argument("--export", metavar="NAME", help="export a profile's configuration to JSON")
    action.add_argument("--import", metavar="FILE", dest="import_file", help="import a configuration")
    action.add_argument("--clear-cookies", metavar="NAME", help="delete a profile's cookies")
    action.add_argument("--diagnostics", action="store_true", help="test everything and write a report")
    parser.add_argument("--template", metavar="NAME", help="with --create-profile: starting configuration")
    parser.add_argument("--output", metavar="PATH", help="with --export: target file or folder")
    parser.add_argument("--yes", action="store_true", help="skip the confirmation question")
    parser.add_argument("--headless", action="store_true", help="with --profile: no visible window")
    parser.add_argument("--verbose", action="store_true", help="show log messages")
    return parser


def confirm(question: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        print("Confirmation is required; add --yes to run this without a prompt.", file=sys.stderr)
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def list_profiles(service) -> None:
    rows = [("", "ID", "NAME", "STATUS", "SYSTEM", "LAST USED")]
    for p in service.list_profiles():
        rows.append(("*" if p.id == service.active_id else "", p.id, p.name, p.status, p.identity.os,
                     (p.last_used_at or "never")[:16].replace("T", " ")))
    widths = [max(len(row[i]) for row in rows) for i in range(6)]
    for row in rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())
    print("\n* = selected profile. Times are UTC.")


def run_browser(service, profile_id: str, headless: bool) -> int:
    # A terminated CLI must still close the browser and save its data.
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        status = service.launch(profile_id, headless)
        print(f"Browser {status.browser_version} is running with '{service.profiles.get(profile_id).name}'.")
        for check in status.checks:
            if check.status != "ok":
                print(f"Warning: {check.name} is not in effect (expected {check.expected}, "
                      f"page sees {check.actual}).")
        print(f"Network privacy: {status.privacy.status} - {status.privacy.summary}")
        print("Close the browser window or press Ctrl+C to finish.", flush=True)
        while service.status.running:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nClosing the browser...")
    finally:
        service.close()
    if service.status.last_exit == "crashed":
        print("The browser ended unexpectedly. The profile was checked and is still usable.",
              file=sys.stderr)
        return 1
    return 0


def run_cli(args: argparse.Namespace) -> int:
    from core.service import IdentityService

    service = IdentityService(verbose=args.verbose)
    for profile_id in service.recovered:
        print(f"Recovered {profile_id} after an unexpected shutdown.")
    if args.create_profile is not None:
        profile = service.create_profile(args.create_profile, args.template)
        print(f"Created '{profile.name}' ({profile.id}).")
    elif args.list_profiles:
        list_profiles(service)
    elif args.profile is not None:
        return run_browser(service, service.profiles.resolve(args.profile), args.headless)
    elif args.delete_profile is not None:
        profile_id = service.profiles.resolve(args.delete_profile)
        if not confirm(f"Permanently delete '{args.delete_profile}' with its cookies, history and "
                       "website data?", args.yes):
            print("Nothing was deleted.")
            return 1
        service.delete_profile(profile_id)
        print(f"Deleted '{args.delete_profile}'.")
    elif args.export is not None:
        path = service.export_profile(service.profiles.resolve(args.export), args.output or ".")
        print(f"Exported to {path.resolve()} (configuration only, no cookies).")
    elif args.import_file is not None:
        profile = service.import_profile(args.import_file)
        print(f"Imported as '{profile.name}' ({profile.id}).")
    elif args.clear_cookies is not None:
        profile_id = service.profiles.resolve(args.clear_cookies)
        if not confirm(f"Delete all cookies of '{args.clear_cookies}'? You will be signed out of "
                       "websites.", args.yes):
            print("Nothing was deleted.")
            return 1
        service.clear_cookies(profile_id)
        print(f"Cookies of '{args.clear_cookies}' were deleted. Settings and website storage were kept.")
    elif args.diagnostics:
        from core.diagnostics import FAIL, run_diagnostics, save_report

        report = run_diagnostics(service, progress=lambda text: print(f"... {text}", flush=True))
        paths = save_report(report, service.paths.reports)
        print("\n" + report.to_text())
        print("Saved:", *paths, sep="\n  ")
        return 1 if report.overall == FAIL else 0
    return 0


def run_gui() -> int:
    try:
        import tkinter
    except ImportError:
        print("The desktop interface needs Tk. Linux: sudo apt install python3-tk. "
              "macOS (Homebrew): brew install python-tk.", file=sys.stderr)
        return 1
    from gui.dashboard import run

    try:
        return run()
    except tkinter.TclError as exc:
        print(f"The desktop interface could not open ({exc}). The command line still works: "
              "python main.py --help", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for option, needs in (("template", "create_profile"), ("output", "export")):
        if getattr(args, option) is not None and getattr(args, needs) is None:
            parser.error(f"--{option} can only be used with --{needs.replace('_', '-')}")
    try:
        from core.errors import IdentityManagerError
        actions = (args.create_profile, args.profile, args.delete_profile, args.export,
                   args.import_file, args.clear_cookies)
        is_cli = args.list_profiles or args.diagnostics or any(a is not None for a in actions)
        try:
            return run_cli(args) if is_cli else run_gui()
        except IdentityManagerError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
    except ModuleNotFoundError as exc:
        print(f"Missing dependency '{exc.name}'. Run: python -m pip install -r requirements.txt",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
