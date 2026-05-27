from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException
from models.message import Message, MessageType
from models.user import User
from schemas import MessageCreate


async def save_message(
    db: AsyncSession,
    room_id: int,
    sender: User,
    data: MessageCreate,
    message_type: MessageType = MessageType.TEXT,
    file_id: int | None = None,
) -> Message:
    # data is always a MessageCreate schema here — safe to access .content directly
    msg = Message(
        content=data.content,
        message_type=message_type,
        sender_id=sender.id,
        room_id=room_id,
        file_id=file_id,
        reply_to_id=data.reply_to_id,
    )
    db.add(msg)
    await db.flush()
    await db.refresh(msg)
    # Re-fetch with sender eagerly loaded for serialization
    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender), selectinload(Message.file))
        .where(Message.id == msg.id)
    )
    return result.scalar_one()




def _enrich_message(msg) -> dict:
    """Convert a Message ORM object to a dict with file metadata populated."""
    from schemas import MessageOut
    d = MessageOut.model_validate(msg).model_dump()
    if msg.file:
        d['file_mime'] = msg.file.mime_type
        d['file_name'] = msg.file.original_name
        d['file_size'] = msg.file.size_bytes
    return d

async def get_room_messages(
    db: AsyncSession,
    room_id: int,
    limit: int = 50,
    before_id: int | None = None,
) -> list[Message]:
    query = (
        select(Message)
        .options(selectinload(Message.sender), selectinload(Message.file))
        .where(Message.room_id == room_id, Message.is_deleted == 0)
        .order_by(Message.id.desc())
        .limit(limit)
    )
    if before_id:
        query = query.where(Message.id < before_id)
    result = await db.execute(query)
    return list(reversed(result.scalars().all()))


async def delete_message(db: AsyncSession, message_id: int, user: User) -> Message:
    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    if msg.sender_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot delete another user's message")
    msg.is_deleted = 1
    msg.content = "[deleted]"
    await db.flush()
    return msg




async def edit_message(db: AsyncSession, message_id: int, user: User, new_content: str):
    from datetime import datetime, timezone
    result = await db.execute(
        select(Message).options(selectinload(Message.sender), selectinload(Message.file)).where(Message.id == message_id)
    )
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    if msg.sender_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot edit another user's message")
    if msg.is_deleted:
        raise HTTPException(status_code=400, detail="Cannot edit a deleted message")
    msg.content = new_content.strip()
    msg.edited_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(msg)
    return msg

async def save_system_message(db: AsyncSession, room_id: int, content: str) -> Message:
    # FIX: The original code hardcoded sender_id=1 which causes a FK violation if
    # no user with id=1 exists (e.g. fresh DB, or if user was deleted).
    # System messages are now stored with sender_id=None by making the FK nullable.
    # The Message model's sender_id FK is kept non-nullable for user messages, so we
    # use a separate path here that bypasses the ORM relationship and stores NULL directly.
    # Alternatively, find the first available user as a fallback.
    from sqlalchemy import text
    # Store system message with NULL sender — handled gracefully on the frontend
    # (message_type=SYSTEM is displayed as a system notice, not attributed to a user)
    await db.execute(
        text(
            "INSERT INTO messages (content, message_type, sender_id, room_id, is_deleted) "
            "VALUES (:content, 'system', NULL, :room_id, 0)"
        ),
        {"content": content, "room_id": room_id},
    )
    await db.flush()
    # Return the last inserted system message for this room
    result = await db.execute(
        select(Message)
        .where(Message.room_id == room_id, Message.message_type == MessageType.SYSTEM)
        .order_by(Message.id.desc())
        .limit(1)
    )
    return result.scalar_one()
