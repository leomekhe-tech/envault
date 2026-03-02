#!/usr/bin/env python3
"""
envault - Secure encrypted secret manager for developers
"""

import os
import sys
import json
import base64
import hashlib
import argparse
import getpass
from pathlib import Path
from datetime import datetime, timezone

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False

VAULT_FILE = ".envault"
VERSION = "0.1.1"


def derive_key(password: str, salt: bytes) -> bytes:
    if not HAS_CRYPTO:
        raise RuntimeError("cryptography package required: pip install cryptography")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return kdf.derive(password.encode())


def encrypt(data: str, password: str) -> dict:
    salt = os.urandom(16)
    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, data.encode(), None)
    return {
        "salt": base64.b64encode(salt).decode(),
        "nonce": base64.b64encode(nonce).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
    }


def decrypt(vault_data: dict, password: str) -> str:
    salt = base64.b64decode(vault_data["salt"])
    nonce = base64.b64decode(vault_data["nonce"])
    ciphertext = base64.b64decode(vault_data["ciphertext"])
    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None).decode()


def load_vault(vault_path: Path, password: str) -> dict:
    if not vault_path.exists():
        return {}
    with open(vault_path) as f:
        vault_enc = json.load(f)
    try:
        plain = decrypt(vault_enc, password)
        return json.loads(plain)
    except Exception:
        print("❌ Wrong password or corrupted vault.", file=sys.stderr)
        sys.exit(1)


def save_vault(vault_path: Path, secrets: dict, password: str):
    plain = json.dumps(secrets)
    vault_enc = encrypt(plain, password)
    with open(vault_path, "w") as f:
        json.dump(vault_enc, f, indent=2)


def get_password(confirm=False) -> str:
    pw = getpass.getpass("Vault password: ")
    if confirm:
        pw2 = getpass.getpass("Confirm password: ")
        if pw != pw2:
            print("❌ Passwords don't match.", file=sys.stderr)
            sys.exit(1)
    return pw


def find_vault() -> Path:
    """Find .envault in current or parent directories"""
    cwd = Path.cwd()
    for directory in [cwd] + list(cwd.parents):
        vault = directory / VAULT_FILE
        if vault.exists():
            return vault
    return cwd / VAULT_FILE


def cmd_init(args):
    vault_path = Path.cwd() / VAULT_FILE
    if vault_path.exists():
        print(f"⚠️  Vault already exists: {vault_path}")
        return
    pw = get_password(confirm=True)
    save_vault(vault_path, {}, pw)
    print(f"✅ Vault created: {vault_path}")
    print("   Add to .gitignore: echo '.envault' >> .gitignore")


