"""Domain objects and Factory Method implementation."""
from dataclasses import dataclass
from datetime import date
from abc import ABC, abstractmethod

@dataclass(frozen=True)
class TaskDraft:
    title: str
    description: str
    due_date: str
    priority: int
    kind: str
    project_id: int

class TaskFactory(ABC):
    """Creator: subclasses choose the concrete TaskDraft configuration."""
    @abstractmethod
    def create(self, title: str, description: str, due_date: str, project_id: int) -> TaskDraft:
        raise NotImplementedError

class StandardTaskFactory(TaskFactory):
    def create(self, title: str, description: str, due_date: str, project_id: int) -> TaskDraft:
        return TaskDraft(title, description, due_date, 2, "standard", project_id)

class UrgentTaskFactory(TaskFactory):
    def create(self, title: str, description: str, due_date: str, project_id: int) -> TaskDraft:
        return TaskDraft(title, description, due_date, 1, "urgent", project_id)

@dataclass(frozen=True)
class Task:
    id: int
    owner_id: int
    project_id: int
    project_name: str
    title: str
    description: str
    due_date: str
    priority: int
    kind: str
    status: str
    created_at: str
    completed_at: str | None

    @property
    def overdue(self) -> bool:
        return self.status == "open" and bool(self.due_date) and self.due_date < date.today().isoformat()
