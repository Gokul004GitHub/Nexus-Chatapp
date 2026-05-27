# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] — 2026-05-27

### Added
- JWT authentication (register, login, access & refresh tokens)
- Chat rooms — create, join, delete
- Real-time messaging via WebSocket
- WebRTC video & audio peer-to-peer calls
- Screen sharing (replaces video track on demand)
- P2P file transfer via RTCDataChannel
- Chunked multipart file upload REST endpoint
- User profile with avatar support
- FastAPI backend with async SQLAlchemy (SQLite dev / PostgreSQL prod)
- Next.js 16 + React 19 + TypeScript frontend
- Zustand state management (auth, chat, call stores)
- Tailwind CSS styling
