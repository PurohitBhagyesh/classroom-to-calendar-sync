"""Google API OAuth 2.0 authentication helper."""

import os
import tempfile
from pathlib import Path
from typing import Optional

# Allow OAuth scope canonicalization from Google
os.environ["OAUTHLIB_RELAX_TOKEN_SCOPE"] = "1"

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build

from config import CREDENTIALS_FILE, SCOPES, TOKEN_FILE


MATERIALS_SCOPE = "https://www.googleapis.com/auth/classroom.courseworkmaterials.readonly"


class AuthManager:
    """Manages OAuth 2.0 tokens and builds authenticated Google API service clients."""

    def __init__(self, credentials_path: Path = CREDENTIALS_FILE, token_path: Path = TOKEN_FILE):
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self._credentials: Optional[Credentials] = None

    def _save(self, creds):
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=self.token_path.parent, delete=False) as token:
            token.write(creds.to_json())
        os.replace(token.name, self.token_path)
        self._credentials = creds

    def authorize_materials(self):
        """Explicit opt-in only. Keep the previous login if consent is incomplete."""
        if self.token_path.exists() and self.get_credentials().has_scopes([MATERIALS_SCOPE]):
            return
        self._save(self.request_consent(materials=True))

    def request_consent(self, materials=False):
        scopes = [*SCOPES, MATERIALS_SCOPE] if materials else list(SCOPES)
        flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), scopes)
        creds = flow.run_local_server(port=0, prompt="consent", timeout_seconds=180)
        granted = set(creds.granted_scopes or [])
        # Google returns canonical student-submissions names for coursework grants.
        for role in ("me", "students"):
            if f"https://www.googleapis.com/auth/classroom.student-submissions.{role}.readonly" in granted:
                granted.add(f"https://www.googleapis.com/auth/classroom.coursework.{role}.readonly")
        if not creds.refresh_token or not set(scopes).issubset(granted):
            raise ValueError("Google did not grant all requested permissions.")
        return creds

    def get_credentials(self) -> Credentials:
        """Reuse the saved grants. A network error must not trigger another login."""
        creds = self._credentials
        if creds is None and self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path))
        if creds is None:
            flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)
            self._save(creds)
        elif not creds.valid:
            creds.refresh(Request())
            self._save(creds)
        self._credentials = creds
        return creds

    def get_classroom_service(self) -> Resource:
        """Returns authenticated Google Classroom API client."""
        creds = self.get_credentials()
        return build("classroom", "v1", credentials=creds)

    def classroom_client(self):
        from classroom_client import ClassroomClient
        client = ClassroomClient(self.get_classroom_service(), self.get_drive_service())
        client.materials_enabled = self.get_credentials().has_scopes([MATERIALS_SCOPE])
        if not client.materials_enabled:
            print("[Info] Standalone Materials skipped. Enable Materials in Connections.")
        return client

    def get_drive_service(self) -> Resource:
        """Returns authenticated Google Drive API client."""
        creds = self.get_credentials()
        return build("drive", "v3", credentials=creds)

    def get_calendar_service(self) -> Resource:
        """Returns authenticated Google Calendar API client."""
        creds = self.get_credentials()
        return build("calendar", "v3", credentials=creds)

    def get_tasks_service(self) -> Optional[Resource]:
        """Returns authenticated Google Tasks API client."""
        try:
            creds = self.get_credentials()
            return build("tasks", "v1", credentials=creds)
        except Exception as e:
            print(f"[Warning] Google Tasks service unavailable: {e}")
            return None

    def get_gmail_service(self) -> Optional[Resource]:
        """Returns authenticated Gmail API client."""
        try:
            creds = self.get_credentials()
            return build("gmail", "v1", credentials=creds)
        except Exception as e:
            print(f"[Warning] Gmail service unavailable: {e}")
            return None
