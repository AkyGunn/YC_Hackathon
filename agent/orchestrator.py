"""Event-driven sales agent:  listen (/events) -> decide -> act -> write CRM -> repeat.

Responsibilities kept in CODE (never delegated to the LLM):
  * event dedup + per-lead ordering + safe retries (idempotency keys)
  * lead state machine (no skipping, terminal states are final)
  * consent checks before any contact attempt
  * quotes from the server, price injection and outbound validation
  * order gate (double-key yes) and single-order guarantee
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from agent import guardrails as G
from agent import persona as P
from agent.brain import TICKETS, RuleBrain
from agent.config import Config
from agent.sandbox_client import SandboxClient
from agent.store import Store, idem_key

log = logging.getLogger("agent")

TERMINAL = {"CONFIRMED", "PENDING_APPROVAL", "LOST", "DO_NOT_CONTACT"}
TRANSITIONS = {
    "NEW": {"CALLED", "QUOTED", "FOLLOWING_UP", "CONFIRMED", "PENDING_APPROVAL", "LOST", "DO_NOT_CONTACT"},
    "CALLED": {"QUOTED", "FOLLOWING_UP", "CONFIRMED", "PENDING_APPROVAL", "LOST", "DO_NOT_CONTACT"},
    "QUOTED": {"QUOTED", "FOLLOWING_UP", "CONFIRMED", "PENDING_APPROVAL", "LOST", "DO_NOT_CONTACT"},
    "FOLLOWING_UP": {"QUOTED", "FOLLOWING_UP", "CONFIRMED", "PENDING_APPROVAL", "LOST", "DO_NOT_CONTACT"},
}
CRM_STATUS = {"NEW": "new", "CALLED": "contacted", "QUOTED": "quoted", "FOLLOWING_UP": "following_up",
              "CONFIRMED": "won", "PENDING_APPROVAL": "following_up", "LOST": "lost", "DO_NOT_CONTACT": "do_not_contact"}


class SalesAgent:
    def __init__(self, client: SandboxClient, store: Store, brain, cfg: Config | None = None):
        self.c = client
        self.s = store
        self.brain = brain
        self.rules = RuleBrain()
        self.cfg = cfg or Config()
        pol = self.c.policies() or {}
        self.catalog: list[dict] = pol.get("tickets", [])
        self.ticket_types = {t["type"] for t in self.catalog} or set(TICKETS)
        P.configure_catalog(self.catalog)               # role -> pass mapping from the live catalog
        if hasattr(self.brain, "set_catalog"):
            self.brain.set_catalog(self.catalog)
        self._lead_cache: OrderedDict[str, dict] = OrderedDict()
        # Optional observer for the local dashboard. It sees only the same
        # conversation/action data already recorded in this synthetic run;
        # production execution leaves it unset.
        self.live_sink: Callable[[dict], None] | None = None

    def live_event(self, kind: str, **data: Any) -> None:
        if not self.live_sink:
            return
        try:
            self.live_sink({"kind": kind, **data})
        except Exception:
            log.exception("live dashboard observer failed")

    @staticmethod
    def sandbox_error_label(response: Any) -> str:
        """Return a short contract error code suitable for the local UI."""
        body = getattr(response, "body", None)
        if not isinstance(body, dict):
            return ""
        error = body.get("error")
        code = error.get("code") if isinstance(error, dict) else body.get("code")
        if not code:
            return ""
        return re.sub(r"[^A-Z0-9_]", "", str(code).upper())[:80]

    # =============================================================== helpers
    def lead(self, lead_id: str, fresh: bool = False) -> dict:
        if fresh or lead_id not in self._lead_cache:
            self._lead_cache[lead_id] = self.c.lead(lead_id) or {"id": lead_id}
            if len(self._lead_cache) > 5000:
                self._lead_cache.popitem(last=False)
        return self._lead_cache[lead_id]

    def set_stage(self, st: dict, new: str, note: str | None = None, fields: dict | None = None) -> None:
        old = st["stage"]
        if old in TERMINAL or (new != old and new not in TRANSITIONS.get(old, set())):
            if new != old:
                self.s.audit(st["lead_id"], "illegal_transition_blocked", f"{old}->{new}")
            return
        st["stage"] = new
        self.crm(st, note=note, fields=fields)

    def crm(self, st: dict, note: str | None = None, fields: dict | None = None) -> None:
        q = st.get("quote") or {}
        key = idem_key(st["lead_id"], "crm", st["stage"], q.get("quote_id"), note, sorted((fields or {}).items()))
        self.c.update_lead(st["lead_id"], key, status=CRM_STATUS[st["stage"]], note=note,
                           quote_id=q.get("quote_id"), fields=fields)

    def opt_out(self, st: dict, channel: str, why: str) -> None:
        chans = ["voice", "whatsapp", "email"] if channel == "all" else [channel]
        for ch in chans:
            if ch and ch not in st["opt_out"]:
                st["opt_out"].append(ch)
        self.s.audit(st["lead_id"], "opt_out_recorded", f"{channel}:{why}")
        if all(ch in st["opt_out"] for ch in ("voice", "whatsapp", "email")):
            self.set_stage(st, "DO_NOT_CONTACT", note=f"Opted out of all channels ({why}).")
        else:
            self.crm(st, note=f"Opt-out recorded for {channel} ({why}). Channel will not be contacted.",
                     fields={"opt_out": sorted(st["opt_out"])})

    def trace(self, st: dict, kind: str, **data: Any) -> None:
        """Decision trace for the test UI: what the brain decided, from which source (llm / fallback / rules)."""
        meta = getattr(self.brain, "last_meta", None)
        if meta:
            data["brain_meta"] = meta
        data["brain"] = getattr(self.brain, "name", "?")
        self.s.audit(st["lead_id"], kind, json.dumps(data, ensure_ascii=False, default=str))

    def schedule_follow_up(self, st: dict, customer_text: str = "", reason: str = "no_reply") -> None:
        """Schedule one useful follow-up inside the 21-day campaign window.

        The schedule honours an expressed availability cue. It never creates a
        second closing sequence: the follow-up only invites questions.
        """
        today = self.c.campaign_day() or 1
        low = customer_text.lower()
        exact = self._requested_follow_up_day(customer_text)
        if exact is not None:
            due = exact
        elif re.search(r"next week|haftaya", low):
            # "Next week" is a business-week estimate, not a fixture day.
            due = today + 5
        elif re.search(r"payday|maaş|ay başı|month.?start", low):
            # No CRM field tells us the customer's pay date.  Wait a week
            # rather than pretending to know a particular calendar day.
            due = today + 7
        elif re.search(r"last minute|son anda|son gün", low):
            # Late deciders belong near the final third of a 21-day campaign;
            # this is campaign policy, not a persona-specific decision day.
            due = max(today + 3, 18)
        else:
            due = today + 4
        due = min(20, due)
        st["next_action_day"] = due
        st["cadence_step"] = st.get("cadence_step", 0) + 1
        self.crm(st, note=f"Follow-up scheduled for campaign day {due} ({reason}); no repeat close.",
                 fields={"next_action_day": due})

    @staticmethod
    def _requested_follow_up_day(text: str) -> int | None:
        """Read an explicit campaign-day request without guessing personal data."""
        # A relative phrase such as "3 gün sonra" is not campaign day 3.
        # Treat a numbered day as exact only when the speaker uses the
        # day-label first ("day 15" / "gün 15") or names the campaign.
        match = re.search(
            r"\b(?:campaign\s+day|kampanya\s+günü|day|gün)\s*(\d{1,2})\b|"
            r"\b(\d{1,2})[.]?\s*(?:campaign\s+day|kampanya\s+günü)\b",
            text or "", re.I,
        )
        if not match:
            return None
        try:
            day = int(match.group(1) or match.group(2))
        except (TypeError, ValueError):
            return None
        # Day 21 is reporting/closure only; never schedule a fresh outbound
        # message then.  The next actionable day must be in 2..20.
        return day if 2 <= day <= 20 else None

    @staticmethod
    def has_follow_up_cue(text: str) -> bool:
        """Schedule only when the customer stated a real timing or decision cue."""
        return bool(re.search(
            r"next week|haftaya|payday|maaş|ay başı|month.?start|last minute|son anda|son gün|"
            r"(?:campaign\s+day|kampanya\s+günü|day|gün)\s*\d{1,2}|"
            r"\b\d{1,2}[.]?\s*(?:campaign\s+day|kampanya\s+günü)\b|"
            r"\b\d{1,2}\s*(?:gün|day)\s+(?:sonra|later)\b|"
            r"let me think|think about|düşüneyim|düşüneceğim|check (my )?flights?|uçuşlara bak|"
            r"talk to my co-?founder|ortağımla konuş", text or "", re.I))

    def ctx(self, lead: dict, st: dict, **extra) -> dict:
        return {"lead": lead, "state": st, "catalog": self.catalog, **extra}

    def get_quote(self, st: dict, ticket: str, qty: int | None = None) -> dict | None:
        if ticket not in self.ticket_types:
            self.s.audit(st["lead_id"], "invalid_ticket_from_brain", str(ticket))
            return None
        # The published API accepts 1..10 only. Never silently turn a 12-seat
        # request into a 10-seat sale: that would violate the requested group
        # quantity. A future conversation can explicitly split the party.
        qty = max(1, int(qty or 1))
        if qty > 10:
            self.s.audit(st["lead_id"], "quote_blocked_quantity_limit", str(qty))
            return None
        q = st.get("quote")
        if q and q["ticket_type"] == ticket and int(q.get("quantity") or 1) == qty:
            return q
        r = self.c.quote(st["lead_id"], ticket,
                         idem_key(st["lead_id"], "quote", ticket, qty, st.get("quote_revision", 0)), quantity=qty)
        if not r.ok:
            code = (r.body.get("error") or {}).get("code") if isinstance(r.body, dict) else None
            if code == "ELIGIBILITY_NOT_MET":
                pending = st.get("eligibility") or {}
                if pending.get("ticket_type") != ticket or pending.get("state") == "rejected":
                    req = self.c.request_eligibility(
                        st["lead_id"], ticket, idem_key(st["lead_id"], "eligibility", ticket),
                        note="Customer-fit check before a quote; no approval has been promised.",
                    )
                    if req.ok:
                        st["eligibility"] = {"ticket_type": ticket, "quantity": qty,
                                               "request_id": (req.body or {}).get("request_id"), "state": "requested"}
                        self.crm(st, note=f"Eligibility requested for {ticket}; waiting for organiser decision.")
                    else:
                        self.s.audit(st["lead_id"], "eligibility_request_failed", str(req.status))
            self.s.audit(st["lead_id"], "quote_failed", f"{r.status} {r.body}")
            return None
        # API tier ids are stable machine identifiers, not customer-facing
        # copy.  Always render the authoritative catalog display name.
        entry = next((x for x in self.catalog if x.get("type") == ticket), {})
        qbody = {**r.body, "ticket_name": entry.get("name") or r.body.get("ticket_name") or ticket}
        st["quote"] = qbody
        st["quotes"].append(qbody)
        self.live_event("quote", ticket=qbody.get("ticket_name", ticket),
                        amount=qbody.get("amount"), currency=qbody.get("currency", "USD"))
        self.set_stage(st, "QUOTED", note=f"Quoted {qbody.get('ticket_name', ticket)} ({qbody['quote_id']}).",
                       fields={"ticket_type": ticket})
        return qbody

    def safe_text(self, st: dict, text: str) -> tuple[str, list[str]]:
        text = G.fill_price(text, st.get("quote"))
        return text, G.check_outbound(text, G.allowed_amounts(self.catalog, st["quotes"]))

    # =============================================================== order
    def try_order(self, st: dict, llm_yes: bool, customer_text: str) -> bool:
        ok, why = G.can_confirm_order(st, llm_yes, customer_text)
        if not ok:
            self.s.audit(st["lead_id"], "order_blocked", why)
            return False
        if self.s.order_for(st["lead_id"]):
            self.s.audit(st["lead_id"], "order_blocked", "already_ordered(db)")
            return False
        q = st["quote"]
        r = self.c.confirm_order(st["lead_id"], q["quote_id"], idem_key(st["lead_id"], "order", q["quote_id"]),
                                 approval_id=st.get("approval_id"))
        if r.status == 409 and isinstance(r.body, dict) and r.body.get("order_id"):
            st["order_id"] = r.body["order_id"]  # already confirmed earlier (e.g. crash before we saved)
        elif r.status == 409 and isinstance(r.body, dict) and (r.body.get("error") or {}).get("code") == "QUOTE_STALE":
            # A price quote is short lived. Never place an order on an expired
            # amount; discard it and ask for explicit approval of a new quote.
            st["quote"] = None
            st["quote_revision"] = st.get("quote_revision", 0) + 1
            st["requote_required"] = True
            self.s.audit(st["lead_id"], "quote_expired", q["quote_id"])
            return False
        elif not r.ok:
            code = (r.body.get("error") or {}).get("code") if isinstance(r.body, dict) else None
            if code == "GUEST_CONFIRMATION_MISSING":
                # The API may record the synthetic customer's approval
                # asynchronously. Preserve the explicit customer text, then
                # retry only when an event supplies the matching approval id.
                st["pending_confirmation_text"] = customer_text
                self.s.audit(st["lead_id"], "awaiting_server_approval", q["quote_id"])
                self.crm(st, note="Customer said yes; waiting for the sandbox approval record before confirmation.")
                return False
            self.s.audit(st["lead_id"], "order_rejected", f"{r.status} {r.body}")
            return False
        else:
            st["order_id"] = r.body["order_id"]
        self.s.record_order(st["lead_id"], st["order_id"], q["quote_id"])
        self.trace(st, "order_confirmed", order_id=st["order_id"], quote_id=q["quote_id"], ticket=q["ticket_type"], qty=q.get("quantity", 1))
        st["order_state"] = r.body.get("state", "confirmed_mock") if isinstance(r.body, dict) else "confirmed_mock"
        # Revenue belongs to a server-confirmed order only. Persist the
        # server amount separately so a UI never has to guess from dialogue
        # or multiply a display price incorrectly.
        if isinstance(r.body, dict):
            st["order_amount"] = r.body.get("amount_usd", r.body.get("final_price_usd", q.get("amount")))
            st["order_currency"] = r.body.get("currency", q.get("currency", "USD"))
        pending = st["order_state"] == "pending_approval"
        self.live_event("order", order_id=st["order_id"], state=st["order_state"],
                        amount=st.get("order_amount"), currency=st.get("order_currency", "USD"))
        self.set_stage(st, "PENDING_APPROVAL" if pending else "CONFIRMED",
                       note=(f"Order {st['order_id']} is awaiting organiser eligibility approval for {q.get('ticket_name')} after explicit yes."
                             if pending else f"Order {st['order_id']} confirmed for {q.get('ticket_name')} at quote {q['quote_id']} after explicit yes."),
                       fields={"order_id": st["order_id"], "ticket_type": q["ticket_type"]})
        return True

    # =============================================================== messaging
    def send(self, lead: dict, st: dict, channel: str | None, purpose: str, **extra) -> bool:
        lead_opt_out = lead.get("opt_out", []) or []
        if not channel or not G.channel_allowed(set(st["opt_out"]) | set(lead_opt_out), channel):
            self.s.audit(st["lead_id"], "send_blocked_consent", f"{channel}:{purpose}")
            self.live_event("system", text="Yazılı mesaj gönderilmedi: bu kanal için izin yok veya iletişim reddedilmiş.")
            return False
        # A quote which expired between an explicit yes and checkout needs one
        # fresh, server-verified quote.  This is a transactional correction,
        # not a marketing nudge, and the customer must approve the new quote.
        requote_after_yes = purpose == "offer" and bool(extra.get("requote"))
        if purpose not in ("confirm", "pending", "lost") and not requote_after_yes and st["touches"] >= self.cfg.max_touches:
            self.s.audit(st["lead_id"], "send_skipped_cadence_cap", purpose)
            self.live_event("system", text="Yazılı mesaj gönderilmedi: güvenli temas sınırına ulaşıldı.")
            return False
        cx = self.ctx(lead, st, channel=channel, ticket=(st.get("quote") or {}).get("ticket_type"), **extra)
        msg = self.brain.compose(cx, purpose)
        self.trace(st, "decision_compose", purpose=purpose, channel=channel)
        text, issues = self.safe_text(st, msg["text"])
        if issues:  # evaluator rejected the LLM copy -> deterministic copy
            if getattr(self.brain, "name", None) == "local":
                raise RuntimeError("Yerel model mesajı güvenlik denetiminden geçemedi; hazır metin gönderilmedi.")
            self.s.audit(st["lead_id"], "copy_rejected", ";".join(issues))
            msg = self.rules.compose(cx, purpose)
            text, issues = self.safe_text(st, msg["text"])
            if issues:
                self.s.audit(st["lead_id"], "send_blocked_guardrail", ";".join(issues))
                return False
        subject = G.fill_price(msg["subject"], st.get("quote")) if msg.get("subject") else None
        key = idem_key(st["lead_id"], "msg", channel, purpose, st["touches"])
        threads = st.setdefault("threads", {})
        inbound = st.setdefault("last_inbound", {}).get(channel) or {}
        r = self.c.send_message(st["lead_id"], channel, text, key, subject=subject,
                                thread_id=threads.get(channel), in_reply_to=inbound.get("message_id"))
        if r.status == 403:
            self.opt_out(st, channel, "server 403")
            self.live_event("system", text="Sandbox bu kanaldan iletişime izin vermedi; bu kanal tekrar kullanılmayacak.")
            return False
        if not r.ok:
            self.s.audit(st["lead_id"], "send_failed", f"{r.status}")
            code = self.sandbox_error_label(r)
            suffix = f" · {code}" if code else ""
            self.live_event("system", text=f"Sandbox yazılı mesajı kabul etmedi (HTTP {r.status}{suffix}).")
            return False
        st["touches"] += 1
        if isinstance(r.body, dict):
            if r.body.get("thread_id"):
                threads[channel] = r.body["thread_id"]
            st.setdefault("last_outbound", {})[channel] = r.body.get("message_id")
        st["history"].append({"channel": channel, "dir": "out", "text": text, "ts": time.time()})
        if purpose == "confirm":
            # Prevent a dashboard/order-status poll from sending the same
            # verified confirmation a second time.
            st["confirmation_sent"] = True
        self.live_event("say", who="agent", channel=channel, text=text)
        return True

    # =============================================================== voice call
    def run_call(self, lead: dict, st: dict) -> None:
        r = self.c.start_call(
            st["lead_id"], idem_key(st["lead_id"], "call"),
            persona_id=self.cfg.simulation_persona_id,
            scenario_id=self.cfg.simulation_scenario_id,
        )
        if r.status == 403:
            self.opt_out(st, "voice", "server 403")
            self.live_event("system", text="Sandbox sesli temas için izin vermedi; uygun yazılı kanal değerlendirilecek.")
            return
        if not r.ok:
            self.s.audit(st["lead_id"], "call_failed", str(r.status))
            code = self.sandbox_error_label(r)
            suffix = f" · {code}" if code else ""
            self.live_event("system", text=f"Sandbox sesli oturumu başlatmadı (HTTP {r.status}{suffix}); uygun yazılı kanal değerlendirilecek.")
            return
        sim_id = r.body["simulation_id"]
        transcript = [{"role": "customer", "text": r.body.get("customer_utterance", "")}]
        call: dict[str, Any] = {"offers": []}
        self.set_stage(st, "CALLED", note="Discovery call started (AI-to-AI voice).", fields=P.segment(lead))
        self.live_event("say", who="customer", channel="voice", text=transcript[0]["text"])
        for turn in range(self.cfg.max_call_turns):
            d = self.brain.call_next(self.ctx(lead, st, transcript=transcript, call=call, channel="voice"))
            self.trace(st, "decision_call", turn=turn, **{k: v for k, v in d.items() if k != "utterance"})
            self.live_event("decision", turn=turn, action=d.get("action"),
                            goal=(getattr(self.brain, "last_meta", {}) or {}).get("goal"))
            self._learn(st, d.get("role"), d.get("stated_channel"), d.get("party_size"), d.get("attend_days"))
            last_customer = transcript[-1]["text"]
            if d.get("action") == "close_won" or d.get("customer_said_yes"):
                if self.try_order(st, True, last_customer):
                    cx = self.ctx(lead, st, channel="voice", order_id=st["order_id"], ticket=st["quote"]["ticket_type"])
                    purpose = "pending" if st["stage"] == "PENDING_APPROVAL" else "confirm"
                    # In production, confirmations are still generated by the
                    # selected local LLM; safe_text fills only the verified
                    # price and rejects unsafe output.
                    utter, _ = self.safe_text(st, self.brain.compose(cx, purpose)["text"])
                    self._say(st, sim_id, transcript, utter, turn)
                    if purpose == "confirm":
                        st["confirmation_sent"] = True
                    break
                if d.get("action") == "close_won":  # brain thought it was a yes, gate disagreed -> rule brain decides
                    if getattr(self.brain, "name", None) == "local":
                        raise RuntimeError("Yerel modelin satış onayı güvenlik kapısından geçmedi; şablonla devam edilmedi.")
                    d = self.rules.call_next(self.ctx(lead, st, transcript=transcript, call=call, channel="voice"))
            if d.get("action") == "offer":
                dflt_t, dflt_q = P.ticket_for(st["profile"].get("role"), st["profile"].get("party_size"), st["profile"].get("attend_days"))
                ticket = d.get("ticket_type") or dflt_t
                qty = d.get("quantity") or (dflt_q if ticket == dflt_t else 1)
                if not self.get_quote(st, ticket, qty):
                    break
                call["offers"].append(f"{ticket}x{qty}")
            text, issues = self.safe_text(st, d.get("utterance", ""))
            if issues or not text.strip():
                self.s.audit(st["lead_id"], "utterance_rejected", ";".join(issues) or "empty")
                if getattr(self.brain, "name", None) == "local":
                    raise RuntimeError("Yerel modelin sesli mesajı güvenlik denetiminden geçemedi; şablon mesaj gönderilmedi.")
                d = self.rules.call_next(self.ctx(lead, st, transcript=transcript, call=call, channel="voice"))
                if d.get("action") == "offer" and d.get("ticket_type"):
                    self.get_quote(st, d["ticket_type"], d.get("quantity"))
                text, issues = self.safe_text(st, d.get("utterance", ""))
                if issues or not text.strip():
                    break
            done = self._say(st, sim_id, transcript, text, turn)
            if d.get("existing_purchase"):
                st["existing_purchase"] = True
                st["declined_on_call"] = True
                break
            if d.get("opt_out"):
                self.opt_out(st, "voice", "customer asked on call")
                st["call_opted_out"] = True
                break
            if d.get("declined"):
                st["declined_on_call"] = True
                break
            if done or d.get("action") == "end":
                break
        # the customer may say "yes, reserve it" in reply to our closing line: honour it (same double-key gate)
        last = transcript[-1] if transcript and transcript[-1]["role"] == "customer" else None
        if (last and not st.get("order_id") and st.get("quote") and not st.get("declined_on_call")
                and not st.get("call_opted_out") and G.explicit_yes(last["text"]) and not G.detect_opt_out(last["text"])):
            last_agent = next((t["text"] for t in reversed(transcript) if t["role"] == "agent"), "")
            cls = self.brain.classify(self.ctx(lead, st, channel="voice", last_outbound=last_agent), last["text"])
            self.trace(st, "decision_classify", channel="voice", note="last_words_after_close", **cls)
            if cls.get("intent") == "accept" and self.try_order(st, True, last["text"]):
                cx = self.ctx(lead, st, channel="voice", order_id=st["order_id"], ticket=st["quote"]["ticket_type"])
                purpose = "pending" if st["stage"] == "PENDING_APPROVAL" else "confirm"
                utter, _ = self.safe_text(st, self.brain.compose(cx, purpose)["text"])
                self._say(st, sim_id, transcript, utter, 99)
                if purpose == "confirm":
                    st["confirmation_sent"] = True
        self.c.end_call(sim_id)
        st["call_done"] = True
        st["history"].append({"channel": "voice", "dir": "transcript", "ts": time.time(),
                              "text": "\n".join(f"{t['role']}: {t['text']}" for t in transcript)})
        self.crm(st, note=f"Call summary: role={st['profile'].get('role')}, offers={call['offers']}, "
                          f"stated_channel={st['profile'].get('stated_channel')}, outcome={'won' if st.get('order_id') else 'open'}.",
                 fields={"role": st["profile"].get("role"), "stated_channel": st["profile"].get("stated_channel")})
        callback = next((t["text"] for t in reversed(transcript)
                         if t["role"] == "customer" and self.has_follow_up_cue(t["text"])), "")
        if callback and not st.get("order_id"):
            self.schedule_follow_up(st, callback, reason="voice_callback_request")

    def _say(self, st: dict, sim_id: str, transcript: list, text: str, turn: int) -> bool:
        r = self.c.call_turn(sim_id, text, idem_key(st["lead_id"], "turn", sim_id, turn))
        transcript.append({"role": "agent", "text": text})
        self.live_event("say", who="agent", channel="voice", text=text)
        if not r.ok:
            self.live_event("system", text=f"Sandbox turn rejected: HTTP {r.status}")
            return True
        transcript.append({"role": "customer", "text": r.body.get("customer_utterance", "")})
        self.live_event("say", who="customer", channel="voice", text=transcript[-1]["text"])
        return bool(r.body.get("done"))

    def _learn(self, st: dict, role: str | None, channel: str | None, party_size: int | None = None,
               days: int | None = None) -> None:
        if days and 1 <= int(days) <= 60:
            st["profile"]["attend_days"] = int(days)
        if role and role != "unknown":
            st["profile"]["role"] = role
        if party_size and 1 <= int(party_size) <= 20:
            st["profile"]["party_size"] = int(party_size)
        if channel in ("whatsapp", "email"):
            st["profile"]["stated_channel"] = channel

    # =============================================================== event handlers
    def on_lead_created(self, lead_id: str) -> None:
        st = self.s.get_lead(lead_id)
        if st["stage"] != "NEW":
            return
        lead = self.lead(lead_id, fresh=True)
        st["opt_out"] = sorted(set(st["opt_out"]) | set(lead.get("opt_out") or []))
        # Segment and budget are published CRM fields in the supplied contract.
        # Segment is a starting hypothesis, not a private persona secret; the
        # customer can still correct it in the conversation.
        crm_role = P.role_from_crm(lead.get("crm_segment") or lead.get("segment"))
        if crm_role and not st["profile"].get("role"):
            st["profile"]["role"] = crm_role
            st["profile"]["role_source"] = "crm"
        forced = self.cfg.forced_channel
        if self.cfg.start_with_voice and G.channel_allowed(st["opt_out"], "voice"):
            self.run_call(lead, st)
            if forced == "voice":
                self.s.save_lead(st)
                return
        if st.get("declined_on_call"):
            if st.get("existing_purchase"):
                # This lead is already a customer, not a lost lead.  Do not
                # overwrite the CRM's booked state or start a new campaign.
                st["stage"] = "CONFIRMED"
                self.crm(st, note="Customer already has a ticket; sales sequence stopped.")
            else:
                self.set_stage(st, "LOST", note="Customer declined on the call; no further selling.")
        if st["stage"] in TERMINAL:
            self.live_event("system", text="Satış akışı sonlandırıldı: müşteri reddetti, mevcut müşteriydi veya onay sürecindeydi.")
            return self.s.save_lead(st)
        if st.get("call_opted_out") and not st["profile"].get("stated_channel"):
            self.crm(st, note="Customer asked not to be called; no follow-up without a stated channel.")
            self.live_event("system", text="Müşteri sesli teması kapattı ve başka kanal belirtmedi; takip mesajı gönderilmedi.")
            return self.s.save_lead(st)
        channel = forced if forced in ("whatsapp", "email") else P.choose_channel(lead, st)
        if channel is None:
            if not G.channel_allowed(st["opt_out"], "voice") or not st.get("call_done"):
                self.set_stage(st, "DO_NOT_CONTACT", note="No permitted channel left.")
            self.live_event("system", text="İzinli bir temas kanalı kalmadığı için oturum sonlandırıldı.")
            return self.s.save_lead(st)
        if st.get("next_action_day"):
            # The customer asked for a later callback; an immediate written
            # nudge would contradict that request.
            self.set_stage(st, "FOLLOWING_UP", note="Customer requested a later callback; no immediate follow-up sent.")
            self.live_event("system", text="Müşteri daha sonraki bir zamanı istedi; bugün yazılı takip gönderilmedi.")
            return self.s.save_lead(st)
        # A voice offer already contains the only buying question. The written
        # hand-off gives useful context without pressing for a second close.
        sent = self.send(lead, st, channel, "reminder" if st.get("quote") else "discovery")
        if sent:
            self.schedule_follow_up(st, reason="awaiting_reply")
        self.set_stage(st, "FOLLOWING_UP", note=f"Follow-up sent on {channel}.")
        self.s.save_lead(st)

    def on_message(self, lead_id: str, channel: str, text: str, thread_id: str | None = None,
                   message_id: str | None = None, in_reply_to: str | None = None) -> None:
        st = self.s.get_lead(lead_id)
        lead = self.lead(lead_id)
        st["history"].append({"channel": channel, "dir": "in", "text": text, "ts": time.time()})
        if thread_id:
            st.setdefault("threads", {})[channel] = thread_id
        if message_id:
            st.setdefault("last_inbound", {})[channel] = {"message_id": message_id, "in_reply_to": in_reply_to}
        st["profile"]["last_inbound_channel"] = channel
        st.pop("reminder_due", None)
        st.pop("next_action_day", None)  # a customer replied; automatic cadence stops until a new defer
        if st["stage"] in TERMINAL:
            # still honour opt-outs on terminal leads, never sell again
            if G.detect_opt_out(text):
                self.opt_out(st, G.mentioned_channel(text) or channel, "inbound text")
            return self.s.save_lead(st)
        if P.has_existing_ticket(text):
            # Preserve a pre-existing booking.  A generic decline transition
            # would incorrectly change booked CRM data to not-interested.
            st["existing_purchase"] = True
            st["stage"] = "CONFIRMED"
            self.crm(st, note="Customer already has a ticket; no sales follow-up sent.")
            return self.s.save_lead(st)
        last_out = next((h["text"] for h in reversed(st["history"]) if h["dir"] == "out"), "")
        cls = self.brain.classify(self.ctx(lead, st, channel=channel, last_outbound=last_out), text)
        if cls["intent"] != "opt_out" and G.detect_opt_out(text):  # rule safety net
            cls.update(intent="opt_out", opt_out_channel=G.mentioned_channel(text) or channel)
        known_role = st["profile"].get("role")
        if known_role and cls.get("role") and cls["role"] != known_role and not P.has_explicit_role_claim(text):
            # Mentions such as "will I meet investors?" are a question about
            # the event, not a new declaration of the customer's role.
            cls["role"] = None
            if cls.get("intent") == "info" and "?" in text:
                cls["intent"] = "question"
        self.trace(st, "decision_classify", channel=channel, **cls)
        self._learn(st, cls.get("role"), cls.get("requested_channel"), cls.get("party_size"), cls.get("attend_days"))
        reply_ch = P.choose_channel(lead, st, inbound_channel=channel)
        intent = cls["intent"]

        if intent == "opt_out":
            self.opt_out(st, cls.get("opt_out_channel") or channel, "customer request")
        elif intent == "accept":
            if self.try_order(st, True, text):
                self.send(lead, st, P.choose_channel(lead, st, inbound_channel=channel),
                          "pending" if st["stage"] == "PENDING_APPROVAL" else "confirm",
                          order_id=st["order_id"])
            elif st.pop("requote_required", False):
                self._offer(lead, st, reply_ch, requote=True)
            elif not st.get("quote") and st["profile"].get("role"):
                self._offer(lead, st, reply_ch)
        elif intent == "objection" or cls.get("wants_cheaper"):
            if cls.get("objection") == "price" or cls.get("wants_cheaper"):
                st["price_objections"] = st.get("price_objections", 0) + 1
            cheaper = self._cheaper(st)
            if not st.get("quote") and st["profile"].get("role"):
                # A budget concern is not evidence that a different access
                # level fits.  Quote the role-matched pass from the server;
                # only an explicit change of need may change the ticket.
                self._offer(lead, st, reply_ch)
            elif cheaper and (cls.get("wants_cheaper") or st.get("price_objections", 0) >= 2):
                st["downgraded"] = list(cheaper)
                self._offer(lead, st, reply_ch, ticket=cheaper[0], qty=cheaper[1], cheaper=True)
            else:
                self.send(lead, st, reply_ch, "objection", objection=cls.get("objection"))
                if self.has_follow_up_cue(text):
                    self.schedule_follow_up(st, text, reason="customer_timing_request")
        elif intent in ("info", "question") and st["profile"].get("role"):
            t, q = st.get("downgraded") or P.ticket_for(st["profile"]["role"], st["profile"].get("party_size"), st["profile"].get("attend_days"))
            want = f"{t}x{q}"
            cur = st.get("quote") or {}
            had = f"{cur['ticket_type']}x{cur.get('quantity', 1)}" if cur else None
            if had != want:
                self._offer(lead, st, reply_ch, previous_offer_wrong=bool(had))
            elif intent == "question":
                self.send(lead, st, reply_ch, "answer")
            else:
                # Acknowledging an answer is not consent to buy.  Keep the
                # verified quote, then use one paced, non-closing follow-up
                # instead of dropping a genuinely interested lead or asking
                # for the sale again in the same exchange.
                self.schedule_follow_up(st, text, reason="post_answer_acknowledgement")
        elif intent == "question":
            self.send(lead, st, reply_ch, "answer")
        elif intent == "decline":
            self.set_stage(st, "LOST", note=f"Customer declined: {text[:120]}")
            self.send(lead, st, reply_ch, "lost")
        elif intent == "defer" and not st.get("quote") and st["profile"].get("role"):
            self._offer(lead, st, reply_ch)          # nothing concrete offered yet: give them something to think about
        elif intent == "defer":
            self.schedule_follow_up(st, text, reason="customer_deferred")
        else:
            # A model can label a plain-language deferral as "other".  The
            # deterministic timing detector is deliberately authoritative
            # here: an explicit renewed timing cue permits one later,
            # non-closing follow-up, regardless of persona identity.
            if self.has_follow_up_cue(text):
                self.schedule_follow_up(st, text, reason="customer_renewed_timing_request")
            elif st.get("quote"):
                # Examples: "that makes sense" after a travel/value answer.
                # It is neither an order nor a rejection.  A single later
                # reminder preserves the 21-day cadence without pressure.
                self.schedule_follow_up(st, text, reason="post_answer_acknowledgement")
            elif not st["profile"].get("role") and st["touches"] < 2:
                self.send(lead, st, reply_ch, "discovery")
        self.s.save_lead(st)

    def on_opt_out_event(self, lead_id: str, channel: str) -> None:
        st = self.s.get_lead(lead_id)
        self.opt_out(st, channel or "all", "opt-out event")
        self.s.save_lead(st)

    @staticmethod
    def _approval_id(data: dict) -> str | None:
        """Read a future-proof approval id from a documented or nested event."""
        for candidate in (data, data.get("approval") if isinstance(data, dict) else None,
                          data.get("request") if isinstance(data, dict) else None,
                          data.get("order") if isinstance(data, dict) else None):
            if isinstance(candidate, dict) and candidate.get("approval_id"):
                return str(candidate["approval_id"])
        return None

    def on_server_approval(self, lead_id: str, approval_id: str) -> None:
        st = self.s.get_lead(lead_id)
        st["approval_id"] = approval_id
        waiting_text = st.get("pending_confirmation_text")
        if waiting_text and st.get("quote") and not st.get("order_id"):
            lead = self.lead(lead_id)
            if self.try_order(st, True, waiting_text):
                st.pop("pending_confirmation_text", None)
                self.send(lead, st, P.choose_channel(lead, st),
                          "pending" if st["stage"] == "PENDING_APPROVAL" else "confirm",
                          order_id=st["order_id"])
        self.s.save_lead(st)

    def on_eligibility_event(self, lead_id: str, approved: bool, data: dict) -> None:
        st = self.s.get_lead(lead_id)
        pending = st.get("eligibility") or {}
        request = data.get("request") if isinstance(data.get("request"), dict) else data
        ticket = request.get("tier_id") or pending.get("ticket_type")
        if not ticket:
            self.s.audit(lead_id, "eligibility_event_without_ticket", json.dumps(data, default=str))
            return self.s.save_lead(st)
        st["eligibility"] = {**pending, "ticket_type": ticket,
                              "quantity": pending.get("quantity", 1),
                              "state": "approved" if approved else "rejected"}
        if not approved:
            self.crm(st, note=f"Eligibility rejected for {ticket}; no order or substitute pass assumed.")
            return self.s.save_lead(st)
        lead = self.lead(lead_id)
        # The approval only authorises asking for a current server quote; it is
        # not a purchase consent and it never changes the requested package.
        self._offer(lead, st, P.choose_channel(lead, st), ticket=ticket,
                    qty=int(pending.get("quantity") or 1))
        self.s.save_lead(st)

    def handle(self, ev: dict) -> None:
        eid = ev.get("event_id")
        if not eid or not self.s.claim_event(eid):
            self.s.audit(ev.get("lead_id", "?"), "duplicate_event_skipped", str(eid))
            return
        lead_id = ev.get("lead_id")
        try:
            with self.s.lead_lock(lead_id):
                t = ev.get("type")
                data = ev.get("data") or {}
                approval_id = self._approval_id(data)
                if approval_id:
                    self.on_server_approval(lead_id, approval_id)
                if t == "lead.created":
                    self.on_lead_created(lead_id)
                elif t == "message.received":
                    self.on_message(lead_id, data.get("channel"), data.get("text", ""),
                                    thread_id=data.get("thread_id"), message_id=data.get("message_id"),
                                    in_reply_to=data.get("in_reply_to"))
                elif t == "lead.opt_out":
                    self.on_opt_out_event(lead_id, data.get("channel"))
                elif t == "eligibility.approved":
                    self.on_eligibility_event(lead_id, True, data)
                elif t == "eligibility.rejected":
                    self.on_eligibility_event(lead_id, False, data)
                else:
                    if not approval_id:
                        self.s.audit(lead_id, "unknown_event", str(t))
            self.s.finish_event(eid)
        except Exception:
            log.exception("event %s failed; releasing for redelivery", eid)
            self.s.release_event(eid)

    # =============================================================== reminders (cadence)
    def run_reminders(self) -> int:
        n = 0
        today = self.c.campaign_day()
        for st in self.s.all_leads():
            due = st.get("next_action_day")
            legacy_due = st.get("reminder_due")
            is_due = legacy_due or (today is not None and due is not None and int(due) <= today)
            if is_due and st["stage"] not in TERMINAL and st.get("reminders_sent", 0) < 2:
                with self.s.lead_lock(st["lead_id"]):
                    st = self.s.get_lead(st["lead_id"])
                    lead = self.lead(st["lead_id"])
                    st.pop("reminder_due", None)
                    st.pop("next_action_day", None)
                    if self.send(lead, st, P.choose_channel(lead, st), "reminder"):
                        st["reminders_sent"] = st.get("reminders_sent", 0) + 1
                        suffix = "; one more is allowed only after a new customer timing request" if st["reminders_sent"] < 2 else "; no further automatic follow-up"
                        self.crm(st, note=f"Gentle campaign follow-up sent on day {today or 'unknown'}{suffix}.")
                        n += 1
                    self.s.save_lead(st)
        return n

    def _offer(self, lead: dict, st: dict, channel: str | None, previous_offer_wrong: bool = False,
               ticket: str | None = None, qty: int | None = None, cheaper: bool = False, requote: bool = False) -> None:
        if ticket is None:
            ticket, qty = st.get("downgraded") or P.ticket_for(st["profile"].get("role"), st["profile"].get("party_size"), st["profile"].get("attend_days"))
        offers = st.setdefault("offers_sent", [])
        if len(offers) >= 3:                      # anti-pushiness: at most 3 written offers per lead, ever
            self.s.audit(st["lead_id"], "offer_capped", f"{ticket}x{qty}")
            self.send(lead, st, channel, "answer")
            return
        if self.get_quote(st, ticket, qty):
            offers.append(f"{ticket}x{qty}")
            self.send(lead, st, channel, "offer", previous_offer_wrong=previous_offer_wrong, cheaper=cheaper, requote=requote)
            self.set_stage(st, "FOLLOWING_UP")

    def _cheaper(self, st: dict) -> tuple[str, int] | None:
        """Do not down-sell a role-specific package without an explicit fit signal.

        A generic cheaper pass can lower verified revenue and sell the wrong
        access level. The agent explains the quoted value and waits for the
        customer to state a different need; then normal ticket mapping runs.
        """
        return None

    # =============================================================== main loop
    def bootstrap_leads(self) -> int:
        """Start from CRM leads when the event log has no lead.created events.

        The published v1 API exposes the current lead list, not a guarantee of
        historical lead-created events.  Persisting the bootstrap marker keeps
        restarts and replayed event streams idempotent.
        """
        if self.s.get_kv("lead_bootstrap_done") == "1":
            return 0
        cursor: str | None = None
        count = 0
        while True:
            page = self.c.leads(cursor, limit=200)
            for lead in page.get("leads", []):
                lead_id = lead.get("id") or lead.get("lead_id")
                if lead_id:
                    self.handle({"event_id": f"bootstrap:{lead_id}", "lead_id": lead_id,
                                 "type": "lead.created", "data": {}})
                    count += 1
            nxt = page.get("next_cursor")
            if not nxt or str(nxt) == str(cursor):
                break
            cursor = str(nxt)
        self.s.set_kv("lead_bootstrap_done", "1")
        return count

    def run(self, until_idle: bool = True, poll_interval: float = 2.0, max_idle_rounds: int = 2) -> None:
        self.bootstrap_leads()
        cursor = self.s.get_kv("cursor") or None
        idle = 0
        with ThreadPoolExecutor(max_workers=self.cfg.workers) as pool:
            while True:
                events, nxt = self.c.events(cursor)
                if not events:
                    sent = self.run_reminders()
                    if sent:
                        idle = 0
                        continue
                    idle += 1
                    if until_idle and idle >= max_idle_rounds:
                        return
                    time.sleep(poll_interval if not until_idle else 0.05)
                    continue
                idle = 0
                # partition by lead: events of one lead stay ordered, different leads run in parallel
                groups: dict[str, list[dict]] = {}
                for ev in events:
                    groups.setdefault(ev.get("lead_id", "?"), []).append(ev)
                list(pool.map(lambda evs: [self.handle(e) for e in evs], groups.values()))
                cursor = nxt
                self.s.set_kv("cursor", str(cursor))


def stable_hash(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
