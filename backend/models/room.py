from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Table, func
from sqlalchemy.orm import relationship
from core.database import Base

# Many-to-many: users <-> rooms
room_members = Table(
    "room_members",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("room_id", Integer, ForeignKey("rooms.id", ondelete="CASCADE"), primary_key=True),
)


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    is_private = Column(Boolean, default=False)
    is_direct = Column(Boolean, default=False)   # True for 1-on-1 DMs
    room_code = Column(String(20), unique=True, index=True)  # Short join code
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    owner = relationship("User", back_populates="owned_rooms", foreign_keys=[owner_id])
    members = relationship("User", secondary=room_members, lazy="selectin")
    messages = relationship("Message", back_populates="room", cascade="all, delete-orphan")
    files = relationship("FileRecord", back_populates="room")
