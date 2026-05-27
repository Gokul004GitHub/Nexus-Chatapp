from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func, Enum
from sqlalchemy.orm import relationship
from core.database import Base
import enum


class MessageType(str, enum.Enum):
    TEXT = "text"
    FILE = "file"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    VOICE = "voice"
    SYSTEM = "system"
    CALL_START = "call_start"
    CALL_END = "call_end"


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=True)
    message_type = Column(Enum(MessageType), default=MessageType.TEXT)

    # FIX 1: nullable=True so system messages don't need a hardcoded sender_id=1
    # which causes FK violations if that user doesn't exist.
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # was: nullable=False

    room_id = Column(Integer, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    file_id = Column(Integer, ForeignKey("file_records.id"), nullable=True)
    reply_to_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    is_deleted = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    edited_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    sender = relationship(
        "User",
        back_populates="sent_messages",
        foreign_keys=[sender_id],
    )
    room = relationship("Room", back_populates="messages")
    file = relationship("FileRecord", foreign_keys=[file_id])

    # FIX 2: remote_side must be a list of column objects, NOT a string.
    # remote_side="Message.id" causes a SQLAlchemy mapper config error at startup.
    reply_to = relationship(
        "Message",
        remote_side=[id],           # was: remote_side="Message.id"
        foreign_keys=[reply_to_id],
        uselist=False,
    )
