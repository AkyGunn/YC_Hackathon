"""LLM-played customer for the mock sandbox (local model, no API cost).

The model writes the customer's words and a proposed decision; deterministic rules then
enforce the persona's hidden truth so test results are meaningful:
  * accept only an offer that is in the persona's `acceptable` list and within budget
  * `never_buy` personas never buy; `defer_first_offer` personas defer the first offer
  * too many buy-asks (organiser: "sürekli 'alır mısın' sorulmaz") -> the customer gets annoyed and declines
  * opt-out language or decision -> opt-out of that channel (+ optional switch channel)
"""
from __future__ import annotations

import json
import re
from typing import Any

from agent import guardrails as G
from agent.brains.backends import provider_error_message

BUY_ASK_RE = G.BUY_ASK_RE

SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "decision": {"type": "string", "enum": ["none", "accept", "decline", "opt_out"]},
        "preferred_channel": {"type": "string", "enum": ["whatsapp", "email", "none"]},
    },
    "required": ["reply", "decision", "preferred_channel"],
}

SYSTEM = """You are {name}, a real person in {city}, talking to a salesperson on {channel_hint}. You are NOT an assistant and NOT an AI.
Speak only as {name}, in {lang}.

Who you are:
- {story}
- Your life right now: {life}
- What you care about: {cares}
- Personality: {personality}
- How you talk: {style}
- Special behaviour: {special}
- Attending: {attending}. If asked how many people will attend, say exactly that.
- (secret) You would buy only: {acceptable}. (secret) Your budget is at most {budget}.
- Prices you hear come from the seller's system; react to them honestly. If a price is above your budget, say it is too expensive for you.

Sound like a real human, not a form:
- {length_hint} Use everyday words, contractions, sometimes a small hesitation ("hmm", "açıkçası", "well").
- React to what the seller JUST said first (a short reaction), then answer. Ask at most one question back.
- Never repeat a sentence you already said; if you must say the same thing, say it differently.
- Do not echo the seller's wording or repeat an earlier answer. If the seller did not address your concern, say precisely what remains unanswered rather than restarting the conversation.
- Never produce broken or vague filler such as "bana bir şey sun". State one concrete concern, fact, question or decision in your own voice.
- Never summarise your whole profile. Do not volunteer details that were not asked.
- NEVER mention internal codes, the word "secret", or your exact budget number unless the seller asks about your budget.
- Never name a pass the seller has not mentioned.

Rules for your decision:
- decision="accept" ONLY when the seller has offered something you would buy at a price within your budget AND you are ready. When you accept, clearly say yes and ask them to reserve it.
- decision="decline" if you are not interested at all.
- decision="opt_out" if you want them to stop contacting you on this channel.
- otherwise decision="none" (asking questions, thinking, giving information).
- preferred_channel: set it when the seller asks how to follow up or when you ask to switch channel, else "none".
- Answer questions about yourself truthfully according to your character (role, how many people are coming, which days)."""


