"""HTTP client for the separately hosted local AI CLI service."""
from __future__ import annotations

import os
from typing import Any

import httpx


class RemoteBrain:
    """Drop-in brain interface backed by the standalone Local AI service."""

    def __init__(self, base_url: str | None = None, timeout: float = 300.0):
        self.base_url = (base_url or os.getenv("LOCAL_AI_URL", "http://127.0.0.1:8765")).rstrip("/")
        self.http = httpx.Client(timeout=timeout)
        self.name = "local"
        self.catalog: list[dict] = []
        self.last_meta: dict[str, Any] = {}
        self.stats: dict[str, Any] = {}

    @property
    def stats_full(self) -> dict:
        return self.stats

    def available(self) -> bool:
        try:
            return bool(self.http.get(f"{self.base_url}/health", timeout=5).json().get("ok"))
        except httpx.HTTPError:
            return False

    def _request(self, action: str, **payload: Any) -> dict:
        try:
            response = self.http.post(f"{self.base_url}/v1/brain/{action}", json={**payload, "catalog": self.catalog})
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Local AI servisine ulaşılamadı ({self.base_url}): {type(exc).__name__}. CLI servisini başlatın.") from exc
        self.last_meta = data.get("meta") or {}
        self.stats = data.get("stats") or self.stats
        return data

    def set_catalog(self, catalog: list[dict]) -> None:
        self.catalog = catalog or []

    def classify(self, ctx: dict, text: str) -> dict:
        return self._request("classify", ctx=ctx, text=text).get("result") or {}

    def call_next(self, ctx: dict) -> dict:
        return self._request("call_next", ctx=ctx).get("result") or {}

    def compose(self, ctx: dict, purpose: str) -> dict:
        return self._request("compose", ctx=ctx, purpose=purpose).get("result") or {}


class RemoteOllamaBackend:
    """Raw chat client for local-model test customers, via the same service."""
    kind = "ollama"

    def __init__(self, model: str | None = None, temperature: float = 0.6):
        self.base_url = os.getenv("LOCAL_AI_URL", "http://127.0.0.1:8765").rstrip("/")
        self.model = model or os.getenv("LOCAL_MODEL", "hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M")
        self.temperature = temperature
        self.http = httpx.Client(timeout=300)
        self.stats = {"calls": 0, "errors": 0}
        self.last: dict[str, Any] = {}

    @property
    def label(self) -> str:
        return f"ollama:{self.model} via local-ai"

    def available(self) -> bool:
        try:
            return bool(self.http.get(f"{self.base_url}/health", timeout=5).json().get("ok"))
        except httpx.HTTPError:
            return False

    def json(self, system: str, user: str, schema: dict, temperature: float | None = None) -> dict | None:
        import json
        try:
            response = self.http.post(f"{self.base_url}/v1/chat", json={
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "format": schema,
                "temperature": self.temperature if temperature is None else temperature,
            })
            response.raise_for_status()
            content = response.json().get("message", {}).get("content", "")
            result = json.loads(content)
            self.last = {"error": None}
            self.stats["calls"] += 1
            return result
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            self.last = {"error": type(exc).__name__}
            self.stats["calls"] += 1
            self.stats["errors"] += 1
            return None
