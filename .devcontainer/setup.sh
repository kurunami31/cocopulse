#!/usr/bin/env bash
# Runs automatically when the Codespace is created.
set -e

echo "==> Installing OpenCode CLI"
curl -fsSL https://opencode.ai/v2/install | bash || echo "OpenCode install skipped"

echo "==> Installing Python dependencies"
python -m pip install --upgrade pip
if [ -f requirements.txt ]; then
  pip install -r requirements.txt
fi
if [ -f cocopulse-web/requirements.txt ]; then
  pip install -r cocopulse-web/requirements.txt
fi

echo "==> Setup complete."
echo "   Start OpenCode:            opencode"
echo "   Or the web server:         OPENCODE_PASSWORD=... opencode serve --hostname 0.0.0.0 --port 4096"
echo "   Run the web system:        cd cocopulse-web && python manage.py runserver 0.0.0.0:8000"
