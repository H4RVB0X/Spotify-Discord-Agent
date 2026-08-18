# Spotify-Discord-Agent

A hand-coded Discord bot powered by a **Google ADK** agent, with full
**Spotify** integration (read, playback control, and listening analytics)
and a swappable LLM backend (Gemini / Ollama). Deployed and running on
**Google Cloud Run**, with a dual storage backend (SQLite / Firestore).

> **Status:** All planned phases complete, including stretch (playback
> control) and analytics beyond original scope. Deployed to production.

---

## Overview

The bot listens for messages in Discord, passes them to an LLM agent built
with Google's Agent Development Kit (ADK), and the agent decides whether to
answer directly or call one of 15 tools — checking or controlling Spotify
playback, posting an announcement, sending a phone notification, or
querying listening history and analytics.

**Features:**

- Conversational agent with tool-calling (ADK), backed by Gemini Flash-Lite
- Spotify integration — currently playing, recently played, skip/previous
  track, volume control
- Listening-history analytics — most-played artists/tracks, total
  listening time, listening patterns by hour and day of week, free-text
  search, date-range queries — all aggregated in Python over stored history
- Background poller logging every play to persistent storage (SQLite
  locally, Firestore in the cloud), idempotent by design
- Swappable model backend — Gemini (cloud) or Ollama (local), via a single
  env var and factory function
- Swappable storage backend — SQLite or Firestore, via a single env var
  and factory function, behind one shared interface
- Announcement tool (posts to a fixed, allowlisted channel — no
  model-chosen destinations) and Pushover phone notifications
- Full three-tier cost control: per-turn LLM call cap, per-user cooldown,
  daily token budget
- User and channel allowlists, checked before any agent call
- Structured (JSON) usage logging, Cloud Logging-compatible
- Deployed on Cloud Run: health-checked, SIGTERM-aware, `min/max-instances=1`

---

## Architecture

```
spotify-discord-agent/
├── config.py                # env loading, model + storage backend factories, allowlists
├── agent.py                 # ADK agent definition + tool registration (15 tools)
├── bot.py                   # discord.py client, on_message → agent, health server,
│                             # signal handling, cost-control gates
├── budget.py                 # per-user cooldown, daily token budget
├── health.py                 # async HTTP listener on $PORT (Cloud Run health checks)
├── listener_poller.py        # background asyncio task, polls Spotify, logs plays
├── storage/
│   ├── base.py               # PlayStorage abstract interface
│   ├── sqlite_store.py       # local SQLite implementation
│   ├── firestore_store.py    # cloud Firestore implementation
│   └── __init__.py           # resolves the active backend via config, once, shared
├── tools/
│   ├── discord_tools.py      # send_announcement()
│   ├── pushover_tools.py     # send_pushover_notification()
│   ├── spotify_tools.py      # currently_playing(), recently_played(), skip_track(),
│   │                          # previous_track(), set_volume()
│   ├── memory_tools.py       # plays_on(), search_plays(), top_artists(), top_tracks(),
│   │                          # total_listening_time(), listening_by_hour(), listening_by_day()
│   └── spotipy_setup.py      # one-time local script — run once to get a Spotify refresh token
├── tests/
│   ├── test_agent_spike.py   # standalone live tool-calling verification (20-message spike)
│   ├── test_chunk_message.py # unit tests, message-chunking logic
│   ├── test_session.py       # unit tests, session get-or-create branching (mocked)
│   └── discord_event_test.py # scratch/manual event-handling check
├── docs/
│   └── decisions.md          # condensed architecture decisions record
├── Dockerfile
├── .dockerignore
├── requirements.txt
└── .env                      # not committed
```

- All configuration goes through `config.get_env()` — never `os.environ`
  directly — so the move to GCP Secret Manager only changes *where* values
  come from, not the code.
- Storage sits behind `storage/base.py`'s `PlayStorage` interface. Neither
  the poller nor the memory tools know or care whether they're talking to
  SQLite or Firestore — verified in practice, not just designed for, by
  running the same test suite against both backends.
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

## Storage backend

SQLite locally, Firestore in production — same three-method interface
(`save_play`, `get_plays`, `search_plays`), selected via `STORAGE_BACKEND`
in `.env`. Both idempotent: repeated, overlapping polls never create
duplicate rows, via a composite `(track_id, played_at)` key (SQLite
`PRIMARY KEY` + `INSERT OR IGNORE`; Firestore deterministic document ID +
an existence check before write).

Firestore has no `GROUP BY` — all aggregation (top artists, top tracks,
listening patterns) happens in Python (`collections.Counter`) over raw rows
returned identically by either backend.

