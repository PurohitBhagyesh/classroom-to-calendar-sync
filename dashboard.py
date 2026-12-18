"""One JSON request per process. Keep third-party logs out of the UI."""
import contextlib
import json
import os
import sqlite3
import sys
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "automation"))
from config import BASE_DIR, DATABASE_FILE, CREDENTIALS_FILE, TOKEN_FILE, DEFAULT_RECIPIENT_EMAIL


def row(title, detail, due="", kind="", day=False):
    stamp = ""
    if due:
        dt = datetime.fromisoformat(due)
        if not day and dt.tzinfo:
            dt = dt.astimezone()
        stamp = dt.strftime("%Y-%m-%d" if day else "%Y-%m-%d %H:%M")
    return dict(title=title, detail=detail, due=stamp, kind=kind)


def run(action, arg="", ai=False, mail=False):
    rows = []
    if action == "overview":
        if DATABASE_FILE.exists():
            with sqlite3.connect(DATABASE_FILE.as_uri()+"?mode=ro", uri=True) as db:
                db.row_factory = sqlite3.Row
                for r in db.execute("SELECT * FROM sync_records WHERE deadline_iso != ''"):
                    rows.append(row(r["item_title"], r["course_name"] + (" • "+r["file_name"] if r["file_name"] else ""),
                                    r["deadline_iso"], "PDF" if r["file_name"] else "Classroom", r["is_all_day"]))
        rows.sort(key=lambda r: r["due"])
        return "Saved deadlines on this Mac", rows
    if action == "setup":
        for label, present in [("Google OAuth credentials", CREDENTIALS_FILE.exists()),
                               ("Saved sign-in (check access to verify)", TOKEN_FILE.exists()),
                               ("Gemini key • optional", os.getenv("GEMINI_API_KEY")),
                               ("Email recipient • optional", DEFAULT_RECIPIENT_EMAIL)]:
            rows.append(row(label, "Configured" if present else "Missing"))
        return "Local configuration", rows
    if action == "pdf":
        from pdf_extractor import PDFDeadlineExtractor
        path = Path(arg) if arg else BASE_DIR/"sample_assignment.pdf"
        extractor = PDFDeadlineExtractor()
        for d in extractor.extract_deadlines(extractor.extract_text(str(path)), file_name=path.name):
            rows.append(row(d.title, d.context_snippet, d.due_datetime.isoformat(), d.confidence, d.is_all_day))
        return path.name+" • Local scan only", rows
    if action not in ("preview", "sync", "courses"):
        raise ValueError("Unknown action")
    if not CREDENTIALS_FILE.exists():
        return "Add credentials.json to the project folder first.", []
    from main import AuthManager, ClassroomClient, CalendarClient, TasksClient, SyncManager, GeminiAssignmentSolver, EmailDispatcher
    auth = AuthManager()
    classroom = ClassroomClient(auth.get_classroom_service(), auth.get_drive_service())
    if action == "courses":
        return "Active Google Classroom courses", [row(c["name"], c.get("section") or "Active") for c in classroom.get_courses(states=["ACTIVE"])]
    live = action == "sync"
    solver = GeminiAssignmentSolver() if live and ai else None
    if live and ai and not solver.is_available():
        return "Sync cancelled. Check GEMINI_API_KEY.", []
    if live and mail and (not ai or not DEFAULT_RECIPIENT_EMAIL):
        return "Sync cancelled. Check RECIPIENT_EMAIL and enable Gemini.", []
    manager = SyncManager(classroom, CalendarClient(auth.get_calendar_service()) if live else None,
                          TasksClient(auth.get_tasks_service()) if live else None,
                          EmailDispatcher(auth.get_gmail_service()) if live and mail else None, solver)
    manager.gemini_solver = solver
    stats, logs = manager.sync(filter_course_name=arg.strip() or None, dry_run=not live)
    for entry in logs:
        rows.append(row(entry["summary"], entry.get("source", "Calendar"), entry["due"],
                        entry["action"].replace("DRY_RUN_", "Would ").capitalize()))
    return (f"{stats.courses_scanned} courses • {stats.items_scanned} items • {stats.pdfs_analyzed} PDFs • "
            f"{stats.events_skipped} unchanged • {stats.tasks_synced} tasks • "
            f"{stats.assignments_solved} AI guides • {stats.errors} errors"), rows


if __name__ == "__main__":
    try:
        with contextlib.redirect_stdout(sys.stderr):
            message, items = run(sys.argv[1], sys.argv[2], sys.argv[3]=="1", sys.argv[4]=="1")
    except Exception as exc:
        message, items = f"{type(exc).__name__} — Check the file, Google access or network and retry.", []
    print(json.dumps(dict(message=message, items=items, recipient=DEFAULT_RECIPIENT_EMAIL)))
