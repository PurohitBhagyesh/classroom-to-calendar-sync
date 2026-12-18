"""Local recipient management and explicit OAuth renewal for the same account."""
import argparse
import contextlib
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "automation"))
from config import DEFAULT_RECIPIENT_EMAIL, ENV_FILE, TOKEN_FILE


def set_recipient(path, address):
    if address and not re.fullmatch(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", address):
        raise ValueError("Enter one valid email address.")
    lines = path.read_text().splitlines() if path.exists() else []
    lines = [line for line in lines if line.partition("=")[0].strip() != "RECIPIENT_EMAIL"]
    lines.append("RECIPIENT_EMAIL=" + address)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        tmp.write("\n".join(lines) + "\n")
    os.replace(tmp.name, path)


def renew():
    from auth import AuthManager, MATERIALS_SCOPE
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    materials = False
    if TOKEN_FILE.exists():
        try:
            materials = Credentials.from_authorized_user_file(str(TOKEN_FILE)).has_scopes([MATERIALS_SCOPE])
        except ValueError:
            pass
    auth = AuthManager()
    print("Choose the same Google account as your saved history. Use a separate installation for another account.")
    with contextlib.redirect_stdout(None):
        creds = auth.request_consent(materials)
    user = build("drive", "v3", credentials=creds).about().get(fields="user(emailAddress)").execute()["user"]
    if input(f"Replace the login for this installation with {user['emailAddress']}? Type yes: ").strip() == "yes":
        auth._save(creds)
        print("Google login saved. The email recipient has not changed.")
    else:
        print("Login unchanged.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["show", "recipient", "disable-mail", "renew", "materials"])
    action = parser.parse_args().action
    if action == "show":
        print("Solution recipient:", DEFAULT_RECIPIENT_EMAIL or "disabled")
        print("Saved token:", "present" if TOKEN_FILE.exists() else "missing")
    elif action == "materials":
        from auth import AuthManager
        with contextlib.redirect_stdout(None):
            AuthManager().authorize_materials()
        print("Materials authorized.")
    elif action == "renew":
        renew()
    else:
        address = input("New solution recipient: ").strip() if action == "recipient" else ""
        if action == "recipient" and not address:
            sys.exit("No change.")
        try:
            set_recipient(ENV_FILE, address)
        except ValueError as exc:
            sys.exit(str(exc))
        print("Saved. Restart the CLI or app and run python scripts/settings.py show to verify.")


if __name__ == "__main__":
    main()
