from celery import Celery
from celery.schedules import crontab

celery = Celery("examzhub")


def init_celery(app):
	celery.conf.update(
		broker_url=app.config["CELERY_BROKER_URL"],
		result_backend=app.config["CELERY_RESULT_BACKEND"],
		broker_connection_retry_on_startup=True,
		timezone="Asia/Kolkata",
	)
	celery.conf.beat_schedule = {
		"daily-exam-reminder": {
			"task": "examzhub.daily_reminders",
			"schedule": crontab(
				hour=app.config["REMINDER_HOUR"],
				minute=app.config["REMINDER_MINUTE"],
			),
		},
		"slot-ending-notifications": {
			"task": "examzhub.slot_ending_notifications",
			"schedule": 60.0,
		},
		"auto-close-and-publish": {
			"task": "examzhub.auto_close_and_publish",
			"schedule": 60.0,
		},
		"monthly-exam-report": {
			"task": "examzhub.monthly_report",
			"schedule": crontab(day_of_month=1, hour=8, minute=0),
		},
	}

	class ContextTask(celery.Task):
		def __call__(self, *args, **kwargs):
			with app.app_context():
				return self.run(*args, **kwargs)

	celery.Task = ContextTask
	return celery
