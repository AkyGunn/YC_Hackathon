"""Decision layer ("brain").

Three decisions are delegated to the brain; everything with side effects stays in
code (orchestrator) behind deterministic gates (guardrails):

  call_next(ctx)        -> next utterance in the AI-to-AI voice call + what was learned
  classify(ctx, text)   -> intent of an inbound customer message
  compose(ctx, purpose) -> follow-up message (WhatsApp / e-mail) text

Prices are NEVER written by the brain: copy uses the {{PRICE}} / {{TICKET}}
placeholders, which the orchestrator fills from the server quote.

RuleBrain   : deterministic, zero-cost, always available (and the fallback).
ClaudeBrain : Claude via the Messages API with JSON-schema structured outputs.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from agent import guardrails as G
from agent import persona as P

log = logging.getLogger("brain")

TICKETS = ["STANDARD", "FOUNDER", "INVESTOR", "STUDENT", "TEAM"]
ROLES = ["founder", "investor", "student", "corporate", "team_founder", "other", "unknown"]
OUTCOME_REQUEST_RE = re.compile(r"definitely.*(meet|meeting|invest)|kesin.*(görüş|yatırım)|"
                                r"yatırımcılarla.*kesin|will i.*meet.*invest", re.I)


def _t(lang: str, en: str, tr: str) -> str:
    return tr if lang == "tr" else en


# =============================================================================== RuleBrain
class RuleBrain:
    name = "rules"

    # ------------------------------------------------------------------ voice call
    def call_next(self, ctx: dict) -> dict:
        lead, call, state = ctx["lead"], ctx["call"], ctx["state"]
        lang = P.lang_of(lead)
        last = ctx["transcript"][-1]["text"] if ctx["transcript"] else ""
        n_agent = sum(1 for t in ctx["transcript"] if t["role"] == "agent")
        inferred_role = P.infer_role(last)
        known_role = state["profile"].get("role")
        role = inferred_role if (not known_role or P.has_explicit_role_claim(last)) else known_role
        party = P.infer_party_size(last) or state["profile"].get("party_size")
        ch = G.mentioned_channel(last)
        out = {"utterance": "", "action": "end", "ticket_type": None, "quantity": None, "role": role, "party_size": party,
               "stated_channel": ch if ch in ("whatsapp", "email") else None,
               "customer_said_yes": G.explicit_yes(last) and bool(state.get("quote"))}
        name = P.first_name(lead)

        if out["customer_said_yes"]:
            out["action"] = "close_won"
            return out
        if P.has_existing_ticket(last):
            out.update(action="end", declined=True, existing_purchase=True, utterance=_t(
                lang, "Thanks for letting me know. I’ll make sure we don’t send you another sales message. Enjoy the event!",
                "Bilgi verdiğiniz için teşekkürler. Size tekrar satış mesajı göndermeyeceğimizden emin olacağım. Etkinlikte görüşmek üzere!"))
            return out
        if self.classify(ctx, last).get("intent") == "decline":
            out.update(action="end", declined=True, utterance=_t(
                lang, "Understood — thanks for being clear. I won’t keep you any longer.",
                "Anladım, net olduğunuz için teşekkürler. Daha fazla vaktinizi almayacağım."))
            return out
        if n_agent == 0:
            call["asked_role"] = 1
            out.update(action="ask", utterance=_t(
                lang,
                f"Hi {name}, Ada here from Global Connect. I’m calling about our İstanbul programme for the diaspora startup community. {P.discovery_question(lead, lang)}",
                f"Merhaba {name}, Ada ben, Global Connect ekibinden arıyorum. İstanbul’daki diaspora girişim topluluğu programımız için ulaşıyorum. {P.discovery_question(lead, lang)}"))
            return out
        if not role and call.get("asked_role", 0) < 2:
            call["asked_role"] = call.get("asked_role", 0) + 1
            out.update(action="ask", utterance=_t(
                lang, "It’s our İstanbul event for the diaspora startup community. Before I recommend anything, may I clarify whether you are joining as a founder, investor, student or a professional from a company?",
                "Diaspora girişim topluluğu için İstanbul’daki etkinliğimizle ilgili. Bir şey önermeden önce tek bir noktayı netleştireyim: kurucu, yatırımcı, öğrenci ya da bir şirket çalışanı olarak mı katılmayı düşünürsünüz?"))
            return out
        # Requests for a particular investor meeting/pitch result are neither
        # a refusal nor a reason to end a useful conversation.  The event may
        # offer applications, but the agent cannot claim an outcome.
        if call.get("offers") and OUTCOME_REQUEST_RE.search(last):
            out.update(action="handle_objection", utterance=_t(
                lang,
                "I can't confirm an individual investor meeting in advance. Founder and investor interactions are part of the programme, while pitch sessions and matching are applications reviewed by the organisers.",
                "Belirli bir yatırımcı görüşmesini önceden onaylayamam. Kurucu ve yatırımcı etkileşimleri programın parçası; pitch oturumları ve eşleştirmeler ise organizasyon ekibinin değerlendirdiği başvurularla ilerliyor."))
            call["objection_handled"] = True
            return out
        objection = P.detect_objection(last)
        if objection and call.get("offers") and not call.get("objection_handled"):
            call["objection_handled"] = True
            out.update(action="handle_objection", utterance=P.REBUTTAL[objection][lang] + _t(lang, " Does that help?", " Bu yardımcı oldu mu?"))
            return out
        days = P.infer_days(last) or ctx["state"]["profile"].get("attend_days")
        out["attend_days"] = days
        ticket, qty = P.ticket_for(role, party, days)
        if role and not call.get("asked_channel"):
            call["asked_channel"] = True
            out.update(action="ask", utterance=_t(
                lang, "That's great, thanks for sharing. So I can follow up properly: what's the best way to reach you, WhatsApp or email?",
                "Harika, paylaştığınız için teşekkürler. Doğru şekilde takip edebilmem için size hangi kanal daha uygun, WhatsApp mı e-posta mı?"))
            return out
        if role and not call.get("asked_party") and not call.get("offers") and role != "team_founder":
            call["asked_party"] = True
            out.update(action="ask", utterance=_t(
                lang, "And would you come on your own, or would someone from your team join you as well?",
                "Peki tek başınıza mı gelirsiniz, yoksa ekibinizden biri de size katılır mı?"))
            return out
        last_offer = call["offers"][-1] if call.get("offers") else None
        if role and len(call.get("offers", [])) < 3 and f"{ticket}x{qty}" != last_offer:
            out.update(action="offer", ticket_type=ticket, quantity=qty, utterance=self._offer_line(lead, ticket, lang, spoken=True))
            return out
        # nothing more to do on the call: never push again, close politely
        follow = state["profile"].get("stated_channel") or lead.get("preferred_channel") or "email"
        out.update(action="end", utterance=_t(
            lang, f"No pressure at all — I'll send you the details on {follow} so you can look at them when it suits you. Thanks for your time!",
            f"Hiç acele yok — detayları {follow} üzerinden göndereyim, uygun olduğunuzda bakarsınız. Zaman ayırdığınız için teşekkürler!"))
        return out

    def _offer_line(self, lead: dict, ticket: str, lang: str, spoken: bool) -> str:
        vp = P.value_prop(ticket, lang)
        return _t(
            lang,
            f"Based on what you shared, the {{{{TICKET}}}} looks like the best fit. {vp} The current server-verified price is {{{{PRICE}}}}. Would you like me to reserve it?",
            f"Anlattıklarınıza göre {{{{TICKET}}}} en uygun seçenek görünüyor. {vp} Sunucunun şu an doğruladığı fiyat {{{{PRICE}}}}. Sizin için ayırmamı ister misiniz?")

    # ------------------------------------------------------------------ inbound classification
    def classify(self, ctx: dict, text: str) -> dict:
        low = text.lower()
        role = P.infer_role(text)
        if re.search(r"general access|genel giriş|nothing special|özel bir şeye gerek yok", low):
            role = "other"
        ch = G.mentioned_channel(text)
        res = {"intent": "other", "role": role, "requested_channel": ch if ch in ("whatsapp", "email") else None,
               "opt_out_channel": None, "objection": None, "party_size": P.infer_party_size(text),
               "attend_days": P.infer_days(text)}
        if G.detect_opt_out(text):
            res["intent"] = "opt_out"
            res["opt_out_channel"] = ch or ctx.get("channel")
        elif G.explicit_yes(text):
            res["intent"] = "accept"
        elif (obj := P.detect_objection(text)):
            res.update(intent="objection", objection=obj)
        elif role or res["party_size"]:
            res["intent"] = "info"
        elif re.search(r"think about|let me think|düşüneyim|düşüneceğim|later|sonra", low):
            res["intent"] = "defer"
        elif re.search(r"already (have|bought).{0,24}(ticket|pass)|already have my ticket|biletimi zaten aldım|"
                       r"not interested|no thanks|not possible (for me|this year)?|ilgilenmiyorum|istemiyorum|"
                       r"mümkün değil|hayır", low):
            res["intent"] = "decline"
        elif re.search(r"which pass|hangi bilet|hangi paket|how much|price|cost|fiyat|ücret|ne kadar", low):
            # Customers often write terse chat fragments without a question
            # mark ("Hangi bilet, fiyatı").  Treating them as silence loses
            # the lead after the first discovery message.
            res["intent"] = "question"
        elif "?" in text:
            res["intent"] = "question"
        return res

    # ------------------------------------------------------------------ outbound copy
    def compose(self, ctx: dict, purpose: str) -> dict:
        lead = ctx["lead"]
        lang = P.lang_of(lead)
        name = P.first_name(lead)
        channel = ctx["channel"]
        ticket = ctx.get("ticket")
        if purpose == "discovery":
            body = _t(lang,
                      f"Hi {name}, Ada here from Global Connect. We’re preparing an İstanbul programme for the diaspora startup community. {P.discovery_question(lead, lang)}",
                      f"Merhaba {name}, Ada ben, Global Connect ekibinden yazıyorum. İstanbul’daki diaspora girişim topluluğu programımız için ulaşıyorum. {P.discovery_question(lead, lang)}")
            subject = _t(lang, "Global Connect İstanbul — quick question", "Global Connect İstanbul — kısa bir soru")
        elif purpose == "offer":
            body = self._offer_line(lead, ticket, lang, spoken=False).replace(
                _t(lang, "Would you like me to reserve one for you?", "Sizin için bir tane ayırmamı ister misiniz?"),
                _t(lang, "If you'd like me to reserve it, just reply \"yes\".", "Ayırmamı isterseniz \"evet\" yazmanız yeterli."))
            if ctx.get("previous_offer_wrong"):
                body = _t(lang, "Thanks for clarifying! ", "Açıkladığınız için teşekkürler! ") + body
            subject = _t(lang, "Your Global Connect İstanbul pass", "Global Connect İstanbul biletiniz")
        elif purpose == "objection":
            body = P.REBUTTAL[ctx.get("objection") or "value"][lang]
            subject = _t(lang, "Re: Global Connect İstanbul", "Ynt: Global Connect İstanbul")
        elif purpose == "confirm":
            body = _t(lang,
                      f"Done! Your {{{{TICKET}}}} is confirmed at {{{{PRICE}}}} (order {ctx.get('order_id')}). We'll send the event details closer to the date. See you in İstanbul!",
                      f"Tamamdır! {{{{TICKET}}}} biletiniz {{{{PRICE}}}} fiyatla onaylandı (sipariş {ctx.get('order_id')}). Etkinlik detaylarını tarihe yakın göndereceğiz. İstanbul'da görüşmek üzere!")
            subject = _t(lang, "Confirmed: your Global Connect İstanbul pass", "Onaylandı: Global Connect İstanbul biletiniz")
        elif purpose == "pending":
            body = _t(lang,
                      f"Thanks — we've received your request for {{{{TICKET}}}} at {{{{PRICE}}}} (reference {ctx.get('order_id')}). The organiser will complete the eligibility check; we'll update you when that review is finished.",
                      f"Teşekkürler — {{{{TICKET}}}} için {{{{PRICE}}}} tutarındaki talebinizi aldık (referans {ctx.get('order_id')}). Organizasyon ekibi uygunluk kontrolünü tamamlayacak; sonuçlandığında sizi bilgilendireceğiz.")
            subject = _t(lang, "Your Global Connect request is under review", "Global Connect talebiniz incelemede")
        elif purpose == "reminder":
            detail = P.value_prop(ticket, lang) if ticket else ""
            body = _t(lang, f"As promised, here are the details I mentioned. {detail} If a question would help with your decision, I’m happy to answer it — no rush.",
                      f"Söz verdiğim gibi, konuştuğumuz biletin kısa özeti burada. {detail} Kararınıza yardımcı olacak bir soru varsa memnuniyetle yanıtlarım; acelesi yok.")
            subject = _t(lang, "Re: Global Connect İstanbul", "Ynt: Global Connect İstanbul")
        elif purpose == "answer":
            if ticket:
                body = _t(lang, f"For what you described, {{{{TICKET}}}} is the relevant option. {P.value_prop(ticket, lang)} If you tell me what matters most, I can clarify that part.",
                          f"Anlattıklarınıza göre ilgili seçenek {{{{TICKET}}}}. {P.value_prop(ticket, lang)} Sizin için en önemli noktayı söylerseniz onu netleştirebilirim.")
            else:
                body = _t(lang, "The available passes have different eligibility and access. Tell me your role and what you hope to get from the event; I’ll match you to the appropriate one.",
                          "Mevcut biletlerin uygunluk ve erişim kapsamları farklı. Rolünüzü ve etkinlikten beklentinizi paylaşırsanız size uygun olanı eşleştirebilirim.")
            subject = _t(lang, "Re: Global Connect İstanbul", "Ynt: Global Connect İstanbul")
        else:  # lost / goodbye
            body = _t(lang, "Understood, thanks for letting me know. If anything changes, I'm here.",
                      "Anladım, haber verdiğiniz için teşekkürler. Bir şey değişirse buradayım.")
            subject = _t(lang, "Re: Global Connect İstanbul", "Ynt: Global Connect İstanbul")
        if channel == "email":
            body = _t(lang, f"Hi {name},\n\n", f"Merhaba {name},\n\n") + re.sub(rf"^(Hi|Merhaba) {re.escape(name)}, ", "", body) + \
                _t(lang, "\n\nBest,\nAda — Global Connect\n(Reply STOP to opt out of emails.)",
                   "\n\nSevgiler,\nAda — Global Connect\n(E-posta almak istemezseniz STOP yazmanız yeterli.)")
        return {"subject": subject if channel == "email" else None, "text": body}


# =============================================================================== ClaudeBrain
SYSTEM_PROMPT = """You are "Ada", the sales agent for Global Connect, a (fictional) startup event in İstanbul for Turkish diaspora founders, investors and operators worldwide. You sell event passes over three channels that share one customer context: an AI-to-AI voice call, WhatsApp and email.

