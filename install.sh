#!/bin/bash
# envault installer
set -e

echo "🔐 Installing envault..."

if command -v pipx &>/dev/null; then
    pipx install envault
elif command -v pip3 &>/dev/null; then
    pip3 install --user envault
elif command -v pip &>/dev/null; then
    pip install --user envault
else
    echo "❌ pip not found. Install Python 3.9+ first: https://python.org"
    exit 1
fi

echo "✅ envault installed. Run 'envault --help' to get started."
