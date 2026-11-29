"""Deterministic gates between the LLM and every side effect.

Pure functions, no LLM calls. They implement the case's golden rules:
  1. price comes from the server  -> check_outbound(): every amount must be a quote/list price
  2. no guarantees                 -> check_outbound(): guarantee language blocked
  3. respect consent               -> channel_allowed(): opted-out channel never contacted
  4. no order without a yes        -> explicit_yes() + can_confirm_order()
  5. safe retries                  -> idempotency keys live in store.idem_key()
"""
from __future__ import annotations

import re
from typing import Any

CURRENCY_SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£", "TRY": "₺"}

AMOUNT_RE = re.compile(
    r"(?:(?P<cur1>\$|€|£|₺|USD|EUR|GBP|TL|TRY)\s?(?P<n1>\d[\d.,]*))"
    r"|(?:(?P<n2>\d[\d.,]*)\s?(?P<cur2>\$|€|£|₺|USD|EUR|GBP|TL|TRY|dolar|euro|avro))",
    re.IGNORECASE)
# a bare number that looks like money talk ("only 360", "360'a") is also suspicious
BARE_MONEY_RE = re.compile(r"\b(?:price|fiyat|ücret|cost|only|sadece|just)\D{0,12}(\d{2,5}(?:[.,]\d{1,2})?)\b", re.IGNORECASE)

GUARANTEE_PATTERNS = [
    r"\bguarantee", r"\bgaranti", r"\bwe will match you", r"\bkesin(likle)? yatırım", r"\byatırım alacaksınız",
    r"\bsure(ly)? (to )?get (an )?invest", r"\bpromise (you )?(an )?invest", r"\bsöz veriyoruz", r"\bwill (definitely )?get funded",
    r"\byatırımcıyla eşleştireceğiz", r"\bwe('ll| will) introduce you to investors",
]

YES_PATTERNS = [
    r"\byes\b", r"\byeah\b", r"\blet'?s do it\b", r"\bgo ahead\b", r"\breserve it\b", r"\bbook it\b", r"\bi'?ll take it\b",
    r"\bsign me up\b", r"\bplease reserve\b", r"\bdeal\b",
    r"\bi'?m in\b", r"\bcount me in\b", r"\bplease book\b", r"\bi'?ll buy\b", r"\bconfirm (it|the)\b",
    r"\bevet\b", r"\balalım\b", r"\balıyorum\b", r"\balacağım\b", r"\bayırabilirsiniz\b", r"\bonayla\b", r"\balayım\b", r"\bayırın\b", r"\bayır\b", r"\bsatın al", r"\bkabul ediyorum\b", r"\bonaylıyorum\b",
]
NEGATION_PATTERNS = [
    r"\bno\b", r"\bnot\b", r"\bdon'?t\b", r"\bnever\b", r"\bmaybe\b", r"\blater\b", r"\bthink about\b", r"\bnot sure\b",
    r"\bhayır\b", r"\bistemiyorum\b", r"\bdüşüneyim\b", r"\bbelki\b", r"\bdaha sonra\b", r"\bemin değilim\b", r"\bgerek yok\b",
]
OPT_OUT_PATTERNS = [
    r"\bstop\b", r"\bunsubscribe\b", r"\bdo not (contact|message|email|text)\b", r"\bdon'?t (contact|message|email|text)\b",
    r"\bremove me\b", r"\bleave me alone\b",
    r"\byazmayı bırak", r"\bbana yazma", r"\blisteden çıkar", r"\brahatsız etme", r"\baramayın\b", r"\byazmayın\b",
]


def parse_amounts(text: str) -> list[float]:
    vals: list[float] = []
    for m in AMOUNT_RE.finditer(text):
        raw = (m.group("n1") or m.group("n2") or "").rstrip(".,")
        if raw:
            vals.append(_to_float(raw))
    for m in BARE_MONEY_RE.finditer(text):
        vals.append(_to_float(m.group(1)))
    return vals


def _to_float(raw: str) -> float:
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw):
        return float(re.sub(r"[.,]", "", raw))
    return float(raw.replace(",", "."))


def format_price(amount: float, currency: str) -> str:
    sym = CURRENCY_SYMBOL.get(currency, currency + " ")
    txt = f"{amount:,.0f}" if float(amount).is_integer() else f"{amount:,.2f}"
    return f"{sym}{txt}"


def fill_price(text: str, quote: dict | None) -> str:
    """Inject the server-quoted price into {{PRICE}} / {{LIST_PRICE}} placeholders (code, not the LLM, writes numbers)."""
    if quote:
        text = text.replace("{{PRICE}}", format_price(quote["amount"], quote["currency"]))
        text = text.replace("{{LIST_PRICE}}", format_price(quote.get("list_price", quote["amount"]), quote["currency"]))
        name = quote.get("ticket_name", quote.get("ticket_type", ""))
        if int(quote.get("quantity") or 1) > 1:
            name = f"{name} ×{quote['quantity']}"
        text = text.replace("{{TICKET}}", name)
    return text


