"""Runnable unit and integration tests, no external test packages needed."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from taskflow.database import DatabaseManager, TaskRepository
from taskflow.domain import StandardTaskFactory, UrgentTaskFactory
from taskflow.patterns import (TaskEventPublisher, ActivityObserver, NotificationObserver,
                               ConsoleNotifierAdapter, LegacyConsoleGateway, DeadlineSortStrategy,
                               PrioritySortStrategy)
from taskflow.service import TaskFlowService, ValidationError
from taskflow.web import render_page

class StubLegacyGateway:
    def __init__(self):
        self.calls=[]
    def send_message(self, recipient_code, payload):
        self.calls.append((recipient_code, payload))

class TaskFlowTests(unittest.TestCase):
    def setUp(self):
        DatabaseManager._instance = None  # isolated test db; production only has one instance
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DatabaseManager(Path(self.tmp.name)/"taskflow_test.db")
        self.db.initialize()
        with self.db.connect() as conn:
            conn.execute("INSERT INTO users(id, display_name) VALUES (1, 'Test Student')")
            conn.execute("INSERT INTO users(id, display_name) VALUES (2, 'Other Student')")
            conn.execute("INSERT INTO projects(id, owner_id, name) VALUES (1, 1, 'Python')")
            conn.execute("INSERT INTO projects(id, owner_id, name) VALUES (2, 2, 'Private')")
        self.repo = TaskRepository(self.db)
        self.gateway = StubLegacyGateway()
        self.publisher = TaskEventPublisher()
        self.publisher.subscribe(ActivityObserver(self.repo))
        self.publisher.subscribe(NotificationObserver(self.repo, ConsoleNotifierAdapter(self.gateway)))
        self.app = TaskFlowService(self.repo, self.publisher)

    def tearDown(self):
        DatabaseManager._instance = None
        self.tmp.cleanup()

    def test_factory_method_standard_vs_urgent(self):
        std = StandardTaskFactory().create("Learn", "", "2026-11-28", 1)
        urgent = UrgentTaskFactory().create("Submit", "", "2026-11-28", 1)
        self.assertEqual((std.priority, std.kind), (2,"standard"))
        self.assertEqual((urgent.priority, urgent.kind), (1,"urgent"))

    def test_singleton_shared_instance(self):
        self.assertIs(DatabaseManager(), DatabaseManager())
        with self.assertRaises(ValueError):
            DatabaseManager(Path(self.tmp.name)/"other.db")

    def test_adapter_translates_interface(self):
        ConsoleNotifierAdapter(self.gateway).notify(1, "hello")
        self.assertEqual(self.gateway.calls[-1], ("user-1", "hello"))

    def test_observer_emits_to_both_observers(self):
        self.app.create_task("Lab 4", "Read notes", "2026-11-27", 1, "standard")
        self.assertIn("Lab 4", self.repo.list_notifications(1)[0]["message"])
        self.assertEqual(self.repo.list_activities(1)[0]["event_type"], "created")
        self.assertEqual(len(self.gateway.calls), 1)

    def test_strategy_switches_sort_order(self):
        self.app.create_task("Later urgent", "", "2026-12-31", 1, "urgent")
        self.app.create_task("Soon normal", "", "2026-11-25", 1, "standard")
        self.assertEqual(self.app.list_tasks(sort="deadline")[0].title, "Soon normal")
        self.assertEqual(self.app.list_tasks(sort="priority")[0].title, "Later urgent")

    def test_create_complete_delete_integration(self):
        task_id = self.app.create_task("Report", "finish doc", "2026-12-20", 1, "standard")
        self.assertEqual(self.repo.get_task(1, task_id).status, "open")
        self.assertTrue(self.app.complete_task(task_id))
        self.assertEqual(self.repo.get_task(1, task_id).status, "done")
        self.assertFalse(self.app.complete_task(task_id))
        self.assertTrue(self.app.delete_task(task_id))
        self.assertIsNone(self.repo.get_task(1, task_id))
        self.assertEqual(len(self.repo.list_activities(1)), 3)

    def test_unknown_project_rejected(self):
        with self.assertRaises(ValidationError):
            self.app.create_task("Private access", "", "2026-12-01", 2)

    def test_invalid_date_and_title_rejected(self):
        with self.assertRaises(ValidationError):
            self.app.create_task(" ", "", "2026-12-01", 1)
        with self.assertRaises(ValidationError):
            self.app.create_task("Title", "", "2026-02-30", 1)

    def test_status_filter(self):
        a = self.app.create_task("One", "", "2026-12-11", 1)
        self.app.create_task("Two", "", "2026-12-12", 1)
        self.app.complete_task(a)
        self.assertEqual(len(self.app.list_tasks(status="open")), 1)
        self.assertEqual(len(self.app.list_tasks(status="done")), 1)

    def test_html_escapes_untrusted_text(self):
        self.app.create_task("<script>alert(1)</script>", "<img src=x>", "2026-12-05", 1)
        html = render_page(self.app)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_unsubscribe_observer(self):
        observer = ActivityObserver(self.repo)
        bus = TaskEventPublisher()
        bus.subscribe(observer)
        bus.subscribe(observer)
        self.assertEqual(len(bus._subscribers), 1)
        bus.unsubscribe(observer)
        self.assertEqual(len(bus._subscribers), 0)

    def test_unknown_filter_and_kind_rejected(self):
        with self.assertRaises(ValidationError):
            self.app.list_tasks(status="broken")
        with self.assertRaises(ValidationError):
            self.app.list_tasks(sort="broken")
        with self.assertRaises(ValidationError):
            self.app.create_task("Title", "", "2026-12-01", 1, "fantasy")
        with self.assertRaises(ValidationError):
            self.app.create_task("Title", "", "2026-12-01", "not_an_int")
        with self.assertRaises(ValidationError):
            self.app.create_task("T"*101, "", "2026-12-01", 1)
        with self.assertRaises(ValidationError):
            self.app.create_task("Title", "D"*501, "2026-12-01", 1)

    def test_no_crossover_between_users(self):
        task_id = self.app.create_task("Private", "", "2026-12-01", 1)
        other = TaskFlowService(self.repo, self.publisher, owner_id=2)
        self.assertEqual(other.list_tasks(), [])
        self.assertFalse(other.complete_task(task_id))
        self.assertFalse(other.delete_task(task_id))
        self.assertIsNotNone(self.repo.get_task(1, task_id))

    def test_http_screen_create_and_complete(self):
        from http.server import ThreadingHTTPServer
        from threading import Thread
        from urllib.request import urlopen, Request
        from urllib.parse import urlencode
        from urllib.error import HTTPError
        from taskflow.web import make_handler
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app))
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = "http://127.0.0.1:" + str(server.server_address[1])
        try:
            with urlopen(base + "/") as resp:
                self.assertIn(b"TaskFlow", resp.read())
            payload = urlencode({"title":"HTTP Task", "description":"Web test", "due_date":"2026-12-20", "project_id":"1", "kind":"urgent"}).encode()
            with urlopen(Request(base + "/tasks", payload, method="POST")) as resp:
                self.assertIn(b"HTTP Task", resp.read())
            task = self.app.list_tasks()[0]
            with urlopen(Request(base + f"/tasks/{task.id}/complete", b"x=1", method="POST")) as resp:
                self.assertIn(b"done", resp.read())
            with self.assertRaises(HTTPError) as ctx:
                urlopen(base + "/not-found")
            self.assertEqual(ctx.exception.code, 404)
            with self.assertRaises(HTTPError) as ctx:
                urlopen(Request(base + "/tasks", urlencode({"title":"", "project_id":"1", "due_date":"2026-12-01"}).encode(), method="POST"))
            self.assertEqual(ctx.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=3)

    def test_parameterized_queries_keep_sql_as_data(self):
        title = "Do task'); DROP TABLE tasks;--"
        self.app.create_task(title, "", "2026-12-01", 1)
        self.assertEqual(self.app.list_tasks()[0].title, title)
        with self.db.connect() as conn:
            self.assertIsNotNone(conn.execute("SELECT name FROM sqlite_master WHERE name='tasks'").fetchone())

if __name__ == "__main__":
    unittest.main()
