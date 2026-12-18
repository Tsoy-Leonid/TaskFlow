"""Adapter, Observer and Strategy implementations."""
from abc import ABC, abstractmethod

class LegacyConsoleGateway:
    """An example legacy API with a different notification interface."""
    def send_message(self, recipient_code: str, payload: str):
        # In production, this may be replaced by a provider integration.
        print(f"[LegacyGateway] {recipient_code}: {payload}")

class Notifier(ABC):
    @abstractmethod
    def notify(self, owner_id: int, message: str):
        raise NotImplementedError

class ConsoleNotifierAdapter(Notifier):
    """Adapter translates notify(...) to send_message(...)."""
    def __init__(self, legacy_gateway):
        self.legacy_gateway = legacy_gateway

    def notify(self, owner_id: int, message: str):
        self.legacy_gateway.send_message(f"user-{owner_id}", message)

class EventObserver(ABC):
    @abstractmethod
    def update(self, owner_id: int, task_id: int | None, event_type: str, description: str):
        raise NotImplementedError

class TaskEventPublisher:
    def __init__(self):
        self._subscribers: list[EventObserver] = []

    def subscribe(self, observer: EventObserver):
        if observer not in self._subscribers:
            self._subscribers.append(observer)

    def unsubscribe(self, observer: EventObserver):
        if observer in self._subscribers:
            self._subscribers.remove(observer)

    def publish(self, owner_id, task_id, event_type, description):
        for subscriber in tuple(self._subscribers):
            subscriber.update(owner_id, task_id, event_type, description)

class ActivityObserver(EventObserver):
    def __init__(self, repository):
        self.repository = repository

    def update(self, owner_id, task_id, event_type, description):
        self.repository.add_activity(owner_id, task_id, event_type, description)

class NotificationObserver(EventObserver):
    def __init__(self, repository, notifier: Notifier):
        self.repository = repository
        self.notifier = notifier

    def update(self, owner_id, task_id, event_type, description):
        self.repository.add_notification(owner_id, description)
        self.notifier.notify(owner_id, description)

class SortStrategy(ABC):
    @abstractmethod
    def order(self, tasks):
        raise NotImplementedError

class DeadlineSortStrategy(SortStrategy):
    def order(self, tasks):
        return sorted(tasks, key=lambda task: (task.due_date or "9999-12-31", task.id))

class PrioritySortStrategy(SortStrategy):
    def order(self, tasks):
        return sorted(tasks, key=lambda task: (task.priority, task.due_date or "9999-12-31", task.id))