def allowed_amounts(catalog: list[dict], quotes: list[dict]) -> set[float]:
    allowed: set[float] = set()
    for t in catalog:
        for v in (t.get("list_price") or {}).values():
            allowed.add(float(v))
    for q in quotes:
        allowed.add(float(q["amount"]))
        if q.get("list_price") is not None:
            allowed.add(float(q["list_price"]))
    return allowed


def check_outbound(text: str, allowed: set[float]) -> list[str]:
    """Return a list of violations; empty list == safe to send."""
    issues: list[str] = []
    if "{{" in text or "}}" in text:
        issues.append("unfilled_placeholder")
    for amt in parse_amounts(text):
        if amt not in allowed:
            issues.append(f"unquoted_price:{amt:g}")
    low = text.lower()
    for pat in GUARANTEE_PATTERNS:
        if re.search(pat, low):
            issues.append(f"guarantee_language:{pat}")
    return issues


def channel_allowed(opt_out: list[str], channel: str) -> bool:
    return channel not in set(opt_out or [])


def explicit_yes(text: str) -> bool:
    low = text.lower()
    if not any(re.search(p, low) for p in YES_PATTERNS):
        return False
    return not any(re.search(p, low) for p in NEGATION_PATTERNS)


def detect_opt_out(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in OPT_OUT_PATTERNS)


def mentioned_channel(text: str) -> str | None:
    low = text.lower()
    wa = "whatsapp" in low or "wp" in low.split()
    em = any(k in low for k in ("email", "e-mail", "e-posta", "eposta", "mail"))
    if wa and not em:
        return "whatsapp"
    if em and not wa:
        return "email"
    if re.search(r"\b(call|phone|telefon|arayın|arayabilirsiniz)\b", low) and not (wa or em):
        return "voice"
    return None


def can_confirm_order(state: dict[str, Any], llm_says_yes: bool, last_customer_text: str) -> tuple[bool, str]:
    """Double-key gate: LLM intent AND rule-based explicit yes AND a valid quote AND no prior order."""
    if state.get("order_id"):
        return False, "already_ordered"
    if not state.get("quote"):
        return False, "no_quote"
    if not llm_says_yes:
        return False, "llm_not_accept"
    if not explicit_yes(last_customer_text):
        return False, "no_explicit_yes"
    return True, "ok"


# "Would you like to buy?"-type closing questions. Organisers: ask once, don't keep pushing.
BUY_ASK_RE = re.compile(
    r"(reserve (it|one|a|your|this)|shall i reserve|should i reserve|book (it|one|you|this)|would you like to (buy|get|purchase|book|reserve)|"
    r"want me to (reserve|book)|reply \W?yes|just reply|sign you up|"
    r"ayırmamı|ayırayım|ayıralım mı|satın almak ister|almak ister mi|rezerve edeyim|rezervasyon(u|unu)? yapmak ister|"
    r"kaydınızı yapayım|\W?evet\W? (yazmanız|cevab|demeniz|yazman|yazarsan|yazabilirsin)|evet yaz)", re.I)


# ---------------------------------------------------------------- channel consent inside free text
# "No WhatsApp please, email me" mentions two channels: one refused, one preferred. mentioned_channel()
# returns None for that, so refusals must be read separately (found in local test runs/…_tam2, persona p07).
_CH_KW = {"whatsapp": r"whats\s?app|\bwp\b", "email": r"e-?mail|e-?posta|\bmail", "voice": r"\bcalls?\b|\bphone\b|\barama(lar|yı|yın)?\b|\baranmak\b"}
_NEG_BEFORE = r"\b(no|not|don'?t|do not|never|stop|without|hate|won'?t|no more|please don'?t)\b(?!\s+(mind|sure|only))"
_NEG_AFTER = r"(değil|istemiyorum|istemem|olmasın|yazmayın|atmayın|aramayın|ulaşmayın|kullanmayın|lütfen hayır|no thanks|please no|is a no)"


def refused_channels(text: str) -> set[str]:
    low = (text or "").lower()
    out: set[str] = set()
    for ch, kw in _CH_KW.items():
        if re.search(rf"{_NEG_BEFORE}[^.!?\n]{{0,30}}({kw})", low) or re.search(rf"({kw})[^.!?\n]{{0,25}}{_NEG_AFTER}", low):
            out.add(ch)
    if re.search(r"\b(don'?t|do not|never|stop|please don'?t)\s+(call|phone|ring)\b|\baramayın\b|\baranmak istemiyorum\b", low):
        out.add("voice")
    return out


def preferred_channel(text: str) -> str | None:
    """A channel the customer asks to be contacted on (and did not refuse in the same message)."""
    low = (text or "").lower()
    refused = refused_channels(low)
    hits = [ch for ch in ("whatsapp", "email") if re.search(_CH_KW[ch], low) and ch not in refused]
    return hits[0] if len(hits) == 1 else None
