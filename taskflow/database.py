"""SQLite connection configuration (Singleton) and Repository/DAO."""
import sqlite3
from pathlib import Path
from threading import Lock
from contextlib import contextmanager
from .domain import Task

SCHEMA_FILE = Path(__file__).resolve().parents[1] / "schema.sql"

class DatabaseManager:
    """Singleton of DB *configuration*, not a shared sqlite3 connection."""
    _instance = None
    _lock = Lock()

    def __new__(cls, path=None):
        with cls._lock:
            if cls._instance is None:
                obj = super().__new__(cls)
                obj.path = str(Path(path) if path is not None else Path(__file__).resolve().parents[1] / "taskflow.db")
                cls._instance = obj
            elif path is not None and str(Path(path)) != cls._instance.path:
                raise ValueError("DatabaseManager is already configured with another path")
            return cls._instance

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=5)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        with self.connect() as conn:
            conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

class TaskRepository:
    """Repository; all variable SQL values use placeholders."""
    def __init__(self, db: DatabaseManager):
        self.db = db

    def list_projects(self, owner_id):
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT id, name FROM projects WHERE owner_id = ? ORDER BY name", (owner_id,))]

    def project_belongs_to(self, owner_id, project_id):
        with self.db.connect() as conn:
            return conn.execute("SELECT 1 FROM projects WHERE id = ? AND owner_id = ?", (project_id, owner_id)).fetchone() is not None

    def create_task(self, owner_id, draft):
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO tasks(owner_id, project_id, title, description, due_date, priority, kind) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (owner_id, draft.project_id, draft.title, draft.description, draft.due_date, draft.priority, draft.kind))
            return cur.lastrowid

    def list_tasks(self, owner_id, status="all"):
        query = ("SELECT t.*, p.name AS project_name FROM tasks t "
                 "JOIN projects p ON p.id = t.project_id WHERE t.owner_id = ?")
        params = [owner_id]
        if status != "all":
            query += " AND t.status = ?"
            params.append(status)
        with self.db.connect() as conn:
            return [Task(**dict(r)) for r in conn.execute(query, params).fetchall()]

    def get_task(self, owner_id, task_id):
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT t.*, p.name AS project_name FROM tasks t "
                "JOIN projects p ON p.id=t.project_id WHERE t.owner_id=? AND t.id=?",
                (owner_id, task_id)).fetchone()
            return Task(**dict(row)) if row else None

    def complete_task(self, owner_id, task_id):
        with self.db.connect() as conn:
            cur = conn.execute(
                "UPDATE tasks SET status='done', completed_at=CURRENT_TIMESTAMP "
                "WHERE id=? AND owner_id=? AND status='open'", (task_id, owner_id))
            return cur.rowcount == 1

    def delete_task(self, owner_id, task_id):
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id=? AND owner_id=?", (task_id, owner_id))
            return cur.rowcount == 1

    def add_activity(self, owner_id, task_id, event_type, details):
        with self.db.connect() as conn:
            conn.execute("INSERT INTO activity_logs(user_id, task_id, event_type, details) VALUES (?, ?, ?, ?)",
                         (owner_id, task_id, event_type, details))

    def add_notification(self, owner_id, message):
        with self.db.connect() as conn:
            conn.execute("INSERT INTO notifications(user_id, message) VALUES (?, ?)", (owner_id, message))

    def list_notifications(self, owner_id, limit=7):
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT message, created_at FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT ?", (owner_id, limit))]

    def list_activities(self, owner_id, limit=10):
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT event_type, details, created_at FROM activity_logs "
                "WHERE user_id=? ORDER BY id DESC LIMIT ?", (owner_id, limit))]
