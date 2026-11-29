"""Persona test runner: 12 hand-written personas, LLM- (or rule-) played customers, full step-by-step logs.

    python -m scripts.run_persona_tests --brain local --customer llm            # free, local model
    python -m scripts.run_persona_tests --brain rules --customer llm            # deterministic agent baseline
    python -m scripts.run_persona_tests --brain local --personas p03,p12        # subset
    python -m scripts.run_persona_tests --brain openai --customer openai        # both sides use OpenAI; costs API credit

Output: runs/<timestamp>_<brain>_<customer>/
    run.json          everything (summary, per-persona checks, full timelines) — the web UI reads this
    report.md         human-readable summary table
    personas/pXX.md   one readable conversation per persona (agent decisions inline)
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time

from scripts.session import ROOT, Session

ICON = {"voice": "📞", "whatsapp": "💬", "email": "✉️"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", default="local", help="rules | local | claude_v1 | claude_v2 | openai")
    ap.add_argument("--customer", default="llm", help="llm | openai | rules")
    ap.add_argument("--personas", default="", help="comma separated ids, e.g. p01,p03")
    ap.add_argument("--model", default=None, help="local model for agent+customer (default hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--label", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "runs"))
    ap.add_argument("--quiet", action="store_true", help="do not print the conversation live")
    a = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    t0 = time.time()

    def live(e: dict) -> None:   # progress: every utterance / quote / order as it happens
        if a.quiet:
            return
        t = f"{time.time() - t0:6.0f}s"
        if e["kind"] == "say":
            who = "Ada     " if e["who"] == "agent" else "müşteri "
            print(f"{t} [{e['lead_id']}] {ICON.get(e.get('channel'), '•')} {who}: {e['text'][:150].replace(chr(10), ' ')}", flush=True)
        elif e["kind"] in ("quote", "order", "violation", "opt_out"):
            print(f"{t} [{e['lead_id']}]    ⚑ {e['kind']}: {e['text'][:120]}", flush=True)

    ids = [x.strip() for x in a.personas.split(",") if x.strip()] or None
    try:
        s = Session(ids, a.brain, a.customer, model=a.model, workers=a.workers, label=a.label, on_event=live)
    except (RuntimeError, ValueError) as e:
        sys.exit(f"✘ {e}")
    print(f"▶ {len(s.personas)} persona · ajan={s.brain.name} · müşteri={a.customer}"
          f"{' (' + s.cust_backend.model + ')' if s.cust_backend else ''}", flush=True)
    run = s.run(a.out)
    sm = run["summary"]
    print(f"✔ {sm['passed']}/{sm['personas']} persona geçti · sipariş {sm['orders']} · gelir ≈ ${sm['revenue_usd_equiv']} · "
          f"ihlal {sm['violations_total']} · {sm['seconds']} sn")
    print(f"  → {os.path.relpath(os.path.join(a.out, run['run_id']), ROOT)}/report.md")


if __name__ == "__main__":
    main()
