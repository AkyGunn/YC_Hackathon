"""CLI entry point.

  python -m agent.main run            # live loop against SANDBOX_BASE_URL (poll /events forever)
  python -m agent.main drain          # process all pending events, then exit
  python -m agent.main smoke LEAD_ID  # exercise the 3 channels for one lead (pre-demo check)
  python -m agent.main evaluate       # request the official dev-lab open-scenario report
"""
from __future__ import annotations

import argparse
import json
import logging

from agent.brains import make_brain
from agent.config import Config
from agent.orchestrator import SalesAgent
from agent.sandbox_client import SandboxClient
from agent.store import Store


def build(cfg: Config) -> SalesAgent:
    if cfg.brain == "rules":
        raise RuntimeError("agent.main is the production entry point: 'rules' is test-only. "
                           "Use the local LLM with AGENT_BRAIN=local or auto.")
    client = SandboxClient(cfg.sandbox_base_url, cfg.sandbox_token)
    brain = make_brain(cfg.brain, cfg.model, cfg.effort)
    logging.getLogger("agent").info("brain=%s base_url=%s", brain.name, cfg.sandbox_base_url)
    return SalesAgent(client, Store(cfg.db_path), brain, cfg)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "drain", "smoke", "evaluate"])
    ap.add_argument("lead_id", nargs="?")
    ap.add_argument("--agent-version", default="local", help="Git SHA or readable agent version for the dev lab")
    ap.add_argument("--scenario", help="Optional public scenario id, e.g. sc_01")
    ap.add_argument("--persona", help="Optional public persona id for one deliberate simulation")
    a = ap.parse_args()
    cfg = Config()
    if a.cmd == "smoke":
        cfg.simulation_scenario_id = a.scenario
        cfg.simulation_persona_id = a.persona
    agent = build(cfg)
    if a.cmd == "run":
        agent.run(until_idle=False)
    elif a.cmd == "drain":
        agent.run(until_idle=True)
        print(json.dumps(agent.s.audit_counts(), indent=2))
    elif a.cmd == "evaluate":
        result = agent.c.evaluate_dev(a.agent_version, a.scenario)
        print(json.dumps({"status": result.status, "body": result.body}, indent=2, ensure_ascii=False))
    else:
        if not a.lead_id:
            ap.error("smoke needs a LEAD_ID")
        agent.on_lead_created(a.lead_id)
        agent.run(until_idle=True)
        print(json.dumps(agent.s.get_lead(a.lead_id), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
