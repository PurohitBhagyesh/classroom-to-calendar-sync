"""Lightweight local web server bridging index.html to dashboard.py and local config files."""

import contextlib
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import config
import dashboard

PORT = int(os.environ.get("CLASSROOM_SYNC_PORT", "8765"))
ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
sys.path.insert(0, str(ROOT / "automation"))


def _read_env() -> dict[str, str]:
    values: dict[str, str] = {}
    if config.ENV_FILE.exists():
        for line in config.ENV_FILE.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                k, v = stripped.split("=", 1)
                values[k.strip()] = v.strip()
    return values


def _write_env(updates: dict[str, str]) -> None:
    values = _read_env()
    for key, val in updates.items():
        if val:
            values[key] = val
            os.environ[key] = val
        else:
            values.pop(key, None)
            os.environ.pop(key, None)
    lines = [f"{k}={v}" for k, v in values.items()]
    config.ENV_FILE.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    if "RECIPIENT_EMAIL" in updates:
        config.DEFAULT_RECIPIENT_EMAIL = updates["RECIPIENT_EMAIL"]
        dashboard.DEFAULT_RECIPIENT_EMAIL = updates["RECIPIENT_EMAIL"]


def _config_status() -> dict:
    client_id = ""
    if config.CREDENTIALS_FILE.exists():
        try:
            raw = json.loads(config.CREDENTIALS_FILE.read_text(encoding="utf-8"))
            client_id = (raw.get("installed") or raw.get("web") or {}).get("client_id", "")
        except Exception:
            pass
    return {
        "has_credentials": config.CREDENTIALS_FILE.exists(),
        "has_token": config.TOKEN_FILE.exists(),
        "has_gemini_key": bool(os.environ.get("GEMINI_API_KEY")),
        "recipient_email": config.DEFAULT_RECIPIENT_EMAIL,
        "client_id": client_id,
        "reminder_timer": os.environ.get("REMINDER_TIMER", "24h, 2h"),
    }


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def log_message(self, format, *args):
        pass

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def do_GET(self):
        if self.path == "/api/deadlines":
            with contextlib.redirect_stdout(sys.stderr):
                message, items = dashboard.run("overview")
            self._send_json(200, {"message": message, "items": items})
            return

        if self.path == "/api/config":
            self._send_json(200, _config_status())
            return

        if self.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        try:
            data = self._read_json()
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body."})
            return

        if self.path == "/api/config":
            action = data.get("action")
            if action == "save_google":
                raw_cred = (data.get("google_cred") or "").strip()
                client_id = (data.get("client_id") or "").strip()
                client_secret = (data.get("client_secret") or "").strip()

                if raw_cred:
                    try:
                        parsed = json.loads(raw_cred)
                    except json.JSONDecodeError:
                        self._send_json(400, {"error": "Google credentials must be valid JSON."})
                        return
                    target = config.TOKEN_FILE if ("token" in parsed or "refresh_token" in parsed) else config.CREDENTIALS_FILE
                    target.write_text(json.dumps(parsed, indent=2) + "\n", encoding="utf-8")
                    self._send_json(200, {"message": f"Saved to {target.name}.", "config": _config_status()})
                    return

                if not client_id and not client_secret:
                    self._send_json(400, {"error": "Enter Client ID / Client Secret or paste OAuth JSON."})
                    return

                existing = {}
                if config.CREDENTIALS_FILE.exists():
                    try:
                        existing = json.loads(config.CREDENTIALS_FILE.read_text(encoding="utf-8"))
                    except Exception:
                        existing = {}
                installed = existing.get("installed") or {
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                    "redirect_uris": ["http://localhost"],
                }
                if client_id:
                    installed["client_id"] = client_id
                if client_secret:
                    installed["client_secret"] = client_secret
                existing["installed"] = installed
                config.CREDENTIALS_FILE.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
                self._send_json(200, {"message": "Saved Google OAuth Client ID / Secret.", "config": _config_status()})
                return

            if action == "clear_google":
                if config.TOKEN_FILE.exists():
                    config.TOKEN_FILE.unlink()
                self._send_json(200, {"message": "Signed out (removed token.json).", "config": _config_status()})
                return

            if action == "save_gemini":
                key = (data.get("gemini_key") or "").strip()
                email = (data.get("recipient_email") or "").strip()
                if not key and not email:
                    self._send_json(400, {"error": "Paste a Gemini API key or recipient email first."})
                    return
                updates = {}
                if key:
                    updates["GEMINI_API_KEY"] = key
                if email or "recipient_email" in data:
                    updates["RECIPIENT_EMAIL"] = email
                _write_env(updates)
                self._send_json(200, {"message": "Saved settings.", "config": _config_status()})
                return

            if action == "clear_email":
                _write_env({"RECIPIENT_EMAIL": ""})
                self._send_json(200, {"message": "Cleared recipient email.", "config": _config_status()})
                return

            if action == "clear_gemini":
                _write_env({"GEMINI_API_KEY": ""})
                self._send_json(200, {"message": "Cleared Gemini API key.", "config": _config_status()})
                return

            if action == "save_timer":
                timer = (data.get("reminder_timer") or "").strip() or "24h, 2h"
                _write_env({"REMINDER_TIMER": timer})
                self._send_json(200, {"message": f"Reminder timer set to {timer}.", "config": _config_status()})
                return

            self._send_json(400, {"error": "Unknown configuration action."})
            return

        if self.path == "/api/sync":
            mode = "sync" if data.get("live") else "preview"
            course = (data.get("course") or "").strip()
            ai = bool(data.get("ai", True))
            mail = ai
            try:
                with contextlib.redirect_stdout(sys.stderr):
                    message, items = dashboard.run(mode, course, ai=ai, mail=mail)
                self._send_json(200, {"message": message, "items": items})
            except Exception as exc:
                self._send_json(500, {"error": f"{type(exc).__name__}: {exc}"})
            return

        self._send_json(404, {"error": "Not found."})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), AppHandler)
    print(f"Classroom Sync web app running at http://localhost:{PORT}/")
    server.serve_forever()
