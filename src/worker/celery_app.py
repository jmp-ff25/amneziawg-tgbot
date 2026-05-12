"""
Celery application.

Брокер и result backend — Redis.
Задачи регистрируются через autodiscover из src.worker.tasks.
"""

from celery import Celery

from src.config import settings

celery_app = Celery(
    "amneziawg",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.worker.tasks.peers"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,

    # Retry policy по умолчанию для всех задач
    task_acks_late=True,              # подтверждаем задачу только после выполнения
    task_reject_on_worker_lost=True,  # вернуть в очередь если worker упал

    # Результаты хранятся 1 час — боту этого достаточно
    result_expires=3600,

    # Расписание для служебных задач
    beat_schedule={
        "reconcile-wg-state": {
            "task": "src.worker.tasks.peers.reconcile_wg_state",
            "schedule": 300.0,   # каждые 5 минут
        },
        "cleanup-stale-reservations": {
            "task": "src.worker.tasks.peers.cleanup_stale_reservations",
            "schedule": 60.0,    # каждую минуту
        },
    },
)
