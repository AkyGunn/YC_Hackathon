"""OpenAI adapter safety tests; they never contact the OpenAI service."""
from __future__ import annotations

import httpx

from agent.brains.backends import OpenAIBackend


def test_openai_rate_limit_is_recorded_without_falling_through_to_network(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")
    monkeypatch.setenv("OPENAI_MIN_REQUEST_INTERVAL", "0")
    monkeypatch.setenv("OPENAI_MAX_RETRIES", "0")
    request_seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        request_seen.append(request)
        return httpx.Response(429, json={"error": {"message": "rate limit"}}, request=request)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    backend = OpenAIBackend(http_client=http)
    out = backend.json("system", "user", {"type": "object", "properties": {}, "additionalProperties": False})

    assert out is None
    assert len(request_seen) == 1
    assert backend.stats["calls"] == 1
    assert backend.stats["rate_limited"] == 1
    assert backend.stats["errors"] == 1
    assert backend.last["error"].startswith("http_429")


def test_openai_depleted_credit_is_terminal_and_not_retried(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-real-key")
    monkeypatch.setenv("OPENAI_MIN_REQUEST_INTERVAL", "0")
    monkeypatch.setenv("OPENAI_MAX_RETRIES", "2")
    request_seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        request_seen.append(request)
        return httpx.Response(429, json={"error": {"code": "credit_balance_exhausted"}}, request=request)

    backend = OpenAIBackend(http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert backend.json("system", "user", {"type": "object", "properties": {}, "additionalProperties": False}) is None

    assert len(request_seen) == 1
    assert backend.fatal_error == "http_429:credit_balance_exhausted"
    assert backend.stats["retries"] == 0
