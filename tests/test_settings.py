import plistlib
import pytest
from scripts.settings import set_recipient
from scripts.background import job


def test_recipient_only(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GEMINI_API_KEY=example\nRECIPIENT_EMAIL=old@example.org\n")
    set_recipient(env, "new@example.org")
    assert env.read_text() == "GEMINI_API_KEY=example\nRECIPIENT_EMAIL=new@example.org\n"
    with pytest.raises(ValueError):
        set_recipient(env, "student@example.org\nBcc:anyone@example.org")
    set_recipient(env, "")
    assert env.read_text().endswith("RECIPIENT_EMAIL=\n")


def test_background_schedule():
    data = plistlib.loads(plistlib.dumps(job("5th & 6th", 30, 30)))
    assert data["StartInterval"] == 1800 and data["RunAtLoad"]
    assert data["ProgramArguments"][-4:] == ["--course", "5th & 6th", "--days", "30"]
