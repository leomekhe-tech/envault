# Stop storing secrets in plain text — here's a better way

Every developer has done it. A `.env` file committed to git, a Slack message with `DATABASE_URL=...`, a sticky note with an API key. It happens because the secure alternatives are either too complex (HashiCorp Vault) or require trusting a third-party cloud (Doppler, 1Password).

I built `envault` to fill that gap: a simple, encrypted, local-first secret manager that works like `.env` files but keeps your secrets safe.

## The problem

```bash
# This is in thousands of public repos right now
DATABASE_URL=postgres://admin:password123@prod-server/myapp
STRIPE_SECRET_KEY=sk_live_...
AWS_SECRET_ACCESS_KEY=...
```

`direnv` and `.env` loaders are convenient, but they store secrets in plain text. One accidental commit and your production credentials are public forever.

## The solution: envault

```bash
pip install envault
cd myproject
envault init         # creates encrypted .envault file
envault set DATABASE_URL "postgres://admin:password123@prod-server/myapp"
envault set STRIPE_KEY   # prompts, nothing logged to terminal
```

Your secrets are now encrypted with AES-256-GCM. The `.envault` file is safe to store anywhere — Git, Drive, USB.

## How the encryption works

```
Your secret
    │
    ▼
PBKDF2-SHA256 (480,000 iterations) + random salt (16 bytes)
    │
    ▼
AES-256-GCM key (32 bytes)
    │
    ▼
Encrypt + random nonce (12 bytes)
    │
    ▼
.envault (JSON — safe to commit or share)
```

Each `set` generates fresh random salt and nonce. Same secret + same password → different ciphertext every time. No determinism to exploit.

## Daily workflow

```bash
# Store secrets
envault set DB_URL "postgres://..."
envault set API_KEY          # prompted, not echoed

# Use them
export $(envault get DB_URL --export)

# Generate secure random secrets
envault generate JWT_SECRET --length 64
envault generate SESSION_KEY --special --print

# Rotate a compromised key
envault rotate STRIPE_KEY

# Share with your team
envault export -o .envault.shared
# → share file + password via Signal/Bitwarden
```

## Team sharing without a cloud

The team workflow is where `envault` shines. No account to create, no SaaS to trust:

1. Developer A creates vault, sets secrets, exports `.envault.shared`
2. Shares file via any channel (even public!) + password via secure channel
3. Developer B: `cp .envault.shared .envault && envault list`

The exported file is safe to send over email. Without the password, it's 256 bits of nothing.

## vs. the alternatives

| | envault | direnv | Doppler | HashiCorp Vault |
|---|---|---|---|---|
| Encrypted | ✅ AES-256 | ❌ | ✅ | ✅ |
| No cloud | ✅ | ✅ | ❌ | ✅ self-host |
| Simple install | ✅ `pip install` | ✅ | ✅ | ❌ complex |
| Team sharing | ✅ file-based | ❌ | ✅ | ✅ |
| `.env` compat | ✅ import/export | ✅ | ✅ | ❌ |

## Get it

```bash
pip install envault
# or
pipx install envault
```

Source: [github.com/leomekhe-tech/envault](https://github.com/leomekhe-tech/envault)

The project is MIT licensed. Contributions welcome — especially shell completion and a `--env` flag to inject secrets directly into a subprocess.

---

*What's your current setup for managing dev secrets? Would love to hear what's working (or not) in the comments.*
