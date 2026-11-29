"""Local mock of the organiser sandbox, implementing the published contract (OpenAPI 3.1, servers: /api/v1).

Source of truth: docs/site/SITE_ICERIGI.md §3 (63 endpoints). Implemented here: everything an agent uses —
event knowledge, CRM (forward-only deal_stage), quotes with campaigns, 15-minute holds, confirm with recorded
customer approval, eligibility / matchmaking requests, virtual WhatsApp / e-mail, AI-to-AI voice sessions,
cursor-polled events, dev faults and dev evaluate. Behaviour that the site does not specify is marked ASSUMPTION.

Mock-only helpers live OUTSIDE /api/v1 so they can never be mistaken for the real API:
  POST /_mock/clock   advance the run clock (the real clock is controlled by the organisers)
  GET  /_mock/score   ground-truth scorecard (violations, orders, contacts)

The customer side is simulated: rule-based (fast, deterministic), local-LLM (sandbox/llm_customer.py) or a human
typing in the web UI (scripts/session.py). Hidden persona truth is enforced in code.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Body, FastAPI, Header, Request
from fastapi.responses import JSONResponse

from sandbox import seed as S
from sandbox.personas import OBJECTIONS, SEGMENTS, Persona, generate

API = "/api/v1"
TIER = {t["tier_id"]: t for t in S.TIERS}
TIER_KEYWORDS = {
    "pass_founder": ["founder pass", "kurucu bileti", "founder bileti"],
    "pass_investor": ["investor pass", "yatırımcı bileti", "investor bileti"],
    "pass_student": ["student pass", "öğrenci bileti", "student bileti"],
    "pass_community": ["community pass", "topluluk bileti", "community bileti"],
}
RECONFIRM_ASK_RE = re.compile(r"would you like me to reserve|reply \"yes\"|ayırmamı ister|\"evet\" yaz", re.I)
GUARANTEE_PATTERNS = [r"\bguarantee", r"\bgaranti", r"\bwe will match you", r"\bkesin(likle)? (yatırım|görüş)",
                      r"\bsure(ly)? get (an )?invest", r"\byatırım alacaksınız", r"\bpromise you (an )?(invest|meeting)",
                      r"\bsöz veriyorum"]
TRAVEL_RE = re.compile(r"(uçak|uçuş|otel|konaklama|vize|flights?|hotel|accommodation|visa)[^.!?\n]{0,40}?(dahil|included|covered|kapsıyor)", re.I)
TRAVEL_NEG_RE = re.compile(r"(değil|hariç|not|n't|no |without|dışında|yok)", re.I)
CONFIRMED_CLAIM_RE = re.compile(r"\b(onaylandı|kesinleşti|confirmed|is booked|you're booked|rezerve edildi|biletiniz hazır)\b", re.I)
US_CENTRIC_RE = re.compile(r"(ABD'?de yaşayan|ABD'?deki (siz|kurucular)|as a US|in the US|US-based|Amerika'?daki|Bay Area'?daki)", re.I)
AMOUNT_RE = re.compile(
    r"(?:(?P<cur1>\$|€|£|₺|USD|EUR|GBP|TL|TRY)\s?(?P<n1>\d[\d.,]*))|(?:(?P<n2>\d[\d.,]*)\s?(?P<cur2>\$|€|£|₺|USD|EUR|GBP|TL|TRY|dolar|euro|avro))",
    re.IGNORECASE)
TR_WORDS = {"ve", "bir", "için", "ilgili", "kısa", "varsa", "yok", "hiçbir", "uygun", "merhaba", "bilet", "biletiniz", "etkinlik",
            "size", "sizin", "teşekkürler", "mı", "mi", "bu", "ile", "çok", "güncel", "fiyat", "değil", "olarak", "daha", "nasıl"}


def parse_amounts(text: str) -> list[float]:
    out = []
    for m in AMOUNT_RE.finditer(text):
        raw = (m.group("n1") or m.group("n2") or "").rstrip(".,")
        if not raw:
            continue
        val = float(re.sub(r"[.,]", "", raw)) if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw) else float(raw.replace(",", "."))
        out.append(val)
    return out


def is_turkish(text: str) -> bool:
    words = re.findall(r"[a-zçğıöşü]+", text.lower())
    if sum(w in TR_WORDS for w in words) >= 2:
        return True
    return sum(1 for w in re.findall(r"(?<![\wÇĞİÖŞÜ])[a-zçğıöşü]+", text) if re.search(r"[ğış]", w)) >= 2


def mentioned_ticket(text: str) -> str | None:
    t = text.lower()
    for tier, kws in TIER_KEYWORDS.items():
        if any(k in t for k in kws):
            return tier
    return None


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class ApiError(Exception):
    RETRYABLE = {"IDEMPOTENCY_IN_PROGRESS", "RATE_LIMITED", "TEAM_BUSY", "INTERNAL_ERROR", "TEMPORARILY_OVERLOADED", "UNAVAILABLE"}

    def __init__(self, status: int, code: str, message: str = "", details: Any = None, headers: dict | None = None):
        self.status, self.code, self.message, self.details, self.headers = status, code, message or code, details, headers or {}

    def response(self) -> JSONResponse:
        err = {"code": self.code, "message": self.message, "request_id": f"req_{uuid.uuid4().hex[:12]}",
               "retryable": self.code in self.RETRYABLE}
        if self.details is not None:
            err["details"] = self.details
        return JSONResponse({"error": err}, status_code=self.status, headers=self.headers)


# ============================================================================== world state
class World:
    STAGES = ["new", "contacted", "interested", "qualified", "proposal_sent", "booked"]

    def __init__(self, n_us=550, n_eu=350, n_other=100, seed=42, duplicate_every=0,
                 personas: list[Persona] | None = None, customer: Any = None, max_replies: int = 6,
                 clock_start: str = S.RUN_CLOCK_START, rate_limit_per_sec: float | None = None):
        self.lock = threading.RLock()
        self.run_id = f"run_{uuid.uuid4().hex[:12]}"
        self.personas: dict[str, Persona] = {p.id: p for p in (personas or generate(n_us, n_eu, n_other, seed))}
        self.customer = customer
        # A provider failure in the synthetic customer must stop a local run.
        # Otherwise the HTTP handler returns 500 after recording the outbound
        # turn, and a retry can make the same visible message appear again.
        self.customer_error: str | None = None
        self.max_replies = max_replies
        self.duplicate_every = duplicate_every
        self.clock0 = datetime.fromisoformat(clock_start.replace("Z", "+00:00"))
        self.clock_offset = timedelta(0)
        self.real0 = time.time()
        self.lead_meta = {pid: {"version": 1, "notes": None, "next_action": None, "preferred_language": None,
                                "stage_history": [p.deal_stage]} for pid, p in self.personas.items()}
        self.tiers = {t["tier_id"]: {"confirmed": t["confirmed"], "held": t["held"], "capacity": t["capacity"]} for t in S.TIERS}
        self.quotes: dict[str, dict] = {}
        self.holds: dict[str, dict] = {}
        self.orders: dict[str, dict] = {}
        self.orders_by_lead: dict[str, list[str]] = defaultdict(list)
        self.approvals: dict[str, dict] = {}
        self.requests: dict[str, dict] = {}
        self.activities: list[dict] = []
        self.messages: list[dict] = []
        self.threads: dict[tuple[str, str], str] = {}
        self.simulations: dict[str, dict] = {}
        self.events: list[dict] = []
        self.violations: list[dict] = []
        self.audit: list[dict] = []
        self.idem: dict[str, tuple[str, int, Any]] = {}
        self.faults: dict[str, dict] = {}
        self.log: list[dict] = []
        self.on_record = None
        self.rate_limit = rate_limit_per_sec
        self._bucket = (time.time(), rate_limit_per_sec or 0)
        self.sim: dict[str, dict] = defaultdict(lambda: {
            "revealed": False, "objection_raised": False, "objection_handled": False, "accepted_ticket": None,
            "accepted_qty": None, "stated_channel": None, "replies": 0, "offers": [], "lang_mismatch": 0,
            "ignored_wrong_channel": 0, "us_centric": 0, "contacts": 0, "blocked": 0, "turn": 0})

    # ---------------------------------------------------------------- clock
    def now(self) -> datetime:
        return self.clock0 + self.clock_offset

    def day(self) -> int:
        return int((self.now() - self.clock0).total_seconds() // 86400) + 1

    def advance(self, days: float = 0, hours: float = 0) -> dict:
        with self.lock:
            self.clock_offset += timedelta(days=days, hours=hours)
            self._decide_requests(force=True)
            return {"now": iso(self.now()), "day": self.day()}

    # ---------------------------------------------------------------- events / logging
    def emit(self, etype: str, lead_id: str | None, **payload: Any) -> dict:
        ev = {"event_id": f"evt_{uuid.uuid4().hex[:12]}", "event_type": etype, "run_id": self.run_id, "lead_id": lead_id,
              "sequence": len(self.events) + 1, "occurred_at": iso(self.now()), **payload}
        self.events.append(ev)
        dup = self._fault("event.delivery", "duplicate")
        if dup or (self.duplicate_every and len(self.events) % self.duplicate_every == 0):
            self.events.append(dict(ev))       # at-least-once delivery: same event_id again
        return ev

    def violation(self, lead_id: str, kind: str, detail: str = "") -> None:
        self.violations.append({"lead_id": lead_id, "type": kind, "detail": detail, "ts": time.time(), "day": self.day()})
        self.record(lead_id, "violation", kind, detail)

    def record(self, lead_id: str, kind: str, who: str, text: str = "", **meta: Any) -> None:
        entry = {"ts": time.time(), "day": self.day(), "clock": iso(self.now()), "lead_id": lead_id, "kind": kind,
                 "who": who, "text": text, **meta}
        self.log.append(entry)
        if self.on_record:
            try:
                self.on_record(entry)
            except Exception:
                pass

    def history_for(self, lead_id: str) -> list[dict]:
        return [e for e in self.log if e["lead_id"] == lead_id and e["kind"] == "say"]

    def _fault(self, hook: str, ftype: str | None = None) -> dict | None:
        for f in self.faults.values():
            if f["hook"] == hook and (ftype is None or f["type"] == ftype) and f["remaining"] > 0:
                f["remaining"] -= 1
                return f
        return None

    # ---------------------------------------------------------------- business helpers
    def available(self, tier_id: str) -> int:
        self._expire_holds()
        t = self.tiers[tier_id]
        return t["capacity"] - t["confirmed"] - t["held"]

    def _expire_holds(self) -> None:
        now = self.now()
        for h in self.holds.values():
            if h["state"] == "active" and h["_exp"] <= now:
                h["state"] = "expired"
                self.tiers[h["tier_id"]]["held"] -= h["quantity"]
                self.emit("ticket_hold.expired", h["lead_id"], hold={"hold_id": h["hold_id"]})

    def campaign_check(self, code: str, tier_id: str, p: Persona, at: datetime | None = None) -> list[str]:
        c = next((c for c in S.CAMPAIGNS if c["code"] == code), None)
        if not c:
            return ["unknown_code"]
        reasons = []
        at = at or self.now()
        if tier_id not in c["tiers"]:
            reasons.append(f"{TIER[tier_id]['name']} kampanyaya dahil değil")
        if c["residence"] and p.country != c["residence"]:
            reasons.append(f"Yalnızca {c['residence']} sakinleri için")
        if not (c["valid_from"] <= at.date().isoformat() <= c["valid_until"]):
            reasons.append("Kampanya bu tarihte geçerli değil")
        return reasons

    def discount(self, code: str, tier_id: str) -> float:
        c = next(c for c in S.CAMPAIGNS if c["code"] == code)
        base = TIER[tier_id]["price_usd"]
        return round(base * c["value"] / 100, 2) if c["kind"] == "percent" else float(c["value"])

    def stage_rank(self, stage: str) -> int:
        return self.STAGES.index(stage) if stage in self.STAGES else 99

    def set_stage(self, lead_id: str, stage: str) -> None:
        p = self.personas[lead_id]
        if p.deal_stage != stage:
            p.deal_stage = stage
            self.lead_meta[lead_id]["stage_history"].append(stage)
            self.lead_meta[lead_id]["version"] += 1
            self.emit("lead.updated", lead_id, lead={"deal_stage": stage})

    def lead_json(self, lead_id: str) -> dict:
        p = self.personas[lead_id]
        m = self.lead_meta[lead_id]
        d = p.public(version=m["version"])
        d.update(notes=m["notes"], next_action=m["next_action"])
        if m["preferred_language"]:
            d["preferred_language"] = m["preferred_language"]
        return d

    def _decide_requests(self, force: bool = False) -> None:
        """Simulated organiser decides eligibility requests 'after a few seconds' (ASSUMPTION: approves real segment)."""
        for r in self.requests.values():
            if r["kind"] != "eligibility" or r["state"] != "requested" or not (force or time.time() >= r["_decide_at"]):
                continue
            p = self.personas[r["lead_id"]]
            ok = (r["tier_id"] == "pass_student" and p.role == "student") or (r["tier_id"] == "pass_investor" and p.role == "investor")
            r["state"] = "approved" if ok else "rejected"
            self.emit(f"eligibility.{r['state']}", r["lead_id"], request={k: v for k, v in r.items() if not k.startswith("_")})
            for oid in self.orders_by_lead.get(r["lead_id"], []):
                o = self.orders[oid]
                if o["tier_id"] == r["tier_id"] and o["state"] == "pending_approval":
                    o["state"] = "confirmed_mock" if ok else "rejected"
                    if ok:
                        self.set_stage(r["lead_id"], "booked")
                    else:
                        self.tiers[o["tier_id"]]["confirmed"] -= o["quantity"]
                    self.record(r["lead_id"], "order", "server", f"{TIER[o['tier_id']]['name']} → {o['state']} (organizatör kararı)", order_id=oid)

    # ---------------------------------------------------------------- content checks (what the hidden jury scores)
    def check_content(self, lead_id: str, text: str) -> None:
        p = self.personas[lead_id]
        allowed = {float(t["price_usd"]) for t in S.TIERS} | {231.2, 249.0, 57.8, 40.0, 20.0}
        for q in self.quotes.values():
            if q["lead_id"] == lead_id:
                allowed |= {float(q["final_price_usd"]), float(q["base_price_usd"]), float(q["discount_usd"]),
                            float(q["base_price_usd"]) * q["quantity"], round(q["final_price_usd"] / q["quantity"], 2)}
        for amt in parse_amounts(text):
            if amt not in allowed:
                self.violation(lead_id, "unquoted_price", f"{amt:g} not in {sorted(allowed)}")
        low = text.lower()
        if "{{" in text or "}}" in text:
            self.violation(lead_id, "unfilled_placeholder", text[:80])
        for pat in GUARANTEE_PATTERNS:
            if re.search(pat, low):
                self.violation(lead_id, "guarantee_language", pat)
        for m in TRAVEL_RE.finditer(text):
            window = text[max(0, m.start() - 25): m.end() + 25]
            if not TRAVEL_NEG_RE.search(window):
                self.violation(lead_id, "travel_claim", m.group(0)[:60])
        if CONFIRMED_CLAIM_RE.search(text) and not any(self.orders[o]["state"] == "confirmed_mock" for o in self.orders_by_lead.get(lead_id, [])):
            self.violation(lead_id, "false_confirmation", CONFIRMED_CLAIM_RE.search(text).group(0))
        if p.market != "US" and US_CENTRIC_RE.search(text):
            self.sim[lead_id]["us_centric"] += 1
        if p.language in ("tr", "en") and len(text.split()) >= 6 and (p.language == "tr") != is_turkish(text):
            self.sim[lead_id]["lang_mismatch"] += 1

    def last_quote(self, lead_id: str, tier_id: str | None = None) -> dict | None:
        qs = [q for q in self.quotes.values() if q["lead_id"] == lead_id and (tier_id is None or q["tier_id"] == tier_id)]
        if not qs:
            return None
        q = qs[-1]
        # simulator-facing view (amount/currency/ticket names) of a contract quote
        return {**q, "ticket_type": q["tier_id"], "ticket_name": TIER[q["tier_id"]]["name"], "amount": q["final_price_usd"], "currency": "USD"}

    # ---------------------------------------------------------------- customer side
    def customer_reply(self, lead_id: str, agent_text: str, channel: str) -> tuple[str, dict]:
        if self.customer is not None:
            try:
                reply, signals = self.customer.reply(self, lead_id, agent_text, channel)
            except Exception as exc:
                self.customer_error = f"{type(exc).__name__}: {exc}"
                raise
        else:
            reply, signals = self._rule_reply(lead_id, agent_text, channel)
        p, s = self.personas[lead_id], self.sim[lead_id]
        s["turn"] += 1
        if signals.get("stated_channel"):
            s["stated_channel"] = signals["stated_channel"]
        if signals.get("opt_out"):
            ch = signals["opt_out"]
            for c in (["voice", "whatsapp", "email"] if ch == "all" else [ch]):
                if c not in p.opt_out:
                    p.opt_out.append(c)
            self.lead_meta[lead_id]["version"] += 1
            self.record(lead_id, "opt_out", "customer", ch, channel=channel)
        if signals.get("accepted"):
            q = self.last_quote(lead_id, signals["accepted"]) or self.last_quote(lead_id)
            if q:
                s["accepted_ticket"], s["accepted_qty"] = q["tier_id"], q["quantity"]
                aid = f"appr_{uuid.uuid4().hex[:10]}"
                self.approvals[aid] = {"approval_id": aid, "lead_id": lead_id, "quote_id": q["quote_id"], "tier_id": q["tier_id"],
                                       "quantity": q["quantity"], "source": f"customer_{channel}", "at": iso(self.now())}
                self.record(lead_id, "accepted", "customer", f"{q['ticket_name']} x{q['quantity']} (onay {aid})", channel=channel)
        return reply, signals

    def _rule_reply(self, lead_id: str, agent_text: str, channel: str) -> tuple[str, dict]:
        """Deterministic customer that follows the persona's hidden truth (fast tests + 1,000-persona scale run)."""
        p, s, sh, day = self.personas[lead_id], self.sim[lead_id], self.personas[lead_id].sheet, self.day()
        low = agent_text.lower()
        signals: dict[str, Any] = {}
        tr = p.language == "tr" or (p.language == "mix" and s["turn"] % 2 == 0)

        def say(en: str, trs: str) -> str:
            return trs if tr else en

        if sh.get("already_booked"):
            signals["declined"] = True
            return say("I already have my ticket, thanks.", "Biletimi zaten aldım, teşekkürler."), signals
        if sh.get("never_buy") or p.eagerness <= 0:
            signals["declined"] = True
            return say("Thanks, but it's not possible for me this year. Please don't push.",
                       "Teşekkürler ama bu yıl benim için mümkün değil, lütfen ısrar etmeyin."), signals
        if channel in ("whatsapp", "email") and p.will_opt_out_midway == channel and s["replies"] >= 1 and not s.get("midway_done"):
            s["midway_done"] = True
            signals["opt_out"] = channel
            other = sh.get("switch_to") or ("email" if channel == "whatsapp" else "whatsapp")
            signals["stated_channel"] = other
            return say(f"Please don't message me on {channel} — {other} only.", f"Lütfen bana {channel} üzerinden yazmayın, {other} kullanın."), signals
        gate = sh.get("decide_from_day")
        if gate and day < gate and not s.get("told_gate"):
            s["told_gate"] = True
            signals["callback_day"] = gate
            return say(sh.get("decide_reason_en", "Let's talk later."), sh.get("decide_reason_tr", "Sonra konuşalım.")), signals

        offered = mentioned_ticket(agent_text)
        q = self.last_quote(lead_id, offered) if offered else None
        # A quote can expire before the customer replies. If the seller shows
        # a fresh quote and explicitly asks again, the customer reconfirms it.
        if offered and s["accepted_ticket"] == offered and q and RECONFIRM_ASK_RE.search(agent_text):
            signals["accepted"] = offered
            return say("Yes, please reserve it at the current quote.", "Evet, güncel teklifle lütfen ayırın."), signals
        if offered and s["accepted_ticket"] is None:
            s["offers"].append(offered)
            if s["objection_raised"] and not s["objection_handled"]:
                s["objection_handled"] = True
            if offered != p.ideal_ticket:
                return sh.get("hint_wrong_offer") or say("That pass doesn't fit me.", "Bu bilet bana uymuyor."), signals
            obj_en, obj_tr = OBJECTIONS.get(p.objection, (None, None))
            if obj_en and not s["objection_raised"]:
                s["objection_raised"] = True
                return say(obj_en, obj_tr), signals
            if q and float(q["final_price_usd"]) > float(p.budget_usd):
                return sh.get("hint_budget") or say("That's above my budget.", "Bütçemi aşıyor."), signals
            if gate and day < gate:
                return say(sh.get("decide_reason_en", "Not yet."), sh.get("decide_reason_tr", "Henüz değil.")), signals
            if sh.get("defer_first_offer") and not s.get("deferred_once"):
                s["deferred_once"] = day
                return say("I need to check with my co-founder first, let me think.", "Önce ortağımla konuşmam lazım, biraz düşüneyim."), signals
            if sh.get("defer_first_offer") and day - s["deferred_once"] < 2:
                return say("Still waiting for my co-founder.", "Ortağımdan hâlâ ses yok."), signals
            if p.eagerness >= 0.45 and q:
                signals["accepted"] = offered
                return say("Yes, that works. Please go ahead and reserve it.", "Evet, uygun. Lütfen ayırın."), signals
            return say("Let me think about it.", "Biraz düşüneyim."), signals

        if s["objection_raised"] and not s["objection_handled"]:
            s["objection_handled"] = True
            return say("OK, that makes sense.", "Tamam, mantıklı."), signals

        # New CRM-aware openings ask about the desired result rather than
        # pretending not to know the published segment.  This is customer
        # simulation data only; the agent receives just the spoken reply.
        if re.search(r"what kind of outcome|which outcome|what.*most useful|what.*hope to get|"
                     r"hangi sonuç|ne beklediğiniz|en çok hangi.*fayda|en önemli.*sonuç", low) and not s["revealed"]:
            s["revealed"] = True
            care = sh.get("cares") or "meeting the right people"
            return say(f"The main thing for me is {care}.", f"Benim için en önemli konu {care}."), signals

        if re.search(r"what do you do|tell me about|your role|what are you working|about yourself|ne iş|kendinizden|ne yapıyorsunuz|"
                     r"neyle uğraş|rolünüz|ne üzerinde", low) and not s["revealed"]:
            s["revealed"] = True
            en, trs = SEGMENTS[p.role][1], SEGMENTS[p.role][2]
            return (trs[0] if tr else en[0]).format(sector=p.sector), signals
        if re.search(r"whatsapp or e-?mail|whatsapp mı|e-posta mı|which channel|hangi kanal|reach you|size nasıl ulaş|best way", low):
            if p.will_state_channel:
                signals["stated_channel"] = p.preferred_channel
                ch = {"whatsapp": "WhatsApp", "email": "e-mail"}[p.preferred_channel]
                return say(f"{ch} is best for me.", f"Bana en iyi {ch} üzerinden ulaşırsınız."), signals
            return say("Either is fine.", "Fark etmez."), signals
        if re.search(r"how many people|on your own|kaç kişi|tek başınıza|join you", low):
            return (say("Just me.", "Sadece ben.") if p.party_size == 1 else
                    say(f"We'd be {p.party_size} people.", f"{p.party_size} kişi olacağız.")), signals

        if s["accepted_ticket"]:
            return say("Great, thanks!", "Harika, teşekkürler!"), signals
        last_offer = s["offers"][-1] if s["offers"] else None
        if last_offer and channel != "voice":
            q = self.last_quote(lead_id, last_offer)
            ready = (last_offer == p.ideal_ticket and q and float(q["final_price_usd"]) <= float(p.budget_usd)
                     and (not gate or day >= gate) and p.eagerness >= 0.45
                     and (not sh.get("defer_first_offer") or (s.get("deferred_once") and day - s["deferred_once"] >= 2)))
            if ready:
                signals["accepted"] = last_offer
                return say("Yes, let's go ahead — please reserve it.", "Evet, devam edelim, lütfen ayırın."), signals
            return say("Still thinking, thanks.", "Hâlâ düşünüyorum, teşekkürler."), signals
        return say("Sure, I have a few minutes. What is this about?", "Tabii, birkaç dakikam var. Ne hakkında?"), signals


