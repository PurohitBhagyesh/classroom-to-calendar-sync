import base64
from email import message_from_bytes, policy
from unittest.mock import MagicMock

import main
from email_dispatcher import EmailDispatcher


def test_receipt_message():
    service = MagicMock()
    assert EmailDispatcher(service, "student@example.com").send_receipt("Lab", "lab.pdf")
    raw = service.users().messages().send.call_args.kwargs["body"]["raw"]
    msg = message_from_bytes(base64.urlsafe_b64decode(raw), policy=policy.default)
    assert msg["To"] == "student@example.com"
    assert "2–5 minutes" in msg.get_content()
    assert "lab.pdf" in msg.get_content()


def test_cli_order_and_receipt_failure(monkeypatch):
    calls = []
    auth, solver, mail, pdf = [MagicMock() for _ in range(4)]
    monkeypatch.setattr(main, "AuthManager", auth)
    monkeypatch.setattr(main, "GeminiAssignmentSolver", solver)
    monkeypatch.setattr(main, "EmailDispatcher", mail)
    monkeypatch.setattr(main, "SolutionPDFGenerator", pdf)
    monkeypatch.setattr(main, "DEFAULT_RECIPIENT_EMAIL", "student@example.com")
    monkeypatch.setattr("sys.argv", ["main.py", "solve", "sample_assignment.pdf", "--email-me"])
    mail.return_value.send_receipt.side_effect = lambda *a: calls.append("receipt") or False
    solver.return_value.solve_assignment.side_effect = lambda **kw: calls.append("generate") or "answers"
    mail.return_value.send_solution_email.side_effect = lambda **kw: calls.append("solution") or True
    main.main()
    assert calls == ["receipt", "generate", "solution"]
    assert mail.call_args.kwargs["default_recipient"] == "student@example.com"
