import uuid
import os
import aiofiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, UploadFile
from models.file import FileRecord
from models.user import User
from config import settings


async def upload_file(
    db: AsyncSession,
    file: UploadFile,
    uploader: User,
    room_id: int | None = None,
) -> FileRecord:
    stored_name = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_name)

    total_size = 0
    size_exceeded = False

    # FIX: Do NOT call `await out.close()` manually inside an `async with aiofiles.open()`
    # block. The context manager already calls close on exit — calling it explicitly a second
    # time raises "I/O operation on closed file". Instead, set a flag and let the `async with`
    # block exit naturally, then clean up after.
    async with aiofiles.open(file_path, "wb") as out:
        while chunk := await file.read(1024 * 64):  # 64 KB chunks
            total_size += len(chunk)
            if total_size > settings.max_file_bytes:
                size_exceeded = True
                break                   # ← exit loop; `async with` closes the file cleanly
            await out.write(chunk)

    if size_exceeded:
        if os.path.exists(file_path):
            os.remove(file_path)        # ← clean up partial file after the context manager closed it
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB",
        )

    record = FileRecord(
        original_name=file.filename,
        stored_name=stored_name,
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=total_size,
        room_id=room_id,
        uploader_id=uploader.id,
    )
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


async def get_file(db: AsyncSession, file_id: int) -> FileRecord:
    result = await db.execute(select(FileRecord).where(FileRecord.id == file_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    return record


async def get_file_path(db: AsyncSession, file_id: int) -> tuple[FileRecord, str]:
    record = await get_file(db, file_id)
    path = os.path.join(settings.UPLOAD_DIR, record.stored_name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File missing from storage")
    record.download_count += 1
    await db.flush()
    return record, path


async def delete_file(db: AsyncSession, file_id: int, user: User):
    record = await get_file(db, file_id)
    if record.uploader_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot delete another user's file")
    path = os.path.join(settings.UPLOAD_DIR, record.stored_name)
    if os.path.exists(path):
        os.remove(path)
    await db.delete(record)
    await db.flush()
