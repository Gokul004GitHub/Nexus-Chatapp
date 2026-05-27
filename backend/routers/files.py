from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from core.security import get_current_user, decode_token
from schemas import FileOut
from services import file_service

router = APIRouter(prefix="/files", tags=["files"])


async def _auth_from_token_query(
    token: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Auth helper that accepts JWT as a query param (needed for
    browser-native <img> / <video> / <audio> src= attributes
    which cannot send Authorization headers).
    """
    if not token:
        raise HTTPException(status_code=401, detail="Token required")
    try:
        payload = decode_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    from sqlalchemy import select
    from models.user import User
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@router.post("/upload", response_model=FileOut, status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    room_id: int | None = Query(None),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file (max 100 MB). Optionally associate with a room."""
    return await file_service.upload_file(db, file, current_user, room_id)


@router.get("/{file_id}", response_model=FileOut)
async def get_file_info(
    file_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get file metadata without downloading."""
    return await file_service.get_file(db, file_id)


@router.get("/{file_id}/download")
async def download_file(
    file_id: int,
    current_user=Depends(_auth_from_token_query),
    db: AsyncSession = Depends(get_db),
):
    """Download a file with Content-Disposition: attachment."""
    record, path = await file_service.get_file_path(db, file_id)
    return FileResponse(
        path=path,
        media_type=record.mime_type,
        filename=record.original_name,
        headers={"Content-Disposition": f'attachment; filename="{record.original_name}"'},
    )


@router.get("/{file_id}/inline")
async def serve_inline(
    file_id: int,
    current_user=Depends(_auth_from_token_query),
    db: AsyncSession = Depends(get_db),
):
    """
    Serve file inline — used by <img>, <video>, <audio> src= in the chat UI.
    Accepts token as query param since browsers can't set headers on media requests.
    """
    record, path = await file_service.get_file_path(db, file_id)
    return FileResponse(
        path=path,
        media_type=record.mime_type,
        filename=record.original_name,
        headers={
            "Content-Disposition": f'inline; filename="{record.original_name}"',
            "Cache-Control": "private, max-age=3600",
            "Accept-Ranges": "bytes",
        },
    )


@router.delete("/{file_id}", status_code=204)
async def delete_file(
    file_id: int,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a file. Only the uploader can delete."""
    await file_service.delete_file(db, file_id, current_user)
