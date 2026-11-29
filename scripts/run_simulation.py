"""End-to-end simulation: mock sandbox (1,000 personas) + the agent, then a scorecard.

    python -m scripts.run_simulation [--n 1000] [--brain rules|claude|auto] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import socket
import threading
import time

import httpx
import uvicorn

from agent.brains import make_brain
from agent.config import Config
from agent.orchestrator import SalesAgent
from agent.sandbox_client import SandboxClient
from agent.store import Store
from sandbox.mock_server import World, create_app, scorecard


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(world: World) -> str:
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(world), host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):
        try:
            httpx.get(f"http://127.0.0.1:{port}/policies", timeout=1)
            break
        except httpx.HTTPError:
            time.sleep(0.05)
    return f"http://127.0.0.1:{port}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--brain", default="rules")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="docs/simulation_result.json")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)
    n_us, n_eu = round(a.n * 0.55), round(a.n * 0.35)
    world = World(n_us, n_eu, a.n - n_us - n_eu, seed=a.seed)
    base = start_server(world)
    cfg = Config(sandbox_base_url=base, workers=a.workers, db_path=":memory:", brain=a.brain)
    client = SandboxClient(base, http=httpx.Client(base_url=base, timeout=30, limits=httpx.Limits(max_connections=64)))
    agent = SalesAgent(client, Store(":memory:"), make_brain(a.brain, cfg.model, cfg.effort), cfg)
    t0 = time.time()
    agent.run(until_idle=True)
    dt = time.time() - t0
    score = scorecard(world)
    stages: dict[str, int] = {}
    for st in agent.s.all_leads():
        stages[st["stage"]] = stages.get(st["stage"], 0) + 1
    result = {"brain": agent.brain.name, "seconds": round(dt, 1), "sandbox_score": score,
              "agent_stages": stages, "agent_audit": agent.s.audit_counts()}
    if hasattr(agent.brain, "stats"):
        result["claude_stats"] = agent.brain.stats
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
