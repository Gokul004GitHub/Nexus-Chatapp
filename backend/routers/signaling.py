from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from services.signaling_service import manager, handle_signaling_message
from core.security import decode_token
from core.database import get_db
import logging

router = APIRouter(tags=["signaling"])
logger = logging.getLogger(__name__)


@router.websocket("/ws/signaling/{room_id}/{user_id}")
async def signaling_endpoint(
    websocket: WebSocket,
    room_id: str,
    user_id: str,
    token: str = Query(..., description="JWT access token"),
):
    """
    WebSocket endpoint for WebRTC signaling.

    Connect: ws://host/ws/signaling/{room_id}/{user_id}?token={access_token}

    On connect  → server sends peer_list + broadcasts peer_joined to others
    On message  → routed based on 'type' field (offer/answer/ice/chat/etc.)
    On close    → server broadcasts peer_left to remaining room members
    """
    # ── Auth ──────────────────────────────────────────────────────────────────
    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    # Ensure the user_id in the path matches the token subject
    if payload.get("sub") != user_id:
        await websocket.close(code=4001, reason="Token subject does not match user_id")
        return

    if payload.get("type") != "access":
        await websocket.close(code=4001, reason="Refresh token not accepted here")
        return

    # ── Look up username from DB ───────────────────────────────────────────────
    username = user_id
    display_name = None
    try:
        from core.database import AsyncSessionLocal
        from sqlalchemy import select
        from models.user import User
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).where(User.id == int(user_id)))
            db_user = result.scalar_one_or_none()
            if db_user:
                username = db_user.username
                display_name = db_user.display_name
    except Exception as e:
        logger.warning(f"Could not fetch username for user_id={user_id}: {e}")

    # ── Connect ───────────────────────────────────────────────────────────────
    await manager.connect(websocket, room_id, user_id, username=username, display_name=display_name)
    logger.info(f"WS connected: user={user_id} ({username}) room={room_id}")

    try:
        while True:
            raw = await websocket.receive_text()
            await handle_signaling_message(room_id, user_id, raw)

    except WebSocketDisconnect:
        logger.info(f"WS disconnected: user={user_id} room={room_id}")

    except Exception as e:
        logger.error(f"WS error for user={user_id} room={room_id}: {e}")

    finally:
        # Always clean up — safe even if already disconnected
        manager.disconnect(room_id, user_id)
        await manager.broadcast_to_room(
            room_id,
            {"type": "peer_left", "user_id": user_id},
        )
