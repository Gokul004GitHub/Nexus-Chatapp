from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from core.security import get_current_user
from schemas import MessageCreate, MessageOut
from services import message_service
from pydantic import BaseModel

router = APIRouter(prefix="/rooms/{room_id}/messages", tags=["messages"])


class MessageEdit(BaseModel):
    content: str


@router.get("", response_model=list[MessageOut])
async def get_messages(
    room_id: int,
    limit: int = Query(50, ge=1, le=200),
    before_id: int | None = Query(None),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    msgs = await message_service.get_room_messages(db, room_id, limit, before_id)
    # Enrich each message with file metadata if present
    result = []
    for m in msgs:
        out = MessageOut.model_validate(m)
        if m.file:
            out.file_mime = m.file.mime_type
            out.file_name = m.file.original_name
            out.file_size = m.file.size_bytes
        result.append(out)
    return result


@router.post("", response_model=MessageOut, status_code=201)
async def send_message(
    room_id: int,
    data: MessageCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    msg = await message_service.save_message(db, room_id, current_user, data)
    out = MessageOut.model_validate(msg)
    if msg.file:
        out.file_mime = msg.file.mime_type
        out.file_name = msg.file.original_name
        out.file_size = msg.file.size_bytes
    return out


@router.patch("/{message_id}", response_model=MessageOut)
async def edit_message(
    room_id: int,
    message_id: int,
    data: MessageEdit,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    msg = await message_service.edit_message(db, message_id, current_user, data.content)
    out = MessageOut.model_validate(msg)
    if msg.file:
        out.file_mime = msg.file.mime_type
        out.file_name = msg.file.original_name
        out.file_size = msg.file.size_bytes
    return out


@router.delete("/{message_id}")
async def delete_message(
    room_id: int,
    message_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await message_service.delete_message(db, message_id, current_user)
    return {"message": "Deleted"}

class FileMessageCreate(BaseModel):
    file_id: int
    file_name: str
    file_mime: str
    file_size: int
    reply_to_id: int | None = None


@router.post("/file", response_model=MessageOut, status_code=201)
async def send_file_message(
    room_id: int,
    data: FileMessageCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a message tied to an already-uploaded file.
    Determines message_type from MIME type automatically.
    """
    from models.message import MessageType
    from models.file import FileRecord
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    # Look up the file record
    result = await db.execute(select(FileRecord).where(FileRecord.id == data.file_id))
    file_record = result.scalar_one_or_none()
    if not file_record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found")

    # Determine message_type from MIME
    mime = data.file_mime or file_record.mime_type
    if mime.startswith("image/"):
        msg_type = MessageType.IMAGE
    elif mime.startswith("video/"):
        msg_type = MessageType.VIDEO
    elif mime.startswith("audio/webm") or mime.startswith("audio/ogg"):
        # heuristic: short recordings are voice; uploaded audio files are audio
        msg_type = MessageType.VOICE if "voice-" in data.file_name else MessageType.AUDIO
    elif mime.startswith("audio/"):
        msg_type = MessageType.AUDIO
    else:
        msg_type = MessageType.FILE

    from models.message import Message
    msg = Message(
        content=data.file_name,
        message_type=msg_type,
        sender_id=current_user.id,
        room_id=room_id,
        file_id=data.file_id,
        reply_to_id=data.reply_to_id,
    )
    db.add(msg)
    await db.flush()

    # Reload with relationships
    result2 = await db.execute(
        select(Message)
        .options(selectinload(Message.sender), selectinload(Message.file))
        .where(Message.id == msg.id)
    )
    msg = result2.scalar_one()

    out = MessageOut.model_validate(msg)
    out.file_mime = file_record.mime_type
    out.file_name = file_record.original_name
    out.file_size = file_record.size_bytes
    return out
