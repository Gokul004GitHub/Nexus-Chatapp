# WebRTC Full-Suite Chat App — Project Structure

```
webrtc-chat/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Settings & environment config
│   ├── requirements.txt         # Python dependencies
│   ├── .env.example             # Environment variable template
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py          # JWT auth, password hashing
│   │   └── database.py          # SQLAlchemy async DB setup
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py              # User ORM model
│   │   ├── room.py              # Chat room ORM model
│   │   ├── message.py           # Message ORM model
│   │   └── file.py              # File transfer ORM model
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py              # Pydantic user schemas
│   │   ├── room.py              # Pydantic room schemas
│   │   ├── message.py           # Pydantic message schemas
│   │   └── file.py              # Pydantic file schemas
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py              # /auth — register, login, refresh
│   │   ├── users.py             # /users — profile, list
│   │   ├── rooms.py             # /rooms — CRUD rooms
│   │   ├── messages.py          # /messages — history, delete
│   │   ├── files.py             # /files — upload, download
│   │   └── signaling.py         # /ws — WebSocket signaling server
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py      # Auth business logic
│   │   ├── room_service.py      # Room management logic
│   │   ├── message_service.py   # Message persistence logic
│   │   ├── file_service.py      # File storage logic
│   │   └── signaling_service.py # WebRTC signaling logic
│   │
│   └── uploads/                 # Uploaded file storage directory
│
└── frontend/
    ├── index.html               # Entry point
    ├── app.js                   # Main app logic
    ├── webrtc.js                # WebRTC peer connection manager
    ├── signaling.js             # WebSocket signaling client
    ├── ui.js                    # DOM manipulation helpers
    └── style.css                # Full application styles
```

## Stack
- **Backend**: FastAPI + SQLAlchemy (async) + SQLite (dev) / PostgreSQL (prod)
- **Auth**: JWT (python-jose) + bcrypt
- **Realtime**: WebSocket (native FastAPI)
- **Signaling**: Custom SFU-style signaling over WS
- **File Transfer**: Chunked multipart upload via REST
- **Frontend**: Vanilla JS + WebRTC APIs (no framework dependency)
- **STUN/TURN**: Google STUN (free) — swap with Coturn for production

## WebRTC Flow
1. Caller sends `offer` → signaling server → Callee
2. Callee sends `answer` → signaling server → Caller
3. Both exchange `ice-candidate` via signaling server
4. Peer connection established — media flows P2P
5. Screen share replaces video track on demand
6. File transfer uses RTCDataChannel directly (P2P, no server relay)
