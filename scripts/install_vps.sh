#!/usr/bin/env bash
set -euo pipefail

if [[ "$(uname -m)" != "x86_64" ]]; then
  echo "Script ini ditujukan untuk VPS Ubuntu/Debian x86_64." >&2
  exit 1
fi

if [[ "$EUID" -eq 0 ]]; then
  SUDO=""
else
  SUDO="sudo"
fi

$SUDO apt-get update
$SUDO apt-get install -y \
  ca-certificates curl gnupg git unzip \
  python3 python3-venv python3-pip fonts-liberation

$SUDO install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://dl.google.com/linux/linux_signing_key.pub \
  | $SUDO gpg --dearmor --yes -o /etc/apt/keyrings/google-chrome.gpg
$SUDO chmod a+r /etc/apt/keyrings/google-chrome.gpg
printf '%s\n' \
  "deb [arch=amd64 signed-by=/etc/apt/keyrings/google-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main" \
  | $SUDO tee /etc/apt/sources.list.d/google-chrome.list >/dev/null
$SUDO apt-get update
$SUDO apt-get install -y google-chrome-stable

if command -v timedatectl >/dev/null 2>&1; then
  $SUDO timedatectl set-timezone Asia/Jakarta || true
fi

echo
echo "Instalasi VPS selesai. Versi terpasang:"
python3 --version
google-chrome --version

echo
echo "Langkah berikutnya: tambahkan Self-hosted Runner dari Settings > Actions > Runners di repository GitHub."
