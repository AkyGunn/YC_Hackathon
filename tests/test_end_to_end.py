"""End-to-end against the mock sandbox: golden rules hold under retries and duplicate events."""
import pytest
import httpx
import socket
import threading
import time
import uvicorn

from agent.brain import RuleBrain
from agent.config import Config
from agent.orchestrator import SalesAgent
from agent.sandbox_client import SandboxClient
from agent.store import Store
from sandbox.mock_server import World, create_app, scorecard


@pytest.fixture()
def env():
    world = World(30, 20, 10, seed=7, duplicate_every=5)  # aggressive duplicate delivery
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    server = uvicorn.Server(uvicorn.Config(create_app(world), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        try:
            httpx.get(f"{base}/api/v1/policies", timeout=0.2)
            break
        except httpx.HTTPError:
            time.sleep(0.02)
    else:
        server.should_exit = True
        raise RuntimeError("local mock test server did not start")
    http = httpx.Client(base_url=base, timeout=10)
    agent = SalesAgent(SandboxClient(base, http=http), Store(":memory:"), RuleBrain(), Config(workers=1))
    yield world, agent
    http.close()
    server.should_exit = True
    thread.join(timeout=2)


def test_full_run_no_violations(env):
    world, agent = env
    agent.run(until_idle=True)
    sc = scorecard(world)
    assert sc["violations_total"] == 0, sc["violations"]
    assert sc["leads_with_multiple_orders"] == 0
    assert sc["orders"] > 0
    assert sc["orders_with_correct_ticket"] == sc["orders"]
    assert sc["orders_with_crm_won_and_quote"] == sc["orders"]
    assert sc["followups_on_stated_channel"] == sc["followups_after_channel_stated"]


def test_replaying_all_events_is_safe(env):
    world, agent = env
    agent.run(until_idle=True)
    orders_before = len(world.orders)
    msgs_before = len(world.messages)
    agent.s.set_kv("cursor", "0")          # simulate a restart that re-reads the whole stream
    agent.run(until_idle=True)
    assert len(world.orders) == orders_before
    assert len(world.messages) == msgs_before


def test_opted_out_voice_is_never_called(env):
    world, agent = env
    agent.run(until_idle=True)
    voice_out = {p.id for p in world.personas.values() if "voice" in p.opt_out}
    called = {s["lead_id"] for s in world.simulations.values()}
    assert not (voice_out & called)


def test_no_order_without_yes(env):
    world, agent = env
    lead_id = next(iter(world.personas))
    st = agent.s.get_lead(lead_id)
    st["quote"] = agent.c.quote(lead_id, "pass_community", "k1").body
    assert agent.try_order(st, True, "Hmm, maybe.") is False
    assert not world.orders


def test_every_lead_is_processed_without_errors(env, caplog):
    """Regression: a NameError inside the brain once silently stalled 96% of leads (events kept being released)."""
    world, agent = env
    agent.run(until_idle=True)
    assert not [r for r in caplog.records if r.levelname == "ERROR"], "event handling raised"
    stages = [st["stage"] for st in agent.s.all_leads()]
    assert len(stages) == len(world.personas)
    assert "NEW" not in stages


def test_day_pass_for_one_day_attendee():
    from agent import persona as P
    # A day pass is optional in the live catalog; exercise the behaviour with
    # a minimal server-shaped catalog instead of relying on the mock seed.
    P.configure_catalog([
        {"type": "DAY", "name": "Day Pass", "list_price": {"USD": 120}},
        {"type": "STANDARD", "name": "Standard Pass", "list_price": {"USD": 225}},
        {"type": "FOUNDER", "name": "Founder Pass", "list_price": {"USD": 400}},
    ])
    assert P.ticket_for("corporate", 1, days=1) == ("DAY", 1)
    assert P.ticket_for("corporate", 1, days=2) == ("STANDARD", 1)
    assert P.ticket_for("founder", 1, days=1) == ("FOUNDER", 1)       # role-specific perks still win
    assert P.ticket_for("other", None) == ("STANDARD", 1)             # day pass is never the default
