"""Published sandbox-contract regressions; all use httpx.MockTransport only."""
from __future__ import annotations

import json

import httpx

from agent.sandbox_client import SandboxClient


def test_messages_use_only_published_thread_fields():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(202, json={"message_id": "msg_2", "thread_id": "thread_1"})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http).send_message(
        "lead_1", "email", "Details attached.", "same-key", subject="Details",
        thread_id="thread_1", in_reply_to="msg_1",
    )

    assert response.status == 202
    assert seen["path"] == "/api/v1/messages"
    assert seen["body"] == {
        "lead_id": "lead_1", "channel": "email", "text": "Details attached.",
        "subject": "Details", "thread_id": "thread_1", "in_reply_to": "msg_1",
    }


def test_message_validation_retry_drops_only_optional_fields():
    payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        payloads.append(payload)
        if len(payloads) == 1:
            return httpx.Response(422, json={"error": {"code": "VALIDATION_ERROR"}})
        return httpx.Response(202, json={"message_id": "msg_2", "thread_id": "thread_1"})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http).send_message(
        "lead_1", "email", "Details attached.", "same-key", subject="Details", thread_id="thread_1",
    )

    assert response.ok
    assert payloads == [
        {"lead_id": "lead_1", "channel": "email", "text": "Details attached.", "subject": "Details", "thread_id": "thread_1"},
        {"lead_id": "lead_1", "channel": "email", "text": "Details attached."},
    ]


def test_team_dev_run_reset_uses_the_published_endpoint():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"run_id": "run_1", "state": "seed"})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http).reset_run("run_1")

    assert response.ok
    assert seen == {"method": "POST", "path": "/api/v1/runs/run_1/reset", "body": {}}


def test_opaque_event_cursor_and_thread_metadata_are_preserved():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["after"] == "opaque-cursor-A"
        return httpx.Response(200, json={
            "data": [{
                "event_id": "evt_1", "event_type": "message.received", "lead_id": "lead_1",
                "channel": "whatsapp", "thread_id": "thread_wa",
                "message": {"message_id": "msg_in", "text": "Please email me.", "in_reply_to": "msg_out"},
            }],
            "next_cursor": "opaque-cursor-B", "has_more": False, "poll_after_ms": 1000,
        })

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    events, cursor = SandboxClient("http://test", http=http).events("opaque-cursor-A")

    assert cursor == "opaque-cursor-B"
    assert events[0]["data"] == {
        "channel": "whatsapp", "text": "Please email me.", "thread_id": "thread_wa",
        "message_id": "msg_in", "in_reply_to": "msg_out",
    }


def test_retry_after_reuses_the_same_request_on_rate_limit(monkeypatch):
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request.headers.get("Idempotency-Key", ""))
        if len(attempts) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"}, json={"error": {"code": "RATE_LIMITED"}})
        return httpx.Response(200, json={"ok": True})

    monkeypatch.setattr("agent.sandbox_client.time.sleep", lambda _seconds: None)
    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http, retries=1)._req("POST", "/quotes", json={"lead_id": "lead_1"}, idem="stable")

    assert response.ok
    assert attempts == ["stable", "stable"]


def test_eligibility_request_uses_the_published_payload():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/eligibility-requests"
        assert json.loads(request.content) == {
            "lead_id": "lead_1", "tier_id": "pass_investor", "note": "Customer-fit check",
        }
        return httpx.Response(201, json={"request_id": "orq_1", "state": "requested"})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http).request_eligibility(
        "lead_1", "pass_investor", "idem-1", note="Customer-fit check",
    )

    assert response.ok


def test_external_sandbox_needs_an_exact_host_allow_list(monkeypatch):
    import pytest

    monkeypatch.setenv("ALLOW_EXTERNAL_SANDBOX", "1")
    with pytest.raises(ValueError):
        SandboxClient("https://sandbox.example.test/api/v1")

    monkeypatch.setenv("SANDBOX_ALLOWED_HOSTS", "sandbox.example.test")
    client = SandboxClient("https://sandbox.example.test/api/v1")
    client.http.close()


