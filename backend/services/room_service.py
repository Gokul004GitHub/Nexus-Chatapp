import random
import string
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException
from models.room import Room, room_members
from models.user import User
from schemas import RoomCreate


def _generate_code(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


async def create_room(db: AsyncSession, data: RoomCreate, owner: User) -> Room:
    code = _generate_code()
    while True:
        existing = await db.execute(select(Room).where(Room.room_code == code))
        if not existing.scalar_one_or_none():
            break
        code = _generate_code()

    room = Room(
        name=data.name,
        description=data.description,
        is_private=data.is_private,
        room_code=code,
        owner_id=owner.id,
    )
    # FIX: db.add(room) MUST come before room.members.append(owner).
    # Appending to a relationship on a transient (not-yet-tracked) object can silently
    # fail or raise an InvalidRequestError in SQLAlchemy because the ORM hasn't set up
    # the identity map entry yet. Adding first makes the object "pending", so the
    # relationship append is correctly recorded.
    db.add(room)                        # ← was AFTER append (WRONG order)
    room.members.append(owner)          # ← now appending on a pending object (CORRECT)
    await db.flush()
    await db.refresh(room)
    return room


async def get_room(db: AsyncSession, room_id: int) -> Room:
    result = await db.execute(
        select(Room).options(selectinload(Room.members)).where(Room.id == room_id)
    )
    room = result.scalar_one_or_none()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


async def get_room_by_code(db: AsyncSession, code: str) -> Room:
    result = await db.execute(
        select(Room)
        .options(selectinload(Room.members))
        .where(Room.room_code == code.upper())
    )
    room = result.scalar_one_or_none()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


async def join_room(db: AsyncSession, room_id: int, user: User) -> Room:
    room = await get_room(db, room_id)
    member_ids = [m.id for m in room.members]
    if user.id not in member_ids:
        room.members.append(user)
        await db.flush()
    return room


async def leave_room(db: AsyncSession, room_id: int, user: User):
    room = await get_room(db, room_id)
    room.members = [m for m in room.members if m.id != user.id]
    await db.flush()


async def list_user_rooms(db: AsyncSession, user_id: int) -> list[Room]:
    # FIX: Use .distinct() to prevent duplicate Room rows when a user appears
    # in the room_members join table more than once (shouldn't happen with proper
    # constraints, but defensive — also prevents issues if query plan returns extras).
    result = await db.execute(
        select(Room)
        .join(room_members, Room.id == room_members.c.room_id)
        .where(room_members.c.user_id == user_id)
        .options(selectinload(Room.members))
        .distinct()                     # ← added for safety
    )
    return list(result.scalars().unique().all())  # .unique() dedups in-Python too


async def create_direct_room(db: AsyncSession, user_a: User, user_b: User) -> Room:
    """Get or create a 1-on-1 DM room between two users."""
    result = await db.execute(
        select(Room)
        .join(room_members, Room.id == room_members.c.room_id)
        .where(Room.is_direct == True, room_members.c.user_id == user_a.id)  # noqa: E712
        .options(selectinload(Room.members))
        .distinct()
    )
    for room in result.scalars().unique().all():
        member_ids = {m.id for m in room.members}
        if member_ids == {user_a.id, user_b.id}:
            return room

    code = _generate_code()
    room = Room(
        name=f"DM:{user_a.username}:{user_b.username}",
        is_private=True,
        is_direct=True,
        room_code=code,
        owner_id=user_a.id,
    )
    db.add(room)                        # ← add before extend (same fix as create_room)
    room.members.extend([user_a, user_b])
    await db.flush()
    await db.refresh(room)
    return room