---

## Cost & safety controls

Three independent tiers, each catching a different failure mode:

1. **`max_llm_calls`** (ADK `RunConfig`, capped at 25) — hard limit on LLM
   round-trips per turn. `LlmCallsLimitExceededError` is caught explicitly
   and returns a clean message rather than failing silently.
   - **Known limitation:** the cap stops further LLM calls but does not
     roll back tool side-effects (e.g. an announcement already sent) that
     fired before the limit was hit.
2. **Per-user cooldown** (`budget.py`) — minimum 3 seconds between messages
   from the same user, in-memory.
3. **Daily token budget** (`budget.py`) — 150,000 tokens/day, resets at
   midnight, checked before every call and recorded after every response,
   sized against the heaviest real usage day observed during development.

Plus: user allowlist + channel allowlist checked before any agent call, and
a bot-message guard (`message.author.bot`) to prevent relay/webhook loops.

Structured JSON logging of `usage_metadata` (prompt/response/total tokens,
model) per LLM call — visible directly in Cloud Logging.

---

## Deployment

Runs on Google Cloud Run:

- `min-instances=1` / `max-instances=1` — keeps the persistent Discord
  WebSocket alive without risking a second concurrent instance
- `--no-cpu-throttling` — required; Cloud Run's default throttles CPU
  outside HTTP request windows, which stalls a WebSocket-driven background
  process
- HTTP health check on `$PORT` (`health.py`, `aiohttp`), run concurrently
  with the Discord client and the listening-history poller via
  `asyncio.gather`
- Graceful `SIGTERM` handling — closes the Discord gateway and cancels the
  health server and poller cleanly on revision replacement
- Secrets (Discord token, API keys, Spotify credentials) in GCP Secret
  Manager, granted to the Cloud Run service account per-secret
- Spotify auth uses a `MemoryCacheHandler` seeded from a stored refresh
  token — required because the default file-based token cache doesn't
  exist in a fresh container, and the interactive browser OAuth flow
  cannot run headless

**Six deployment bugs found and fixed** (full detail in
`docs/decisions.md`):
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
STORAGE_BACKEND              # sqlite | firestore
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
python3 -m pytest -v                    # unit tests: chunking, session logic (mocked)
python3 -m tests.test_agent_spike       # live spike: 20-message tool-calling verification
```

Unit tests cover pure logic (message chunking, including the word-boundary
and hard-cut edge cases) and async branching logic (session get-or-create,
mocked with `unittest.mock.AsyncMock` and `pytest-asyncio`) without hitting
real external services. The agent spike is a separate, deliberate category
— a live integration check against the real Discord/Gemini/Spotify stack,
verifying all 15 tools fire correctly and discriminate against unrelated
queries, run on demand rather than in CI.

---

## Documentation

`docs/decisions.md` — condensed record of the key architecture decisions:
ADK vs. hand-rolled agent loop, Gemini vs. Ollama backend, in-process
poller vs. a separate Cloud Run Job, the storage interface
(SQLite/Firestore), allowlist design, the three-tier cost control
strategy, scope decisions made during the build (what was pulled forward,
explored and rejected, or deliberately parked), and the six deployment
bugs found getting to Cloud Run.

---

## Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Bot skeleton, ADK agent wiring, async handling, chunking | ✅ Done |
| 2 | Announcement + Pushover tools, allowlists, `max_llm_calls`, logging | ✅ Done |
| 3 | Spotify OAuth, currently playing / recently played | ✅ Done |
| — | Thin Cloud Run deployment | ✅ Done |
| 5 | Playback control (skip/previous/volume) — pulled forward from stretch | ✅ Done |
| 4 | Listening-history storage, poller, NL query + analytics tools | ✅ Done |
| 6 | Firestore migration, full `budget.py` cost controls, ADRs, test suite | ✅ Done |

---

## Explored and descoped

- **Genre-based analytics** — verified directly against the live API
  (`sp.artist()`) that Spotify no longer returns genre data for apps in
  Development Mode. Confirmed by testing, not assumed; no schema change or
  implementation attempted as a result.
- **Music recommendation** — a materially different, harder problem than
  analytics (predicting music the user doesn't have, vs. aggregating what
  they've already played); remains out of scope.
- **Explicit session lifecycle** (`/start`, idle timeout) and **persistent
  conversation memory across restarts** — both considered mid-build,
  parked as unplanned scope with no demonstrated need against the
  project's actual single-user usage pattern.

## Out of scope

Voice, TTS, multi-server support, web dashboard.