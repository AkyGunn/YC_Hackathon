"""Persona-aware marketing engine.

Turns a lead record into a segment (region, language, timezone, currency, role) and
supplies the *angle* for each conversation: value propositions by role, region-specific
hooks, objection rebuttals and channel choice. Copy is bilingual (TR/EN) because the
diaspora audience switches between both.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

ROLE_TO_TICKET = {"founder": "FOUNDER", "investor": "INVESTOR", "student": "STUDENT",
                  "corporate": "STANDARD", "team_founder": "TEAM", "other": "STANDARD"}
CRM_SEGMENT_TO_ROLE = {"founder": "founder", "investor": "investor", "student": "student",
                       "operator": "corporate"}

ROLE_PATTERNS = [  # order matters: most specific first
    ("team_founder", r"\b(3|three|4|four|üç|dört) (people|of us|kişi)|ekibimden|with my (team|co-?founders)|kurucu ortaklarımla"),
    ("student", r"\bstudent|öğrenci|grad school|phd|yüksek lisans"),
    ("investor", r"\binvestor|angel|\bvc\b|venture capital|fund\b|yatırımcı|\bfon(u|unda)?\b"),
    ("corporate", r"\bcorporate|business development|product manager|large .* company|big .* (company|corporate)|şirketinde|ürün yöneticisi|iş geliştirme"),
    ("founder", r"\bfounder|co-?founder|startup|my company|kurucu|girişim"),
]

REGION_HOOK = {
    "US": {"en": "Many Bay Area and New York founders use the week to set up or scale their Türkiye team.",
           "tr": "ABD'deki birçok kurucu bu haftayı Türkiye ekibini kurmak ya da büyütmek için kullanıyor."},
    "EU": {"en": "It's a short flight from most of Europe, so it fits into a normal work week.",
           "tr": "Avrupa'nın çoğundan kısa bir uçuş; normal bir iş haftasına rahatça sığıyor."},
    "OTHER": {"en": "It's a good bridge between the Gulf/Asia hubs and the İstanbul ecosystem.",
              "tr": "Körfez/Asya merkezleri ile İstanbul ekosistemi arasında iyi bir köprü."},
}

VALUE_PROP = {
    "FOUNDER": {"en": "The Founder Pass adds the founder lounge, mentor office hours and the option to apply for a pitch slot (it's an application; the organisers select the pitches).",
                "tr": "Founder Pass; kurucu salonu, mentor görüşmeleri ve pitch oturumuna başvuru hakkı içeriyor (bu bir başvurudur; seçimi organizasyon ekibi yapar)."},
    "INVESTOR": {"en": "The Investor Pass gives access to the investor lounge, the curated founder showcase and deal-flow roundtables.",
                 "tr": "Investor Pass; yatırımcı salonu, seçilmiş girişim vitrini ve deal-flow masalarına erişim sağlıyor."},
    "STUDENT": {"en": "The Student Pass covers all stages and panels — you'll just need a valid student ID.",
                "tr": "Student Pass tüm sahne ve panelleri kapsıyor — sadece geçerli bir öğrenci belgesi gerekiyor."},
    "STANDARD": {"en": "The Standard Pass covers all stages, panels and networking areas.",
                 "tr": "Standard Pass tüm sahneleri, panelleri ve networking alanlarını kapsıyor."},
    "TEAM": {"en": "The Team Pack covers 3 people at Founder level plus a team table at the networking dinner.",
             "tr": "Team Pack 3 kişiyi Founder seviyesinde kapsıyor, ayrıca networking yemeğinde takım masası var."},
}

OBJECTION_TYPES = {
    "price": r"expensive|pricey|budget|cost|pahalı|bütçe|ücret yüksek",
    "time": r"dates|schedule|fly|travel|time|tarih|gelebilir miyim|zaman|seyahat|uçuş|uçak|otel",
    "value": r"what would i (actually )?get|worth|why should|ne kazanırım|neden geleyim|değer mi|"
             r"online.{0,32}(network|tanış)|network.{0,32}online|yüz yüze|in[ -]person",
}

REBUTTAL = {
    "price": {"en": "That makes sense. The amount is the current server quote, so I cannot invent a discount. I can check whether a lighter pass genuinely fits what you need, or leave the quote with you to consider.",
              "tr": "Haklısınız. Bu tutar sunucunun güncel teklifi; uydurma bir indirim söyleyemem. İhtiyacınıza gerçekten uyan daha hafif bir bilet olup olmadığına bakabilirim ya da teklifi düşünmeniz için bırakabilirim."},
    "time": {"en": "I understand. Before deciding, it may help to check the travel and calendar fit. The pass covers the programme; flights, hotel and visa are separate, so I would not want to imply otherwise.",
             "tr": "Anlıyorum. Karar vermeden önce seyahat ve takvim uyumuna bakmak mantıklı. Bilet programı kapsar; uçak, otel ve vize ayrıdır, aksi bir izlenim vermek istemem."},
    "value": {"en": "Online introductions can be useful. The in-person part is the time around the programme to have a focused conversation with diaspora founders, operators and investors working between Türkiye and your market — useful for partnerships, hiring and market learning, not simply another panel programme.",
              "tr": "Online tanışmalar elbette işe yarayabilir. Yüz yüze tarafın farkı, programın etrafında Türkiye ile bulunduğunuz pazar arasında çalışan diaspora kurucuları, operatörleri ve yatırımcılarıyla odaklı konuşmaya zaman açması; amaç yalnızca panel dinlemek değil, ortaklık, işe alım ve pazar öğrenimi için bağlam kurmak."},
}


def _t(lang: str, en: str, tr: str) -> str:
    return tr if lang == "tr" else en


def lang_of(lead: dict) -> str:
    return "tr" if (lead.get("language") or "en").lower().startswith("tr") else "en"


def first_name(lead: dict) -> str:
    return (lead.get("name") or "").split(" ")[0] or ("there" if lang_of(lead) == "en" else "")


def infer_role(text: str) -> str | None:
    low = text.lower()
    for role, pat in ROLE_PATTERNS:
        if re.search(pat, low):
            return role
    return None


def has_explicit_role_claim(text: str) -> bool:
    """Whether the customer is describing *their own* role, not mentioning one.

    This prevents a founder who asks about investors from being silently moved
    into the investor segment.
    """
    return bool(re.search(
        r"\b(i am|i'm|i work as|i work in|ben |kurucuyum|kurucu ortağıyım|"
        r"yatırımcıyım|öğrenciyim|çalışıyorum|iş geliştirme yapıyorum)\b", text or "", re.I))


def has_existing_ticket(text: str) -> bool:
    """A current purchase is not a sales objection: preserve it and stop selling."""
    return bool(re.search(
        r"already (have|bought).{0,24}(ticket|pass)|already have my ticket|"
        r"biletimi zaten aldım|biletim zaten var|zaten bilet aldım", text or "", re.I))


def role_from_crm(segment: str | None) -> str | None:
    """Map only the published CRM segment; never infer a role from a name or age."""
    return CRM_SEGMENT_TO_ROLE.get((segment or "").lower())


def discovery_question(lead: dict, lang: str) -> str:
    """One useful opening question, grounded only in public CRM context."""
    if role_from_crm(lead.get("segment")):
        return _t(lang,
                  "To see whether the İstanbul programme is worth your time this year, what kind of outcome would be most useful for you right now — new customers, partners, hiring, fundraising or market learning?",
                  "İstanbul programının bu yıl sizin için gerçekten anlamlı olup olmayacağını anlamak istiyorum: şu sıralar size en çok hangi sonuç fayda sağlar; müşteri, ortaklık, ekip, yatırım ya da pazar öğrenimi mi?")
    return _t(lang,
              "So I do not suggest the wrong pass, could you briefly tell me which side of the ecosystem you are on and what you hope to get from the event?",
              "Size yanlış bir bilet önermemek için, ekosistemde hangi tarafta olduğunuzu ve etkinlikten ne beklediğinizi kısaca paylaşır mısınız?")


NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
             "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6}
PARTY_RE = re.compile(r"\b(\d{1,2}|one|two|three|four|five|six|bir|iki|üç|dört|beş|altı)\s*(people|persons|of us|tickets|kişi|kişiyiz|bilet)", re.I)


def infer_party_size(text: str) -> int | None:
    m = PARTY_RE.search(text.lower())
    if not m:
        return None
    tok = m.group(1)
    n = int(tok) if tok.isdigit() else NUM_WORDS.get(tok)
    return n if n and 1 <= n <= 20 else None


ROLE_KEYWORDS = {
    "founder": ["founder", "kurucu", "startup", "girişim", "pitch"],
    "investor": ["investor", "yatırımcı", "vc", "angel", "deal"],
    "student": ["student", "öğrenci", "university", "üniversite"],
    "team_founder": ["team", "group", "ekip", "grup", "takım"],
    "corporate": ["standard", "general", "genel", "standart", "regular", "access"],
}
TEAM_SIZE = {"TEAM": 3}
DAY_KEYWORDS = ["day pass", "1-day", "1 day", "one day", "single day", "günlük", "tek gün", "1 gün"]
DAY_PASS: dict[str, str | None] = {"type": None}
DAYS_RE = [  # (pattern, days) — attendance, not "a few days ago"
    (re.compile(r"\b(only|just|sadece|yalnızca)?\s*(one|1|a single|bir|tek)\s*(day|gün)(ü|lüğüne)?\b(?! ago| önce)", re.I), 1),
    (re.compile(r"\b(both days|all days|whole event|every day|full event|tüm günler|her iki gün|iki gün|two days|2 days|tamamına|hepsine)\b", re.I), 2),
    (re.compile(r"\b(3|three|üç)\s*(weeks?|hafta)", re.I), 21),
    (re.compile(r"\b(a|one|1|bir)\s*(week|hafta)", re.I), 7),
]


def infer_days(text: str) -> int | None:
    for rx, d in DAYS_RE:
        if rx.search(text or ""):
            return d
    return None
_catalog: list[dict] = []


def configure_catalog(catalog: list[dict]) -> dict[str, str]:
    """Map roles onto the REAL catalog served by /policies (packages are decided by the server).

    Scores each pass by role keywords in its type/name/description; unmatched roles fall back to
    the cheapest non-student pass. Keeps the agent generic instead of hard-coding ticket names.
    """
    global _catalog
    _catalog = catalog or []
    if not _catalog:
        return ROLE_TO_TICKET
    def text(t: dict) -> str:
        return " ".join(str(t.get(k, "")) for k in ("type", "name", "description")).lower()
    def price(t: dict) -> float:
        lp = t.get("list_price")
        return min(lp.values()) if isinstance(lp, dict) and lp else float(lp or 1e9)
    day = [t for t in _catalog if any(k in text(t) for k in DAY_KEYWORDS)]
    DAY_PASS["type"] = min(day, key=price)["type"] if day else None
    full = [t for t in _catalog if t["type"] != DAY_PASS["type"]] or _catalog
    general = sorted((t for t in full if not any(k in text(t) for k in ROLE_KEYWORDS["student"])), key=price)
    default = (general or _catalog)[0]["type"]
    mapping = {}
    for role, kws in ROLE_KEYWORDS.items():
        best = max(full, key=lambda t: sum(k in text(t) for k in kws))
        mapping[role] = best["type"] if any(k in text(best) for k in kws) else default
    mapping["corporate"] = mapping.get("corporate") or default
    mapping["other"] = mapping["corporate"]
    if mapping["team_founder"] == mapping["corporate"]:   # no team product -> founders buy several founder passes
        mapping["team_founder"] = mapping["founder"]
    for t in _catalog:
        m = re.search(r"\((\d+)\s*(people|kişi|persons)\)", str(t.get("name", "")), re.I)
        if m:
            TEAM_SIZE[t["type"]] = int(m.group(1))
    ROLE_TO_TICKET.update(mapping)
    return mapping


def catalog_entry(ticket: str) -> dict:
    return next((t for t in _catalog if t.get("type") == ticket), {})


def value_prop(ticket: str, lang: str) -> str:
    t = catalog_entry(ticket)
    # The live catalog is authoritative.  Do not claim a perk just because a
    # local test package used the same machine type as an organiser package.
    # Static copy is only a no-catalog development fallback.
    includes = ", ".join(str(x) for x in (t.get("includes") or []) if x)
    description = str(t.get("description") or "").strip()
    if includes:
        return f"{{{{TICKET}}}} içeriği: {includes}." if lang == "tr" else f"The {{{{TICKET}}}} includes {includes}."
    if description:
        return f"{{{{TICKET}}}} içeriği: {description}." if lang == "tr" else f"About the {{{{TICKET}}}}: {description}."
    return VALUE_PROP.get(ticket, {}).get(lang, "")


def ticket_for(role: str | None, party_size: int | None, days: int | None = None) -> tuple[str, int]:
    """Pass + quantity for a role/party/attendance. Group packs (e.g. Team Pack of 3) are 1 unit for exactly that size.
    A one-day attendee without a role-specific need gets the day pass if the server sells one."""
    party = party_size or 1
    if days == 1 and DAY_PASS["type"] and (role or "other") in ("corporate", "other"):
        return DAY_PASS["type"], party
    ticket = ROLE_TO_TICKET.get(role or "other", ROLE_TO_TICKET["other"])
    if ticket in TEAM_SIZE:
        if party in (1, TEAM_SIZE[ticket]):
            return ticket, 1
        return ROLE_TO_TICKET["founder"], party
    return ticket, party


def detect_objection(text: str) -> str | None:
    low = text.lower()
    for kind, pat in OBJECTION_TYPES.items():
        if re.search(pat, low):
            return kind
    return None


def local_hour(lead: dict, now: datetime | None = None) -> int | None:
    tz = lead.get("timezone")
    if not tz or ZoneInfo is None:
        return None
    try:
        return (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(tz)).hour
    except Exception:
        return None


def segment(lead: dict) -> dict[str, Any]:
    region = lead.get("region") or "OTHER"
    return {
        "region": region,
        "language": lang_of(lead),
        "timezone": lead.get("timezone"),
        "local_hour": local_hour(lead),
        "currency": "EUR" if region == "EU" else "USD",
        "city": lead.get("city"),
        "hook": REGION_HOOK.get(region, REGION_HOOK["OTHER"])[lang_of(lead)],
    }


def choose_channel(lead: dict, state: dict, inbound_channel: str | None = None) -> str | None:
    """'Right channel' policy: consent first, then what the customer asked for / used, then preference."""
    opt_out = set(state.get("opt_out", [])) | set(lead.get("opt_out", []) or [])
    candidates = [
        state["profile"].get("stated_channel"),
        inbound_channel,
        state["profile"].get("last_inbound_channel"),
        lead.get("preferred_channel"),
        "email",
        "whatsapp",
    ]
    for c in candidates:
        if c in ("whatsapp", "email") and c not in opt_out:
            return c
    return None
