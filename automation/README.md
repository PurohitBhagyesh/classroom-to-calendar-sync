# How a deadline reaches the calendar

1. **Sign in.** [auth.py](auth.py) handles Google authorization. [classroom_client.py](classroom_client.py) reads coursework and attachments.
2. **Find dates.** [pdf_extractor.py](pdf_extractor.py) looks for dates in PDF text. A teacher can also set a due date directly in Classroom.
3. **Compare with history.** [sync_manager.py](sync_manager.py) checks SQLite for an existing record. A preview shows proposed changes before a live run.
4. **Save reminders.** [calendar_client.py](calendar_client.py) manages events. [tasks_client.py](tasks_client.py) manages checklist items. Saved IDs let the next run update existing entries.
5. **Optionally create a study guide.** [gemini_solver.py](gemini_solver.py) requests a draft, [pdf_generator.py](pdf_generator.py) formats it and [email_dispatcher.py](email_dispatcher.py) handles delivery.

[Return to the project guide](../README.md)
