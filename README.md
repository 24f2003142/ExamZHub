# ExamZHub
Examination Management Portal: Flask + Vue + SQLite + Redis + Celery. Admin, Examiner and Student roles with slot booking, rubric evaluation and result publishing.

For the repeatable demonstration dataset and end-to-end walkthrough, see
[the ExamZHub Demo Guide](docs/ExamZHub_Demo_Guide.docx) and
`backend/scripts/seed_demo.py`.

`Start-ExamZHub.ps1` recreates missing Python dependencies and the SQLite
instance, initializes the administrator account, and starts the web app,
Celery worker, and Celery Beat. It preserves an existing `backend/.env`; if
that file is missing, it copies `.env.example` and prompts you to review the
generated settings.

`backend/scripts/seed_demo.py` automatically uses `backend/venv` when invoked
with another Python interpreter. If the project venv is missing, run
`Start-ExamZHub.ps1 -SetupOnly` first.
