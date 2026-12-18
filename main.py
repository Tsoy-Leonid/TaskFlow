"""Start TaskFlow: python main.py"""
import sqlite3
from pathlib import Path
from taskflow.database import DatabaseManager, TaskRepository
from taskflow.patterns import (TaskEventPublisher, ActivityObserver, NotificationObserver,
                               ConsoleNotifierAdapter, LegacyConsoleGateway)
from taskflow.service import TaskFlowService
from taskflow.web import serve

ROOT = Path(__file__).resolve().parent

def create_application(db_path=None):
    manager = DatabaseManager(db_path if db_path else ROOT / "taskflow.db")
    manager.initialize()
    with manager.connect() as conn:
        # Seed data are inserted only once thanks to INSERT OR IGNORE.
        for statement in (ROOT / "seed.sql").read_text(encoding="utf-8").split(";"):
            if statement.strip():
                conn.execute(statement)
    repo = TaskRepository(manager)
    publisher = TaskEventPublisher()
    publisher.subscribe(ActivityObserver(repo))
    publisher.subscribe(NotificationObserver(repo, ConsoleNotifierAdapter(LegacyConsoleGateway())))
    return TaskFlowService(repo, publisher, owner_id=1)

if __name__ == "__main__":
    serve(create_application())
