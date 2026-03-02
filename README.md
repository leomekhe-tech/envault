# 🔐 envault

> Encrypted secret manager for developers. AES-256-GCM. No cloud. No daemon. One command.

[![PyPI version](https://img.shields.io/pypi/v/envault)](https://pypi.org/project/envault/)
[![Python](https://img.shields.io/pypi/pyversions/envault)](https://pypi.org/project/envault/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Why envault?

Every developer has been there: `.env` files committed by accident, secrets in Slack, credentials in plain text on a shared server. `envault` fixes this with zero overhead.

- **No cloud** — your secrets never leave your machine
- **No daemon** — one binary, runs on demand
- **Team-ready** — share encrypted vaults via Git, Drive, or USB
- **`.env` compatible** — import/export in seconds

---

## Install

```bash
pip install envault
```

Or with pipx (recommended for CLI tools):

```bash
pipx install envault
```

---

## Usage

```bash
# Initialize a vault in your project
envault init

# Store a secret
envault set DATABASE_URL "postgres://user:pass@localhost/mydb"
envault set STRIPE_KEY  # prompts for value (nothing logged)

# Retrieve a secret
envault get DATABASE_URL

# List all keys (values masked by default)
envault list
envault list --reveal

# Delete a key
envault delete OLD_SECRET

# Import from existing .env file
envault import .env.local

# Export as .env file
envault export -o .env.decrypted

# Inject secrets into a subprocess — no .env file needed
envault env -- python manage.py runserver
envault env -- docker-compose up
```

---

## How it works

```
Your secret
    │
    ▼
PBKDF2-SHA256 (480,000 iterations) ──── random salt (16 bytes)
    │
    ▼
AES-256-GCM key (32 bytes)
    │
    ▼
Encrypt ──── random nonce (12 bytes)
    │
    ▼
.envault  ← JSON file, safe to store anywhere
```

Each `envault set` uses a fresh random salt and nonce. Same secret + same password = different ciphertext every time.

---

## Comparison

| Tool | Encrypted | No cloud | CLI | Team sharing | .env compat |
|------|-----------|----------|-----|--------------|-------------|
| **envault** | ✅ AES-256-GCM | ✅ | ✅ | ✅ | ✅ |
| direnv | ❌ | ✅ | ✅ | ❌ | ✅ |
| Doppler | ✅ | ❌ Cloud | ✅ | ✅ | ✅ |
| HashiCorp Vault | ✅ | ✅ | ✅ | ✅ | ❌ Complex |
| git-secret | ✅ GPG | ✅ | ❌ Complex | ⚠️ | ❌ |

---

## Team workflow

```bash
# Developer A: create and share
envault init
envault set API_KEY "sk-prod-..."
envault export -o .envault.team
# Share .envault.team + password via secure channel

# Developer B: import
cp .envault.team .envault
envault list  # enter shared password
```

---

## Requirements

- Python 3.9+
- `cryptography` (installed automatically)

---

## License

MIT — see [LICENSE](LICENSE)