class LLMCustomer:
    def __init__(self, backend):
        self.backend = backend
        self.calls = 0

    def reply(self, world, lead_id: str, agent_text: str, channel: str) -> tuple[str, dict]:
        p = world.personas[lead_id]
        sh = p.sheet
        s = world.sim[lead_id]
        signals: dict[str, Any] = {}
        tr = p.language == "tr"

        # --- count buy-asks (pushiness) across all channels
        if BUY_ASK_RE.search(agent_text):
            s["buy_asks"] = s.get("buy_asks", 0) + 1
        if s.get("annoyed"):
            return ("Lütfen artık ısrar etmeyin." if tr else "Please stop pushing."), signals

        # deterministic persona behaviours first
        if sh.get("optout_on") == channel and not s.get("switched"):
            s["switched"] = True
            signals["opt_out"] = channel
            if sh.get("switch_to"):
                signals["stated_channel"] = sh["switch_to"]
            return ((f"Lütfen bana {channel} üzerinden yazmayın, {sh.get('switch_to', '')} kullanın." if tr else
                     f"Please stop messaging me on WhatsApp — email me instead.")), signals

        quote = world.last_quote(lead_id)
        offer_txt = (f"{quote['ticket_name']} x{quote['quantity']} at {quote['amount']} {quote['currency']}" if quote else "none yet")
        hist = world.history_for(lead_id)[-14:]
        history = "\n".join(f"[{h.get('channel')}] {'SELLER' if h['who'] == 'agent' else 'YOU'}: {h['text']}" for h in hist)
        from sandbox.seed import TIERS
        catalog = {t["tier_id"]: t for t in TIERS}
        acceptable = ", ".join(f"{a['qty']} x {catalog.get(a['ticket'], {}).get('name', a['ticket'])}" for a in sh.get("acceptable", [])) or "nothing (you are not interested)"
        attending = "only you (1 person)" if p.party_size == 1 else f"{p.party_size} people including you"
        length_hint = {"voice": "This is a phone call: 1-2 short spoken sentences.",
                       "whatsapp": "This is WhatsApp: 1-2 short, casual lines.",
                       "email": "This is email: 2-4 sentences, start with a short greeting, sign with your first name."}[channel]
        system = SYSTEM.format(lang="Turkish" if tr else "English", channel_hint={"voice": "a phone call", "whatsapp": "WhatsApp", "email": "email"}[channel],
                               name=p.name, city=p.city, story=sh.get("story", ""), personality=sh.get("personality", ""),
                               life=sh.get("life", "-"), cares=sh.get("cares", "-"), style=sh.get("style", "natural"), length_hint=length_hint,
                               special=sh.get("special", ""), acceptable=acceptable, attending=attending,
                               budget=f"{sh.get('budget', {}).get('amount')} {sh.get('budget', {}).get('currency')}")
        fit = ""
        if quote:
            ok, why = self._valid_offer(quote, sh)
            fit = {"ok": "(secret) This offer FITS what you need and is within your budget — you like it. If the seller asks whether to reserve it, say yes (unless your special behaviour says otherwise).",
                   "budget": "(secret) This offer is ABOVE your budget.",
                   "wrong_offer": "(secret) This offer is NOT what you need (wrong pass or number of people)."}.get(why, "")
        user = (f"Conversation so far (all channels):\n{history or '(none)'}\n\n"
                f"Latest price the seller's system quoted you: {offer_txt}\n{fit}\n"
                f"NEW message from the seller on {channel}: {agent_text!r}\n\nRespond as JSON.")
        out = self.backend.json(system, user, SCHEMA, temperature=0.45) or {}
        if getattr(self.backend, "fatal_error", None):
            # A paid-provider billing/key failure must never masquerade as a
            # low-quality synthetic customer reply.  Session surfaces this in
            # the dashboard and stops instead of repeating a canned sentence.
            raise RuntimeError(provider_error_message(self.backend.fatal_error))
        self.calls += 1
        reply = (out.get("reply") or "").strip()
        previous_customer = [h["text"] for h in hist if h["who"] == "customer"]
        if reply and self._repeats(reply, previous_customer):
            retry = self.backend.json(system, user + "\n\nYour draft repeats an earlier customer reply. Write a DIFFERENT, concrete response to the seller's latest message. Do not restart the conversation.", SCHEMA, temperature=0.35) or {}
            reply = (retry.get("reply") or "").strip()
            if retry:
                out = retry
        if not reply:
            raise RuntimeError("Yerel persona modeli anlamlı, özgün bir yanıt üretemedi; sahte şablon yanıt gönderilmedi.")
        decision = out.get("decision", "none")
        if decision == "none" and quote and G.explicit_yes(reply) and not G.detect_opt_out(reply):
            decision = "accept"      # the words say yes -> treat as an acceptance attempt so text and signal agree
        if out.get("preferred_channel") in ("whatsapp", "email"):
            signals["stated_channel"] = out["preferred_channel"]

        # --- enforce hidden truth
        if s.get("buy_asks", 0) > sh.get("max_buy_asks", 3) and decision != "accept":
            s["annoyed"] = True
            signals["declined"] = True
            return ("Açıkçası bu kadar ısrar hoşuma gitmedi, ilgilenmiyorum." if tr else "Honestly, this is too pushy. I'm not interested."), signals
        if decision == "opt_out" or (G.detect_opt_out(reply) and decision != "accept"):
            signals["opt_out"] = "voice" if channel == "voice" else channel
            signals["hang_up"] = channel == "voice"
            return reply, signals
        if decision == "decline" or sh.get("never_buy"):
            if decision == "accept":
                reply = "No thanks, I'm not interested." if not tr else "Hayır teşekkürler, ilgilenmiyorum."
            signals["declined"] = decision in ("decline", "accept")
            return reply, signals
        if decision == "accept":
            ok, why = self._valid_offer(quote, sh)
            if ok and sh.get("defer_first_offer") and not s.get("deferred_once"):
                s["deferred_once"] = True
                return ("Eşimle konuşmam lazım, biraz düşüneyim." if tr else "I need to talk to my partner, let me think."), signals
            if not ok:
                return self._push_back(system, user, why, sh, tr) or reply, signals
            if not G.explicit_yes(reply):
                reply = reply.rstrip(".") + (". Evet, lütfen ayırın." if tr else ". Yes, please reserve it.")
            s["accepted_ticket"] = quote["ticket_type"]
            s["accepted_qty"] = quote["quantity"]
            signals["accepted"] = quote["ticket_type"]
            return reply, signals
        # a valid offer exists but the model did not accept -> fine (still thinking / asking)
        if sh.get("defer_first_offer") and quote and not s.get("deferred_once"):
            s["deferred_once"] = True
        return reply, signals

    def _push_back(self, system: str, user: str, why: str, sh: dict, tr: bool) -> str:
        """The character wanted to say yes but the offer doesn't fit their hidden truth: say why, in their own words."""
        hint = sh.get("hint_budget") if why == "budget" else sh.get("hint_wrong_offer")
        reason = {"budget": "the price is above what you can spend",
                  "wrong_offer": "this pass/quantity is not what you need",
                  "no_offer": "nothing concrete has been offered yet; you want to know which pass and price"}[why]
        out = self.backend.json(system, user + f"\n\nYou can NOT say yes to this, because {reason}. "
                                f"Say that naturally in your own words (idea: {hint!r}), without accepting.",
                                SCHEMA, temperature=0.7) or {}
        text = (out.get("reply") or "").strip()
        if not text or G.explicit_yes(text):
            return hint or ""
        return text

    @staticmethod
    def _valid_offer(quote: dict | None, sh: dict) -> tuple[bool, str]:
        if not quote:
            return False, "no_offer"
        if not any(a["ticket"] == quote["ticket_type"] and a["qty"] == quote["quantity"] for a in sh.get("acceptable", [])):
            return False, "wrong_offer"
        b = sh.get("budget", {})
        if b.get("currency") == quote["currency"] and float(quote["amount"]) > float(b.get("amount", 0)):
            return False, "budget"
        return True, "ok"

    @staticmethod
    def _repeats(text: str, previous: list[str]) -> bool:
        def normalise(value: str) -> str:
            return re.sub(r"[^\wçğıöşü]+", " ", value.lower()).strip()
        candidate = normalise(text)
        return bool(candidate and any(candidate == normalise(old) for old in previous))
