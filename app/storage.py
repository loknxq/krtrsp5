from typing import Dict, List, Optional
from app.schemas import TaskResponse

_tasks: Dict[int, dict] = {}
_next_id = 1

def create_task(task_data: dict, owner_id: int) -> TaskResponse:
    global _next_id
    task_id = _next_id
    _next_id += 1
    task = {
        "id": task_id,
        "title": task_data["title"],
        "description": task_data.get("description"),
        "status": task_data["status"],
        "priority": task_data["priority"],
        "owner_id": owner_id
    }
    _tasks[task_id] = task
    return TaskResponse(**task)

def get_user_tasks(user_id: int, status: Optional[str] = None, min_priority: Optional[int] = None) -> List[TaskResponse]:
    result = []
    for task in _tasks.values():
        if task["owner_id"] == user_id:
            if status and task["status"] != status:
                continue
            if min_priority and task["priority"] < min_priority:
                continue
            result.append(TaskResponse(**task))
    return result

def get_task_by_id(task_id: int) -> Optional[dict]:
    return _tasks.get(task_id)

def update_task_status(task_id: int, status: str) -> bool:
    if task_id in _tasks:
        _tasks[task_id]["status"] = status
        return True
    return False

def delete_task(task_id: int) -> bool:
    if task_id in _tasks:
        del _tasks[task_id]
        return True
    return False

def get_all_tasks() -> List[dict]:
    return list(_tasks.values())

def clear_storage():
    global _tasks, _next_id
    _tasks.clear()
    _next_id = 1