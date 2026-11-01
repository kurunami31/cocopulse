#!/usr/bin/env bash
# Start the OpenCode web server inside a Codespace so a forwarded port can reach it.
#
# Usage:
#   bash scripts/start-opencode.sh            # port 4096
#   bash scripts/start-opencode.sh 4096       # explicit port
#   OPENCODE_PASSWORD=secret bash scripts/start-opencode.sh
#
# Accessibility check (run in a second terminal):
#   curl -s -o /dev/null -w "%{http_code}\n" http://localhost:4096

set -e

PORT="${1:-4096}"
PASSWORD="${OPENCODE_PASSWORD:-cocopulse-demo}"

echo "==> Environment"
uname -a || true

if ! command -v opencode >/dev/null 2>&1; then
  echo "==> OpenCode not found - installing"
  curl -fsSL https://opencode.ai/v2/install | bash
  if [ -d "$HOME/.local/bin" ]; then
    export PATH="$HOME/.local/bin:$PATH"
  fi
fi

if ! command -v opencode >/dev/null 2>&1; then
  echo "!! OpenCode install failed. Install manually with:"
  echo "   curl -fsSL https://opencode.ai/v2/install | bash"
  exit 1
fi

echo "==> OpenCode version: $(opencode --version 2>/dev/null || echo unknown)"
echo "==> Starting server on 0.0.0.0:${PORT} (password: ${PASSWORD})"
echo "    Open the Codespaces Ports tab, forward port ${PORT}, then open the URL."
echo

export OPENCODE_PASSWORD="$PASSWORD"
exec opencode serve --hostname 0.0.0.0 --port "${PORT}"
