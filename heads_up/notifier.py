"""Where calls, emails and family messages go.

SimulatedNotifier: everything lands in an outbox that the Streamlit app shows as
the call screen, email preview and family message.

GmailNotifier: same outbox, and the emails and family messages are ALSO sent for
real through Gmail, but only ever to one test inbox (HEADS_UP_TEST_INBOX). Calls
stay simulated (a phone service like Twilio would be the next step).
"""
from __future__ import annotations

import base64
import html
import os
from dataclasses import dataclass, field
from datetime import datetime
from email.message import EmailMessage


@dataclass
class OutboxItem:
    at: datetime
    channel: str          # "call" | "email" | "family_message"
    to: str
    body: str
    meta: dict = field(default_factory=dict)


class SimulatedNotifier:
    def __init__(self) -> None:
        self.outbox: list[OutboxItem] = []

    def call(self, at: datetime, to: str, script: str, attempt: int) -> OutboxItem:
        item = OutboxItem(at, "call", to, script, {"attempt": attempt})
        self.outbox.append(item)
        return item

    def email(self, at: datetime, to: str, subject: str, body: str, link: str) -> OutboxItem:
        item = OutboxItem(at, "email", to, body, {"subject": subject, "link": link})
        self.outbox.append(item)
        return item

    def family_message(self, at: datetime, to: str, body: str) -> OutboxItem:
        item = OutboxItem(at, "family_message", to, body)
        self.outbox.append(item)
        return item

    def question_to_gloria(self, at: datetime, to: str, body: str) -> OutboxItem:
        """'Ask Gloria' decisions: tell her about the text instead of editing anything."""
        item = OutboxItem(at, "question", to, body)
        self.outbox.append(item)
        return item


# Process-wide guard: Streamlit rebuilds the agent on every restart, which replays the
# same steps. Each real email goes out once per run of the app, and never more than MAX.
_SENT: set[tuple] = set()
MAX_REAL_EMAILS = 20


class GmailNotifier(SimulatedNotifier):
    """Also sends emails, family messages and questions through Gmail, to the test inbox only."""

    def __init__(self, service, test_inbox: str, font_px: int = 22, button_px: int = 56) -> None:
        super().__init__()
        if not test_inbox or "@" not in test_inbox:
            raise ValueError("Set HEADS_UP_TEST_INBOX in .env to the one inbox that may get real emails")
        self.service, self.test_inbox = service, test_inbox
        self.font_px, self.button_px = font_px, button_px

    @classmethod
    def from_env(cls, profile: dict) -> "GmailNotifier":
        from .google_auth import gmail_service
        a11y = profile["user"].get("accessibility", {})
        return cls(gmail_service(), os.getenv("HEADS_UP_TEST_INBOX", ""),
                   a11y.get("email_font_size_px", 22), a11y.get("email_button_min_height_px", 56))

    def email(self, at, to, subject, body, link):
        item = super().email(at, to, subject, body, link)
        self._send(item, f"[Heads-Up test] {subject}", f"for Gloria ({to})", body,
                   button=("Got it", link))
        return item

    def family_message(self, at, to, body):
        item = super().family_message(at, to, body)
        self._send(item, "[Heads-Up test] Message for family", f"for the family contact ({to})", body)
        return item

    def question_to_gloria(self, at, to, body):
        item = super().question_to_gloria(at, to, body)
        self._send(item, "[Heads-Up test] A text Heads-Up didn't act on", f"for Gloria ({to})", body)
        return item

    def _send(self, item: OutboxItem, subject: str, meant_for: str, body: str, button=None) -> None:
        key = (item.channel, item.at.isoformat(), item.to, body)
        if key in _SENT:
            item.meta["gmail"] = "already sent"
            return
        if len(_SENT) >= MAX_REAL_EMAILS:
            item.meta["gmail"] = f"not sent: limit of {MAX_REAL_EMAILS} real emails reached"
            return
        footer = (f"Test email {meant_for}, demo clock {item.at:%a %b %d %I:%M %p}. "
                  "Fictional sample data from the ShiftKey persona."
                  + (" The Got it button is a demo link: press Got it in the Heads-Up app instead." if button else ""))
        try:  # building and sending both stay inside: a failed email must not stop the replay or the calls
            msg = EmailMessage()
            msg["To"], msg["Subject"] = self.test_inbox, " ".join(subject.split())  # no header injection
            msg.set_content(f"{body}\n\n{button[0] + ': ' + button[1] if button else ''}\n\n{footer}")
            msg.add_alternative(self._html(body, button, footer), subtype="html")
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            self.service.users().messages().send(userId="me", body={"raw": raw}).execute()
            _SENT.add(key)
            item.meta["gmail"] = f"sent to {self.test_inbox}"
        except Exception as err:
            item.meta["gmail"] = f"not sent: {err}"

    def _html(self, body: str, button, footer: str) -> str:
        paras = "".join(f'<p style="margin:0 0 18px">{html.escape(p).replace(chr(10), "<br>")}</p>'
                        for p in body.split("\n\n") if p.strip())
        btn = ""
        if button:  # the link only works inside the demo app; the button shows what Gloria would tap
            btn = (f'<p><a href="{html.escape(button[1], quote=True)}" style="display:inline-block;'
                   f'min-height:{self.button_px}px;line-height:{self.button_px}px;padding:0 32px;'
                   'background:#1a5c2e;color:#fff;border-radius:10px;text-decoration:none;'
                   f'font-weight:700">{html.escape(button[0])}</a></p>')
        return (f'<div style="font-family:Arial,sans-serif;font-size:{self.font_px}px;line-height:1.5;'
                f'color:#111;max-width:640px">{paras}{btn}'
                f'<p style="font-size:14px;color:#555">{html.escape(footer)}</p></div>')
