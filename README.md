# Spotify-Discord-Agent

A Discord bot powered by a **Google ADK** agent, with **Spotify** integration
and a swappable LLM backend (Gemini / Ollama). Deploys to **Google Cloud Run**.

> **Status:** Phase 1 complete (bot skeleton + agent wiring). Phase 2 (relay
> and notification tools) in progress.

---

## Overview

The bot listens for messages in Discord, passes them to an LLM agent built
with Google's Agent Development Kit (ADK), and the agent decides whether to
answer directly or call a tool — relaying a message, sending a notification,
or querying Spotify listening data.

**Features:**

- Conversational agent with tool-calling (ADK)
- Spotify integration — currently playing / recently played / listening
  history queries
- Swappable model backend — Gemini (cloud) or Ollama (local), via a single
  env var
- Cost controls — call caps, user allowlists, daily token budget
- Cloud Run deployment with health checks and graceful shutdown

---

## Architecture

```
spotify-discord-agent/
├── config.py              # env loading, model backend factory, allowlists
├── agent.py               # ADK agent definition + system instruction
├── budget.py              # token accounting, rate limits, daily cap
├── bot.py                 # discord.py client, on_message → agent
├── health.py              # HTTP listener on $PORT (Cloud Run health checks)
├── storage/
│   ├── base.py            # storage interface
│   ├── sqlite_store.py    # local implementation
│   └── firestore_store.py # cloud implementation
├── tools/
│   ├── discord_tools.py   # relay_message(), send_pushover()
│   ├── spotify_tools.py   # currently_playing(), recently_played()
│   └── memory_tools.py    # top_artists(), plays_on(), search_plays()
├── listener_poller.py     # background task that logs plays
├── tests/
├── docs/adr/               # architecture decision records
├── Dockerfile
└── db/schema.sql
```

- All configuration goes through environment variables (`.env` locally,
  Secret Manager in the cloud).
- All persistence sits behind a storage interface, so SQLite and Firestore
  are interchangeable.
- Tools only take/return JSON-serialisable data — no raw Discord objects
  passed into tool signatures.

---

## Model backend

Gemini Flash-Lite is the default backend; Ollama is supported as a local
fallback via `MODEL_BACKEND=gemini|ollama`, resolved through a single
factory function.

| Backend | Speed | One-tool turn |
|---|---|---|
| Ollama (27B, local) | 7 tok/s | ~37s |
| Ollama (~4B, local) | 40 tok/s | ~7s |
| Gemini Flash-Lite | fast + network | ~2s |

---

## Cost & safety controls

- Max LLM calls per turn capped via ADK's `RunConfig`
- Thinking budget minimised (thinking tokens bill at output rate)
- User allowlist + per-user cooldown
- Daily token budget, checked before every call
- Bot-message guard to prevent relay loops
- Structured (JSON) logging

---

## Setup

```bash
git clone https://github.com/H4RVB0X/Spotify-Discord-Agent/tree/main
cd spotify-discord-agent
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in the values below
python3 -m bot
```

**Environment variables:**

```
DISCORD_TOKEN
MODEL_BACKEND            # gemini | ollama
GEMINI_API_KEY
GEMINI_MODEL
OLLAMA_MODEL
SPOTIFY_CLIENT_ID
SPOTIFY_CLIENT_SECRET
SPOTIFY_REFRESH_TOKEN
PUSHOVER_TOKEN
PUSHOVER_USER
ALLOWED_USER_IDS
ALLOWED_CHANNEL_IDS
DAILY_TOKEN_BUDGET
MAX_LLM_CALLS
PORT                     # injected by Cloud Run
```

---

## Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Bot skeleton, agent wiring | ✅ Done |
| 2 | Relay + notification tools, allowlists, budget controls | 🔨 In progress |
| 3 | Spotify OAuth, currently playing / recently played | ⏳ Planned |
| 4 | Listening-history storage + natural-language queries | ⏳ Planned |
| 5 | Playback control (stretch) | ⏳ Stretch |
| 6 | Cloud Run deployment, Firestore | ⏳ Planned |

---

## Testing

```bash
python3 -m pytest
```

External services (Spotify, Discord) are mocked in tests.

---

## Deployment

Runs on Google Cloud Run with `min-instances=1` to keep the Discord
WebSocket connection alive, an HTTP health-check endpoint, and secrets
managed via GCP Secret Manager.

---

## Out of scope

Voice, TTS, music recommendation, multi-server support, web dashboard.
