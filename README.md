![Classroom Sync](assets/branding/banner.svg)

# Classroom Sync

[![CI](https://github.com/PurohitBhagyesh/classroom-to-calendar-sync/actions/workflows/ci.yml/badge.svg)](https://github.com/PurohitBhagyesh/classroom-to-calendar-sync/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An assignment can have a due date in Google Classroom, a separate milestone in an attached PDF, or both. Classroom Sync reads these dates and helps students add them to Google Calendar and Google Tasks. Use the **Python command line** or the **macOS dashboard**.

[Offline demo](#offline-demo) · [Mac app](#mac-app) · [Google setup](#google-setup) · [Commands](#commands) · [Account and email](#account-and-email) · [Automatic startup](#automatic-startup) · [Testing](#testing)

## At a glance

- **Classroom integration:** authorize one Google account, preview active courses and create or update deadline records.
- **PDF intelligence:** extract assignment dates from embedded PDF text and produce a guide for one or more milestones.
- **Two ways to run:** use the terminal workflow or the native macOS dashboard, including local PDF preview and sync controls.
- **Local-first state:** keep sync IDs and history in SQLite while credentials, tokens and generated files remain outside Git.

## Find your way around

For a viva, open the [sample assignment](examples/pdfs/sample_assignment.pdf), then follow the [automation walkthrough](automation/README.md). Explain how one PDF produces three reminders.

| What you want to show | Where to look |
| --- | --- |
| Start the terminal or change defaults | [main.py](main.py) and [config.py](config.py) |
| Sign in and retrieve coursework | [Google authorization](automation/auth.py) and [Classroom](automation/classroom_client.py) |
| Find dates and avoid duplicate entries | [PDF scanner](automation/pdf_extractor.py) and [sync manager](automation/sync_manager.py) |
| Show events and checklists | [Calendar](automation/calendar_client.py) and [Tasks](automation/tasks_client.py) |
| Generate and email a guide | [Gemini](automation/gemini_solver.py), [PDF writer](automation/pdf_generator.py) and [Gmail](automation/email_dispatcher.py) |
| Explore the Mac app | [SwiftUI](macos/), [Python bridge](dashboard.py) and [desktop guide](docs/DESKTOP.md) |
| Configure startup and accounts | [Scripts](scripts/) and [setup examples](examples/config/) |
| Check results | [Tests](tests/) and [automated checks](.github/workflows/ci.yml) |
| Find presentation material | [Sample PDFs](examples/pdfs/) and [illustrations](assets/) |

### Private files on your Mac

Keep these in the project root. During a demonstration, show the [example settings](examples/config/) instead.

| Local file | Purpose |
| --- | --- |
| `credentials.json` | Identifies the Google desktop app |
| `token.json` | Stores authorization after sign-in |
| `.env` | Holds local settings such as the optional Gemini key and email address |
| `sync_state.sqlite` | Records Calendar and Tasks IDs for future syncs |
| `logs/`, `solutions/`, `local-backups/` | Store run details, generated guides and backups |

## Offline demo

Install Python 3.11 or newer for the recommended setup. The sample scan needs no Google account or API key.

```bash
git clone https://github.com/PurohitBhagyesh/classroom-to-calendar-sync.git
cd classroom-to-calendar-sync
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py test-pdf examples/pdfs/sample_assignment.pdf
```

Expect three dates for the proposal, midterm report and final demo. Compare the results with the [sample PDF](examples/pdfs/sample_assignment.pdf). The scanner reads embedded text. Image-only scans need OCR first.

Start the interactive CLI with `python main.py`. At the **classroom>** prompt, try `test-pdf examples/pdfs/lab1.pdf`, `setup`, `preview`, `status` or `help sync`. Type `exit` to return to your shell. Bare `sync` in a normal shell is a different system command.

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

For a presentation, start with **PDF scanner → Try sample assignment**. Then preview one test course, sync it and preview again to demonstrate how the app skips unchanged deadlines. See the [desktop guide](docs/DESKTOP.md) for a walkthrough.

## Google setup

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/). Enable Classroom, Drive, Calendar, Tasks and Gmail APIs.
2. Configure OAuth consent and add your test account if the app is in testing. Create an OAuth client of type **Desktop app**.
3. Save the downloaded client file as `credentials.json` in the repository root. Run `python main.py setup` or use **Connections → Check Google access**.
4. Review the requested permissions. The shared OAuth configuration requests Gmail send access even when study guide email is disabled.
5. For standalone Materials posts, choose **Connections → Enable Materials** on the Mac or run `python scripts/settings.py materials`. Existing assignment attachments work without this extra grant.
6. Preview a course before syncing. The name filter matches substrings. A blank filter includes all active courses. The desktop app scans all ages, while the CLI defaults to 30 days.

**Preview** reads Google data and may refresh local sign-in tokens. It skips Calendar and Tasks writes, Gemini processing and solution emails. **Live sync** reads the courses again and configures Calendar popup and email reminders 24 hours and 2 hours before deadlines. Check detected dates against the original assignments.

### Optional study guides

Set `GEMINI_API_KEY` in a local `.env` to generate guides from PDF text. Set `RECIPIENT_EMAIL` only if you intend to email generated guides. Leave unused settings empty. Check generated material for accuracy.

The Mac app starts with Gemini and guide delivery off. Live CLI runs use the environment settings independently. Only process assignments you have permission to share with Gemini and the intended recipient. Calendar reminder emails are separate from guide delivery.

## Account and email

Run these from the project directory in your shell with the virtual environment active. Exit the interactive prompt first.

| Command | Purpose |
| --- | --- |
| `python scripts/settings.py show` | Display the effective recipient and whether a token file exists. It never prints keys or tokens. |
| `python scripts/settings.py recipient` | Enter a single new address for solution emails. |
| `python scripts/settings.py disable-mail` | Clear the default recipient. |
| `python scripts/settings.py renew` | Request a fresh Google token in the browser for the same account. Confirm the address before saving. |

Restart the CLI or Mac app after a change. An exported `RECIPIENT_EMAIL` takes priority over the project's `.env`. Run `unset RECIPIENT_EMAIL` in your shell if you want the file setting to take effect. Changing the recipient does not change the Google account used for Classroom, Calendar, Tasks or sending Gmail.

**Switching Google accounts** — Use a separate clean clone and sign in there with `python main.py setup`. Keep each account's token, database, solution files and recipient separate. Never paste tokens into chat or Git. For renewal, stop watch and automatic startup first, then restart them after checking access. The Mac supports one scheduled installation per user.

**Guide delivery** — With a Gemini key configured, `python main.py solve --pdf examples/pdfs/lab1.pdf` sends the sample text to Gemini and saves the guide locally. Add `--email-me` for an acknowledgment and a second email with the completed solution, or `--email ADDRESS` to override the recipient for one request. Generation time varies. If all models fail, no solution email is sent. Live manual sync and watch use your configured key and recipient for new PDFs. The Mac app has separate switches.

## Automatic startup

On macOS the per-user LaunchAgent runs at login and every 30 minutes while logged in. It syncs Calendar and Tasks for active courses containing **5th Sem**, with a 30-day age filter. It disables Gemini and solution emails. Calendar event reminders still apply. Preview first. Double-click `macos/Enable Automatic Sync.command` in Finder or use the commands below. Installation starts a live run when macOS loads the job.

```bash
python scripts/background.py preview
./run.sh autostart
./run.sh autostart-status
```

Check `logs/background.log` and `logs/background-error.log` for results. A scheduled job can be idle between runs. Check the last exit code and the most recent log entry. If bootstrap fails, run the install command from your logged-in Mac Terminal and check status again. If the project path is inaccessible, check macOS privacy permissions for the folder. Reinstall after moving the checkout.

Use `./run.sh autostart "Algorithms" 30 60` to change the course substring, maximum age in days and interval in minutes. Run `./run.sh stop-autostart` to unload the job and remove its login file. Avoid overlapping manual live sync or watch runs.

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