def test_connection_check_only_uses_published_read_endpoints():
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json={"ok": True})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    checks = SandboxClient("http://test", http=http, retries=0).connection_check()

    assert [(x["path"], x["status"], x["ok"]) for x in checks] == [
        ("/event", 200, True), ("/tickets", 200, True), ("/campaigns", 200, True),
    ]
    assert seen == [
        ("GET", "/api/v1/event"), ("GET", "/api/v1/tickets"), ("GET", "/api/v1/campaigns"),
    ]


def test_team_key_is_attached_to_new_published_api_methods():
    seen: list[tuple[str, str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, request.headers["Authorization"]))
        if request.url.path.endswith("/personas"):
            return httpx.Response(200, json={"data": [{"persona_id": "persona_0001"}]})
        return httpx.Response(200, json={"ok": True})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    client = SandboxClient("http://test", token="sbx_team_test", http=http)

    assert client.event().ok
    assert client.tickets().ok
    assert client.campaigns().ok
    assert client.personas() == [{"persona_id": "persona_0001"}]
    assert all(auth == "Bearer sbx_team_test" for _, _, auth in seen)


def test_published_simulation_status_and_webhook_methods():
    seen: list[tuple[str, str, dict | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content) if request.content else None
        seen.append((request.method, request.url.path, payload))
        if request.url.path.endswith("/simulations/start"):
            return httpx.Response(202, json={"simulation_id": "sim_1", "state": "scenario_selected"})
        return httpx.Response(200, json={"state": "running"})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    client = SandboxClient("http://test", token="sbx_team_test", http=http)
    started = client.start_simulation("lead_014", "sim-key", "persona_0001", "sc_13")
    current = client.simulation("sim_1")
    hook = client.webhook_subscription("https://example.test/webhook", "secret", ["message.received"], "hook-key")

    assert started.status == 202
    assert current.body == {"state": "running"}
    assert hook.ok
    assert seen == [
        ("POST", "/api/v1/simulations/start", {
            "lead_id": "lead_014", "mode": "ai_to_ai_voice",
            "persona_id": "persona_0001", "scenario_id": "sc_13",
        }),
        ("GET", "/api/v1/simulations/sim_1", None),
        ("POST", "/api/v1/webhook-subscriptions", {
            "url": "https://example.test/webhook", "secret": "secret",
            "events": ["message.received"],
        }),
    ]


def test_open_scenarios_and_named_voice_smoke_use_published_fields():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/scenarios"):
            return httpx.Response(200, json={"data": [{"scenario_id": "sc_13", "lead_id": "lead_014"}]})
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        seen["idem"] = request.headers.get("Idempotency-Key")
        return httpx.Response(202, json={"simulation_id": "sim_1", "next": {"text": "Hello"}})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    client = SandboxClient("http://test", http=http)
    assert client.scenarios() == [{"scenario_id": "sc_13", "lead_id": "lead_014"}]
    response = client.start_call("lead_014", "sim-key", scenario_id="sc_13")

    assert response.ok
    assert response.body["customer_utterance"] == "Hello"
    assert seen == {"path": "/api/v1/simulations/start", "body": {
        "lead_id": "lead_014", "mode": "ai_to_ai_voice", "scenario_id": "sc_13",
    }, "idem": "sim-key"}


def test_live_message_poll_is_scoped_to_the_selected_lead():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/v1/messages"
        assert str(request.url.params) == "lead_id=lead_014"
        return httpx.Response(200, json={"data": [{
            "message_id": "msg_1", "lead_id": "lead_014", "direction": "inbound",
            "channel": "email", "text": "Could you send the agenda?",
        }]})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    rows = SandboxClient("http://test", http=http).messages("lead_014")
    assert rows[0]["message_id"] == "msg_1"


def test_order_status_is_read_from_the_sandbox_not_inferred_from_copy():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/v1/orders/order_42"
        return httpx.Response(200, json={"order_id": "order_42", "state": "pending_approval", "amount_usd": 549})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    response = SandboxClient("http://test", http=http).order("order_42")
    assert response.ok
    assert response.body["state"] == "pending_approval"


def test_lead_history_uses_the_published_unified_timeline_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/v1/leads/lead_014/timeline"
        assert request.url.params["limit"] == "100"
        assert request.url.params["order"] == "asc"
        return httpx.Response(200, json={"data": [{"kind": "order", "id": "order_1"}]})

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    rows = SandboxClient("http://test", http=http).timeline("lead_014")
    assert rows == [{"kind": "order", "id": "order_1"}]
