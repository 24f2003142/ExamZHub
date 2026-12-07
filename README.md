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

## Temporary free Render demo

The root `render.yaml` can be used to create a demo from this GitHub repository
in Render. Select **New > Blueprint**, connect this repository, and provide
`ADMIN_EMAIL` and `ADMIN_PASSWORD` when prompted. Render generates the Flask
and JWT secrets and provisions the web service, PostgreSQL, and Redis-compatible
Key Value service.

This free configuration is for evaluation only: the web service can sleep,
the database expires after 30 days, and Redis data can be lost on restart.
It does not provision Celery workers, so queued notifications and scheduled
tasks are not processed. Do not use it for production or important data.
