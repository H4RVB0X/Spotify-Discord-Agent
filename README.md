# Spotify-Discord-Agent

A hand-coded Discord bot powered by a **Google ADK** agent, with full
**Spotify** integration (read + playback control) and a swappable LLM
backend (Gemini / Ollama). Deployed and running on **Google Cloud Run**.

> **Status:** Phases 1–3 and 5 (stretch) complete and deployed to production.
> Phase 4 (listening history) in progress.

---

## Overview

The bot listens for messages in Discord, passes them to an LLM agent built
with Google's Agent Development Kit (ADK), and the agent decides whether to
answer directly or call a tool — checking/controlling Spotify playback,
posting an announcement, sending a phone notification, or (soon) querying
listening history.

**Features:**

- Conversational agent with tool-calling (ADK), backed by Gemini Flash-Lite
- Spotify integration — currently playing, recently played, skip/previous
  track, volume control
- Swappable model backend — Gemini (cloud) or Ollama (local), via a single
  env var and factory function
- Announcement tool (posts to a fixed, allowlisted channel — no
  model-chosen destinations) and Pushover phone notifications
- Cost controls — `max_llm_calls` cap with graceful failure handling,
  per-user and per-channel allowlists
- Structured (JSON) usage logging, Cloud Logging-compatible
- Deployed on Cloud Run: health-checked, SIGTERM-aware, `min/max-instances=1`

---

## Architecture

```
spotify-discord-agent/
├── config.py              # env loading, model backend factory, allowlists
├── agent.py                # ADK agent definition + tool registration
├── bot.py                  # discord.py client, on_message → agent, health server, signal handling
├── health.py               # async HTTP listener on $PORT (Cloud Run health checks)
├── tools/
│   ├── discord_tools.py    # send_announcement()
│   ├── pushover_tools.py   # send_pushover_notification()
│   └── spotify_tools.py    # currently_playing(), recently_played(), skip_track(),
│                            # previous_track(), set_volume()
├── tests/
│   └── test_agent_spike.py # standalone tool-calling verification (20-message spike)
├── Dockerfile
├── .dockerignore
├── requirements.txt
└── .env                     # not committed
```

**Not yet built** (see Roadmap):
```
├── budget.py                # daily token cap, per-user cooldown
├── storage/                 # SQLite locally, Firestore in cloud
├── tools/memory_tools.py    # top_artists(), plays_on(), search_plays()
├── listener_poller.py       # background task, logs plays
└── docs/adr/                # architecture decision records
```

- All configuration goes through `config.get_env()` — never `os.environ`
  directly — so the move to GCP Secret Manager only changes *where* values
  come from, not the code.
- Tools take/return JSON-serialisable primitives only — no raw Discord or
  Spotify objects in a tool signature.
- The announcement tool posts to a single, fixed, env-configured channel —
  the model never chooses an arbitrary destination.

---

## Model backend

Gemini Flash-Lite is the default and only backend actively used in
production. Ollama is fully wired as a proven, tested-to-construct
alternative (`MODEL_BACKEND=gemini|ollama`, resolved through one factory
function in `config.py`) but not exercised under live tool-calling load —
Cloud Run has no local model to run, so this is a deliberate,
interview-defensible abstraction rather than a dead code path.

| Backend | Speed | One-tool turn |
|---|---|---|
| Ollama (27B, local) | ~7 tok/s | ~37s |
| Gemini Flash-Lite | fast + network | ~2–3s |

---

## Cost & safety controls

- `max_llm_calls` capped via ADK's `RunConfig`, with a caught
  `LlmCallsLimitExceededError` giving the user a clean message instead of a
  silent failure
  - **Known limitation:** the cap stops further LLM calls but does not roll
    back tool side-effects (e.g. an announcement) that already fired before
    the limit was hit
- User allowlist + channel allowlist, checked before any agent call
- Bot-message guard (`message.author.bot`) to prevent relay/webhook loops
- Structured JSON logging of `usage_metadata` (prompt/response/total
  tokens, model) per LLM call — visible directly in Cloud Logging
- **Not yet built:** per-user cooldown, daily token budget (`budget.py`)

---

## Deployment

Runs on Google Cloud Run:

- `min-instances=1` / `max-instances=1` — keeps the persistent Discord
  WebSocket alive without risking a second concurrent instance
- `--no-cpu-throttling` — required; Cloud Run's default throttles CPU
  outside HTTP request windows, which stalls a WebSocket-driven background
  process
- HTTP health check on `$PORT` (`health.py`, `aiohttp`), run concurrently
  with the Discord client via `asyncio.gather`
- Graceful `SIGTERM` handling — closes the Discord gateway and cancels the
  health server cleanly on revision replacement
- Secrets (Discord token, API keys, Spotify credentials) in GCP Secret
  Manager, granted to the Cloud Run service account per-secret
- Spotify auth uses a `MemoryCacheHandler` seeded from a stored refresh
  token — required because the default file-based token cache doesn't
  exist in a fresh container, and the interactive browser OAuth flow
  cannot run headless

**Deployment gotchas hit and fixed** (worth a read before your own attempt):
1. `google-adk[extensions]` is a separate install from base `google-adk`,
   needed for the `LiteLlm` import even when unused
2. Spotify's default OAuth cache is file-based and doesn't survive into a
   container — fixed with a `MemoryCacheHandler` seeded from `.env`
3. `.env` values wrapped in quotes parsed inconsistently between local
   `python-dotenv` and Docker's `--env-file`
4. `datetime.now()` silently returns container-local time (UTC), not the
   user's timezone — fixed with explicit `zoneinfo`
5. Images built on Apple Silicon default to `arm64`; Cloud Run requires
   `amd64` — build with `--platform=linux/amd64`
6. Cloud Run throttles CPU outside request-handling by default, which
   stalls background/WebSocket workloads — fixed with `--no-cpu-throttling`

---

## Setup

```bash
git clone <repo-url>
cd Spotify-Discord-Agent
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in the values below
python3 bot.py
```

**Environment variables:**

```
DISCORD_TOKEN
MODEL_BACKEND               # gemini | ollama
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
ANNOUNCEMENTS_CHANNEL_ID
PORT                         # local dev only — Cloud Run injects this
```

---

## Testing

```bash
python3 -m tests.test_agent_spike
```

Standalone spike sends ~20 varied messages through the real agent and
reports whether tools fire correctly and discriminate against unrelated
queries. No formal `pytest` suite with mocked services exists yet — all
testing so far has been live, against real Discord/Gemini/Spotify.

---

## Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Bot skeleton, ADK agent wiring, async handling, chunking | ✅ Done |
| 2 | Announcement + Pushover tools, allowlists, `max_llm_calls`, logging | ✅ Done |
| 3 | Spotify OAuth, currently playing / recently played | ✅ Done |
| — | Thin Cloud Run deployment | ✅ Done |
| 5 | Playback control (skip/previous/volume) — pulled forward from stretch | ✅ Done |
| 4 | Listening-history storage (SQLite), poller, NL query tools | 🔨 Next |
| 6 | Firestore migration, `budget.py` full cost controls, ADRs, test suite | ⏳ Planned |

---

## Out of scope

Voice, TTS, music recommendation beyond listening-history query,
multi-server support, web dashboard.