# Security Policy

## Supported Versions

| Version | Supported |
| --- | :---: |
| `1.2.x` | Yes |
| `1.1.x` | Security fixes |
| `< 1.1` | No |

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

Instead, report suspected vulnerabilities privately via [GitHub Security Advisories](https://github.com/iganga360/mia/security/advisories/new) with:
- A clear description of the vulnerability and affected component (`src/mia/`, `android/`, `Dockerfile`, or Web PWA).
- Steps to reproduce or a minimal proof of concept.
- Potential impact on Mia's 4-tier `SafetyPolicyGate`, kill switch, bridge authentication, or local-first privacy guarantees.

## Core Security Invariants

Contributions and deployments should preserve these guarantees:
- **No secret leakage**: never hardcode or commit API keys, `MIA_BRIDGE_TOKEN`, or `.mia/` SQLite databases.
- **Structural safety gate**: every device actuation — via chat, REST API, WebSocket, or MCP (`stdio` / `POST /api/mcp`) — must pass `SafetyPolicyGate`.
- **No shell injection**: subprocess drivers (`AndroidAdbDriver`, `DesktopDriver`) must always use `shell=False` and strict input validation.
- **LAN & remote access**: always set a strong `MIA_BRIDGE_TOKEN` before exposing `mia serve --lan` or Docker ports beyond localhost.
