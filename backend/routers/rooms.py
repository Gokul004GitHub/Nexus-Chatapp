from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from core.database import get_db
from core.security import get_current_user
from schemas import RoomCreate, RoomOut, UserPublic
from services import room_service
from models.room import Room, room_members
from models.user import User

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.post("", response_model=RoomOut, status_code=201)
async def create_room(
    data: RoomCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await room_service.create_room(db, data, current_user)
    return _room_out(room)


@router.get("", response_model=list[RoomOut])
async def my_rooms(current_user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rooms = await room_service.list_user_rooms(db, current_user.id)
    return [_room_out(r) for r in rooms]


@router.get("/{room_id}", response_model=RoomOut)
async def get_room(
    room_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await room_service.get_room(db, room_id)
    return _room_out(room)


@router.post("/join/{room_code}", response_model=RoomOut)
async def join_by_code(
    room_code: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await room_service.get_room_by_code(db, room_code)
    room = await room_service.join_room(db, room.id, current_user)
    return _room_out(room)


@router.delete("/{room_id}/leave")
async def leave_room(
    room_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await room_service.leave_room(db, room_id, current_user)
    return {"message": "Left room"}


@router.post("/dm/{target_user_id}", response_model=RoomOut)
async def create_dm(
    target_user_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from services.auth_service import get_user_by_id
    target = await get_user_by_id(db, target_user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    room = await room_service.create_direct_room(db, current_user, target)
    return _room_out(room)


# ── Member management ─────────────────────────────────────────────────────────

@router.get("/{room_id}/members", response_model=list[UserPublic])
async def get_members(
    room_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all members of a room."""
    room = await room_service.get_room(db, room_id)
    return room.members


@router.post("/{room_id}/members/{username}", response_model=UserPublic)
async def add_member(
    room_id: int,
    username: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a user to a room by username. Only room owner can add members."""
    room = await room_service.get_room(db, room_id)
    if room.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the room owner can add members")

    result = await db.execute(select(User).where(User.username == username.lower()))
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail=f"User '{username}' not found")

    member_ids = [m.id for m in room.members]
    if target.id in member_ids:
        raise HTTPException(status_code=409, detail="User is already a member")

    room.members.append(target)
    await db.flush()
    return target


@router.delete("/{room_id}/members/{user_id}")
async def remove_member(
    room_id: int,
    user_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a member from a room. Owner can remove anyone; members can remove themselves."""
    room = await room_service.get_room(db, room_id)
    is_owner = room.owner_id == current_user.id
    is_self = current_user.id == user_id
    if not is_owner and not is_self:
        raise HTTPException(status_code=403, detail="Not allowed")
    if is_owner and user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Owner cannot remove themselves — delete the room instead")

    room.members = [m for m in room.members if m.id != user_id]
    await db.flush()
    return {"message": "Removed"}


def _room_out(room) -> dict:
    return {
        "id": room.id,
        "name": room.name,
        "description": room.description,
        "is_private": room.is_private,
        "is_direct": room.is_direct,
        "room_code": room.room_code,
        "owner_id": room.owner_id,
        "member_count": len(room.members) if room.members else 0,
        "created_at": room.created_at,
    }
