# Classroom Sync for Mac

Open Classroom Sync.app inside the project folder. Keep it beside dashboard.py and .venv. The dashboard uses SwiftUI, launches Python for each operation, and reads saved deadlines from SQLite. No web server is required.

## Demonstration
1. Choose PDF scanner → Try sample assignment. Expect three deadlines, including the final demo on 15 December 2026. This works offline. Use text-based PDFs, since scanned images require OCR.
2. Open Connections and check Google access. This may open a browser for authorization. Local configuration checks only confirm the presence of settings.
3. In Sync center, type a distinctive course name and preview changes. The filter matches any active course containing that text. Blank means all courses. Preview reads Google data and can refresh OAuth tokens but skips Calendar and Tasks writes, Gemini and email.
4. For an authorized test course, choose Sync now and confirm. Live sync reads current data again. Calendar notifications may include email even with guide email disabled. Gemini and emailing new guides are optional. Only enable them for material you have permission to share.
5. Open Deadlines and select All dates for older examples. This is saved sync history, not a live Google completion list. Compare the event with Calendar. Repeat preview to check unchanged records.
6. Change the native due date in a test course and preview the update. Record actual expected and observed results for your report.

## Setup on another Mac
Use macOS 14 or later with Apple developer command line tools and Python 3.11 or newer. From the unzipped project directory run

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    bash build-mac.sh
    "Classroom Sync.app/Contents/MacOS/Campus" --self-test
    open "Classroom Sync.app"

For live use, enable Classroom, Drive, Calendar, Tasks and Gmail APIs for the existing OAuth scopes. Set up a desktop OAuth client, add the test account, and save its credentials.json locally. Optional .env settings are GEMINI_API_KEY and RECIPIENT_EMAIL. Never submit .env, token.json, credentials.json, personal logs, generated solutions or the local database.

## Testing and limitations
Run .venv/bin/python -m pytest -q in a clean copy. Tests use mocks and temporary databases. No live delivery is verified. The dashboard runs one manual operation at a time. Existing CLI scheduling is separate. Avoid running two syncs at once. The CLI may use configured AI and email during live sync independently of the dashboard switches. Check extracted dates manually before syncing. The app is locally signed for development.
