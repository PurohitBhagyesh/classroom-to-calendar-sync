"""Install and run the current user's macOS Classroom Sync LaunchAgent."""
import argparse
import os
from pathlib import Path
import plistlib
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
LABEL = "com.classroom.sync"
PLIST = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
LOGS = ROOT / "logs"


def job(course, days, interval):
    return {
        "Label": LABEL,
        "ProgramArguments": [str(ROOT / ".venv/bin/python"), "-Bu", str(Path(__file__).resolve()),
                             "run", "--course", course, "--days", str(days)],
        "WorkingDirectory": str(ROOT),
        "StartInterval": interval * 60,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "StandardOutPath": str(LOGS / "background.log"),
        "StandardErrorPath": str(LOGS / "background-error.log"),
    }


def run(course, days, preview=False):
    # Unattended runs never request interactive sign-in, AI generation or guide mail.
    os.umask(0o077)
    os.environ.update(GEMINI_API_KEY="", RECIPIENT_EMAIL="")
    sys.path.insert(0, str(ROOT))
    from main import AuthManager, CalendarClient, TasksClient, SyncManager
    from config import TOKEN_FILE
    print(datetime.now().isoformat(timespec="seconds"), "Starting scheduled sync")
    if not TOKEN_FILE.is_file():
        sys.exit("No Google login. Run python main.py setup first.")
    auth = AuthManager()
    manager = SyncManager(auth.classroom_client(),
                          None if preview else CalendarClient(auth.get_calendar_service()),
                          None if preview else TasksClient(auth.get_tasks_service()))
    manager.gemini_solver = None
    stats, _ = manager.sync(filter_course_name=course, max_age_days=days, dry_run=preview)
    print(datetime.now().isoformat(timespec="seconds"), stats)
    return int(bool(stats.errors))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "stop", "status", "run", "preview"])
    parser.add_argument("--course", default="5th Sem")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--interval", type=int, default=30)
    args = parser.parse_args()
    if args.interval < 1 or args.days < 0:
        parser.error("Use a positive interval and nonnegative age.")
    if args.action in ("run", "preview"):
        return run(args.course, args.days, args.action == "preview")
    domain = f"gui/{os.getuid()}"
    target = f"{domain}/{LABEL}"
    if args.action == "status":
        return subprocess.call(["launchctl", "print", target])
    if args.action == "install" and not (ROOT / "token.json").is_file():
        sys.exit("Run python main.py setup before installing.")
    if PLIST.exists():
        current = plistlib.loads(PLIST.read_bytes())
        if current.get("Label") != LABEL or str(ROOT) != current.get("WorkingDirectory"):
            sys.exit("Another installation owns this LaunchAgent. Check its path before replacing it.")
    if subprocess.call(["launchctl", "print", target], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL) == 0:
        subprocess.run(["launchctl", "bootout", target], check=True)
    if args.action == "stop":
        PLIST.unlink(missing_ok=True)
        print("Automatic sync disabled.")
        return
    LOGS.mkdir(mode=0o700, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps(job(args.course, args.days, args.interval)))
    subprocess.run(["plutil", "-lint", str(PLIST)], check=True)
    if subprocess.call(["launchctl", "bootstrap", domain, str(PLIST)]):
        sys.exit("Login file installed but not loaded. Run ./run.sh autostart in Terminal, "
                 "then verify with ./run.sh autostart-status.")
    print(f"Scheduled at login and every {args.interval} minutes. Logs in {LOGS}")


if __name__ == "__main__":
    sys.exit(main())