def cmd_set(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    value = args.value if args.value else getpass.getpass(f"Value for {args.key}: ")
    secrets[args.key] = {
        "value": value,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    save_vault(vault_path, secrets, pw)
    print(f"✅ Set {args.key}")


def cmd_get(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    if args.key not in secrets:
        print(f"❌ Key not found: {args.key}", file=sys.stderr)
        sys.exit(1)
    value = secrets[args.key]["value"]
    if args.export:
        print(f'export {args.key}="{value}"')
    else:
        print(value)


def cmd_list(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    if not secrets:
        print("(vault is empty)")
        return
    print(f"🔐 Vault: {vault_path}\n")
    for key, meta in sorted(secrets.items()):
        updated = meta.get("updated_at", "unknown")[:10]
        val_preview = meta["value"][:4] + "****" if not args.reveal else meta["value"]
        print(f"  {key:<30} {val_preview:<20} (updated: {updated})")


def cmd_generate(args):
    """Generate a secure random secret and store it"""
    import string
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    alphabet = string.ascii_letters + string.digits
    if args.special:
        alphabet += "!@#$%^&*()-_=+[]{}|;:,.<>?"
    value = "".join(os.urandom(1)[0] % len(alphabet) and alphabet[os.urandom(1)[0] % len(alphabet)]
                    for _ in range(args.length))
    # Use secrets module for proper randomness
    import secrets as sec
    value = "".join(sec.choice(alphabet) for _ in range(args.length))
    secrets[args.key] = {"value": value, "updated_at": datetime.now(timezone.utc).isoformat()}
    save_vault(vault_path, secrets, pw)
    if args.print:
        print(value)
    else:
        print(f"✅ Generated {args.length}-char secret for {args.key}")


def cmd_rotate(args):
    """Show old value, prompt for new one, update"""
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    if args.key not in secrets:
        print(f"❌ Key not found: {args.key}", file=sys.stderr)
        sys.exit(1)
    old_preview = secrets[args.key]["value"][:6] + "****"
    print(f"Rotating {args.key} (current: {old_preview})")
    new_value = getpass.getpass(f"New value for {args.key}: ")
    secrets[args.key] = {"value": new_value, "updated_at": datetime.now(timezone.utc).isoformat()}
    save_vault(vault_path, secrets, pw)
    print(f"✅ Rotated {args.key}")


def cmd_delete(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    if args.key not in secrets:
        print(f"❌ Key not found: {args.key}", file=sys.stderr)
        sys.exit(1)
    del secrets[args.key]
    save_vault(vault_path, secrets, pw)
    print(f"✅ Deleted {args.key}")


def cmd_import(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    env_file = Path(args.file)
    if not env_file.exists():
        print(f"❌ File not found: {env_file}", file=sys.stderr)
        sys.exit(1)
    count = 0
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                secrets[key] = {"value": value, "updated_at": datetime.now(timezone.utc).isoformat()}
                count += 1
    save_vault(vault_path, secrets, pw)
    print(f"✅ Imported {count} secrets from {env_file}")


def cmd_env(args):
    """Run a command with all vault secrets injected as environment variables"""
    import subprocess
    cmd = [c for c in args.command if c != "--"]
    if not cmd:
        print("❌ Usage: envault env -- <command> [args...]", file=sys.stderr)
        sys.exit(1)
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    env = os.environ.copy()
    for key, meta in secrets.items():
        env[key] = meta["value"]
    result = subprocess.run(cmd, env=env)
    sys.exit(result.returncode)


def cmd_export(args):
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    lines = []
    for key, meta in sorted(secrets.items()):
        lines.append(f'{key}="{meta["value"]}"')
    output = "\n".join(lines)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output + "\n")
        print(f"✅ Exported {len(secrets)} secrets to {args.output}")
    else:
        print(output)


def main():
    parser = argparse.ArgumentParser(
        prog="envault",
        description="🔐 envault — Secure encrypted secret manager"
    )
    parser.add_argument("--version", action="version", version=f"envault {VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init
    subparsers.add_parser("init", help="Create a new vault in the current directory")

    # set
    p_set = subparsers.add_parser("set", help="Set a secret")
    p_set.add_argument("key", help="Secret key name")
    p_set.add_argument("value", nargs="?", help="Secret value (prompted if omitted)")

    # get
    p_get = subparsers.add_parser("get", help="Get a secret")
    p_get.add_argument("key", help="Secret key name")
    p_get.add_argument("--export", action="store_true", help="Output as export KEY=value")

    # list
    p_list = subparsers.add_parser("list", help="List all secrets")
    p_list.add_argument("--reveal", action="store_true", help="Show full values")

    # delete
    p_del = subparsers.add_parser("delete", help="Delete a secret")
    p_del.add_argument("key", help="Secret key name")

    # import
    p_import = subparsers.add_parser("import", help="Import from .env file")
    p_import.add_argument("file", help="Path to .env file")

    # export
    p_export = subparsers.add_parser("export", help="Export to .env file")
    p_export.add_argument("--output", "-o", help="Output file (stdout if omitted)")

    # generate
    p_gen = subparsers.add_parser("generate", help="Generate a secure random secret")
    p_gen.add_argument("key", help="Secret key name")
    p_gen.add_argument("--length", "-l", type=int, default=32, help="Secret length (default: 32)")
    p_gen.add_argument("--special", "-s", action="store_true", help="Include special characters")
    p_gen.add_argument("--print", "-p", action="store_true", help="Print the generated value")

    # rotate
    p_rot = subparsers.add_parser("rotate", help="Rotate (replace) an existing secret")
    p_rot.add_argument("key", help="Secret key name")

    # env
    p_env = subparsers.add_parser("env", help="Run a command with secrets injected as env vars")
    p_env.add_argument("command", nargs=argparse.REMAINDER, help="Command to run (after --)")

    args = parser.parse_args()

    commands = {
        "init": cmd_init,
        "set": cmd_set,
        "get": cmd_get,
        "list": cmd_list,
        "delete": cmd_delete,
        "import": cmd_import,
        "export": cmd_export,
        "generate": cmd_generate,
        "rotate": cmd_rotate,
        "env": cmd_env,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()


def cmd_run(args):
    """Run a command with secrets injected as environment variables"""
    import subprocess
    vault_path = find_vault()
    pw = get_password()
    secrets = load_vault(vault_path, pw)
    env = os.environ.copy()
    for key, meta in secrets.items():
        env[key] = meta["value"]
    try:
        result = subprocess.run(args.command, env=env, shell=False)
        sys.exit(result.returncode)
    except FileNotFoundError:
        print(f"❌ Command not found: {args.command[0]}", file=sys.stderr)
        sys.exit(1)
