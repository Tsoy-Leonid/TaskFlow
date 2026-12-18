"""Application business logic and policy checks."""
from datetime import date
from .domain import StandardTaskFactory, UrgentTaskFactory
from .patterns import DeadlineSortStrategy, PrioritySortStrategy

class ValidationError(ValueError):
    pass

class TaskFlowService:
    def __init__(self, repository, publisher, owner_id=1):
        self.repository = repository
        self.publisher = publisher
        self.owner_id = owner_id
        self.factories = {"standard": StandardTaskFactory(), "urgent": UrgentTaskFactory()}
        self.sort_strategies = {"deadline": DeadlineSortStrategy(), "priority": PrioritySortStrategy()}

    def create_task(self, title, description, due_date, project_id, kind="standard"):
        title = title.strip()
        description = description.strip()
        if not 1 <= len(title) <= 100:
            raise ValidationError("Title must contain 1–100 characters.")
        if len(description) > 500:
            raise ValidationError("Description must not exceed 500 characters.")
        if kind not in self.factories:
            raise ValidationError("Unknown task type.")
        try:
            if not due_date:
                raise ValueError("Missing due date")
            date.fromisoformat(due_date)
        except ValueError as exc:
            raise ValidationError("Date must be in YYYY-MM-DD format.") from exc
        try:
            project_id = int(project_id)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Invalid project.") from exc
        if not self.repository.project_belongs_to(self.owner_id, project_id):
            raise ValidationError("Project was not found.")
        draft = self.factories[kind].create(title, description, due_date, project_id)
        task_id = self.repository.create_task(self.owner_id, draft)
        self.publisher.publish(self.owner_id, task_id, "created", f"Task created: {title}")
        return task_id

    def complete_task(self, task_id):
        task = self.repository.get_task(self.owner_id, int(task_id))
        if task is None or task.status != "open":
            return False
        if self.repository.complete_task(self.owner_id, task.id):
            self.publisher.publish(self.owner_id, task.id, "completed", f"Task completed: {task.title}")
            return True
        return False

    def delete_task(self, task_id):
        task = self.repository.get_task(self.owner_id, int(task_id))
        if task is None:
            return False
        if self.repository.delete_task(self.owner_id, task.id):
            self.publisher.publish(self.owner_id, None, "deleted", f"Task deleted: {task.title}")
            return True
        return False

    def list_tasks(self, status="all", sort="deadline"):
        if status not in ("all", "open", "done"):
            raise ValidationError("Unknown task status filter.")
        if sort not in self.sort_strategies:
            raise ValidationError("Unknown sort strategy.")
        tasks = self.repository.list_tasks(self.owner_id, status)
        return self.sort_strategies[sort].order(tasks)
