# Contributing to Nexus

Thank you for considering contributing! Here's how to get involved.

## 🐛 Reporting Bugs

1. Check [existing issues](../../issues) to avoid duplicates.
2. Open a new issue with:
   - A clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Browser / OS / Python version if relevant

## 💡 Suggesting Features

Open a [feature request issue](../../issues/new) describing:
- The problem you're solving
- Your proposed solution
- Any alternatives you've considered

## 🔧 Pull Requests

1. **Fork** the repo and create a branch from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. **Make your changes** — keep commits focused and atomic.
3. **Test your changes** locally (both backend and frontend if applicable).
4. **Keep the code style consistent** — no linting errors.
5. **Open a PR** against `main` with a clear description of what changed and why.

## 🗂️ Branch Naming

| Type | Pattern | Example |
|---|---|---|
| Feature | `feature/short-description` | `feature/user-avatars` |
| Bug fix | `fix/short-description` | `fix/ws-reconnect` |
| Docs | `docs/short-description` | `docs/api-setup` |
| Refactor | `refactor/short-description` | `refactor/auth-service` |

## 📋 Code Style

- **Backend (Python):** Follow PEP 8. Use type hints. Keep services and routers separate.
- **Frontend (TypeScript):** Follow the existing ESLint config. Prefer functional components and hooks.

## 📄 License

By contributing, you agree that your contributions will be licensed under the [MIT License](./LICENSE).
