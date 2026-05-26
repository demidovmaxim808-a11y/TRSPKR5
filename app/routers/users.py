from fastapi import APIRouter, Depends
from app.schemas import User
from app.dependencies import get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)) -> dict:
    return {"id": current_user.id, "role": current_user.role}


@router.get("/{user_id}")
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user)
) -> dict:
    return {"id": user_id}