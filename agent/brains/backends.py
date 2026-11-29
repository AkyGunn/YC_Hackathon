"""Model backends with one interface:  backend.json(system, user, schema) -> dict | None

OllamaBackend : local model (tests, no API cost)
ClaudeBackend : Anthropic Messages API (structured outputs, prompt caching, refusal fallbacks)

Both record per-call metadata in `self.last` (latency, tokens, error) so runs can show
exactly what the model did.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from typing import Any

import httpx

log = logging.getLogger("backend")


def provider_error_message(error: str | None) -> str:
    """A safe dashboard message for a non-recoverable paid-model failure.

    Deliberately do not include credentials, provider response bodies or a
    retry loop here.  A depleted balance cannot be repaired by the agent.
    """
    if error and "credit_balance_exhausted" in error:
        return ("OpenAI API bakiyesi/kredisi tükenmiş görünüyor. Bu konuşma durduruldu; "
                "ChatGPT abonelik kredisi ile API bakiyesi ayrıdır. API kuruluşunun faturalandırma/kredi durumunu kontrol edin.")
    if error and "insufficient_quota" in error:
        return "OpenAI API kotası yetersiz. Bu konuşma durduruldu; API kuruluşunun kota ve faturalandırmasını kontrol edin."
    if error and "invalid_api_key" in error:
        return "OpenAI API anahtarı geçersiz veya bu proje için yetkili değil. Anahtarı Ayarlar'dan yeniden girin."
    return "Seçilen model sağlayıcısı yanıt veremedi; bu konuşma güvenilir metin üretemeyeceği için durduruldu."


class OllamaBackend:
    kind = "ollama"

    def __init__(self, model: str | None = None, host: str | None = None, temperature: float = 0.3,
                 num_ctx: int = 4096, timeout: float = 240.0):
        # Fits the project's 4 GB GPU better than the installed 9B model and
        # is materially stronger at multilingual instruction following than
        # the older Qwen3 4B default.
        self.model = model or os.getenv("LOCAL_MODEL", "hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M")
        self.host = (host or os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.http = httpx.Client(timeout=timeout)
        self.stats = {"calls": 0, "errors": 0, "invalid_json": 0, "seconds": 0.0, "out_tokens": 0}
        self._lock = threading.Lock()
        self.last: dict[str, Any] = {}

    @property
    def label(self) -> str:
        return f"ollama:{self.model}"

    def available(self) -> bool:
        try:
            tags = self.http.get(f"{self.host}/api/tags", timeout=5).json()
            return any(m.get("name") == self.model for m in tags.get("models", []))
        except Exception:
            return False

    def json(self, system: str, user: str, schema: dict, temperature: float | None = None) -> dict | None:
        t0 = time.time()
        body = {"model": self.model, "stream": False, "think": False, "format": schema, "keep_alive": "30m",
                "options": {"temperature": self.temperature if temperature is None else temperature, "num_ctx": self.num_ctx},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        out = None
        err = None
        try:
            r = self.http.post(f"{self.host}/api/chat", json=body).json()
            if "error" in r:
                err = r["error"]
            else:
                content = r["message"]["content"]
                try:
                    out = json.loads(content)
                except json.JSONDecodeError:
                    err = "invalid_json"
                with self._lock:
                    self.stats["out_tokens"] += r.get("eval_count", 0)
        except Exception as e:  # network / timeout
            err = str(e)
        dt = time.time() - t0
        with self._lock:
            self.stats["calls"] += 1
            self.stats["seconds"] += dt
            if err == "invalid_json":
                self.stats["invalid_json"] += 1
            elif err:
                self.stats["errors"] += 1
        self.last = {"latency": round(dt, 2), "error": err}
        if err:
            log.warning("ollama call failed: %s", err)
        return out


class ClaudeBackend:
    """Claude via the Anthropic SDK. Costs money: used only when explicitly selected."""
    kind = "claude"

    def __init__(self, model: str | None = None, effort: str | None = None):
        import anthropic
        self.anthropic = anthropic
        self.client = anthropic.Anthropic(max_retries=3)
        self.model = model or os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
        self.effort = effort or os.getenv("CLAUDE_EFFORT", "low")
        self.use_server_fallbacks = True
        self.stats = {"calls": 0, "errors": 0, "invalid_json": 0, "refusals": 0, "seconds": 0.0,
                      "in_tokens": 0, "out_tokens": 0, "cache_read_tokens": 0}
        self._lock = threading.Lock()
        self.last: dict[str, Any] = {}

    @property
    def label(self) -> str:
        return f"claude:{self.model}"

    def json(self, system: str, user: str, schema: dict, temperature: float | None = None) -> dict | None:
        t0 = time.time()
        kwargs: dict[str, Any] = dict(
            model=self.model, max_tokens=4000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        err = None
        out = None
        try:
            if self.use_server_fallbacks:
                try:
                    resp = self.client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
                except self.anthropic.BadRequestError as e:
                    log.warning("server-side fallbacks rejected (%s); continuing without them", e.message)
                    self.use_server_fallbacks = False
                    resp = self.client.messages.create(**kwargs)
            else:
                resp = self.client.messages.create(**kwargs)
            if resp.stop_reason == "refusal":
                err = "refusal"
            else:
                text = next((b.text for b in resp.content if b.type == "text"), None)
                try:
                    out = json.loads(text) if text else None
                except json.JSONDecodeError:
                    err = "invalid_json"
            u = resp.usage
            with self._lock:
                self.stats["in_tokens"] += getattr(u, "input_tokens", 0) or 0
                self.stats["out_tokens"] += getattr(u, "output_tokens", 0) or 0
                self.stats["cache_read_tokens"] += getattr(u, "cache_read_input_tokens", 0) or 0
        except self.anthropic.APIError as e:
            err = f"api_error: {e}"
        dt = time.time() - t0
        with self._lock:
            self.stats["calls"] += 1
            self.stats["seconds"] += dt
            if err == "refusal":
                self.stats["refusals"] += 1
            elif err == "invalid_json":
                self.stats["invalid_json"] += 1
            elif err:
                self.stats["errors"] += 1
        self.last = {"latency": round(dt, 2), "error": err}
        return out


class OpenAIBackend:
    """OpenAI Chat Completions JSON-schema backend; requires OPENAI_API_KEY."""
    kind = "openai"
    # One rate gate is shared by the agent and OpenAI-played test customers.
    # Without it, two clients can burst through an account's RPM limit.
    _pacing_lock = threading.Lock()
    _next_request_at = 0.0

    def __init__(self, model: str | None = None, timeout: float = 90.0, http_client: httpx.Client | None = None):
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not self.api_key:
            raise RuntimeError("OpenAI seçildi ancak OPENAI_API_KEY tanımlı değil.")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        try:
            self.min_interval = max(0.0, float(os.getenv("OPENAI_MIN_REQUEST_INTERVAL", "2.0")))
        except ValueError:
            self.min_interval = 2.0
        try:
            self.max_retries = max(0, min(3, int(os.getenv("OPENAI_MAX_RETRIES", "2"))))
        except ValueError:
            self.max_retries = 2
        self.http = http_client or httpx.Client(timeout=timeout, headers={"Authorization": f"Bearer {self.api_key}"})
        self.stats = {"calls": 0, "errors": 0, "invalid_json": 0, "rate_limited": 0,
                      "retries": 0, "seconds": 0.0, "out_tokens": 0}
        self.last: dict[str, Any] = {}
        self.fatal_error: str | None = None

    @property
    def label(self) -> str:
        return f"openai:{self.model}"

    def json(self, system: str, user: str, schema: dict, temperature: float | None = None) -> dict | None:
        t0 = time.time(); out = None; err = None; rate_limited = False
        name = schema.get("title", "agent_response")
        try:
            payload = {
                "model": self.model, "messages": [{"role": "system", "content": system},
                    {"role": "user", "content": user}], "temperature": temperature if temperature is not None else 0.3,
                "response_format": {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}},
            }
            for attempt in range(self.max_retries + 1):
                with self._pacing_lock:
                    wait = max(0.0, self._next_request_at - time.monotonic())
                    self._next_request_at = max(self._next_request_at, time.monotonic()) + self.min_interval
                if wait:
                    time.sleep(wait)
                response = self.http.post("https://api.openai.com/v1/chat/completions", json=payload)
                if response.status_code != 429:
                    break
                # A depleted API balance is not a transient rate limit.  Do
                # not spend two more requests and then let a test silently
                # degrade into template dialogue.
                try:
                    error_code = str((response.json().get("error") or {}).get("code") or
                                     (response.json().get("error") or {}).get("type") or "")
                except (ValueError, AttributeError):
                    error_code = ""
                if error_code in {"credit_balance_exhausted", "insufficient_quota"}:
                    break
                rate_limited = True
                if attempt >= self.max_retries:
                    break
                retry_after = response.headers.get("retry-after", "")
                try:
                    delay = min(30.0, max(1.0, float(retry_after)))
                except ValueError:
                    delay = min(30.0, 2.0 ** attempt)
                with self._pacing_lock:
                    self._next_request_at = max(self._next_request_at, time.monotonic() + delay)
                self.stats["retries"] += 1
            response.raise_for_status()
            data = response.json(); content = data["choices"][0]["message"]["content"]
            out = json.loads(content)
            self.stats["out_tokens"] += data.get("usage", {}).get("completion_tokens", 0)
        except json.JSONDecodeError:
            err = "invalid_json"
        except httpx.HTTPStatusError as e:
            # 429 can mean a short RPM window *or* an account/project that
            # has no remaining quota.  Keep the provider's safe error code
            # in the run record so an invalid quality run is diagnosable.
            detail = ""
            try:
                payload = e.response.json()
                detail = str((payload.get("error") or {}).get("code") or (payload.get("error") or {}).get("type") or "")
            except (ValueError, AttributeError):
                pass
            err = f"http_{e.response.status_code}" + (f":{detail}" if detail else "")
            if detail in {"credit_balance_exhausted", "insufficient_quota", "invalid_api_key"} or e.response.status_code == 401:
                self.fatal_error = err
            log.warning("OpenAI request failed: %s", err)
        except Exception as e:
            err = str(e)
            log.warning("OpenAI request failed: %s", err)
        dt = time.time() - t0
        self.stats["calls"] += 1; self.stats["seconds"] += dt
        if err: self.stats["errors"] += 1
        if rate_limited: self.stats["rate_limited"] += 1
        if err == "invalid_json": self.stats["invalid_json"] += 1
        self.last = {"latency": round(dt, 2), "error": err, "rate_limited": rate_limited}
        return out
