# 🔐 envault

> Secure, encrypted secret manager for developers and teams.

Store, encrypt, and share environment variables safely — no cloud required.

## Features
- AES-256-GCM encryption (local or with a master password)
- Per-project vaults
- Team-sharing via encrypted export
- `.env` import/export compatible
- Cross-platform (Linux, macOS, Windows)

## Install
```bash
pip install envault
# or
curl -sSL https://envault.dev/install.sh | bash
```

## Usage
```bash
envault init           # Create a new vault for current project
envault set DB_URL "postgres://..."   # Add a secret
envault get DB_URL                   # Retrieve a secret
envault list                         # List all keys
envault export > .env.encrypted      # Export encrypted
envault import .env                  # Import from .env file
```

## Why envault?
- **No cloud**: Your secrets never leave your machine
- **Simple**: One binary, no daemon
- **Team-ready**: Share encrypted vaults via Git or Drive