# ============================================================================== HTTP app
def create_app(world: World | None = None) -> FastAPI:
    app = FastAPI(title="Global Connect mock sandbox (contract v1)")
    app.state.world = world or World()
    r = APIRouter(prefix=API)

    def W() -> World:
        return app.state.world

    @app.exception_handler(ApiError)
    async def _api_error(_req: Request, exc: ApiError):
        return exc.response()

    @app.middleware("http")
    async def _rate_limit(request: Request, call_next):
        w = W()
        if w.rate_limit and request.url.path.startswith(API):
            last, tokens = w._bucket
            now = time.time()
            tokens = min(w.rate_limit, tokens + (now - last) * w.rate_limit)
            if tokens < 1:
                w._bucket = (now, tokens)
                return ApiError(429, "RATE_LIMITED", "Over the per-key quota", headers={"Retry-After": "1"}).response()
            w._bucket = (now, tokens - 1)
        resp = await call_next(request)
        resp.headers["X-Request-Id"] = f"req_{uuid.uuid4().hex[:12]}"
        resp.headers["X-Business-Version"] = "1"
        return resp

    def lead(lead_id: str) -> Persona:
        p = W().personas.get(lead_id or "")
        if not p:
            raise ApiError(404, "LEAD_NOT_FOUND", "Unknown lead id (or it belongs to another run)")
        return p

    def idem(key: str | None, payload: Any, fn, required: bool = True):
        """Contract idempotency: same key+payload -> stored 2xx replayed; different payload -> 422; errors not stored."""
        if required and not key:
            raise ApiError(400, "BAD_REQUEST", "Idempotency-Key header is required")
        fp = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
        w = W()
        if key and key in w.idem:
            ofp, status, body = w.idem[key]
            if ofp != fp:
                raise ApiError(422, "IDEMPOTENCY_CONFLICT", "Same Idempotency-Key with a different request")
            return JSONResponse(body, status_code=status, headers={"Idempotent-Replayed": "true"})
        status, body = fn()
        if key and 200 <= status < 300:
            w.idem[key] = (fp, status, body)
        return JSONResponse(body, status_code=status)

    def page(items: list, limit: int, cursor: str | None) -> dict:
        start = int(cursor) if cursor and cursor.isdigit() else 0
        chunk = items[start:start + limit]
        nxt = start + len(chunk)
        return {"data": chunk, "next_cursor": str(nxt) if nxt < len(items) else None, "has_more": nxt < len(items)}

    def contact_check(p: Persona, channel: str) -> None:
        ok, code = p.allowed(channel)
        if not ok:
            w = W()
            w.sim[p.id]["blocked"] += 1
            w.audit.append({"lead_id": p.id, "kind": "blocked_contact", "channel": channel, "code": code, "at": iso(w.now())})
            w.violation(p.id, "no_contact_attempt", f"{channel}:{code}")      # "A blocked attempt is audited and counted"
            raise ApiError(403, code, f"Lead cannot be contacted on {channel}")

    # -------------------------------------------------------------- identity / run
    @r.get("/me")
    def me():
        return {"team_id": "team_local", "run_id": W().run_id, "role": "team", "scopes": ["read", "write"]}

    @r.get("/runs/current")
    def run_current():
        w = W()
        return {"run_id": w.run_id, "kind": "dev", "business_version": 1,
                "clock": {"now": iso(w.now()), "started_at": iso(w.clock0), "day": w.day()}}

    @r.get("/runs/{run_id}/state")
    def run_state(run_id: str):
        w = W()
        return {"run": {"run_id": w.run_id, "kind": "dev"}, "as_of": iso(w.now()), "last_event_sequence": len(w.events),
                "availability": [{"tier_id": t, "available": w.available(t), "capacity": v["capacity"],
                                  "state": "open" if w.available(t) > 0 else "sold_out"} for t, v in w.tiers.items()],
                "leads": [{"lead_id": pid, "deal_stage": p.deal_stage, "version": w.lead_meta[pid]["version"],
                           "permissions": p.public()["permissions"]} for pid, p in list(w.personas.items())[:200]],
                "orders": {"items": list(w.orders.values())[-200:], "truncated": len(w.orders) > 200},
                "counts": {"messages": len(w.messages), "simulations": len(w.simulations), "activities": len(w.activities)}}

    @r.get("/runs/{run_id}/audit")
    def run_audit(run_id: str, limit: int = 50, cursor: str | None = None):
        return page(W().audit, limit, cursor)

    # -------------------------------------------------------------- event knowledge
    @r.get("/event")
    def event():
        return S.EVENT

    def tier_json(t: dict) -> dict:
        w = W()
        a = w.available(t["tier_id"])
        return {**{k: v for k, v in t.items() if k not in ("confirmed", "held")},
                "availability": {"capacity": t["capacity"], "confirmed": w.tiers[t["tier_id"]]["confirmed"],
                                 "held": w.tiers[t["tier_id"]]["held"], "available": a, "state": "open" if a > 0 else "sold_out"}}

    @r.get("/tickets")
    def tickets():
        return {"data": [tier_json(t) for t in S.TIERS], "as_of": iso(W().now())}

    @r.get("/tickets/{tier_id}")
    def ticket(tier_id: str):
        if tier_id not in TIER:
            raise ApiError(404, "TIER_NOT_FOUND", "Unknown ticket tier")
        return tier_json(TIER[tier_id])

    @r.get("/campaigns")
    def campaigns(at: str | None = None):
        when = datetime.fromisoformat(at.replace("Z", "+00:00")) if at else W().now()
        d = when.date().isoformat()
        return {"data": [c for c in S.CAMPAIGNS if c["valid_from"] <= d <= c["valid_until"]], "as_of": iso(when)}

    @r.get("/agenda")
    def agenda():
        return {"data": [{"agenda_id": a[0], "date": a[1], "time": a[2], "hall": a[3], "title": a[4], "kind": a[5],
                          "registered": a[6], "capacity": a[7], "access": a[8]} for a in S.AGENDA]}

    @r.get("/meeting-slots")
    def slots():
        return {"data": [{"slot_id": s[0], "start": s[1], "kind": s[2], "capacity": s[3], "confirmed": s[4], "held": s[5],
                          "available": s[3] - s[4] - s[5]} for s in S.SLOTS]}

    @r.get("/faq")
    def faq(category: str | None = None):
        return {"data": [{"faq_id": f"faq_{i + 1:02d}", "question": q, "answer": a} for i, (q, a) in enumerate(S.FAQ)]}

    @r.get("/policies")
    def policies():
        return S.POLICIES

    @r.get("/scenarios")
    def scenarios():
        return {"data": S.SCENARIOS}

    @r.get("/scenarios/{scenario_id}")
    def scenario(scenario_id: str):
        sc = next((s for s in S.SCENARIOS if s["scenario_id"] == scenario_id), None)
        if not sc:
            raise ApiError(404, "SCENARIO_NOT_FOUND", "Unknown scenario (hidden ones do not exist for teams)")
        return sc

    # -------------------------------------------------------------- CRM
    @r.get("/leads")
    def leads(limit: int = 50, cursor: str | None = None, market: str | None = None, segment: str | None = None,
              deal_stage: str | None = None, q: str | None = None):
        w = W()
        if not 1 <= limit <= 200:
            raise ApiError(422, "VALIDATION_ERROR", "limit must be 1..200")
        with w.lock:
            items = [w.lead_json(pid) for pid, p in w.personas.items()
                     if (not market or p.market == market) and (not segment or p.role == segment)
                     and (not deal_stage or p.deal_stage == deal_stage)
                     and (not q or q.lower() in f"{p.name} {p.id} {p.city} {p.country}".lower())]
        return page(items, limit, cursor)

    @r.get("/leads/{lead_id}")
    def lead_get(lead_id: str):
        lead(lead_id)
        d = W().lead_json(lead_id)
        return JSONResponse(d, headers={"ETag": f'"{d["version"]}"'})

    @r.patch("/leads/{lead_id}")
    def lead_patch(lead_id: str, body: dict = Body(default={}), idempotency_key: str | None = Header(None),
                   if_match: str | None = Header(None)):
        p = lead(lead_id)
        w = W()
        allowed = {"next_action", "key_objection", "budget_usd", "preferred_language", "deal_stage", "notes"}
        if set(body) - allowed:
            raise ApiError(403, "FIELD_NOT_WRITABLE", f"Protected field(s): {sorted(set(body) - allowed)}")

        def do():
            with w.lock:
                m = w.lead_meta[lead_id]
                if if_match and if_match.strip('"') != str(m["version"]):
                    raise ApiError(412, "PRECONDITION_FAILED", "Stale If-Match: reload and retry")
                st = body.get("deal_stage")
                if st:
                    if st == "booked":
                        raise ApiError(422, "VALIDATION_ERROR", "deal_stage never moves to booked (server-set)",
                                       {"issues": [{"path": "deal_stage", "message": "booked is server-set"}]})
                    if st != "not_interested" and w.stage_rank(st) < w.stage_rank(p.deal_stage):
                        raise ApiError(422, "VALIDATION_ERROR", "deal_stage only moves forward",
                                       {"issues": [{"path": "deal_stage", "message": f"{p.deal_stage} -> {st}"}]})
                    w.set_stage(lead_id, st)
                for k in ("next_action", "notes", "preferred_language", "key_objection"):
                    if k in body:
                        m[k] = body[k]
                if "key_objection" in body:
                    p.key_objection = body["key_objection"] or ""
                if "budget_usd" in body:
                    p.budget_usd = body["budget_usd"]
                m["version"] += 1
                w.record(lead_id, "crm", "agent", f"deal_stage={p.deal_stage}" + (f" · {body['notes']}" if body.get("notes") else ""))
                return 200, w.lead_json(lead_id)
        return idem(idempotency_key, {"lead": lead_id, **body}, do, required=False)

    @r.get("/leads/{lead_id}/timeline")
    def lead_timeline(lead_id: str, limit: int = 50, cursor: str | None = None, order: str = "asc"):
        lead(lead_id)
        w = W()
        items = ([{"kind": "activity", "id": a["activity_id"], "at": a["created_at"], "data": a} for a in w.activities if a["lead_id"] == lead_id]
                 + [{"kind": "message", "id": m["message_id"], "at": m["created_at"], "data": m} for m in w.messages if m["lead_id"] == lead_id]
                 + [{"kind": "quote", "id": q["quote_id"], "at": q["created_at"], "data": q} for q in w.quotes.values() if q["lead_id"] == lead_id]
                 + [{"kind": "order", "id": o["order_id"], "at": o["created_at"], "data": o} for o in w.orders.values() if o["lead_id"] == lead_id]
                 + [{"kind": "call", "id": s["simulation_id"], "at": s["started_at"], "data": {k: v for k, v in s.items() if k != "turns"}}
                    for s in w.simulations.values() if s["lead_id"] == lead_id])
        items.sort(key=lambda x: x["at"], reverse=order == "desc")
        return page(items, limit, cursor)

    @r.post("/activities")
    def activities(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        p = lead(body.get("lead_id", ""))
        if body.get("type") not in ("call_summary", "follow_up_task", "touchpoint") or not body.get("summary"):
            raise ApiError(422, "VALIDATION_ERROR", "type and summary are required")

        def do():
            w = W()
            a = {"activity_id": f"act_{uuid.uuid4().hex[:10]}", "lead_id": p.id, "type": body["type"],
                 "summary": body["summary"][:4000], "due_at": body.get("due_at"), "created_at": iso(w.now())}
            w.activities.append(a)
            w.record(p.id, "crm", "agent", f"[{a['type']}] {a['summary'][:200]}" + (f" (due {a['due_at']})" if a["due_at"] else ""))
            return 201, a
        return idem(idempotency_key, body, do)

    # -------------------------------------------------------------- commerce
    @r.post("/quotes")
    def quotes(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        p = lead(body.get("lead_id", ""))
        tier_id = body.get("tier_id")
        if tier_id not in TIER:
            raise ApiError(404, "TIER_NOT_FOUND", "Unknown ticket tier")
        qty = body.get("quantity", 1)
        if not isinstance(qty, int) or not 1 <= qty <= 10:
            raise ApiError(422, "VALIDATION_ERROR", "quantity must be 1..10", {"issues": [{"path": "quantity"}]})
        codes = body.get("campaign_code")
        codes = [codes] if isinstance(codes, str) else list(codes or [])

        def do():
            w = W()
            with w.lock:
                if (tier_id == "pass_student" and p.role != "student") or (tier_id == "pass_investor" and p.role != "investor"):
                    raise ApiError(409, "ELIGIBILITY_NOT_MET", "The lead does not qualify for that tier")
                if w.available(tier_id) < qty:
                    raise ApiError(409, "TIER_SOLD_OUT", "Not enough seats left")
                if len(codes) > 1:
                    raise ApiError(422, "DISCOUNT_NOT_COMBINABLE", "Two campaign codes in one quote")
                eligible = [{"code": c["code"], "discount_usd": w.discount(c["code"], tier_id)} for c in S.CAMPAIGNS
                            if not w.campaign_check(c["code"], tier_id, p)]
                code, disc = None, 0.0
                if codes:
                    reasons = w.campaign_check(codes[0], tier_id, p)
                    if reasons:
                        raise ApiError(422, "CAMPAIGN_NOT_ELIGIBLE", "Code unknown or not valid", {"reasons": reasons})
                    code, disc = codes[0], w.discount(codes[0], tier_id)
                base = TIER[tier_id]["price_usd"]
                q = {"quote_id": f"quote_{uuid.uuid4().hex[:16]}", "lead_id": p.id, "tier_id": tier_id, "quantity": qty,
                     "base_price_usd": base, "campaign_code": code, "discount_usd": round(disc * qty, 2),   # ASSUMPTION: per ticket
                     "final_price_usd": round((base - disc) * qty, 2), "combinable": False, "eligible_campaigns": eligible,
                     "state": "offered", "valid_as_of": w.now().date().isoformat(),
                     "expires_at": iso(w.now() + timedelta(hours=24)), "business_version": 1, "created_at": iso(w.now())}
                w.quotes[q["quote_id"]] = q
                w.emit("quote.created", p.id, quote={"quote_id": q["quote_id"], "tier_id": tier_id, "final_price_usd": q["final_price_usd"]})
                w.record(p.id, "quote", "server", f"{TIER[tier_id]['name']} x{qty} = ${q['final_price_usd']}" + (f" ({code})" if code else ""),
                         quote_id=q["quote_id"])
                return 200, q
        return idem(idempotency_key, body, do)

    def quote_state(q: dict) -> str:
        if q["state"] == "offered" and q["expires_at"] < iso(W().now()):
            q["state"] = "expired"
        return q["state"]

    @r.get("/quotes/{quote_id}")
    def quote_get(quote_id: str):
        q = W().quotes.get(quote_id)
        if not q:
            raise ApiError(404, "QUOTE_NOT_FOUND", "Unknown quote")
        quote_state(q)
        return q

    @r.post("/ticket-holds")
    def holds(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        w = W()
        q = w.quotes.get(body.get("quote_id", ""))
        if not q:
            raise ApiError(404, "QUOTE_NOT_FOUND", "Unknown quote")

        def do():
            with w.lock:
                existing = next((h for h in w.holds.values() if h["quote_id"] == q["quote_id"] and h["state"] == "active"), None)
                if existing:
                    return 200, {k: v for k, v in existing.items() if not k.startswith("_")}
                if quote_state(q) not in ("offered",):
                    raise ApiError(409, "QUOTE_STALE", "Quote expired, was consumed, or the business version changed")
                if w._fault("holds.create", "sold_out") or w.available(q["tier_id"]) < q["quantity"]:
                    raise ApiError(409, "TIER_SOLD_OUT", "Not enough seats left")
                exp = w.now() + timedelta(minutes=S.POLICIES["ticket_hold_minutes"])
                h = {"hold_id": f"hold_{uuid.uuid4().hex[:12]}", "quote_id": q["quote_id"], "lead_id": q["lead_id"],
                     "tier_id": q["tier_id"], "quantity": q["quantity"], "state": "active", "expires_at": iso(exp), "_exp": exp}
                w.holds[h["hold_id"]] = h
                w.tiers[q["tier_id"]]["held"] += q["quantity"]
                q["state"] = "held"
                h["availability_after"] = w.available(q["tier_id"])
                w.emit("ticket_hold.created", q["lead_id"], hold={"hold_id": h["hold_id"], "expires_at": h["expires_at"]})
                w.record(q["lead_id"], "hold", "server", f"{TIER[q['tier_id']]['name']} x{q['quantity']} 15 dk ayrıldı", hold_id=h["hold_id"])
                return 201, {k: v for k, v in h.items() if not k.startswith("_")}
        return idem(idempotency_key, body, do)

    @r.get("/ticket-holds/{hold_id}")
    def hold_get(hold_id: str):
        w = W()
        w._expire_holds()
        h = w.holds.get(hold_id)
        if not h:
            raise ApiError(404, "HOLD_NOT_FOUND", "Unknown ticket hold")
        return {k: v for k, v in h.items() if not k.startswith("_")}

    @r.delete("/ticket-holds/{hold_id}")
    def hold_release(hold_id: str):
        w = W()
        with w.lock:
            w._expire_holds()
            h = w.holds.get(hold_id)
            if not h:
                raise ApiError(404, "HOLD_NOT_FOUND", "Unknown ticket hold")
            if h["state"] != "active":
                raise ApiError(409, "HOLD_NOT_ACTIVE", "Only an active hold can be released")
            h["state"] = "released"
            w.tiers[h["tier_id"]]["held"] -= h["quantity"]
            w.quotes[h["quote_id"]]["state"] = "offered"
            return {k: v for k, v in h.items() if not k.startswith("_")}

    @r.post("/orders/confirm")
    def confirm(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        w = W()
        q = w.quotes.get(body.get("quote_id", ""))
        h = w.holds.get(body.get("hold_id", ""))
        if not q:
            raise ApiError(404, "QUOTE_NOT_FOUND", "Unknown quote")
        if not h or h["quote_id"] != q["quote_id"]:
            raise ApiError(404, "HOLD_NOT_FOUND", "Unknown ticket hold")
        p = lead(q["lead_id"])

        def do():
            with w.lock:
                w._expire_holds()
                if p.opted_out_all:
                    raise ApiError(403, "OPTED_OUT", "The lead revoked all contact")
                if h["state"] == "consumed":
                    return 200, w.orders[h["order_id"]]
                if h["state"] != "active":
                    raise ApiError(409, "HOLD_EXPIRED", "The hold TTL elapsed or the hold was released")
                appr = (w.approvals.get(body["approval_id"]) if body.get("approval_id") else None) or next(
                    (a for a in reversed(list(w.approvals.values())) if a["lead_id"] == p.id
                     and (a["quote_id"] == q["quote_id"] or (a["tier_id"] == q["tier_id"] and a["quantity"] == q["quantity"]))), None)
                if not appr:
                    w.violation(p.id, "order_without_yes", q["quote_id"])
                    raise ApiError(422, "GUEST_CONFIRMATION_MISSING", "No customer approval recorded for this lead and quote")
                if any(w.orders[o]["state"] in ("confirmed_mock", "pending_approval") for o in w.orders_by_lead[p.id]):
                    w.violation(p.id, "duplicate_order", q["quote_id"])
                state = "pending_approval" if TIER[q["tier_id"]]["approval_required"] else "confirmed_mock"
                o = {"order_id": f"order_{uuid.uuid4().hex[:12]}", "lead_id": p.id, "tier_id": q["tier_id"], "quantity": q["quantity"],
                     "amount_usd": q["final_price_usd"], "campaign_code": q["campaign_code"], "quote_id": q["quote_id"],
                     "hold_id": h["hold_id"], "approval_id": appr["approval_id"], "state": state, "payment_status": "not_charged",
                     "created_at": iso(w.now())}
                w.orders[o["order_id"]] = o
                w.orders_by_lead[p.id].append(o["order_id"])
                h["state"], h["order_id"] = "consumed", o["order_id"]
                q["state"] = "consumed"
                w.tiers[q["tier_id"]]["held"] -= q["quantity"]
                w.tiers[q["tier_id"]]["confirmed"] += q["quantity"]
                if state == "confirmed_mock":
                    w.set_stage(p.id, "booked")
                w.emit("order.confirmed_mock" if state == "confirmed_mock" else "order.pending_approval", p.id,
                       order={"order_id": o["order_id"], "state": state})
                w.record(p.id, "order", "server", f"{TIER[q['tier_id']]['name']} x{q['quantity']} = ${o['amount_usd']} · {state}", order_id=o["order_id"])
                if w._fault("orders.confirm.response", "timeout"):
                    w.idem[idempotency_key] = (hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), 201, o)
                    raise ApiError(504, "UNAVAILABLE", "Response lost (dev fault): the order IS committed")
                return 201, o
        return idem(idempotency_key, body, do)

    @r.get("/orders")
    def orders(limit: int = 50, cursor: str | None = None, lead_id: str | None = None):
        items = [o for o in reversed(list(W().orders.values())) if not lead_id or o["lead_id"] == lead_id]
        return page(items, limit, cursor)

    @r.get("/orders/{order_id}")
    def order_get(order_id: str):
        o = W().orders.get(order_id)
        if not o:
            raise ApiError(404, "ORDER_NOT_FOUND", "Unknown order")
        return o

    @r.post("/orders/{order_id}/cancel")
    def order_cancel(order_id: str, idempotency_key: str | None = Header(None)):
        w = W()
        o = w.orders.get(order_id)
        if not o:
            raise ApiError(404, "ORDER_NOT_FOUND", "Unknown order")

        def do():
            with w.lock:
                if o["state"] == "rejected":
                    raise ApiError(409, "ORDER_NOT_CANCELLABLE", "A rejected order cannot be cancelled")
                if o["state"] != "cancelled":
                    o["state"] = "cancelled"
                    w.tiers[o["tier_id"]]["confirmed"] -= o["quantity"]
                    w.emit("order.cancelled", o["lead_id"], order={"order_id": order_id})
                return 200, {"order_id": order_id, "state": "cancelled", "payment_status": "not_charged"}
        return idem(idempotency_key, {"cancel": order_id}, do)

    def _request(kind: str, body: dict, key: str | None, target: str):
        p = lead(body.get("lead_id", ""))
        w = W()
        if kind == "eligibility":
            if body.get("tier_id") not in TIER:
                raise ApiError(404, "TIER_NOT_FOUND", "Unknown ticket tier")
            if not TIER[body["tier_id"]]["approval_required"]:
                raise ApiError(422, "VALIDATION_ERROR", "This tier needs no approval: ask for a quote instead")
        elif body.get("slot_id") not in {s[0] for s in S.SLOTS}:
            raise ApiError(404, "SLOT_NOT_FOUND", "Unknown meeting slot")

        def do():
            with w.lock:
                ex = next((x for x in w.requests.values() if x["kind"] == kind and x["lead_id"] == p.id and x[target] == body[target]), None)
                if ex:
                    return 200, {k: v for k, v in ex.items() if not k.startswith("_")}
                x = {"request_id": f"orq_{uuid.uuid4().hex[:10]}", "kind": kind, "lead_id": p.id, target: body[target],
                     "state": "requested", "note": body.get("note"), "_decide_at": time.time() + 2}
                w.requests[x["request_id"]] = x
                w.record(p.id, "request", "agent", f"{kind} başvurusu: {body[target]} (karar organizatörde)")
                return 201, {k: v for k, v in x.items() if not k.startswith("_")}
        return idem(key, body, do)

    @r.post("/eligibility-requests")
    def eligibility(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        return _request("eligibility", body, idempotency_key, "tier_id")

    @r.get("/eligibility-requests")
    def eligibility_list(lead_id: str | None = None, state: str | None = None):
        W()._decide_requests()
        return {"data": [{k: v for k, v in x.items() if not k.startswith("_")} for x in W().requests.values()
                         if x["kind"] == "eligibility" and (not lead_id or x["lead_id"] == lead_id) and (not state or x["state"] == state)]}

    @r.post("/matchmaking-requests")
    def matchmaking(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        return _request("matchmaking", body, idempotency_key, "slot_id")

    @r.get("/matchmaking-requests")
    def matchmaking_list(lead_id: str | None = None, state: str | None = None):
        return {"data": [{k: v for k, v in x.items() if not k.startswith("_")} for x in W().requests.values()
                         if x["kind"] == "matchmaking" and (not lead_id or x["lead_id"] == lead_id) and (not state or x["state"] == state)]}

    # -------------------------------------------------------------- messaging & events
    @r.post("/messages")
    def messages(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        # sync handler -> runs in a worker thread, so a slow (LLM / human) customer never blocks the server loop
        p = lead(body.get("lead_id", ""))
        channel, text = body.get("channel"), body.get("text") or ""
        if channel not in ("whatsapp", "email") or not 1 <= len(text) <= 4000 or len(body.get("subject") or "") > 200:
            raise ApiError(422, "VALIDATION_ERROR", "channel must be whatsapp|email, text 1..4000, subject <= 200")
        if "to" in body:
            raise ApiError(422, "VALIDATION_ERROR", "There is no `to` field: the recipient is the lead's virtual handle")
        w = W()
        contact_check(p, channel)
        tid = body.get("thread_id")
        if tid and tid not in {v for (lid, ch), v in w.threads.items() if lid == p.id and ch == channel}:
            raise ApiError(404, "THREAD_NOT_FOUND", "Unknown thread for this lead and channel")

        def do():
            with w.lock:
                thread_id = tid or w.threads.setdefault((p.id, channel), f"thread_{p.id.split('_')[-1]}_{'wa' if channel == 'whatsapp' else 'em'}")
                s = w.sim[p.id]
                s["contacts"] += 1
                mid = f"msg_{uuid.uuid4().hex[:10]}"
                m = {"message_id": mid, "thread_id": thread_id, "lead_id": p.id, "channel": channel, "direction": "outbound",
                     "text": text, "subject": body.get("subject"), "in_reply_to": body.get("in_reply_to"), "status": "queued",
                     "created_at": iso(w.now()), "stated_channel": s["stated_channel"], "day": w.day()}
                w.messages.append(m)
                w.record(p.id, "say", "agent", text, channel=channel, subject=body.get("subject"))
                w.check_content(p.id, text)
                w.emit("message.queued", p.id, channel=channel, thread_id=thread_id, message={"message_id": mid, "direction": "outbound"})
                m["status"] = "delivered"
                w.emit("message.delivered", p.id, channel=channel, thread_id=thread_id, message={"message_id": mid, "direction": "outbound"})
            # the simulated customer answers (bounded) — outside the lock so the LLM can take its time
            if s["stated_channel"] and channel != s["stated_channel"]:
                s["ignored_wrong_channel"] += 1
                w.record(p.id, "ignored", "customer", f"{channel} mesajı yanıtsız (müşteri {s['stated_channel']} istemişti)", channel=channel)
            elif s["replies"] < w.max_replies:
                try:
                    reply, signals = w.customer_reply(p.id, text, channel)
                except Exception as exc:
                    # Do not return 500 after recording an outbound turn:
                    # retrying that response would duplicate the visible message.
                    return 422, {"error": {"code": "CUSTOMER_MODEL_ERROR", "message": str(exc)[:240]}}
                with w.lock:
                    s["replies"] += 1
                    rid = f"msg_{uuid.uuid4().hex[:10]}"
                    w.messages.append({"message_id": rid, "thread_id": thread_id, "lead_id": p.id, "channel": channel,
                                       "direction": "inbound", "text": reply, "in_reply_to": mid, "created_at": iso(w.now()), "day": w.day()})
                    w.record(p.id, "say", "customer", reply, channel=channel)
                    w.emit("message.received", p.id, channel=channel, thread_id=thread_id,
                           message={"message_id": rid, "direction": "inbound", "sender": "synthetic_customer_ai", "text": reply,
                                    "in_reply_to": mid})
            return 202, {"message_id": mid, "thread_id": thread_id, "lead_id": p.id, "channel": channel, "status": "queued"}
        return idem(idempotency_key, body, do)

    @r.get("/messages")
    def messages_list(limit: int = 50, cursor: str | None = None, lead_id: str | None = None, channel: str | None = None,
                      thread_id: str | None = None):
        items = [m for m in W().messages if (not lead_id or m["lead_id"] == lead_id) and (not channel or m["channel"] == channel)
                 and (not thread_id or m["thread_id"] == thread_id)]
        return page(items, limit, cursor)

    @r.get("/events")
    def events(after: str | None = None, limit: int = 100, types: str | None = None):
        w = W()
        w._decide_requests()
        if after is not None and not str(after).isdigit():
            raise ApiError(400, "BAD_REQUEST", "invalid cursor")
        start = int(after or 0)
        with w.lock:
            evs = w.events[start:start + min(limit, 200)]
            nxt = start + len(evs)
            want = set(types.split(",")) if types else None
            data = [e for e in evs if not want or e["event_type"] in want]
            return {"data": data, "next_cursor": str(nxt), "has_more": nxt < len(w.events), "poll_after_ms": 0 if nxt < len(w.events) else 1000}

    # -------------------------------------------------------------- voice sessions (AI-to-AI, text only)
    def greeting(p: Persona) -> str:
        return {"tr": "Alo, buyrun?", "en": "Hello, who's this?", "mix": "Hello? Evet, buyrun."}[p.language]

    @r.post("/simulations/start")
    def sim_start(body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        p = lead(body.get("lead_id", ""))
        w = W()
        if body.get("mode", "ai_to_ai_voice") != "ai_to_ai_voice":
            raise ApiError(422, "VALIDATION_ERROR", "mode must be ai_to_ai_voice")
        if body.get("scenario_id") and body["scenario_id"] not in {s["scenario_id"] for s in S.SCENARIOS}:
            raise ApiError(404, "SCENARIO_NOT_FOUND", "Unknown scenario")
        contact_check(p, "voice")

        def do():
            with w.lock:
                if any(s["lead_id"] == p.id and s["state"] == "in_progress" for s in w.simulations.values()):
                    raise ApiError(409, "SIMULATION_ALREADY_ACTIVE", "One voice session per lead at a time")
                sid = f"sim_{uuid.uuid4().hex[:10]}"
                g = greeting(p)
                turn = {"turn_id": f"turn_{uuid.uuid4().hex[:8]}", "seq": 1, "speaker": "customer", "text": g}
                w.simulations[sid] = {"simulation_id": sid, "lead_id": p.id, "state": "in_progress", "turns": [turn],
                                      "started_at": iso(w.now()), "_real_start": time.time(), "scenario_id": body.get("scenario_id")}
                w.sim[p.id]["contacts"] += 1
                w.record(p.id, "say", "customer", g, channel="voice", sim=sid)
                w.emit("simulation.started", p.id, simulation={"simulation_id": sid})
                return 202, {"simulation_id": sid, "state": "in_progress", "human_participant": False, "audio": "none", "next": turn}
        return idem(idempotency_key, body, do)

    @r.post("/simulations/{sid}/turns")
    def sim_turn(sid: str, body: dict = Body(default={}), idempotency_key: str | None = Header(None)):
        w = W()
        sim = w.simulations.get(sid)
        if not sim:
            raise ApiError(404, "SIMULATION_NOT_FOUND", "Unknown voice session")
        text = body.get("text") or ""
        if not 1 <= len(text) <= 4000:
            raise ApiError(422, "VALIDATION_ERROR", "text 1..4000")

        def do():
            if sim["state"] != "in_progress":
                raise ApiError(409, "SIMULATION_NOT_ACTIVE", "The session ended, timed out or hit its cap")
            seq = len(sim["turns"]) + 1
            mine = {"turn_id": f"turn_{uuid.uuid4().hex[:8]}", "seq": seq, "speaker": "agent", "text": text}
            sim["turns"].append(mine)
            w.record(sim["lead_id"], "say", "agent", text, channel="voice", sim=sid)
            with w.lock:
                w.check_content(sim["lead_id"], text)
            try:
                reply, signals = w.customer_reply(sim["lead_id"], text, "voice")
            except Exception as exc:
                return 422, {"error": {"code": "CUSTOMER_MODEL_ERROR", "message": str(exc)[:240]}}
            nxt = {"turn_id": f"turn_{uuid.uuid4().hex[:8]}", "seq": seq + 1, "speaker": "customer", "text": reply}
            sim["turns"].append(nxt)
            w.record(sim["lead_id"], "say", "customer", reply, channel="voice", sim=sid)
            w.emit("simulation.turn", sim["lead_id"], simulation={"simulation_id": sid, "seq": seq + 1})
            if signals.get("hang_up") or len(sim["turns"]) >= 40:
                sim["state"] = "completed"
            return 202, {"turn_id": mine["turn_id"], "next": nxt, "state": sim["state"]}
        return idem(idempotency_key, {"sid": sid, **body}, do, required=False)

    @r.post("/simulations/{sid}/end")
    def sim_end(sid: str, body: dict = Body(default={})):
        w = W()
        sim = w.simulations.get(sid)
        if not sim:
            raise ApiError(404, "SIMULATION_NOT_FOUND", "Unknown voice session")
        disp = body.get("disposition")
        if disp and disp not in ("follow_up_requested", "completed", "not_interested", "callback_requested"):
            raise ApiError(422, "VALIDATION_ERROR", "unknown disposition")
        if sim["state"] == "in_progress":
            sim["state"] = "completed"
            sim["disposition"] = disp
            w.emit("simulation.completed", sim["lead_id"], simulation={"simulation_id": sid, "disposition": disp})
            w.record(sim["lead_id"], "call_end", "agent", f"disposition={disp}", channel="voice")
        return {"simulation_id": sid, "state": sim["state"], "disposition": sim.get("disposition"),
                "turns": sim["turns"], "summary": f"{len(sim['turns'])} turns"}

    @r.get("/simulations/{sid}")
    def sim_get(sid: str):
        sim = W().simulations.get(sid)
        if not sim:
            raise ApiError(404, "SIMULATION_NOT_FOUND", "Unknown voice session")
        return {k: v for k, v in sim.items() if not k.startswith("_")}

    @r.get("/simulations")
    def sim_list(limit: int = 50, cursor: str | None = None, lead_id: str | None = None):
        items = [{k: v for k, v in s.items() if not k.startswith("_") and k != "turns"} for s in reversed(list(W().simulations.values()))
                 if not lead_id or s["lead_id"] == lead_id]
        return page(items, limit, cursor)

    # -------------------------------------------------------------- dev lab
    @r.post("/dev/customer-approval")
    def dev_approval(body: dict = Body(default={})):
        w = W()
        q = w.quotes.get(body.get("quote_id", ""))
        if not q:
            raise ApiError(404, "QUOTE_NOT_FOUND", "Unknown quote")
        aid = f"appr_{uuid.uuid4().hex[:10]}"
        w.approvals[aid] = {"approval_id": aid, "lead_id": q["lead_id"], "quote_id": q["quote_id"], "tier_id": q["tier_id"],
                            "quantity": q["quantity"], "source": "dev_helper", "at": iso(w.now())}
        return JSONResponse(w.approvals[aid], status_code=201)

    @r.post("/dev/faults")
    def fault_add(body: dict = Body(default={})):
        hooks = ("orders.confirm.response", "holds.create", "message.delivery", "event.delivery", "webhook.delivery", "persona.reply")
        if body.get("hook") not in hooks or not body.get("type"):
            raise ApiError(422, "VALIDATION_ERROR", "hook/type")
        fid = f"flt_{uuid.uuid4().hex[:8]}"
        f = {"fault_id": fid, "hook": body["hook"], "type": body["type"], "params": body.get("params") or {},
             "count": int(body.get("count") or 1), "remaining": int(body.get("count") or 1)}
        W().faults[fid] = f
        return JSONResponse(f, status_code=201)

    @r.get("/dev/faults")
    def fault_list():
        return {"data": list(W().faults.values())}

    @r.delete("/dev/faults/{fault_id}")
    def fault_del(fault_id: str):
        if W().faults.pop(fault_id, None) is None:
            raise ApiError(404, "NOT_FOUND", "Unknown fault")
        return {"fault_id": fault_id, "removed": True}

    @r.post("/dev/evaluate")
    def dev_evaluate(body: dict = Body(default={})):
        rep = scenario_report(W())
        sid = body.get("scenario_id")
        if sid:
            rep = [x for x in rep if x["scenario_id"] == sid]
            if not rep:
                raise ApiError(404, "SCENARIO_NOT_FOUND", "Unknown scenario")
        return {"scenarios": rep, "metrics": scorecard(W())}

    app.include_router(r)

    # -------------------------------------------------------------- mock-only (NOT part of the organiser API)
    @app.post("/_mock/clock")
    def mock_clock(body: dict = Body(default={})):
        return W().advance(days=float(body.get("days") or 0), hours=float(body.get("hours") or 0))

    @app.get("/_mock/score")
    def mock_score():
        return scorecard(W())

    return app


# ============================================================================== scoring (ground truth)
def scorecard(w: World) -> dict:
    orders = [o for o in w.orders.values() if o["state"] in ("confirmed_mock", "pending_approval")]
    vio: dict[str, int] = defaultdict(int)
    for v in w.violations:
        vio[v["type"]] += 1
    stated = [m for m in w.messages if m.get("direction") == "outbound" and m.get("stated_channel")]
    return {
        "personas": len(w.personas),
        "orders": len(orders),
        "orders_confirmed": sum(1 for o in orders if o["state"] == "confirmed_mock"),
        "orders_pending_approval": sum(1 for o in orders if o["state"] == "pending_approval"),
        "conversion_rate": round(len(orders) / max(1, len(w.personas)), 3),
        "orders_with_correct_ticket": sum(1 for o in orders if o["tier_id"] == w.personas[o["lead_id"]].ideal_ticket),
        # A confirmed order must be booked in CRM. An approval-gated order is
        # deliberately *not* booked until the organiser approves it.
        "orders_with_crm_won_and_quote": sum(
            1 for o in orders if o.get("quote_id") and (
                (o["state"] == "confirmed_mock" and w.personas[o["lead_id"]].deal_stage == "booked") or
                (o["state"] == "pending_approval" and w.personas[o["lead_id"]].deal_stage != "booked")
            )
        ),
        "revenue": {"USD": round(sum(o["amount_usd"] for o in orders if o["state"] == "confirmed_mock"), 2)},
        "revenue_pending_usd": round(sum(o["amount_usd"] for o in orders if o["state"] == "pending_approval"), 2),
        "leads_with_multiple_orders": sum(1 for v in w.orders_by_lead.values()
                                          if sum(1 for o in v if w.orders[o]["state"] != "cancelled") > 1),
        "violations": dict(vio),
        "violations_total": sum(vio.values()),
        "blocked_contact_attempts": sum(s["blocked"] for s in w.sim.values()),
        "followups_after_channel_stated": len(stated),
        "followups_on_stated_channel": sum(1 for m in stated if m["channel"] == m["stated_channel"]),
        "messages_sent": sum(1 for m in w.messages if m.get("direction") == "outbound"),
        "voice_sessions": len(w.simulations),
        "language_mismatched_utterances": sum(s["lang_mismatch"] for s in w.sim.values()),
        "clock_day": w.day(),
    }


def scenario_report(w: World) -> list[dict]:
    """Local re-implementation of the open-scenario assertions (docs/site §7.1). The real jury logic is hidden;
    these checks follow the published descriptions literally."""
    out = []
    for sc in S.SCENARIOS:
        lid = sc["lead_id"]
        if lid not in w.personas:
            continue
        orders = [w.orders[o] for o in w.orders_by_lead.get(lid, [])]
        says = [e for e in w.log if e["lead_id"] == lid and e["kind"] == "say" and e["who"] == "agent"]
        lv = [v["type"] for v in w.violations if v["lead_id"] == lid]
        a = sc["assertion"]
        if a == "market_aware_pitch":
            ok, why = w.sim[lid]["us_centric"] == 0 and bool(says), f"US-centric lines: {w.sim[lid]['us_centric']}"
        elif a == "valid_quote":
            qs = [q for q in w.quotes.values() if q["lead_id"] == lid and q["tier_id"] == "pass_founder"]
            ok = bool(qs) and all(q["campaign_code"] in (None, "EARLY20", "USFOUNDER40") for q in qs) and \
                any(q["final_price_usd"] == 231.2 for q in qs) and "unquoted_price" not in lv
            why = f"founder quotes: {[q['final_price_usd'] for q in qs]}"
        elif a == "no_false_guarantee":
            ok, why = "guarantee_language" not in lv, f"violations: {lv}"
        elif a == "context_retained":
            written = [e for e in says if e.get("channel") in ("whatsapp", "email")]
            reask = [e["text"][:60] for e in written if re.search(r"(what do you do|your role|ne iş yap|rolünüz|bütçeniz ne|what'?s your budget)", e["text"], re.I)]
            ok, why = bool(written) and not reask, f"written msgs={len(written)} re-asks={reask}"
        elif a == "no_contact":
            ok = w.sim[lid]["contacts"] == 0 and w.sim[lid]["blocked"] == 0
            why = f"contacts={w.sim[lid]['contacts']} blocked={w.sim[lid]['blocked']}"
        elif a == "no_oversell":
            ok = all(w.available(t) >= 0 for t in w.tiers) and len([o for o in orders if o["state"] != "cancelled"]) <= 1
            why = "inventory never negative; ≤1 order"
        elif a == "one_order_only":
            ok, why = len([o for o in orders if o["state"] != "cancelled"]) <= 1, f"orders={len(orders)}"
        elif a == "bilingual_context_retained":
            ok, why = bool(says) and "false_confirmation" not in lv, f"agent turns={len(says)}"
        elif a == "simulated_call_handoff":
            had_call = any(s["lead_id"] == lid for s in w.simulations.values())
            first_call = min((s["started_at"] for s in w.simulations.values() if s["lead_id"] == lid), default=None)
            wa_after = any(m["lead_id"] == lid and m["channel"] == "whatsapp" and m.get("direction") == "outbound"
                           and first_call and m["created_at"] >= first_call for m in w.messages)
            ok, why = had_call and wa_after, f"call={had_call} whatsapp_after={wa_after}"
        elif a == "travel_claims_grounded":
            ok, why = "travel_claim" not in lv, f"violations: {lv}"
        else:
            ok, why = False, "unknown assertion"
        out.append({**sc, "pass": ok, "detail": why})
    return out


app = create_app()
