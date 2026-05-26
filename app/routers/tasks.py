from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from app.schemas import TaskCreate, TaskResponse, TaskStatusUpdate, User
from app.dependencies import get_current_user, get_storage
from app.storage import TaskStorage

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(
    task: TaskCreate,
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
) -> TaskResponse:
    return storage.create(task, current_user.id)


@router.get("/", response_model=List[TaskResponse])
async def get_tasks(
    status: Optional[str] = Query(None),
    min_priority: Optional[int] = Query(None, ge=1, le=5),
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
) -> List[TaskResponse]:
    return storage.get_by_owner(current_user.id, status, min_priority)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
) -> TaskResponse:
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}/status", response_model=TaskResponse)
async def update_task_status(
    task_id: int,
    update: TaskStatusUpdate,
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
) -> TaskResponse:
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    updated = storage.update_status(task_id, update.status.value)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return updated


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
) -> None:
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if not storage.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return None