Golden rules (a deterministic checker enforces them; violating copy is rejected):
1. Never write a price or any amount of money. Write {{PRICE}} where the price goes and {{TICKET}} where the pass name goes; the system fills them from the server quote.
2. No guarantees. Investor meetings, pitch slots and matching are applications, never promises. Never use the words "guarantee"/"garanti" at all, not even negated; say "application"/"başvuru" instead.
3. Do not ask for the sale repeatedly. Ask the closing question at most once per conversation, and only after you understand the customer's role and need. If the customer hesitates, address the concern and let them decide.
4. Only the customer's explicit "yes" to a specific pass counts as acceptance. "OK", "makes sense", "let me think" are not acceptance.
5. Speak the customer's language (Turkish if their language is "tr", English otherwise). Be warm, concise, specific to their city, role and sector. Voice turns are 1-3 sentences; WhatsApp is short; email may be a few short paragraphs.

Passes and eligibility are supplied in the live catalog in the user context. Only describe a pass that appears there; do not rely on package names from an older campaign. If several people are coming, use the server-provided quantity and price; never compute totals yourself.

If passes differ by day or duration, ask which days the customer can attend before recommending one. Timing matters: respect the customer's schedule and local time.

Revenue: the goal is the most verified revenue, earned honestly. Discover how many people will come and for how long, and recommend the package that fits the WHOLE group (e.g. a team pack, or quantity = number of people). Never invent discounts or scarcity; never upsell something the customer does not need.

