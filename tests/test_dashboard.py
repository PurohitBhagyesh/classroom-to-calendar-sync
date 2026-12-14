import sqlite3
import dashboard


def test_local_scan():
    _, rows = dashboard.run("pdf")
    assert len(rows) == 3
    assert rows[-1]["due"].startswith("2026-12-15")


def test_history(monkeypatch, tmp_path):
    db = tmp_path / "history.sqlite"
    monkeypatch.setattr(dashboard, "DATABASE_FILE", db)
    assert dashboard.run("overview")[1] == []
    assert not db.exists()
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE sync_records(item_title, course_name, file_name, deadline_iso, is_all_day)")
        conn.execute("INSERT INTO sync_records VALUES ('Lab','CS','lab.pdf','2026-12-20T00:00:00',1)")
        conn.execute("INSERT INTO sync_records VALUES ('Guide','CS','lab.pdf','',0)")
    assert dashboard.run("overview")[1] == [dict(title="Lab", detail="CS • lab.pdf", due="2026-12-20",kind="PDF")]


def test_missing_credentials(monkeypatch, tmp_path):
    monkeypatch.setattr(dashboard, "CREDENTIALS_FILE", tmp_path / "missing")
    assert "credentials.json" in dashboard.run("sync")[0]
