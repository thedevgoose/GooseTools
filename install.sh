#!/usr/bin/env bash
#
# install.sh — bootstrap gtools on a fresh Linux install.
#
# Usage (from inside the cloned repo directory):
#   chmod +x install.sh
#   ./install.sh
#
# After this finishes, `gtools` is available from any directory,
# any terminal, and running it with no arguments shows the menu.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "[*] Installing gtools from $REPO_DIR"

# ---------- 1. Make sure we have python3 + pip ----------
if ! command -v python3 >/dev/null 2>&1; then
    echo "[*] Installing python3..."
    sudo apt update
    sudo apt install -y python3 python3-venv python3-pip
fi

# ---------- 2. Make sure we have pipx ----------
# pipx installs gtools into its own isolated venv but exposes the
# `gtools` command globally on your PATH — no manual venv activation
# needed ever again.
if ! command -v pipx >/dev/null 2>&1; then
    echo "[*] Installing pipx..."
    sudo apt install -y pipx || python3 -m pip install --user pipx
    python3 -m pipx ensurepath
fi

# ---------- 3. Install gtools itself ----------
echo "[*] Installing gtools via pipx..."
pipx install --force "$REPO_DIR"

# ---------- 4. Create local config.yaml from the template if missing ----------
# config.yaml is gitignored (holds your real email/name) — config.yaml.example
# is the committed template. Never overwrite an existing config.yaml.
if [[ ! -f "$REPO_DIR/config.yaml" ]]; then
    if [[ -f "$REPO_DIR/config.yaml.example" ]]; then
        cp "$REPO_DIR/config.yaml.example" "$REPO_DIR/config.yaml"
        echo "[+] Created config.yaml from config.yaml.example."
        echo "    Edit $REPO_DIR/config.yaml with your real git name/email before"
        echo "    running 'gtools configure git-auth' or 'gtools bootstrap'."
    else
        echo "[!] No config.yaml.example found — skipping config.yaml creation."
    fi
else
    echo "[*] config.yaml already exists — leaving it untouched."
fi

# ---------- 5. Sanity check ----------
echo ""
if command -v gtools >/dev/null 2>&1; then
    echo "[+] gtools installed successfully."
    echo "[+] Run 'gtools' from any terminal to open the menu."
else
    echo "[!] gtools was installed but isn't on your PATH yet."
    echo "    Run: source ~/.bashrc   (or open a new terminal)"
    echo "    Then try: gtools"
fi

# ---------- 6. Config reminder ----------
echo ""
echo "[*] Edit $REPO_DIR/config.yaml to set your git identity, default"
echo "    wordlist paths, and any repos you want 'gtools sync all' to pull."
echo ""
echo "[*] Next: run 'gtools bootstrap' to install workstation tools,"
echo "    symlink your dotfiles, set the wallpaper, and set up git auth"
echo "    — all in one go, in the correct order."
