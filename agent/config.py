"""Runtime configuration (env vars). Nothing here points at a real comms provider."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    sandbox_base_url: str = field(default_factory=lambda: os.getenv(
        "SANDBOX_API_BASE_URL", os.getenv("SANDBOX_BASE_URL", "http://127.0.0.1:8000")))
    sandbox_token: str | None = field(default_factory=lambda: os.getenv("SANDBOX_TOKEN"))
    # Production uses the local LLM by default.  `rules` belongs only to
    # scripts/run_persona_tests.py and deterministic mock tests.
    brain: str = field(default_factory=lambda: os.getenv("AGENT_BRAIN", "local"))  # local | auto | openai | claude_v1 | claude_v2
    model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-opus-5-5"))
    effort: str = field(default_factory=lambda: os.getenv("CLAUDE_EFFORT", "low"))
    db_path: str = field(default_factory=lambda: os.getenv("AGENT_DB", "agent_state.sqlite3"))
    # The contract can return TEAM_BUSY/429. Start conservatively; operators
    # may raise this only after observing the sandbox rate-limit headers.
    workers: int = field(default_factory=lambda: int(os.getenv("AGENT_WORKERS", "2")))
    # Optional only for a deliberate, named Developer Workspace simulation.
    # Normal event processing must not assume a hidden persona or scenario.
    simulation_persona_id: str | None = field(default_factory=lambda: os.getenv("SANDBOX_PERSONA_ID") or None)
    simulation_scenario_id: str | None = field(default_factory=lambda: os.getenv("SANDBOX_SCENARIO_ID") or None)
    # A normal outbound sequence honours the published written-channel
    # preference first.  Voice is reserved for an explicit voice handoff test
    # or a deliberate caller workflow, never assumed merely because consent
    # exists.
    start_with_voice: bool = field(default_factory=lambda: os.getenv("START_WITH_VOICE", "1") == "1")
    # Optional local-demo override. When set, the first contact uses only this
    # channel instead of following the persona's preferred channel.
    forced_channel: str | None = None
    max_call_turns: int = 9
    max_touches: int = 4          # outbound follow-up messages per lead (cadence cap)
    team_id: str = field(default_factory=lambda: os.getenv("TEAM_ID", "team"))
