"""Production must not silently become the local/template test agent."""
from __future__ import annotations

import pytest

from agent.brains import make_brain
from agent.config import Config
from agent.main import build


def test_auto_refuses_to_fall_back_to_rules_when_local_model_is_missing(monkeypatch):
    monkeypatch.setattr("agent.brains.backends.OllamaBackend.available", lambda _self: False)

    with pytest.raises(RuntimeError, match="local Ollama model"):
        make_brain("auto")


def test_production_entry_point_rejects_only_rules():
    with pytest.raises(RuntimeError, match="test-only"):
        build(Config(brain="rules"))
