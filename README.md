# 💬 Nexus — WebRTC Chat App

A full-stack, real-time chat application with video/audio calls, screen sharing, and peer-to-peer file transfer — all powered by WebRTC.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688?logo=fastapi)
![Frontend](https://img.shields.io/badge/frontend-Next.js%2016-black?logo=next.js)
![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python)
![TypeScript](https://img.shields.io/badge/typescript-5.x-blue?logo=typescript)

---

## ✨ Features

- 🔐 **JWT Authentication** — Register, login, access & refresh tokens
- 🏠 **Chat Rooms** — Create, join, and manage rooms
- 💬 **Real-time Messaging** — WebSocket-based live messaging with history
- 📹 **Video & Audio Calls** — Peer-to-peer WebRTC calls
- 🖥️ **Screen Sharing** — Share your screen mid-call
- 📁 **File Transfer** — P2P file sharing via RTCDataChannel (no server relay)
- 👤 **User Profiles** — Avatar uploads and profile management
- 🌐 **REST + WebSocket API** — Clean, documented FastAPI backend

---

## 🗂️ Project Structure

```
nexus/
├── backend/          # FastAPI Python backend
│   ├── main.py
│   ├── config.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── core/         # DB, security (JWT + bcrypt)
│   ├── models/       # SQLAlchemy ORM models
│   ├── routers/      # API route handlers
│   ├── services/     # Business logic layer
│   └── uploads/      # Uploaded file storage
│
└── frontend/         # Next.js 16 + TypeScript frontend
    ├── src/
    │   ├── app/      # Next.js App Router pages
    │   ├── components/
    │   ├── hooks/
    │   ├── lib/
    │   └── store/    # Zustand state (auth, chat, call)
    └── public/
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | FastAPI, SQLAlchemy (async), SQLite / PostgreSQL |
| **Auth** | JWT (`python-jose`), bcrypt |
| **Realtime** | WebSockets (native FastAPI) |
| **WebRTC Signaling** | Custom signaling server over WebSocket |
| **File Upload** | Chunked multipart REST upload |
| **Frontend** | Next.js 16, React 19, TypeScript |
| **Styling** | Tailwind CSS |
| **State** | Zustand |
| **STUN** | Google STUN (free tier) |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm / yarn / pnpm

---

### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set a strong SECRET_KEY at minimum

# Run the dev server
python main.py
# API available at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

---

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the dev server
npm run dev
# App available at http://localhost:3000
```

---

### Environment Variables

See [`backend/.env.example`](./backend/.env.example) for all available options.

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | JWT signing secret (change in production!) | dev key |
| `DATABASE_URL` | SQLAlchemy DB URL | SQLite |
| `UPLOAD_DIR` | Directory for uploaded files | `uploads/` |
| `MAX_FILE_SIZE_MB` | Max upload size in MB | `50` |
| `CORS_ORIGINS` | Allowed CORS origins (JSON array) | localhost ports |

---

## 📡 WebRTC Flow

```
Caller  ──── offer ────►  Signaling Server  ──── offer ────►  Callee
Caller  ◄─── answer ───  Signaling Server  ◄─── answer ───  Callee
Both  ◄──── ICE candidates (exchanged via signaling server) ────►  Both
                    ↓
         Peer connection established
         Media streams flow P2P
         File transfer via RTCDataChannel (P2P)
```

---

## 🏭 Production Notes

- Replace `SECRET_KEY` in `.env` with a cryptographically random string (32+ chars)
- Swap SQLite for PostgreSQL: set `DATABASE_URL=postgresql+asyncpg://user:pass@host/db`
- Deploy a [Coturn](https://github.com/coturn/coturn) TURN server for clients behind strict NAT
- Serve the backend behind a reverse proxy (nginx / Caddy) with HTTPS (required for WebRTC)
- Set `CORS_ORIGINS` to your production frontend domain only

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](./LICENSE) file for details.
