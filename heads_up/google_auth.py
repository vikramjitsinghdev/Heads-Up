"""Google sign-in for the Gloria TEST account.

credentials.json (OAuth client), token.json (calendar sign-in) and token_gmail.json
(send-only Gmail sign-in) live in the repo root and are git-ignored. Each permission
has its own token, so calendar mode never holds email rights. The first run of each
opens a browser to sign in.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]  # read and edit events, nothing else
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]  # send only: can't read the inbox


def get_credentials(root: Path = ROOT, scopes: list[str] = SCOPES, token_name: str = "token.json"):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    token, secrets = root / token_name, root / "credentials.json"
    creds = Credentials.from_authorized_user_file(str(token), scopes) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not secrets.exists():
                raise FileNotFoundError(f"Missing {secrets}. Download the OAuth client from Google Cloud Console.")
            creds = InstalledAppFlow.from_client_secrets_file(str(secrets), scopes).run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return creds


def calendar_service(root: Path = ROOT):
    from googleapiclient.discovery import build
    return build("calendar", "v3", credentials=get_credentials(root), cache_discovery=False)


def gmail_service(root: Path = ROOT):
    from googleapiclient.discovery import build
    creds = get_credentials(root, GMAIL_SCOPES, "token_gmail.json")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)
