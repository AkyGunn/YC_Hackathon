"""Dashboard-only sandbox regressions; no external HTTP is used here."""
import pytest
import threading
from fastapi import HTTPException

import webui.app as dashboard
from webui.app import _sandbox_sales_summary
from agent.sandbox_client import Resp


def test_history_confirmed_order_is_the_only_revenue_source():
    timeline = [
        {"kind": "quote", "data": {"quote_id": "q_1", "final_price_usd": 549}},
        {"kind": "hold", "data": {"hold_id": "h_1", "state": "confirmed"}},
        {"kind": "order", "data": {
            "order_id": "o_1", "tier_id": "pass_investor", "amount_usd": 549,
            "state": "confirmed_mock",
        }},
    ]

    assert _sandbox_sales_summary(timeline) == {
        "order_id": "o_1", "ticket": "pass_investor", "amount": 549.0,
        "currency": "USD", "status": "confirmed", "label": "Satıldı · sandbox onayladı",
        "revenue": 549.0,
    }


def test_history_quote_or_pending_order_is_not_revenue():
    assert _sandbox_sales_summary([])["revenue"] == 0.0
    pending = _sandbox_sales_summary([{"kind": "order", "data": {
        "order_id": "o_pending", "state": "pending_approval", "amount_usd": 549,
    }}])
    assert pending["status"] == "pending"
    assert pending["revenue"] == 0.0


def test_confirmed_lead_cannot_start_a_second_sandbox_sales_run(monkeypatch):
    class Client:
        def leads(self, limit=200):
            return {"leads": [{"id": "lead_002"}]}

        def scenarios(self):
            return [{"scenario_id": "sc_01", "lead_id": "lead_002"}]

        def timeline(self, lead_id):
            assert lead_id == "lead_002"
            return [{"kind": "order", "data": {
                "order_id": "order_existing", "state": "confirmed_mock", "amount_usd": 549,
            }}]

    monkeypatch.setattr(dashboard, "_sandbox_client_for_session", lambda: Client())
    with pytest.raises(HTTPException) as caught:
        dashboard.sandbox_live_start({"lead_id": "lead_002", "scenario_id": "sc_01"})

    assert caught.value.status_code == 409
    assert "onaylı sipariş" in str(caught.value.detail)


def test_waiting_session_uses_other_written_channel_then_stops_without_sending():
    session = dashboard.SandboxLiveSession.__new__(dashboard.SandboxLiveSession)
    session.done = False
    session._stop_requested = threading.Event()
    session._lock = threading.Lock()
    session.events = []

    state = {"opt_out": [], "history": [{"dir": "out", "channel": "email"}]}
    assert session._next_written_channel({"opt_out": []}, state) == "whatsapp"

    session.stop()
    assert session._stop_requested.is_set()
    assert session.events[-1]["kind"] == "system"
    assert "gönderilmeyecek" in session.events[-1]["text"]


def test_dashboard_reset_requires_exact_confirmation_and_owned_run(monkeypatch):
    calls: list[str] = []

    class Client:
        def runs(self):
            return [{"run_id": "run_owned", "state": "active"}]

        def reset_run(self, run_id):
            calls.append(run_id)
            return Resp(200, {"run_id": run_id, "state": "seed"})

    monkeypatch.setattr(dashboard, "_sandbox_client_for_session", lambda: Client())
    with pytest.raises(HTTPException):
        dashboard.sandbox_reset({"run_id": "run_owned", "confirmation": "wrong"})

    result = dashboard.sandbox_reset({"run_id": "run_owned", "confirmation": "RESET_SANDBOX_RUN"})
    assert result["reset"] is True
    assert calls == ["run_owned"]
