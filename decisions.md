# Key decisions

- **ADK, not hand-rolled** — mentor's brief + GCP deploy target; local-agent 
  project already proves I can hand-roll an agent loop, this one proves I 
  can work inside a framework properly.
- **Gemini default, Ollama kept but untested under load** — Ollama's 37s/turn 
  killed dev iteration speed; kept the LiteLlm abstraction as a "works with 
  hosted and local" talking point since Cloud Run can't run Ollama anyway.
- **In-process poller, not a Cloud Run Job** — container's already always-on 
  for the WebSocket, so splitting it out buys nothing but a second failure mode.
- **Storage behind an interface, SQLite now** — Firestore has no GROUP BY 
  anyway, so aggregation was always going to be in Python; swap-in later 
  should be a new file, not a rewrite.
- **Three-tier cost control** — max_llm_calls (loop cap) → cooldown (spam) → 
  daily budget (backstop). Known gap: max_llm_calls doesn't undo tool 
  side-effects that already fired.
- **Six real deploy bugs, fixed in order hit**: missing adk[extensions], 
  headless Spotify OAuth needing MemoryCacheHandler, .env quoting, container 
  timezone defaulting to UTC, arm64 vs amd64 image mismatch, Cloud Run CPU 
  throttling stalling background work.
- **Scope calls**: pulled playback control forward from stretch (Premium + 
  device were trivially available); explored genre — confirmed via live API 
  test that Spotify blocks it for dev-mode apps, not built; parked 
  recommendation and persistent session memory as genuinely separate problems.