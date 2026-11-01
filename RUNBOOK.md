# RUNBOOK A — Free remote access (GitHub Codespaces)

Work on this project from any device, any time, **with your home PC off** — for free.

## How it works

OpenCode is client–server: the server does the work. With Runbook A the server runs
inside a **GitHub Codespace** (GitHub's cloud), so your PC can be off. You connect
from a phone or laptop browser.

- **Free tier:** GitHub Free includes **120 core-hours/month** (≈60 h on a 2-core
  machine) + 15 GB storage.
- **Not 24/7:** you *start* the Codespace when you work; it auto-stops after ~30 min idle.
- **Cost safety:** set the Codespaces spending limit to **$0** (GitHub → Settings →
  Billing) so it can never charge you.

## One-time setup

### 1. Create the GitHub repository (on github.com)
1. New repository → name it `cocopulse` → **Private**.
2. Do **not** add a README (this repo already has one).
3. Copy the repo URL (e.g. `https://github.com/<you>/cocopulse.git`).

### 2. Push this folder to it (one time, from this PC)
```bash
cd "D:\School\Sir Inoco\Research Proposal"
git remote add origin https://github.com/<you>/cocopulse.git
git branch -M main
git push -u origin main
```

### 3. Open a Codespace
On any device: **github.com/codespaces → New codespace → `cocopulse` → 2-core**.
The `.devcontainer` configuration installs OpenCode and the Python tools automatically.

## Daily use

### On a laptop
In the Codespace terminal:
```bash
opencode
```

### On a phone (recommended path)
Run the OpenCode web server, then forward the port:
```bash
OPENCODE_PASSWORD="choose-a-long-secret" opencode serve --hostname 0.0.0.0 --port 4096
```
In the Codespaces **Ports** tab, forward port **4096** and open the forwarded URL
(`https://<name>-4096.app.github.dev`). Sign in with the password above.
The port is private to your GitHub account by default.

### Run the web system (after Phase 2)
```bash
cd cocopulse-web
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```
Forward port **8000** to view the app.

## Model access

Set your model provider key inside the Codespace (same provider you use locally),
for example as an environment variable or via `opencode` → `/connect`.

## Notes and limits

- The **link/URL is tied to the Codespace**; your PC can be off.
- Codespaces are deleted after ~30 days of inactivity — your repo files are safe in GitHub.
- The **current chat thread will not migrate**; the files do. Your continuity record is
  `Transcript.txt`.
- To stop billing: GitHub → Settings → Billing → Codespaces spending limit = **$0**.
