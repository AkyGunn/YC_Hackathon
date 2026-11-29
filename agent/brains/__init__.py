"""Brain registry.

  rules      : deterministic RuleBrain (no model)                           — free
  claude_v1  : agent/brain.py ClaudeBrain, FROZEN original API version       — costs API credit
  local      : HardenedLLMBrain + Ollama local model (default for testing)  — free
  claude_v2  : HardenedLLMBrain + Claude (the local-tested logic on the API)  — costs API credit
  auto       : local LLM when available; never silently falls back to rules
"""
from __future__ import annotations

import logging
import os

log = logging.getLogger("brains")

BRAINS = ("rules", "claude_v1", "local", "claude_v2", "openai", "auto")


def has_claude_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))


def make_brain(kind: str = "auto", model: str | None = None, effort: str | None = None):
    from agent.brain import ClaudeBrain, RuleBrain
    from agent.brains.backends import ClaudeBackend, OpenAIBackend
    from agent.brains.hardened import HardenedLLMBrain
    from agent.brains.remote import RemoteBrain

    if kind == "claude":          # backwards-compatible alias
        kind = "claude_v2"
    if kind == "auto":
        # Production is local-first.  A missing local model must stop the
        # agent rather than silently turn a real campaign into RuleBrain
        # templates.  Hosted backends remain available only when explicitly
        # selected for future experiments.
        if RemoteBrain().available():
            kind = "local"
        else:
            raise RuntimeError("Production agent needs the configured Local AI CLI service and Ollama model. "
                               "Start the service in YC_Hackathon_Local_AI; rules never replaces the local model in production.")
    if kind == "rules":
        return RuleBrain()
    if kind in ("claude_v1", "claude_v2") and not has_claude_key():
        raise RuntimeError(f"{kind} needs ANTHROPIC_API_KEY (this spends API credit). Use --brain local for free tests.")
    if kind == "claude_v1":
        b = ClaudeBrain(model=model or os.getenv("CLAUDE_MODEL", "claude-opus-5-5"), effort=effort or os.getenv("CLAUDE_EFFORT", "low"))
        b.name = "claude_v1"
        return b
    if kind == "claude_v2":
        return HardenedLLMBrain(ClaudeBackend(model, effort), "claude_v2")
    if kind == "openai":
        return HardenedLLMBrain(OpenAIBackend(model), "openai")
    if kind == "local":
        brain = RemoteBrain()
        if not brain.available():
            raise RuntimeError(f"Local AI servisi/modeli kullanılamıyor ({brain.base_url}). Hedef klasördeki CLI servisini başlatın.")
        return brain
    raise ValueError(f"unknown brain {kind!r}; choose from {BRAINS}")
