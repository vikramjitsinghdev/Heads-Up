"""GmailNotifier: real emails go only to the test inbox, once, in large print. Uses a fake Gmail."""
import base64
from email import message_from_bytes, policy

import pytest

from app import build_agent
from heads_up import notifier as notifier_mod
from heads_up.notifier import GmailNotifier
from heads_up.timeutil import parse_dt

END = parse_dt("2026-10-22T16:00:00-03:00")


class FakeGmail:
    """Just enough of googleapiclient's users().messages().send(...).execute()."""

    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def users(self):
        return self

    def messages(self):
        return self

    def send(self, userId, body):
        self._pending = (userId, body)
        return self

    def execute(self):
        if self.fail:
            raise RuntimeError("quota exceeded")
        user, body = self._pending
        self.sent.append(message_from_bytes(base64.urlsafe_b64decode(body["raw"]), policy=policy.default))
        return {"id": str(len(self.sent))}


@pytest.fixture(autouse=True)
def fresh_guard():
    notifier_mod._SENT.clear()
    yield
    notifier_mod._SENT.clear()


def replay_with(fake, inbox="vikram.test@example.com"):
    agent = build_agent()
    agent.notifier = GmailNotifier(fake, inbox)   # before Michelle's text arrives at 10:48 PM
    agent.advance_to(END)
    return agent


def html_part(msg):
    return next(p.get_content() for p in msg.walk() if p.get_content_type() == "text/html")


def test_real_emails_only_go_to_the_test_inbox():
    fake = FakeGmail()
    replay_with(fake)
    assert fake.sent, "the replay should send the large-print email and the family message"
    assert {m["To"] for m in fake.sent} == {"vikram.test@example.com"}
    assert all(m["Subject"].startswith("[Heads-Up test]") for m in fake.sent)


def test_record_email_is_large_print_with_a_big_button():
    fake = FakeGmail()
    replay_with(fake)
    record = next(m for m in fake.sent if "changed to 2:30" in m["Subject"])
    body = html_part(record)
    assert "font-size:22px" in body and "min-height:56px" in body and ">Got it<" in body
    assert "PICK UP AVA AT 2:30" in body


def test_family_message_is_sent_too():
    fake = FakeGmail()
    replay_with(fake)
    assert any("hasn&#x27;t confirmed" in html_part(m) for m in fake.sent)


def test_restarting_the_replay_does_not_resend():
    fake = FakeGmail()
    replay_with(fake)
    first = len(fake.sent)
    replay_with(fake)            # the Streamlit "Restart" button builds a fresh agent
    assert len(fake.sent) == first


def test_hard_cap_on_real_emails(monkeypatch):
    monkeypatch.setattr(notifier_mod, "MAX_REAL_EMAILS", 1)
    fake = FakeGmail()
    agent = replay_with(fake)
    assert len(fake.sent) == 1
    assert any("limit" in o.meta.get("gmail", "") for o in agent.notifier.outbox)


def test_gmail_failure_does_not_stop_the_replay():
    agent = replay_with(FakeGmail(fail=True))
    assert agent.ladders["chg_sms_005"].status == "ended_unconfirmed"       # calls and alerts still ran
    assert all("not sent" in o.meta["gmail"] for o in agent.notifier.outbox if "gmail" in o.meta)


@pytest.mark.parametrize("inbox", ["", "not-an-email"])
def test_refuses_to_start_without_a_test_inbox(inbox):
    with pytest.raises(ValueError):
        GmailNotifier(FakeGmail(), inbox)


def test_text_in_the_email_is_escaped():
    fake = FakeGmail()
    n = GmailNotifier(fake, "vikram.test@example.com")
    n.question_to_gloria(END, "+19025550101", 'Ava <script>alert(1)</script> "2:30"')
    assert "<script>" not in html_part(fake.sent[0])


def test_line_break_in_a_title_cannot_inject_headers():
    fake = FakeGmail()
    n = GmailNotifier(fake, "vikram.test@example.com")
    n.email(END, "g@example.com", "Pick up Ava\nBcc: attacker@example.com", "body", "https://heads-up.local/x")
    assert fake.sent[0]["Bcc"] is None and fake.sent[0]["To"] == "vikram.test@example.com"
