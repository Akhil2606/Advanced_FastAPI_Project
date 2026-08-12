from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler


scheduler = BackgroundScheduler()


def scheduled_task():
    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    print(
        f"Scheduled task executed at {timestamp}"
    )


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            scheduled_task,
            trigger="interval",
            minutes=1,
            id="customer_scheduled_job",
            replace_existing=True
        )

        scheduler.start()

        print(
            "Scheduler started successfully"
        )


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()

        print(
            "Scheduler stopped successfully"
        )