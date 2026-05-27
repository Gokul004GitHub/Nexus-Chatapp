from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.database import get_db
from core.security import get_current_user
from schemas import UserPublic
from models.user import User

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserPublic])
async def list_users(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return all registered users except the current user."""
    result = await db.execute(
        select(User)
        .where(User.id != current_user.id, User.is_active == True)  # noqa: E712
        .order_by(User.username)
    )
    return result.scalars().all()


@router.get("/search", response_model=list[UserPublic])
async def search_users(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=50),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search users by username or display_name (case-insensitive)."""
    pattern = f"%{q.lower()}%"
    result = await db.execute(
        select(User)
        .where(
            User.id != current_user.id,
            User.is_active == True,  # noqa: E712
            (User.username.ilike(pattern) | User.display_name.ilike(pattern)),
        )
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserPublic)
async def get_user(
    user_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from fastapi import HTTPException
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
