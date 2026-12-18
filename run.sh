#!/bin/bash
# Google Classroom to Google Calendar Automation Runner

set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Check virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
fi

MODE="${1:-sync}"
FILTER="${2:-5th Sem}"
MAX_AGE="${3:-30}"

case "$MODE" in
    "sync")
        echo "🚀 Syncing Google Classroom (Filter: '$FILTER', Max Age: ${MAX_AGE} days)..."
        .venv/bin/python main.py sync --filter "$FILTER" --max-age-days "$MAX_AGE"
        ;;
    "watch")
        INTERVAL="${4:-30}"
        echo "🔄 Starting continuous automation every $INTERVAL minutes..."
        .venv/bin/python main.py watch --interval "$INTERVAL" --filter "$FILTER" --max-age-days "$MAX_AGE"
        ;;
    "autostart")
        exec .venv/bin/python scripts/background.py install --course "$FILTER" --days "$MAX_AGE" --interval "${4:-30}"
        ;;
    "stop-autostart")
        exec .venv/bin/python scripts/background.py stop
        ;;
    "autostart-status")
        exec .venv/bin/python scripts/background.py status
        ;;
    "status")
        .venv/bin/python main.py status
        ;;
    "setup")
        .venv/bin/python main.py setup
        ;;
    *)
        echo "Usage: ./run.sh [sync|watch|autostart|autostart-status|stop-autostart|status|setup]"
        exit 1
        ;;
esac
