from typing import Dict, List, Optional
from app.schemas import TaskResponse, TaskCreate


class TaskStorage:
    def __init__(self):
        self._tasks: Dict[int, TaskResponse] = {}
        self._next_id: int = 1

    def create(self, task_create: TaskCreate, owner_id: int) -> TaskResponse:
        task = TaskResponse(
            id=self._next_id,
            title=task_create.title,
            description=task_create.description,
            status=task_create.status.value,
            priority=task_create.priority,
            owner_id=owner_id
        )
        self._tasks[self._next_id] = task
        self._next_id += 1
        return task

    def get_by_id(self, task_id: int) -> Optional[TaskResponse]:
        return self._tasks.get(task_id)

    def get_by_owner(self, owner_id: int, status: Optional[str] = None, min_priority: Optional[int] = None) -> List[TaskResponse]:
        tasks = [t for t in self._tasks.values() if t.owner_id == owner_id]
        if status:
            tasks = [t for t in tasks if t.status == status]
        if min_priority is not None:
            tasks = [t for t in tasks if t.priority >= min_priority]
        return tasks

    def update_status(self, task_id: int, status: str) -> Optional[TaskResponse]:
        if task_id in self._tasks:
            task = self._tasks[task_id]
            updated_task = TaskResponse(
                id=task.id,
                title=task.title,
                description=task.description,
                status=status,
                priority=task.priority,
                owner_id=task.owner_id
            )
            self._tasks[task_id] = updated_task
            return updated_task
        return None

    def delete(self, task_id: int) -> bool:
        if task_id in self._tasks:
            del self._tasks[task_id]
            return True
        return False

    def delete_by_admin(self, task_id: int) -> bool:
        return self.delete(task_id)

    def get_all_tasks(self) -> List[TaskResponse]:
        return list(self._tasks.values())

    def clear(self) -> None:
        self._tasks.clear()
        self._next_id = 1


_storage = TaskStorage()


def get_storage() -> TaskStorage:
    return _storage