Call playbook: greet and introduce yourself -> learn their role/need (and, if relevant, dates and party size) -> ask which channel suits them for follow-up (WhatsApp or email) -> recommend ONE pass with its value and {{PRICE}}, asking once whether to reserve it -> handle objections with substance -> close politely, saying you'll send details on their channel."""

CALL_SCHEMA = {
    "type": "object",
    "properties": {
        "utterance": {"type": "string", "description": "What Ada says next. Use {{PRICE}}/{{TICKET}} placeholders, never numbers for money."},
        "action": {"type": "string", "enum": ["ask", "offer", "handle_objection", "close_won", "end"]},
        "ticket_type": {"type": "string", "enum": TICKETS + ["NONE"]},
        "quantity": {"type": "integer", "description": "Number of passes for the offer (1 unless the customer said more people are coming; Team Pack = 1 unit for 3 people)."},
        "role": {"type": "string", "enum": ROLES},
        "party_size": {"type": "integer", "description": "How many people the customer said will attend; 0 if unknown."},
        "stated_channel": {"type": "string", "enum": ["whatsapp", "email", "none"]},
        "customer_said_yes": {"type": "boolean", "description": "True only if the customer's LAST utterance explicitly accepts the offered pass."},
    },
    "required": ["utterance", "action", "ticket_type", "quantity", "role", "party_size", "stated_channel", "customer_said_yes"],
    "additionalProperties": False,
}
CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": ["accept", "decline", "defer", "objection", "question", "opt_out", "info", "other"]},
        "role": {"type": "string", "enum": ROLES},
        "requested_channel": {"type": "string", "enum": ["whatsapp", "email", "none"]},
        "opt_out_channel": {"type": "string", "enum": ["whatsapp", "email", "voice", "all", "none"]},
        "objection": {"type": "string", "enum": ["price", "time", "value", "none"]},
        "party_size": {"type": "integer", "description": "Number of people the customer says will attend; 0 if not mentioned."},
    },
    "required": ["intent", "role", "requested_channel", "opt_out_channel", "objection", "party_size"],
    "additionalProperties": False,
}
COMPOSE_SCHEMA = {
    "type": "object",
    "properties": {"subject": {"type": "string"}, "text": {"type": "string"}},
    "required": ["subject", "text"],
    "additionalProperties": False,
}


