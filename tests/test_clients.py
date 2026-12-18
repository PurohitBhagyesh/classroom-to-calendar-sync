"""Unit tests for Calendar, Tasks, Email, and Gemini client modules."""

from datetime import datetime
from unittest.mock import MagicMock, patch
import pytest

from calendar_client import CalendarClient
from email_dispatcher import EmailDispatcher
from gemini_solver import GeminiAssignmentSolver
from tasks_client import TasksClient


class TestClients:
    def test_calendar_client_create_event(self):
        mock_service = MagicMock()
        mock_events = MagicMock()
        mock_service.events.return_value = mock_events
        mock_service.calendars().get.return_value.execute.return_value = {"timeZone": "UTC"}
        mock_events.insert.return_value.execute.return_value = {"id": "event_abc_123"}

        client = CalendarClient(mock_service, user_timezone="UTC")
        result = client.create_or_update_deadline_event(
            calendar_id="cal_123",
            summary="[CS101] Homework 1",
            description="Details",
            due_datetime=datetime(2026, 10, 15, 18, 0),
            is_all_day=False,
            course_id="c1",
            item_id="i1",
        )

        assert result["id"] == "event_abc_123"
        assert mock_events.insert.call_count == 1

    def test_tasks_client_create_task(self):
        mock_service = MagicMock()
        mock_tasks = MagicMock()
        mock_service.tasks.return_value = mock_tasks
        mock_tasks.insert.return_value.execute.return_value = {"id": "task_xyz"}

        client = TasksClient(mock_service)
        assert client.is_available() is True

        result = client.create_or_update_task(
            tasklist_id="tl_123",
            title="Complete Lab 2",
            notes="Notes here",
            due_datetime=datetime(2026, 11, 1, 23, 59),
        )

        assert result["id"] == "task_xyz"
        assert mock_tasks.insert.call_count == 1

    def test_email_dispatcher_missing_recipient(self):
        mock_service = MagicMock()
        with patch("email_dispatcher.DEFAULT_RECIPIENT_EMAIL", ""):
            dispatcher = EmailDispatcher(mock_service, default_recipient=None)
        sent = dispatcher.send_solution_email(
            course_name="Math",
            assignment_title="Algebra",
            pdf_name="alg.pdf",
            solution_markdown="Solutions",
            recipient_email=None,
        )
        assert sent is False

    def test_gemini_solver_disabled_without_key(self):
        with patch.dict("os.environ", {}, clear=True):
            solver = GeminiAssignmentSolver(api_key=None)
            assert solver.is_available() is False
            result = solver.solve_assignment(
                pdf_text="Some text",
                assignment_title="Test",
                course_name="CS",
                pdf_name="test.pdf",
            )
            assert result is None


def test_classroom_time_uses_utc_and_defaults_missing_minutes_to_zero():
    from datetime import timezone
    from classroom_client import ClassroomClient
    item = ClassroomClient(None, None)._parse_coursework_item("c", "Math", {
        "dueDate": {"year": 2026, "month": 12, "day": 22},
        "dueTime": {"hours": 20},
    })
    assert item.native_due_datetime == datetime(2026, 12, 22, 20, tzinfo=timezone.utc)


def test_task_keeps_local_calendar_date():
    from datetime import timezone, timedelta
    service = MagicMock()
    due = datetime(2026, 12, 23, 1, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    TasksClient(service).create_or_update_task("list", "Lab", "", due)
    assert service.tasks().insert.call_args.kwargs["body"]["due"].startswith("2026-12-23")


def test_optional_consent_keeps_saved_login(tmp_path):
    from auth import AuthManager
    token = tmp_path / "token.json"
    token.write_text("previous")
    manager = AuthManager(token_path=token)
    creds = MagicMock(valid=True)
    creds.has_scopes.return_value = False
    manager._credentials = creds
    with patch("auth.InstalledAppFlow.from_client_secrets_file") as flow:
        flow.return_value.run_local_server.return_value.granted_scopes = ["partial"]
        with pytest.raises(ValueError):
            manager.authorize_materials()
    assert token.read_text() == "previous"
    assert manager.get_credentials() is creds


def test_all_reminders_and_patch_existing_event():
    service = MagicMock()
    CalendarClient(service, "Asia/Kolkata").create_or_update_deadline_event(
        "cal", "Lab", "", datetime(2026, 12, 25, 12), False, "c", "i", existing_event_id="old")
    overrides = service.events().patch.call_args.kwargs["body"]["reminders"]["overrides"]
    assert {(r["minutes"], r["method"]) for r in overrides} == {
        (1440, "email"), (120, "email"), (1440, "popup"), (120, "popup")}


def test_email_includes_pdf_without_sending(tmp_path):
    import base64
    from email import message_from_bytes, policy
    service = MagicMock()
    attachment = tmp_path / "guide.pdf"
    attachment.write_bytes(b"%PDF-1.4")
    dispatcher = EmailDispatcher(service, "student@example.com")
    assert dispatcher.send_solution_email("Math", "Lab", "questions.pdf", "Guide", attachment)
    raw = service.users().messages().send.call_args.kwargs["body"]["raw"]
    msg = message_from_bytes(base64.urlsafe_b64decode(raw), policy=policy.default)
    assert msg["To"] == "student@example.com"
    assert next(msg.iter_attachments()).get_payload(decode=True) == attachment.read_bytes()
