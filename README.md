![Classroom Sync](assets/banner.svg)

# Classroom Sync

[![CI](https://github.com/PurohitBhagyesh/classroom-to-calendar-sync/actions/workflows/ci.yml/badge.svg)](https://github.com/PurohitBhagyesh/classroom-to-calendar-sync/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An assignment can have a due date in Google Classroom, a separate milestone in an attached PDF, or both. Classroom Sync reads these dates and helps students add them to Google Calendar and Google Tasks. Use the **Web App**, the **macOS dashboard**, or the **Python command line**.

[Offline demo](#offline-demo) · [Web app](#web-app) · [Mac app](#mac-app) · [Google setup](#google-setup) · [Commands](#commands) · [Testing](#testing)

## Offline demo

Install Python 3.11 or newer for the recommended setup. The sample scan needs no Google account or API key.

```bash
git clone https://github.com/PurohitBhagyesh/classroom-to-calendar-sync.git
cd classroom-to-calendar-sync
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py test-pdf sample_assignment.pdf
```

Expect three dates for the proposal, midterm report and final demo. Compare the results with the [sample PDF](sample_assignment.pdf). The scanner reads embedded text. Image-only scans need OCR first.

## Web app

Start the local web server after completing the Python setup above:

```bash
python server.py
```

Open `http://localhost:8765/` in your browser to view configuration status, edit Google OAuth credentials, Gemini API key, Recipient Email, and Reminder Timer, switch Light/Dark mode, and trigger a live sync.

### Folder structure

- `frontend/` — Web UI (`index.html`, `style.css`)
- `automation/` — Google Classroom, Drive, Calendar, Tasks, PDF extraction, Gemini solver, and Gmail modules
- `tests/` — Pytest unit and integration suite

## Mac app

On macOS 14 or later, install the Xcode command line tools and complete the Python setup above. Build the app locally from source.

```bash
bash build-mac.sh
"./Open Classroom Sync.command" --self-test
"./Open Classroom Sync.command"
```

After building, double-click **Open Classroom Sync.command** in Finder. Keep the app beside the launcher, Python files and virtual environment.

| Window | What you can do |
| --- | --- |
| Deadlines | Search saved events by assignment or course. Switch to All dates to see older entries. |
| PDF scanner | Choose a local file or try the sample assignment without changing Calendar. |
| Connections | Check local configuration and sign in to list active courses. |
| Sync center | Filter courses by name, preview changes, confirm a live run and open generated guides. |

For a presentation, start with **PDF scanner → Try sample assignment**. Then preview one test course, sync it and preview again to demonstrate how the app skips unchanged deadlines. See the [desktop guide](DESKTOP.md) for a walkthrough.

## Google setup

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/). Enable Classroom, Drive, Calendar, Tasks and Gmail APIs.
2. Configure OAuth consent and add your test account if the app is in testing. Create an OAuth client of type **Desktop app**.
3. Save the downloaded client file as `credentials.json` in the repository root. Run `python main.py setup` or use **Connections → Check Google access**.
4. Review the requested permissions. The shared OAuth configuration requests Gmail send access even when study guide email is disabled.
5. Preview a course before syncing. The name filter matches substrings. A blank filter includes all active courses. The desktop app scans all ages, while the CLI defaults to 30 days.

**Preview** reads Google data and may refresh local sign-in tokens. It skips Calendar and Tasks writes, Gemini processing and solution emails. **Live sync** reads the courses again and configures Calendar popup and email reminders 24 hours and 2 hours before deadlines. Check detected dates against the original assignments.

### Optional study guides

Set `GEMINI_API_KEY` in a local `.env` to generate guides from PDF text. Set `RECIPIENT_EMAIL` only if you intend to email generated guides. Leave unused settings empty. Check generated material for accuracy.

The Mac app starts with Gemini and guide delivery off. Live CLI runs use the environment settings independently. Only process assignments you have permission to share with Gemini and the intended recipient. Calendar reminder emails are separate from guide delivery.

## Commands

Run these from the project folder with the virtual environment active.

| Command | Effect |
| --- | --- |
| `python main.py sync --dry-run --filter "Algorithms"` | Preview matching courses |
| `python main.py sync --course-id COURSE_ID` | Sync a specific course after replacing the ID |
| `python main.py status` | Inspect local sync records |
| `python main.py watch --interval 30` | Run a live sync every 30 minutes until interrupted |
| `python main.py solve --help` | Inspect the options for generating a guide from one PDF |

Avoid overlapping live runs. The desktop window performs manual operations. The CLI watch process runs separately.

## How it works

```mermaid
flowchart LR
    A[SwiftUI window] --> B[dashboard.py]
    B --> C[SyncManager]
    D[Python CLI] --> C
    E[Classroom and Drive] --> F[Native dates and PDF extraction]
    F --> C
    C <--> G[(Local SQLite history)]
    C --> H[Calendar and Tasks]
    C -. Optional PDF text .-> I[Gemini]
    I --> J[ReportLab PDF]
    J -. Optional delivery .-> K[Gmail]
```

The dashboard launches a local Python process for each action. SQLite stores event and task IDs for later updates. Saved deadlines reflect sync history and may differ from current Classroom submissions.

## Testing

```bash
python -m pytest -q
```

The suite covers PDF parsing, mocked service calls, sync state, preview behavior and dashboard results. The Mac self-test checks the Python bridge, sample PDF and local history. Neither check verifies live Google delivery.

Keep credentials, tokens, local databases, generated guides and logs out of Git. See [security guidance](SECURITY.md), [contributing](CONTRIBUTING.md) and the [MIT license](LICENSE).
