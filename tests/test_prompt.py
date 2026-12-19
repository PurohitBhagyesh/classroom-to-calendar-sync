import main
from unittest.mock import Mock


def test_short_commands(monkeypatch):
    inputs = iter(["--help", "oops", "help sync", "setup", "status", "preview", "sync", "exit"])
    monkeypatch.setattr(main.console, "input", lambda _: next(inputs, "exit"))
    monkeypatch.setattr("builtins.input", lambda _: "n")
    monkeypatch.setattr(main.sys, "argv", ["main.py"])
    dispatch = Mock()
    monkeypatch.setattr(main, "dispatch", dispatch)
    main.main()
    args = [call.args[0] for call in dispatch.call_args_list]
    assert [item.command for item in args] == ["setup", "status", "sync"]
    assert args[-1].dry_run


def test_appendix_solver(monkeypatch):
    from pdf_extractor import PDFDeadlineExtractor
    monkeypatch.setattr(main.sys, "argv", ["main.py", "solve", "--pdf", "lab1.pdf"])
    solve = Mock()
    monkeypatch.setattr(main, "handle_solve", solve)
    main.main()
    path = solve.call_args.args[0].file_path
    assert path == "lab1.pdf"
    assert PDFDeadlineExtractor().extract_deadlines(str(main.resolve_pdf(path)))[0].due_datetime.isoformat() == "2026-10-28T00:00:00"
