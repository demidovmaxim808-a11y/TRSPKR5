from fastapi import APIRouter, Depends, HTTPException, status
from app.dependencies import require_admin, get_storage
from app.storage import TaskStorage
from app.schemas import User
from collections import Counter

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def get_stats(
    admin: User = Depends(require_admin),
    storage: TaskStorage = Depends(get_storage)
) -> dict:
    all_tasks = storage.get_all_tasks()
    by_status = Counter(task.status for task in all_tasks)
    
    return {
        "total_tasks": len(all_tasks),
        "by_status": {
            "todo": by_status.get("todo", 0),
            "in_progress": by_status.get("in_progress", 0),
            "done": by_status.get("done", 0)
        }
    }


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_task(
    task_id: int,
    admin: User = Depends(require_admin),
    storage: TaskStorage = Depends(get_storage)
) -> None:
    if not storage.delete_by_admin(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return None