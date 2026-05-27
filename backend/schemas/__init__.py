from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    display_name: Optional[str] = None

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Username must be alphanumeric (underscores/hyphens allowed)")
        if len(v) < 3 or len(v) > 50:
            raise ValueError("Username must be 3–50 characters")
        return v.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    display_name: Optional[str]
    avatar_url: Optional[str]
    is_online: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPublic(BaseModel):
    id: int
    username: str
    display_name: Optional[str]
    avatar_url: Optional[str]
    is_online: bool

    model_config = {"from_attributes": True}


# ── Auth Schemas ──────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class RefreshRequest(BaseModel):
    refresh_token: str


# ── Room Schemas ──────────────────────────────────────────────────────────────

class RoomCreate(BaseModel):
    name: str
    description: Optional[str] = None
    is_private: bool = False


class RoomOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_private: bool
    is_direct: bool
    room_code: str
    owner_id: int
    member_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Message Schemas ───────────────────────────────────────────────────────────

class MessageCreate(BaseModel):
    content: str
    reply_to_id: Optional[int] = None


class MessageOut(BaseModel):
    id: int
    content: Optional[str]
    message_type: str
    sender_id: Optional[int]        # nullable — system messages have no sender
    room_id: int
    file_id: Optional[int]
    file_mime: Optional[str] = None   # populated at serialization time
    file_name: Optional[str] = None   # original filename
    file_size: Optional[int] = None   # bytes
    reply_to_id: Optional[int]
    is_deleted: int
    created_at: datetime
    edited_at: Optional[datetime]
    sender: Optional[UserPublic]    # nullable — system messages have no sender

    model_config = {"from_attributes": True}


# ── File Schemas ──────────────────────────────────────────────────────────────

class FileOut(BaseModel):
    id: int
    original_name: str
    mime_type: str
    size_bytes: int
    room_id: Optional[int]
    uploader_id: int
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
