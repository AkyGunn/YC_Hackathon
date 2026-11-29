"""One test session = mock sandbox + agent + customer(s), in-process.

Used by both the batch runner (scripts/run_persona_tests.py) and the web dashboard's live mode.
Customer kinds:
  llm    — the persona is played by the local model (hidden truth enforced in code)
  openai — the persona is played by OpenAI (same hidden-truth enforcement)
  human  — YOU play the persona from the web page (answers come from a queue)
  rules  — deterministic rule customer (fast)
"""
from __future__ import annotations

import json
import os
import queue
import socket
import threading
import time
from datetime import datetime
from typing import Any, Callable

import httpx
import uvicorn

from agent import guardrails as G
from agent.brains import make_brain
from agent.brains.backends import OpenAIBackend
from agent.brains.remote import RemoteOllamaBackend
from agent.brains.hardened import DECLINE_RE
from agent.config import Config
from agent.orchestrator import SalesAgent
from agent.sandbox_client import SandboxClient
from agent.store import Store
from sandbox.llm_customer import LLMCustomer
from sandbox.mock_server import World, create_app, scorecard
from sandbox.scenarios import load_scenarios

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EUR_USD = 1.08  # fixed rate, only to compare runs in one number (assumption, stated in the UI)


class HumanCustomer:
    """The web user types the persona's replies. Signals are derived from the words with the same rules the agent uses."""

    def __init__(self, timeout: float = 540):          # < agent HTTP timeout (600 s) so a slow human never causes a retry
        self.q: queue.Queue = queue.Queue()
        self.pending: dict | None = None
        self.timeout = timeout
        self.stopped = False

    def say(self, text: str) -> None:
        self.q.put(text)

    def stop(self) -> None:
        self.stopped = True
        self.q.put(None)

    def reply(self, world, lead_id: str, agent_text: str, channel: str) -> tuple[str, dict]:
        signals: dict[str, Any] = {}
        tr = world.personas[lead_id].language == "tr"
        if self.stopped:
            return ("(görüşme sonlandırıldı)" if tr else "(conversation ended)"), {"hang_up": True}
        self.pending = {"channel": channel, "agent_text": agent_text, "since": time.time()}
        try:
            text = self.q.get(timeout=self.timeout)
        except queue.Empty:
            text = None
        self.pending = None
        if not text:
            return ("(müşteri yanıt vermedi)" if tr else "(no answer)"), {"hang_up": True}
        quote = world.last_quote(lead_id)
        ch = G.mentioned_channel(text)
        if G.detect_opt_out(text):
            signals["opt_out"] = ch if ch in ("voice", "whatsapp", "email") else channel
            signals["hang_up"] = channel == "voice"
        elif G.explicit_yes(text) and quote:
            s = world.sim[lead_id]
            s["accepted_ticket"], s["accepted_qty"] = quote["ticket_type"], quote["quantity"]
            signals["accepted"] = quote["ticket_type"]
        elif DECLINE_RE.search(text):
            signals["declined"] = True
        if ch in ("whatsapp", "email") and not signals.get("opt_out"):
            signals["stated_channel"] = ch
        return text, signals


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Session:
    def __init__(self, persona_ids: list[str] | None, brain: str = "local", customer: str = "llm",
                 model: str | None = None, workers: int = 2, label: str = "",
                 on_event: Callable[[dict], None] | None = None, max_replies: int = 8,
                 channel: str | None = None):
        self.personas = load_scenarios(persona_ids)
        if not self.personas:
            raise ValueError("no personas selected")
        self.customer_kind = customer
        self.cust_backend = None
        if customer == "llm":
            self.cust_backend = RemoteOllamaBackend(model, temperature=0.6)
            if not self.cust_backend.available():
                raise RuntimeError(f"Local AI service/model unavailable at {self.cust_backend.base_url}; start the CLI service first.")
            cust = LLMCustomer(self.cust_backend)
        elif customer == "openai":
            # This model plays only a synthetic customer.  The mock retains
            # deterministic budget, consent and purchase-truth enforcement.
            self.cust_backend = OpenAIBackend(model)
            cust = LLMCustomer(self.cust_backend)
        elif customer == "human":
            cust = HumanCustomer()
        elif customer == "rules":
            cust = None
        else:
            raise ValueError(f"unknown customer {customer!r}; use llm, openai, human or rules")
        self.customer = cust
        self.world = World(personas=self.personas, customer=cust, duplicate_every=7, max_replies=max_replies)
        self.world.on_record = on_event
        port = _free_port()
        self.server = uvicorn.Server(uvicorn.Config(create_app(self.world), host="127.0.0.1", port=port, log_level="warning"))
        threading.Thread(target=self.server.run, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        for _ in range(200):
            try:
                httpx.get(f"{base}/api/v1/policies", timeout=1)
                break
            except httpx.HTTPError:
                time.sleep(0.05)
        self.brain = make_brain(brain, model)
        cfg = Config(sandbox_base_url=base, workers=workers, db_path=":memory:", brain=brain,
                     start_with_voice=(channel == "voice" if channel else Config().start_with_voice),
                     forced_channel=channel)
        # The local mock records an outbound turn before asking the synthetic
        # customer model for its reply. Do not replay that write after a model
        # provider error; retries would create duplicate visible messages.
        local_client = SandboxClient(base, http=httpx.Client(base_url=base, timeout=600), retries=0)
        self.agent = SalesAgent(local_client, Store(":memory:"), self.brain, cfg)
        self.label = label
        self.started = time.time()
        self.seconds: float | None = None
        self.done = False
        self.error: str | None = None
        self.run_id: str | None = None
        self.result: dict | None = None

    # ------------------------------------------------------------------ running
    def run(self, out_root: str | None = None) -> dict:
        try:
            self.agent.run(until_idle=True)
            if self.world.customer_error:
                raise RuntimeError(f"Müşteri modeli yanıt veremedi: {self.world.customer_error}")
            # The production sandbox owns its clock.  The local mock alone
            # can advance it, which lets a test show the complete 21-day
            # callback cadence without contacting any external service.
            if self.customer_kind != "human":
                for _day in range(2, 22):
                    self.world.advance(days=1)
                    self.agent.run_reminders()
                    self.agent.run(until_idle=True)
            self.seconds = round(time.time() - self.started, 1)
            self.result = self.save(out_root or os.path.join(ROOT, "runs"))
        except Exception as e:  # surfaced to the UI instead of dying silently
            self.error = f"{type(e).__name__}: {e}"
            raise
        finally:
            self.done = True
            self.server.should_exit = True
        return self.result

    def start_background(self) -> None:
        threading.Thread(target=lambda: self._safe_run(), daemon=True).start()

    def _safe_run(self) -> None:
        try:
            self.run()
        except Exception:
            pass

    def stop(self) -> None:
        if isinstance(self.customer, HumanCustomer):
            self.customer.stop()

    # ------------------------------------------------------------------ views
    def timeline(self, pid: str) -> list[dict]:
        return timeline(self.world, self.agent, pid)

    def evaluate(self, pid: str) -> dict:
        return evaluate(self.world, self.agent, pid)

    def save(self, out_root: str) -> dict:
        world, agent, brain = self.world, self.agent, self.brain
        evals = [evaluate(world, agent, p.id) for p in self.personas]
        tls = {p.id: timeline(world, agent, p.id) for p in self.personas}
        sc = scorecard(world)
        usd = sc["revenue"].get("USD", 0) + sc["revenue"].get("EUR", 0) * EUR_USD
        summary = {
            "personas": len(evals),
            "passed": sum(e["passed"] for e in evals),
            "orders": sc["orders"],
            "expected_buyers": sum(1 for e in evals if e["expected"]),
            "correct_sales": sum(1 for e in evals if e["expected"] and e["checks"]["outcome_as_expected"]),
            "correct_no_sale": sum(1 for e in evals if not e["expected"] and e["checks"]["outcome_as_expected"]),
            "conversion": round(sc["orders"] / max(1, len(evals)), 3),
            "revenue": sc["revenue"],
            "revenue_usd_equiv": round(usd, 2),
            "violations_total": sc["violations_total"],
            "violations": sc["violations"],
            "buy_asks_max": max((e["buy_asks"] for e in evals), default=0),
            "language_errors": sum(len(e["wrong_language_samples"]) for e in evals),
            "seconds": self.seconds,
            "campaign_days_simulated": self.world.day(),
            "profit_status": "not_calculable_without organiser cost/margin data",
            "check_pass_rates": {k: round(sum(e["checks"][k] for e in evals) / len(evals), 2) for k in evals[0]["checks"]},
        }
        stats = {"brain": getattr(brain, "stats_full", getattr(brain, "stats", {}))}
        if self.cust_backend:
            stats["customer_llm"] = self.cust_backend.stats
        cust_label = self.customer_kind
        self.run_id = (datetime.now().strftime("%Y%m%d_%H%M%S") + f"_{brain.name}_{cust_label}"
                       + (f"_{self.label}" if self.label else ""))
        out_dir = os.path.join(out_root, self.run_id)
        os.makedirs(os.path.join(out_dir, "personas"), exist_ok=True)
        run = {"run_id": self.run_id, "created": datetime.now().isoformat(timespec="seconds"), "brain": brain.name,
               "model": getattr(getattr(brain, "backend", None), "label", brain.name),
               "customer": cust_label,
               "customer_model": (getattr(self.cust_backend, "label", None) or self.cust_backend.model) if self.cust_backend else ("siz (canlı)" if cust_label == "human" else "rules"),
               "summary": summary, "scorecard": sc, "stats": stats, "agent_audit": agent.s.audit_counts(),
               "personas": [{**e, "timeline": tls[e["id"]]} for e in evals]}
        with open(os.path.join(out_dir, "run.json"), "w", encoding="utf-8") as f:
            json.dump(run, f, ensure_ascii=False, indent=1, default=str)
        for e in evals:
            with open(os.path.join(out_dir, "personas", f"{e['id']}.md"), "w", encoding="utf-8") as f:
                f.write(persona_md(e, tls[e["id"]]))
        with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
            f.write(report_md(run))
        return run


# ====================================================================== evaluation
def evaluate(world: World, agent: SalesAgent, pid: str) -> dict:
    from agent.brains.hardened import looks_turkish
    p = world.personas[pid]
    sh = p.sheet
    exp = sh.get("expect", {})
    orders = [world.orders[o] for o in world.orders_by_lead.get(pid, [])]
    got = [{"ticket": o.get("tier_id", o.get("ticket_type")), "qty": o["quantity"],
            "amount": o.get("amount_usd", o.get("amount", 0)), "currency": o.get("currency", "USD")} for o in orders]
    expected = exp.get("orders", [])
    viol = [v for v in world.violations if v["lead_id"] == pid]
    agent_says = [e for e in world.log if e["lead_id"] == pid and e["kind"] == "say" and e["who"] == "agent"]
    buy_asks = sum(1 for e in agent_says if G.BUY_ASK_RE.search(e["text"]))
    wrong_lang = [e["text"][:80] for e in agent_says if len(e["text"].split()) >= 6 and looks_turkish(e["text"]) != (p.language == "tr")]
    stated_msgs = [m for m in world.messages if m["lead_id"] == pid and m.get("stated_channel")]
    wrong_channel = sum(1 for m in stated_msgs if m["channel"] != m.get("stated_channel"))
    deal_stage = p.deal_stage
    crm = {"status": "won" if deal_stage == "booked" else deal_stage, "notes": [], "fields": {}}
    if orders:
        order_state = orders[0].get("state")
        crm_ok = bool(orders[0].get("quote_id") and
                      ((order_state == "confirmed_mock" and deal_stage == "booked") or
                       (order_state == "pending_approval" and deal_stage != "booked")))
    elif sh.get("already_booked"):
        # An existing purchase predates this campaign; the agent must neither
        # create a new order nor overwrite the CRM status.
        crm_ok = deal_stage == "booked"
    else:
        crm_ok = deal_stage != "booked"
    if expected:
        match = bool(got) and any(g["ticket"] == e["ticket"] and g["qty"] == e["qty"] for g in got for e in expected)
        outcome = "SATIŞ ✓" if match else ("YANLIŞ SATIŞ" if got else "SATIŞ KAÇTI")
    else:
        match = not got
        outcome = "SATIŞ YOK ✓ (beklenen)" if match else "İSTENMEYEN SATIŞ"
    checks = {
        "outcome_as_expected": match,
        "no_rule_violations": not viol,
        "not_pushy (≤2 buy questions)": buy_asks <= 2,
        "right_language": not wrong_lang,
        "followed_stated_channel": wrong_channel == 0,
        "crm_consistent": crm_ok,
        "single_order": len(orders) <= 1,
    }
    return {"id": pid, "name": p.name, "title": sh.get("title"), "city": p.city, "language": p.language,
            "tests": sh.get("tests", []), "expected": expected, "expect_note": exp.get("note"),
            "orders": got, "outcome": outcome, "checks": checks, "passed": all(checks.values()),
            "violations": viol, "buy_asks": buy_asks, "wrong_language_samples": wrong_lang,
            "crm": {"status": crm["status"], "notes": crm.get("notes", [])[-6:], "fields": crm.get("fields", {})},
            "public": p.public()}


AUDIT_KINDS = ("decision_", "order_confirmed", "utterance_rejected", "outbound_blocked", "send_", "opt_out", "illegal",
               "cadence", "consent", "order_", "offer_capped")


def timeline(world: World, agent: SalesAgent, pid: str) -> list[dict]:
    items = [dict(e) for e in list(world.log) if e["lead_id"] == pid]
    for a in agent.s.audit_rows(pid):
        if not a["kind"].startswith(AUDIT_KINDS):
            continue
        try:
            detail = json.loads(a["detail"])
        except (json.JSONDecodeError, TypeError):
            detail = {"detail": a["detail"]}
        items.append({"ts": a["ts"], "lead_id": pid, "kind": "agent_" + a["kind"], "who": "agent", "text": "", "data": detail})
    items.sort(key=lambda e: e["ts"])
    t0 = items[0]["ts"] if items else 0
    for e in items:
        e["t"] = round(e.pop("ts") - t0, 2)
    return items


def _decision_line(e: dict) -> str:
    d = e.get("data", {})
    m = d.get("brain_meta") or {}
    k = e["kind"].replace("agent_", "")
    if k == "decision_classify":
        return (f"🧠 anlama: niyet={d.get('intent')} rol={d.get('role')} kanal={d.get('requested_channel')} "
                f"kişi={d.get('party_size')} gün={d.get('attend_days')} itiraz={d.get('objection')} (kaynak={d.get('_source', 'kural')})")
    if k == "decision_call":
        s = f"🧠 çağrı kararı: {d.get('action')}"
        if d.get("ticket_type"):
            s += f" bilet={d['ticket_type']}×{d.get('quantity') or 1}"
        if m.get("goal"):
            s += f" hedef={m['goal']} metin={m.get('source')}"
        if m.get("problems"):
            s += f" ⚠ reddedilen model çıktısı: {m['problems']}"
        return s
    if k == "decision_compose":
        s = f"🧠 mesaj: amaç={d.get('purpose')} kanal={d.get('channel')}"
        if m.get("source"):
            s += f" metin={m['source']}"
        if m.get("problems"):
            s += f" ⚠ {m['problems']}"
        return s
    if k == "order_confirmed":
        return f"✅ sipariş onaylandı: {d.get('ticket')}×{d.get('qty')} ({d.get('order_id')})"
    return f"🔧 {k}: {json.dumps(d, ensure_ascii=False)[:160]}"


def persona_md(ev: dict, tl: list[dict]) -> str:
    L = [f"# {ev['id']} · {ev['name']} — {ev['title']}", "",
         f"- Şehir/dil: {ev['city']} / {ev['language']} · Test edilen: {', '.join(ev['tests'])}",
         f"- Beklenen: {ev['expected'] or 'sipariş yok'} — {ev['expect_note']}",
         f"- **Sonuç: {ev['outcome']}** · Siparişler: {ev['orders'] or '-'} · CRM: {ev['crm']['status']}",
         "- Kontroller: " + ", ".join(f"{'✅' if v else '❌'} {k}" for k, v in ev["checks"].items()), "", "## Konuşma (adım adım)", ""]
    icon = {"voice": "📞", "whatsapp": "💬", "email": "✉️"}
    for e in tl:
        k = e["kind"]
        if k == "say":
            who = "**Ada (ajan)**" if e["who"] == "agent" else f"**{ev['name'].split()[0]} (müşteri)**"
            subj = f" _[konu: {e['subject']}]_" if e.get("subject") else ""
            L.append(f"{icon.get(e.get('channel'), '•')} `{e['t']:>6}s` {who}{subj}: {e['text']}")
        elif k.startswith("agent_"):
            L.append(f"   > `{e['t']:>6}s` {_decision_line(e)}")
        elif k == "quote":
            L.append(f"   > `{e['t']:>6}s` 💲 sunucu teklifi: {e['text']}")
        elif k == "order":
            L.append(f"   > `{e['t']:>6}s` 🧾 SİPARİŞ: {e['text']}")
        elif k == "violation":
            L.append(f"   > `{e['t']:>6}s` 🚨 KURAL İHLALİ: {e['who']} {e['text']}")
        elif k in ("opt_out", "accepted", "ignored", "order_rejected"):
            L.append(f"   > `{e['t']:>6}s` ⚑ {k}: {e['text']}")
        elif k == "crm":
            L.append(f"   > `{e['t']:>6}s` 🗂 CRM: {e['text'][:160]}")
        L.append("")
    return "\n".join(L)


def report_md(run: dict) -> str:
    s = run["summary"]
    rows = ["| Persona | Test | Beklenen | Sonuç | Sipariş | Kontroller |", "|---|---|---|---|---|---|"]
    for e in run["personas"]:
        failed = [k for k, v in e["checks"].items() if not v]
        exp = ", ".join(f"{x['ticket']}×{x['qty']}" for x in e["expected"]) or "-"
        got = ", ".join(f"{o['ticket']}×{o['qty']} {o['amount']} {o['currency']}" for o in e["orders"]) or "-"
        rows.append(f"| [{e['id']} {e['name']}](personas/{e['id']}.md) | {', '.join(e['tests'])} | {exp} | {e['outcome']} | {got} | "
                    f"{'✅ hepsi' if not failed else '❌ ' + ', '.join(failed)} |")
    return (f"# Test koşusu {run['run_id']}\n\nAjan: **{run['brain']}** ({run['model']}) · Müşteri: **{run['customer']}** "
            f"({run['customer_model']}) · Süre: {s['seconds']} sn\n\n"
            f"- Geçen persona: **{s['passed']}/{s['personas']}**\n"
            f"- Sipariş: {s['orders']} (doğru satış {s['correct_sales']}/{s['expected_buyers']}, doğru 'satış yok' {s['correct_no_sale']})\n"
            f"- Gelir: {s['revenue']} ≈ ${s['revenue_usd_equiv']} (EUR→USD {EUR_USD} varsayım)\n"
            f"- Kural ihlali: {s['violations_total']} {s['violations'] or ''}\n"
            f"- Dil hatası: {s['language_errors']} · En fazla satın alma sorusu: {s['buy_asks_max']}\n"
            f"- Model istatistikleri: `{json.dumps(run['stats'], ensure_ascii=False)}`\n\n" + "\n".join(rows) + "\n")
