# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| 1.x | ✅ Yes |

## Reporting a Vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Instead, report them privately by emailing the maintainer or using [GitHub's private vulnerability reporting](../../security/advisories/new).

Include:
- A description of the vulnerability
- Steps to reproduce
- Potential impact
- Any suggested fixes (optional)

You can expect an acknowledgement within **48 hours** and a resolution plan within **7 days**.

## Security Best Practices for Deployment

- Always change `SECRET_KEY` to a random 32+ character string in production
- Use HTTPS (required for WebRTC and Secure cookies)
- Restrict `CORS_ORIGINS` to your frontend domain only
- Run the backend behind a reverse proxy (nginx / Caddy)
- Use PostgreSQL in production instead of SQLite
- Keep dependencies up to date (`pip list --outdated`, `npm outdated`)
