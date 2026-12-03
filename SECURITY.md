# Security Policy

## Supported versions

This is an early-stage research project. Security fixes are applied to the
latest version on the `main` branch.

## Reporting a vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Instead, report privately via GitHub's
[private vulnerability reporting](https://github.com/OthmaneCHEMLAL/AI-trading/security/advisories/new)
feature, or contact the repository owner directly.

Please include:

- A description of the vulnerability and its potential impact.
- Steps to reproduce or a proof of concept.
- The affected component (backend, frontend, API, etc.).

We will acknowledge reports as soon as possible and work toward a fix.

## Scope

This project is an **educational / research prototype**. It does **not** execute
real-money trades or connect to brokerage accounts, which significantly limits
its real-world risk surface. Nevertheless, please report issues such as:

- Exposure of secrets, API keys, or credentials in the repository or history.
- Injection vulnerabilities (SQL, command, path traversal) in the API.
- Authentication/authorization flaws (note: the API currently has no auth layer
  and should only be run locally).
- WebSocket or CORS misconfigurations that could be exploited.

## Best practices for running this project

- **Never commit secrets.** `.env` files are git-ignored. Keep real API keys
  (Twelve Data, Finnhub, etc.) out of version control and rotate any key that
  may have been exposed.
- **Run locally only.** The FastAPI backend enables permissive CORS
  (`allow_origins=["*"]`) and has no authentication — bind it to localhost and
  do not expose it to the public internet.
- **Use free-tier/demo API keys** where possible; restrict keys by IP/domain
  on the provider side.
- **Paper trading only.** Do not attempt to wire this system to real funds.