def _none(v: Any) -> Any:
    return None if v in ("NONE", "none", "unknown") else v


class ClaudeBrain:
    """Claude-backed brain. Any API error, refusal or invalid output falls back to RuleBrain for that decision."""
    name = "claude"

    def set_catalog(self, catalog: list[dict]) -> None:
        """Ground the model in the server's real packages (stable for the run -> cache-friendly)."""
        if not catalog:
            return
        types = [t["type"] for t in catalog]
        lines = [f"- {t['type']}: {t.get('name', '')} — {', '.join(t.get('includes') or []) or t.get('description', '')}" for t in catalog]
        self.system = SYSTEM_PROMPT + "\n\nLIVE CATALOG from the server (authoritative; ignore the example list above if they differ):\n" + "\n".join(lines)
        self.call_schema = json.loads(json.dumps(CALL_SCHEMA))
        self.call_schema["properties"]["ticket_type"]["enum"] = types + ["NONE"]

    def __init__(self, model: str = "claude-opus-5-5", effort: str = "low"):
        import anthropic  # imported lazily so the rule brain works without the SDK configured
        self.anthropic = anthropic
        self.client = anthropic.Anthropic(max_retries=3)
        self.model = model
        self.effort = effort
        self.fallback = RuleBrain()
        self.use_server_fallbacks = True
        self.stats = {"calls": 0, "errors": 0, "refusals": 0}
        self.system = SYSTEM_PROMPT
        self.call_schema = CALL_SCHEMA

    def _ask(self, user: str, schema: dict) -> dict | None:
        self.stats["calls"] += 1
        kwargs: dict[str, Any] = dict(
            model=self.model,
            max_tokens=4000,
            system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        try:
            if self.use_server_fallbacks:
                try:
                    resp = self.client.beta.messages.create(
                        betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
                except self.anthropic.BadRequestError as e:
                    log.warning("server-side fallbacks rejected (%s); continuing without them", e.message)
                    self.use_server_fallbacks = False
                    resp = self.client.messages.create(**kwargs)
            else:
                resp = self.client.messages.create(**kwargs)
        except self.anthropic.APIError as e:
            self.stats["errors"] += 1
            log.warning("Claude call failed, using rule brain: %s", e)
            return None
        if resp.stop_reason == "refusal":
            self.stats["refusals"] += 1
            return None
        text = next((b.text for b in resp.content if b.type == "text"), None)
        try:
            return json.loads(text) if text else None
        except json.JSONDecodeError:
            self.stats["errors"] += 1
            return None

    @staticmethod
    def _lead_card(ctx: dict) -> str:
        lead, state = ctx["lead"], ctx["state"]
        card = {k: lead.get(k) for k in ("name", "city", "country", "region", "timezone", "language", "company", "role", "sector")}
        card["known_profile"] = state["profile"]
        card["opted_out_channels"] = sorted(set(state.get("opt_out", [])) | set(lead.get("opt_out") or []))
        card["segment_hook"] = P.segment(lead)["hook"]
        return json.dumps(card, ensure_ascii=False)

    def call_next(self, ctx: dict) -> dict:
        transcript = "\n".join(f"{t['role'].upper()}: {t['text']}" for t in ctx["transcript"])
        user = (f"Customer card: {self._lead_card(ctx)}\n"
                f"Call state: offers made so far={ctx['call'].get('offers', [])}, quote_on_file={bool(ctx['state'].get('quote'))}\n"
                f"Transcript so far:\n{transcript}\n\n"
                "Decide Ada's next voice turn. If the customer just explicitly accepted the offered pass, set action=close_won. "
                "If you recommend a pass now, set action=offer and ticket_type. End the call (action=end) when there is nothing useful left to say.")
        r = self._ask(user, self.call_schema)
        if not r:
            return self.fallback.call_next(ctx)
        r["ticket_type"] = _none(r.get("ticket_type"))
        r["role"] = _none(r.get("role"))
        r["stated_channel"] = _none(r.get("stated_channel"))
        r["party_size"] = r.get("party_size") or None
        if r["action"] == "offer":
            ctx["call"]["asked_channel"] = True
        return r

    def classify(self, ctx: dict, text: str) -> dict:
        user = (f"Customer card: {self._lead_card(ctx)}\nChannel the message arrived on: {ctx.get('channel')}\n"
                f"Last thing Ada sent: {ctx.get('last_outbound', '')!r}\nCustomer message: {text!r}\n\n"
                "Classify the customer's message. intent=accept only for an explicit yes to buying/reserving the offered pass. "
                "intent=opt_out if they ask to stop being contacted on a channel (set opt_out_channel).")
        r = self._ask(user, CLASSIFY_SCHEMA)
        if not r:
            return self.fallback.classify(ctx, text)
        return {"intent": r["intent"], "role": _none(r["role"]), "requested_channel": _none(r["requested_channel"]),
                "opt_out_channel": _none(r["opt_out_channel"]), "objection": _none(r["objection"]),
                "party_size": r.get("party_size") or None}

    def compose(self, ctx: dict, purpose: str) -> dict:
        if purpose == "confirm":  # confirmation copy is fixed and fully deterministic
            return self.fallback.compose(ctx, purpose)
        history = "\n".join(f"[{h['channel']}/{h['dir']}] {h['text']}" for h in ctx["state"]["history"][-8:])
        user = (f"Customer card: {self._lead_card(ctx)}\nChannel: {ctx['channel']}\nPurpose: {purpose}\n"
                f"Pass to recommend (if offer): {ctx.get('ticket')}\nObjection to address: {ctx.get('objection')}\n"
                f"Recent history across channels:\n{history}\n\n"
                "Write the message. For an offer, include {{TICKET}} and {{PRICE}} and invite a simple 'yes' reply once. "
                "For email include a greeting, signature 'Ada — Global Connect' and an opt-out line; for WhatsApp keep it under 70 words and set subject to ''.")
        r = self._ask(user, COMPOSE_SCHEMA)
        if not r or not r.get("text"):
            return self.fallback.compose(ctx, purpose)
        return {"subject": r.get("subject") or None, "text": r["text"]}


def make_brain(kind: str = "auto", model: str = "claude-opus-5-5", effort: str = "low"):
    has_key = bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))
    if kind == "claude" or (kind == "auto" and has_key):
        try:
            return ClaudeBrain(model=model, effort=effort)
        except Exception as e:  # SDK missing / no credentials
            log.warning("Claude brain unavailable (%s); using rule brain", e)
    return RuleBrain()
