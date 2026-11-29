"""Hardened LLM brain (v2) — the SAME logic runs on a local model (tests) and on Claude (claude_v2).

Workflow pattern: code decides the conversation GOAL from state; the model
  1) extracts facts from the customer's last message (EXTRACT_SCHEMA), merged with rule-based extraction,
  2) writes the sentence for the chosen goal (WRITE_SCHEMA).
Every model output is validated and repaired; anything that still fails falls back to a deterministic
template, so a weak or misbehaving model can lower quality but never break a golden rule.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any

from agent import guardrails as G
from agent import persona as P
from agent.brain import RuleBrain
from agent.brains.backends import provider_error_message
from agent.brains.prompts_v2 import (EVENT_NOTES, EXTRACT_GUIDE, EXTRACT_SCHEMA, GOAL_GUIDE, SYSTEM_V2,
                                     WRITE_SCHEMA)

BUY_ASK_RE = G.BUY_ASK_RE
CURRENCY_AFTER_PRICE_RE = re.compile(r"(\{\{PRICE\}\})\s*(TL|TRY|USD|EUR|GBP|dolar|dollars?|euro|avro|€|\$|₺)\b", re.I)
TR_WORDS = {"ve", "bir", "için", "size", "sizin", "bu", "ile", "çok", "mı", "mi", "mu", "müsünüz", "misiniz", "merhaba",
            "teşekkürler", "teşekkür", "ederim", "olarak", "daha", "gibi", "nasıl", "ne", "hangi", "bilet", "etkinlik", "değil"}
OFFER_GOALS = {"offer", "offer_cheaper", "offer_message", "confirm_order"}
# hardening found in local tests (runs/20261128_155123_local_llm_try1):
DECLINE_RE = re.compile(r"(not interested|no thanks|no, thank|don'?t contact|won'?t (come|attend|buy)|not for me|pass on this|"
                        r"already (have|bought).{0,24}(ticket|pass)|already have my ticket|not possible (for me|this year)?|"
                        r"biletimi zaten aldım|ilgilenmiyorum|istemiyorum|gerek yok|mümkün değil|katılmayacağım|hayır,? teşekkür|almayacağım|bana uygun değil)", re.I)
PRICE_Q_RE = re.compile(r"(how much|price|cost|fiyat|ne kadar|ücret|kaça)", re.I)
GUARANTEE_Q_RE = re.compile(r"(guarantee|garanti|promise|söz veri|kesin mi|assured)", re.I)
PARTY_Q_RE = re.compile(r"(kaç kişi|kişi olarak|tek başınıza|alone|how many|colleagues|with you|ekibinizden|on your own|yanınızda)", re.I)
GENERIC_FILLER_RE = re.compile(r"\b(great question|that's great, thanks for sharing|çok güzel.{0,30}paylaş|harika,? paylaştığınız için teşekkürler|founder olarak bilinirseniz)\b", re.I)
MALFORMED_TR_INTRO_RE = re.compile(r"global\s+connect.?teny?im", re.I)


def looks_turkish(text: str) -> bool:
    """Turkish function words, or Turkish letters inside lowercase words (names like 'İstanbul'/'Şahin' don't count)."""
    words = re.findall(r"[a-zçğıöşü]+", text.lower())
    if sum(w in TR_WORDS for w in words) >= 2:
        return True
    lower_words = re.findall(r"(?<![\wÇĞİÖŞÜ])[a-zçğıöşü]+", text)
    return sum(1 for w in lower_words if re.search(r"[ğış]", w)) >= 2


def _t(lang: str, en: str, tr: str) -> str:
    return tr if lang == "tr" else en


class HardenedLLMBrain:
    def __init__(self, backend, name: str, allow_template_fallback: bool = True):
        self.backend = backend
        self.name = name
        self.allow_template_fallback = allow_template_fallback
        self.rules = RuleBrain()
        self.system = SYSTEM_V2 + "\n\n" + EVENT_NOTES
        self.catalog: list[dict] = []
        self.last_meta: dict[str, Any] = {}
        self.stats = {"llm_texts": 0, "fallback_texts": 0, "repairs": 0, "extract_llm": 0, "extract_fallback": 0}

    @property
    def stats_full(self) -> dict:
        return {**self.stats, **getattr(self.backend, "stats", {})}

    def set_catalog(self, catalog: list[dict]) -> None:
        self.catalog = catalog or []
        lines = [f"- {t['type']}: {t.get('name', '')} — {', '.join(t.get('includes') or []) or t.get('description', '')}" for t in self.catalog]
        self.system = SYSTEM_V2 + "\n\n" + EVENT_NOTES + "\n\nCatalog (prices only via {{PRICE}}):\n" + "\n".join(lines)

    # ================================================================ context rendering
    def _card(self, ctx: dict) -> str:
        lead, st = ctx["lead"], ctx["state"]
        card = {k: lead.get(k) for k in ("name", "city", "country", "language", "company", "role", "sector", "timezone",
                                         "crm_segment", "key_objection", "source")}
        card["known"] = {k: v for k, v in st["profile"].items() if v}
        card["opted_out"] = sorted(set(st.get("opt_out", [])) | set(lead.get("opt_out") or []))
        return json.dumps(card, ensure_ascii=False)

    def _history(self, ctx: dict, limit: int = 12) -> str:
        lines = []
        for h in ctx["state"].get("history", [])[-limit:]:
            if h["dir"] == "transcript":
                continue
            who = "ADA" if h["dir"] == "out" else "CUSTOMER"
            lines.append(f"[{h['channel']}] {who}: {h['text']}")
        for t in ctx.get("transcript", [])[-limit:]:
            lines.append(f"[voice] {'ADA' if t['role'] == 'agent' else 'CUSTOMER'}: {t['text']}")
        return "\n".join(lines[-limit:]) or "(no conversation yet)"

    # ================================================================ extraction
    def classify(self, ctx: dict, text: str) -> dict:
        rule = self.rules.classify(ctx, text)
        user = (f"Customer card: {self._card(ctx)}\nChannel: {ctx.get('channel')}\n"
                f"Ada's last message: {ctx.get('last_outbound', '')!r}\nCustomer's LAST message: {text!r}\n\n{EXTRACT_GUIDE}")
        r = self.backend.json(self.system, user, EXTRACT_SCHEMA, temperature=0.0)
        if not r or r.get("intent") not in EXTRACT_SCHEMA["properties"]["intent"]["enum"]:
            self.stats["extract_fallback"] += 1
            rule["wants_cheaper"] = rule.get("objection") == "price"
            rule["asks_price"] = bool(PRICE_Q_RE.search(text) and "?" in text)
            rule["asks_guarantee"] = bool(GUARANTEE_Q_RE.search(text))
            rule["need_summary"] = ""
            rule["need_confirmed"] = False
            rule["_source"] = "rules"
            return rule
        self.stats["extract_llm"] += 1
        role = r.get("role") if r.get("role") not in ("unknown", None) else None
        if role in (None, "other") and rule.get("role"):
            role = rule["role"]
        out = {
            "intent": r["intent"],
            "role": role,
            "requested_channel": r.get("requested_channel") if r.get("requested_channel") in ("whatsapp", "email") else rule.get("requested_channel"),
            "opt_out_channel": r.get("opt_out_channel") if r.get("opt_out_channel") not in ("none", None) else rule.get("opt_out_channel"),
            "objection": r.get("objection") if r.get("objection") not in ("none", None) else rule.get("objection"),
            "party_size": (r.get("party_size") or 0) if 0 < (r.get("party_size") or 0) <= 20 else rule.get("party_size"),
            "wants_cheaper": bool(r.get("wants_cheaper")),
            "attend_days": rule.get("attend_days") or ((r.get("attend_days") or 0) if 0 < (r.get("attend_days") or 0) <= 60 else None),
            "need_summary": str(r.get("need_summary") or "").strip()[:240],
            "need_confirmed": bool(r.get("need_confirmed")),
            "_source": "llm",
        }
        # safety nets: rules can only make the agent MORE careful
        if rule["intent"] == "opt_out":
            out["intent"], out["opt_out_channel"] = "opt_out", out["opt_out_channel"] or rule.get("opt_out_channel")
        if out["intent"] == "accept" and not G.explicit_yes(text):
            out["intent"] = "defer"
            out["_note"] = "llm_accept_without_explicit_yes"
        # decline is double-keyed like accept: a price complaint or a question is not a "no"
        if out["intent"] == "decline" and not DECLINE_RE.search(text):
            out["intent"] = "objection" if (out["objection"] or out["wants_cheaper"]) else ("question" if "?" in text else "defer")
            out["_note"] = "llm_decline_without_explicit_no"
        if out["intent"] in ("defer", "other", "info") and PRICE_Q_RE.search(text) and "?" in text:
            out["intent"] = "question"
        # party size only counts when the customer talks about ATTENDING (team size != attendees)
        if (out.get("party_size") or 0) > 1 and not rule.get("party_size") and not PARTY_Q_RE.search(ctx.get("last_outbound") or ""):
            out["party_size"] = None
            out["_note"] = (out.get("_note", "") + " party_size_ignored_not_asked").strip()
        out["asks_price"] = bool(PRICE_Q_RE.search(text) and "?" in text)
        out["asks_guarantee"] = bool(GUARANTEE_Q_RE.search(text))
        return out

    # ================================================================ writing
    def _write(self, ctx: dict, goal: str, channel: str, ticket: str | None = None, extra: str = "") -> dict:
        lead = ctx["lead"]
        lang = P.lang_of(lead)
        entry = P.catalog_entry(ticket) if ticket else {}
        pass_info = f"{{{{TICKET}}}} = {entry.get('name', ticket)} — includes: {', '.join(entry.get('includes') or [])}" if ticket else "none"
        last_customer = next((t["text"] for t in reversed(ctx.get("transcript", [])) if t["role"] == "customer"), None) \
            or next((h["text"] for h in reversed(ctx["state"].get("history", [])) if h["dir"] == "in"), "")
        order_info = f"Verified sandbox order reference: {ctx.get('order_id')}\n" if ctx.get("order_id") else ""
        user = (f"Customer card: {self._card(ctx)}\nLanguage to write in: {'Turkish' if lang == 'tr' else 'English'}\n"
                f"Channel: {channel}\nConversation so far:\n{self._history(ctx)}\n"
                f"Customer's last message: {last_customer!r}\nPass to mention: {pass_info}\n{extra}\n"
                f"{order_info}"
                f"GOAL = {goal}: {GOAL_GUIDE[goal]}\n"
                f"Return JSON with 'text' (Ada's message) and 'subject' ({'a short email subject' if channel == 'email' else 'empty string'}).")
        if GUARANTEE_Q_RE.search(last_customer or ""):
            user += ("\nThe customer asked about a guarantee: answer honestly that pitch slots and investor meetings are by "
                     "application and decided by the organisers (do not use the words guarantee/garanti/promise/söz).")
        has_quote = bool(ctx["state"].get("quote"))
        t0 = time.time()
        r = self.backend.json(self.system, user, WRITE_SCHEMA)
        if getattr(self.backend, "fatal_error", None):
            raise RuntimeError(provider_error_message(self.backend.fatal_error))
        text = (r or {}).get("text", "") or ""
        subject = (r or {}).get("subject") or None
        text, problems, repaired = self._validate(text, lang, goal, channel, has_quote)
        first_problems = problems
        if problems and r is not None:   # one repair round: tell the model exactly what was wrong
            fix = (f"{user}\n\nYour previous answer was rejected: {problems}. Previous answer: {text!r}\n"
                   "Rewrite it fixing exactly these problems. No money amounts or currency (only {{PRICE}}), "
                   f"write in {'Turkish' if lang == 'tr' else 'English'}, keep it short.")
            r2 = self.backend.json(self.system, fix, WRITE_SCHEMA)
            if getattr(self.backend, "fatal_error", None):
                raise RuntimeError(provider_error_message(self.backend.fatal_error))
            if r2 and r2.get("text"):
                text, problems, repaired = self._validate(r2["text"], lang, goal, channel, has_quote)
                subject = r2.get("subject") or subject
                if not problems:
                    repaired = repaired + [f"retry_fixed:{','.join(first_problems)}"]
        meta = {"goal": goal, "latency": round(time.time() - t0, 2), "problems": problems, "repaired": repaired,
                "model_error": getattr(self.backend, "last", {}).get("error")}
        if problems:
            if not self.allow_template_fallback:
                raise RuntimeError("Yerel model güvenli ve doğal bir mesaj üretemedi; şablon metin göndermek yerine görüşme durduruldu.")
            self.stats["fallback_texts"] += 1
            fb = self._template(ctx, goal, channel, ticket)
            meta.update(source="fallback_template", rejected_text=text[:300])
            self.last_meta = meta
            return {"text": fb, "subject": subject if channel == "email" else None}
        self.stats["llm_texts"] += 1
        if repaired:
            self.stats["repairs"] += 1
        meta["source"] = "llm"
        self.last_meta = meta
        if channel == "email" and "STOP" not in text:
            text += _t(lang, "\n\n(Reply STOP to opt out of emails.)", "\n\n(E-posta almak istemezseniz STOP yazmanız yeterli.)")
        return {"text": text, "subject": subject if channel == "email" else None}

    def _validate(self, text: str, lang: str, goal: str, channel: str, has_quote: bool = False) -> tuple[str, list[str], list[str]]:
        problems: list[str] = []
        repaired: list[str] = []
        text = text.strip()
        if not text:
            return text, ["empty"], repaired
        if CURRENCY_AFTER_PRICE_RE.search(text):
            text = CURRENCY_AFTER_PRICE_RE.sub(r"\1", text)
            repaired.append("currency_after_price")
        if goal in OFFER_GOALS and "{{PRICE}}" not in text:
            text += " ({{PRICE}})"
            repaired.append("price_placeholder_added")
        if goal not in OFFER_GOALS and "{{PRICE}}" in text and not has_quote:
            problems.append("price_before_quote")
        if goal not in ("offer", "offer_cheaper", "offer_message") and BUY_ASK_RE.search(text):
            problems.append("buy_ask_outside_offer")
        if re.search(r"\d{2,}", re.sub(r"\{\{\w+\}\}", "", text)) and re.search(r"(\$|€|£|₺|usd|eur|tl\b|dolar|euro|avro)", text, re.I):
            problems.append("raw_money_number")
        if G.check_outbound(text.replace("{{PRICE}}", "").replace("{{TICKET}}", "").replace("{{LIST_PRICE}}", ""), set()):
            issues = [i for i in G.check_outbound(text.replace("{{PRICE}}", "").replace("{{TICKET}}", ""), set()) if not i.startswith("unquoted_price")]
            if issues:
                problems.append("guardrail:" + ",".join(issues))
        words = len(text.split())
        if words >= 6 and (lang == "tr") != looks_turkish(text):
            problems.append("wrong_language")
        limit = {"voice": 75, "whatsapp": 90, "email": 180}.get(channel, 120)
        if words > limit:
            problems.append(f"too_long:{words}")
        if GENERIC_FILLER_RE.search(text) or MALFORMED_TR_INTRO_RE.search(text):
            problems.append("generic_or_malformed_copy")
        return text, problems, repaired

    def _template(self, ctx: dict, goal: str, channel: str, ticket: str | None) -> str:
        lead = ctx["lead"]
        lang = P.lang_of(lead)
        name = P.first_name(lead)
        follow = ctx["state"]["profile"].get("stated_channel") or lead.get("preferred_channel") or "email"
        order_ref = str(ctx.get("order_id") or "").strip()
        T = {
            "greet_and_discover": (f"Hi {name}, Ada here from Global Connect. {P.discovery_question(lead, lang)}",
                                   f"Merhaba {name}, Ada ben, Global Connect ekibinden yazıyorum. {P.discovery_question(lead, lang)}"),
            "discover_role": ("Before I suggest anything, may I clarify whether you are joining as a founder, investor, student or a professional from a company?",
                              "Bir şey önermeden önce tek bir noktayı netleştireyim: kurucu, yatırımcı, öğrenci ya da bir şirket çalışanı olarak mı katılmayı düşünürsünüz?"),
            "discover_need": ("Before we discuss a pass, what would make the trip worthwhile for you?",
                              "Bir bilet konuşmadan önce, bu yolculuğu sizin için anlamlı kılacak sonucu netleştirebilir miyiz?"),
            "ask_channel": ("Thanks for sharing. What's the best way to follow up with you, WhatsApp or email?",
                            "Paylaştığınız için teşekkürler. Takip için size hangi kanal uygun, WhatsApp mı e-posta mı?"),
            "ask_party": ("Would you attend on your own or with a co-founder or colleague?",
                          "Etkinliğe tek başınıza mı, yoksa bir kurucu ortak ya da çalışma arkadaşınızla mı katılırsınız?"),
            "offer": ("Based on what you shared, I'd suggest the {{TICKET}}. Your price is {{PRICE}}. Would you like me to reserve it?",
                      "Anlattıklarınıza göre size {{TICKET}} öneririm. Sizin için fiyat {{PRICE}}. Sizin için ayırmamı ister misiniz?"),
            "offer_cheaper": ("I understand the budget. A lighter option that still fits is the {{TICKET}} at {{PRICE}}. Should I reserve it?",
                              "Bütçenizi anlıyorum. İhtiyacınıza yine uyan daha hafif bir seçenek {{TICKET}}, fiyatı {{PRICE}}. Ayırmamı ister misiniz?"),
            "offer_message": ("Based on what you shared, the {{TICKET}} fits you best. Your price is {{PRICE}}. If you'd like me to reserve it, just reply \"yes\".",
                              "Anlattıklarınıza göre size en uygun bilet {{TICKET}}. Sizin için fiyat {{PRICE}}. Ayırmamı isterseniz \"evet\" yazmanız yeterli."),
            "handle_objection": (P.REBUTTAL["value"]["en"], P.REBUTTAL["value"]["tr"]),
            "answer_question": ("Good question — we have Standard, Founder, Investor, Student and Team passes; pitch sessions and investor meetings are by application.",
                                "Güzel soru — Standard, Founder, Investor, Student ve Team biletlerimiz var; pitch oturumları ve yatırımcı görüşmeleri başvuruyla."),
            "confirm_order": (f"Done! Your {{TICKET}} is confirmed at {{PRICE}}." + (f" Your sandbox order reference is {order_ref}." if order_ref else "") + " Event details will follow before the event. Thank you!",
                              f"Tamamdır! {{TICKET}} biletiniz {{PRICE}} fiyatla onaylandı." + (f" Sandbox sipariş referansınız: {order_ref}." if order_ref else "") + " Etkinlik öncesi detayları göndereceğiz. Teşekkürler!"),
            "pending_order": ("Thanks — we received your {{TICKET}} request at {{PRICE}}. The organisers are reviewing eligibility; this is not confirmed yet. We will update you when that review is complete.",
                              "Teşekkürler — {{TICKET}} için {{PRICE}} tutarındaki talebinizi aldık. Organizasyon ekibi uygunluğu inceliyor; sipariş henüz onaylanmadı. İnceleme tamamlandığında size bilgi vereceğiz."),
            "acknowledge_opt_out": ("Understood, sorry for the bother — we won't contact you here again.",
                                    "Anlaşıldı, rahatsızlık için özür dilerim — bu kanaldan bir daha ulaşmayacağız."),
            "close_politely": (f"No pressure at all — I'll send the details on {follow} so you can decide in your own time. Thanks!",
                               f"Hiç acele yok — detayları {follow} üzerinden göndereyim, dilediğiniz zaman karar verirsiniz. Teşekkürler!"),
            "close_lost": ("Thank you for letting me know. If anything changes, I'm here.",
                           "Haber verdiğiniz için teşekkürler. Bir şey değişirse buradayım."),
            "discovery_message": (f"Hi {name}, this is Ada from Global Connect — an İstanbul event for the diaspora startup community. Could you tell me a bit about yourself and your role, so I can suggest the right pass?",
                                  f"Merhaba {name}, ben Global Connect'ten Ada — İstanbul'da diaspora girişim topluluğu için bir etkinlik düzenliyoruz. Size doğru bileti önerebilmem için kendinizden ve rolünüzden bahseder misiniz?"),
            "reminder": ("Just a gentle check-in on the pass I mentioned — happy to answer any questions, no pressure.",
                         "Bahsettiğim biletle ilgili kısa bir hatırlatma — sorunuz varsa memnuniyetle yanıtlarım, hiçbir baskı yok."),
        }
        if goal == "handle_objection":
            obj = ctx.get("objection") or "value"
            return P.REBUTTAL.get(obj, P.REBUTTAL["value"])[lang]
        en, tr = T.get(goal, T["close_politely"])
        return tr if lang == "tr" else en

    # ================================================================ voice call policy
    def call_next(self, ctx: dict) -> dict:
        lead, st, call = ctx["lead"], ctx["state"], ctx["call"]
        transcript = ctx["transcript"]
        n_agent = sum(1 for t in transcript if t["role"] == "agent")
        last = transcript[-1]["text"] if transcript else ""
        out: dict[str, Any] = {"utterance": "", "action": "ask", "ticket_type": None, "quantity": None,
                               "role": None, "party_size": None, "stated_channel": None, "customer_said_yes": False}
        facts: dict[str, Any] = {}
        if n_agent > 0:
            last_agent = next((t["text"] for t in reversed(transcript) if t["role"] == "agent"), "")
            facts = self.classify({**ctx, "channel": "voice", "last_outbound": last_agent}, last)
            call.setdefault("facts", []).append({k: v for k, v in facts.items() if not k.startswith("_")})
        role = facts.get("role") or st["profile"].get("role")
        party = facts.get("party_size") or st["profile"].get("party_size")
        days = facts.get("attend_days") or st["profile"].get("attend_days")
        out["attend_days"] = days
        chan = facts.get("requested_channel")
        out.update(role=role, party_size=party, stated_channel=chan)
        intent = facts.get("intent")
        if facts.get("need_confirmed") and facts.get("need_summary"):
            call["need_confirmed"] = True
            call["need_summary"] = facts["need_summary"]
        goal = None
        ticket = qty = None

        if n_agent == 0:
            goal = "greet_and_discover"
            call["asked_role"] = 1
        elif intent == "opt_out":
            goal, out["action"], out["opt_out"] = "acknowledge_opt_out", "end", True
        elif intent == "accept" and st.get("quote"):
            out.update(action="close_won", customer_said_yes=True)
            self.last_meta = {"goal": "close_won", "source": "policy", "facts": facts}
            return out
        elif intent == "decline":
            goal, out["action"], out["declined"] = "close_lost", "end", True
        elif not role and call.get("asked_role", 0) < 2:
            goal = "discover_role"
            call["asked_role"] = call.get("asked_role", 0) + 1
        elif (intent == "objection" or facts.get("wants_cheaper")) and not st.get("quote"):
            # Earn the right to discuss a pass: answer the concern first.
            # An objection is useful discovery, not a cue to advance a fixed
            # questionnaire or reveal a price immediately.
            goal = "handle_objection"
            call["objection_handled"] = True
        elif intent == "objection" or facts.get("wants_cheaper"):
            if facts.get("objection") == "price" or facts.get("wants_cheaper"):
                call["price_objections"] = call.get("price_objections", 0) + 1
            cheaper = self._cheaper(st, role, party)
            if cheaper and (facts.get("wants_cheaper") or call.get("price_objections", 0) >= 2):
                goal, ticket, qty = "offer_cheaper", cheaper[0], cheaper[1]
                call["downgraded"] = cheaper
            elif not call.get("objection_handled"):
                goal = "handle_objection"
                call["objection_handled"] = True
            else:
                goal, out["action"] = "close_politely", "end"
        elif not call.get("need_confirmed"):
            # The CRM role can guide the conversation, but it is not enough
            # to justify a recommendation. Learn the person's own decision
            # criteria before discussing a product.
            goal = "discover_need"
            call["asked_need"] = call.get("asked_need", 0) + 1
        elif role and not party and not call.get("asked_party") and role != "team_founder":
            goal = "ask_party"
            call["asked_party"] = True
        elif intent == "defer" and st.get("quote") and not st["profile"].get("stated_channel") and not chan:
            # Ask a channel only when a follow-up is actually useful, rather
            # than using it as the second question of every first call.
            goal = "ask_channel"
            call["asked_channel"] = True
        if goal is None and role:
            ticket, qty = call.get("downgraded") or P.ticket_for(role, party, days)
            last_offer = call["offers"][-1] if call.get("offers") else None
            if f"{ticket}x{qty}" != last_offer and len(call.get("offers", [])) < 3:
                goal = "offer"
            elif intent == "question":
                goal, ticket = "answer_question", None
            else:
                goal, out["action"], ticket = "close_politely", "end", None
        if goal is None:
            goal, out["action"] = "close_politely", "end"
        if goal in ("offer", "offer_cheaper"):
            out.update(action="offer", ticket_type=ticket, quantity=qty)
        elif goal == "handle_objection":
            out["action"] = "handle_objection"
        extra = f"Customer facts just extracted: {json.dumps({k: v for k, v in facts.items() if not k.startswith('_')}, ensure_ascii=False)}" if facts else ""
        w = self._write({**ctx, "objection": facts.get("objection")}, goal, "voice", ticket, extra)
        out["utterance"] = w["text"]
        self.last_meta = {**self.last_meta, "facts_source": facts.get("_source"), "intent": intent}
        return out

    def _cheaper(self, st: dict, role: str | None, party: int | None) -> tuple[str, int] | None:
        # A lower price is not a valid reason to give a role-specific buyer
        # the wrong product.  A new role/need is learned by the normal
        # classifier and then mapped to a fresh server quote.
        return None

    # ================================================================ follow-up messages
    def compose(self, ctx: dict, purpose: str) -> dict:
        goal = {"discovery": "discovery_message", "offer": "offer_cheaper_message" if ctx.get("cheaper") else "offer_message",
                "objection": "handle_objection", "reminder": "reminder", "answer": "answer_question", "lost": "close_lost",
                "confirm": "confirm_order", "pending": "pending_order"}.get(purpose, "reminder")
        if goal == "offer_cheaper_message":
            goal = "offer_cheaper"
        ticket = ctx.get("ticket") if goal in ("offer_message", "offer_cheaper", "confirm_order", "pending_order") else None
        return self._write(ctx, goal, ctx["channel"], ticket)
