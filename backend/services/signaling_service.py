"""
WebRTC Signaling Server
=======================
Manages WebSocket connections and routes WebRTC signaling messages
(offer, answer, ICE candidates) between peers in a room.

Message format (JSON):
  { "type": "<event>", "room_id": "1", "to": "<user_id>", "data": {...} }

Supported event types:
  join          - User joined (sent by server on connect)
  leave         - User leaving
  offer         - SDP offer from caller to callee
  answer        - SDP answer from callee to caller
  ice           - ICE candidate exchange
  chat          - Broadcast chat message to room
  screen_start  - Notify peers screen share started
  screen_stop   - Notify peers screen share stopped
  call_request  - Initiate call
  call_accept   - Accept incoming call
  call_reject   - Reject incoming call
  call_end      - End ongoing call
  peer_list     - Request current peer list (server responds immediately)
"""

import asyncio
import json
import logging
from collections import defaultdict
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        # room_id -> {user_id: WebSocket}
        self.rooms: dict[str, dict[str, WebSocket]] = defaultdict(dict)
        # user_id -> set of room_ids
        self.user_rooms: dict[str, set[str]] = defaultdict(set)
        # user_id -> {username, display_name} — populated at connect time
        self.user_info: dict[str, dict] = {}

    async def connect(
        self,
        websocket: WebSocket,
        room_id: str,
        user_id: str,
        username: str = "",
        display_name: str | None = None,
    ):
        await websocket.accept()
        self.rooms[room_id][user_id] = websocket
        self.user_rooms[user_id].add(room_id)
        self.user_info[user_id] = {
            "username": username or user_id,
            "display_name": display_name,
        }
        logger.info(f"User {user_id} ({username}) connected to room {room_id}")

        # Build a richer peer list for the newcomer
        peer_details = [
            {
                "user_id": uid,
                "username": self.user_info.get(uid, {}).get("username", uid),
                "display_name": self.user_info.get(uid, {}).get("display_name"),
            }
            for uid in self.rooms[room_id]
        ]

        # Notify existing peers about the newcomer (with real username)
        await self.broadcast_to_room(
            room_id,
            {
                "type": "peer_joined",
                "user_id": user_id,
                "username": username or user_id,
                "display_name": display_name,
                "peers": list(self.rooms[room_id].keys()),
            },
            exclude=user_id,
        )

        # Send current peer list (with usernames) to the newcomer
        await self.send_to(
            websocket,
            {
                "type": "peer_list",
                "room_id": room_id,
                "peers": list(self.rooms[room_id].keys()),
                "peer_details": peer_details,
            },
        )

    def disconnect(self, room_id: str, user_id: str):
        """Remove a user from a room. Safe to call multiple times (idempotent)."""
        room = self.rooms.get(room_id)
        if room is not None:
            room.pop(user_id, None)
            self.user_rooms[user_id].discard(room_id)
            # FIX: The original code did `del self.rooms[room_id]` after checking
            # `if not self.rooms[room_id]`, but defaultdict auto-creates entries on access.
            # Checking emptiness via `if not self.rooms[room_id]` is correct, but the
            # bare `del` could still KeyError if another coroutine deleted it concurrently.
            # Use `.pop()` with a default instead — it's atomic and safe.
            if not room:
                self.rooms.pop(room_id, None)   # ← was: del self.rooms[room_id]
        logger.info(f"User {user_id} disconnected from room {room_id}")

    async def send_to(self, websocket: WebSocket, data: dict):
        try:
            await websocket.send_text(json.dumps(data))
        except Exception as e:
            logger.warning(f"Failed to send to websocket: {e}")

    async def send_to_user(self, room_id: str, user_id: str, data: dict):
        ws = self.rooms.get(room_id, {}).get(user_id)
        if ws:
            await self.send_to(ws, data)

    async def broadcast_to_room(
        self, room_id: str, data: dict, exclude: str | None = None
    ):
        tasks = [
            self.send_to(ws, data)
            for uid, ws in self.rooms.get(room_id, {}).items()
            if uid != exclude
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def get_peers(self, room_id: str) -> list[str]:
        return list(self.rooms.get(room_id, {}).keys())

    def is_in_room(self, room_id: str, user_id: str) -> bool:
        return user_id in self.rooms.get(room_id, {})


# Singleton instance shared across all WebSocket connections
manager = ConnectionManager()


async def handle_signaling_message(room_id: str, user_id: str, raw: str):
    """Parse and route an incoming signaling message from a peer."""
    try:
        msg = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning(f"Invalid JSON from user {user_id}: {raw[:120]}")
        return

    msg_type: str = msg.get("type", "")
    to_user: str | None = msg.get("to")

    # Stamp sender on every outbound message
    msg["from"] = user_id

    if msg_type in ("offer", "answer", "ice"):
        # Route to specific peer if addressed, else broadcast
        if to_user:
            await manager.send_to_user(room_id, to_user, msg)
        else:
            await manager.broadcast_to_room(room_id, msg, exclude=user_id)

    elif msg_type == "chat":
        # Enrich file messages with mime/name/size from DB so receivers can render media
        data = msg.get("data", {})
        file_id = data.get("file_id") if data else None
        if file_id and not data.get("file_mime"):
            try:
                from core.database import AsyncSessionLocal
                from sqlalchemy import select
                from models.file import FileRecord
                async with AsyncSessionLocal() as db:
                    result = await db.execute(
                        select(FileRecord).where(FileRecord.id == int(file_id))
                    )
                    record = result.scalar_one_or_none()
                    if record:
                        data["file_mime"] = record.mime_type
                        data["file_name"] = record.original_name
                        data["file_size"] = record.size_bytes
                        # Set message_type based on mime
                        if record.mime_type.startswith("image/"):
                            data["message_type"] = "image"
                        elif record.mime_type.startswith("video/"):
                            data["message_type"] = "video"
                        elif record.mime_type.startswith("audio/"):
                            mt = data.get("message_type", "audio")
                            data["message_type"] = mt if mt == "voice" else "audio"
                        else:
                            data["message_type"] = "file"
                        msg["data"] = data
            except Exception as e:
                logger.warning(f"Could not enrich file message: {e}")
        # Broadcast to all room members including sender (for echo)
        await manager.broadcast_to_room(room_id, msg)

    elif msg_type in ("screen_start", "screen_stop"):
        await manager.broadcast_to_room(room_id, msg, exclude=user_id)

    elif msg_type in ("call_request", "call_accept", "call_reject", "call_end"):
        if to_user:
            await manager.send_to_user(room_id, to_user, msg)
        else:
            await manager.broadcast_to_room(room_id, msg, exclude=user_id)

    elif msg_type == "peer_list":
        ws = manager.rooms.get(room_id, {}).get(user_id)
        if ws:
            await manager.send_to(
                ws,
                {
                    "type": "peer_list",
                    "room_id": room_id,
                    "peers": manager.get_peers(room_id),
                },
            )

    elif msg_type == "typing":
        await manager.broadcast_to_room(room_id, msg, exclude=user_id)

    else:
        logger.debug(f"Unknown signaling type '{msg_type}' from user {user_id}")
