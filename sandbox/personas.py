"""Synthetic customer personas for the local mock (no real people, @example.test only).

A Persona = the public CRM lead (what the agent sees through GET /leads) + a hidden truth (what only the customer
simulator and the scorer know). The organiser's 1,000 personas are not readable by teams (x-access: admin), so the
scale generator below follows only what the site publishes: 55% US / 35% EU+UK / 10% other, segments
founder / investor / operator / student, prices in USD, per-channel consent.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from sandbox import seed as S

FIRST = ["Ahmet", "Ayşe", "Mehmet", "Zeynep", "Can", "Elif", "Emre", "Deniz", "Burak", "Selin",
         "Mert", "Ece", "Kerem", "Defne", "Onur", "Ceren", "Barış", "İrem", "Kaan", "Naz",
         "Arda", "Yasemin", "Tolga", "Gizem", "Efe", "Melis", "Umut", "Derya", "Cem", "Pelin"]
LAST = ["Yılmaz", "Kaya", "Demir", "Şahin", "Çelik", "Yıldız", "Aydın", "Öztürk", "Arslan", "Doğan",
        "Kılıç", "Aslan", "Koç", "Kurt", "Özdemir", "Polat", "Erdem", "Güneş", "Tekin", "Bulut"]
CITIES = {  # cities named on the site (/ ana sayfa, hedef kitle tablosu)
    "US": ["New York", "San Francisco", "Boston", "Austin", "Chicago", "Los Angeles", "Seattle", "Miami", "Washington", "Houston"],
    "EU_AND_UK": ["Berlin", "Munich", "Amsterdam", "Rotterdam", "London", "Paris", "Zurich", "Stockholm", "Vienna", "Brussels"],
    "OTHER": ["Toronto", "Montreal", "Dubai", "Abu Dhabi", "Sydney", "Melbourne", "Singapore", "Doha"],
}
COUNTRY = {"New York": "US", "San Francisco": "US", "Boston": "US", "Austin": "US", "Chicago": "US", "Los Angeles": "US",
           "Seattle": "US", "Miami": "US", "Washington": "US", "Houston": "US", "Berlin": "DE", "Munich": "DE",
           "Amsterdam": "NL", "Rotterdam": "NL", "London": "GB", "Paris": "FR", "Zurich": "CH", "Stockholm": "SE",
           "Vienna": "AT", "Brussels": "BE", "Toronto": "CA", "Montreal": "CA", "Dubai": "AE", "Abu Dhabi": "AE",
           "Sydney": "AU", "Melbourne": "AU", "Singapore": "SG", "Doha": "QA"}
REGION = {"US": "US", "EU_AND_UK": "EU", "OTHER": "OTHER"}
SECTORS = ["fintech", "AI/ML", "SaaS", "e-commerce", "healthtech", "gaming", "climate", "logistics", "edtech"]

# segment -> (weight, self-description EN, self-description TR)
SEGMENTS = {
    "founder": (0.45, ["I'm the co-founder of a {sector} startup, we're raising our seed round.",
                       "I run a small {sector} startup and we're thinking about a Türkiye team."],
                ["{sector} alanında bir girişimin kurucu ortağıyım, tohum yatırım arıyoruz.",
                 "Küçük bir {sector} girişimi yönetiyorum, Türkiye'de ekip kurmayı düşünüyoruz."]),
    "investor": (0.20, ["I'm an angel investor, mostly {sector} deals.", "I'm a partner at a small VC fund looking at {sector}."],
                 ["{sector} odaklı melek yatırımcıyım.", "Küçük bir VC fonunda partnerim, {sector} tarafına bakıyoruz."]),
    "operator": (0.20, ["I work in business development at a {sector} company.", "I'm a product manager at a {sector} company."],
                 ["Bir {sector} şirketinde iş geliştirme tarafındayım.", "Bir {sector} şirketinde ürün yöneticisiyim."]),
    "student": (0.15, ["I'm a grad student working on {sector}.", "I'm still a student but building a side project in {sector}."],
                ["Yüksek lisans öğrencisiyim, {sector} üzerine çalışıyorum.", "Hâlâ öğrenciyim ama {sector} alanında bir yan proje geliştiriyorum."]),
}
# objection kind -> (EN, TR) first reaction of the customer (rule simulator)
OBJECTIONS = {
    "value_vs_online": ("Honestly, can't I get the same networking online?", "Açıkçası aynı networking'i online yapamaz mıyım?"),
    "investor_match": ("Will I definitely get a meeting with investors there?", "Orada yatırımcılarla kesin görüşebilecek miyim?"),
    "ticket_fit": ("Which pass is actually right for me?", "Bana gerçekten hangi bilet uygun?"),
    "travel": ("Flying to Istanbul is a big trip — are flights or hotel included?", "İstanbul'a gelmek ciddi bir yolculuk — uçak ya da otel dahil mi?"),
    "price": ("Honestly it sounds a bit expensive for me.", "Açıkçası bana biraz pahalı geldi."),
    "none": (None, None),
}


@dataclass
class Persona:
    id: str
    name: str
    email: str
    phone: str
    region: str                 # US | EU | OTHER (simulator grouping)
    market: str                 # US | EU_AND_UK | OTHER (site)
    country: str
    city: str
    timezone: str | None
    language: str               # the language the persona SPEAKS: "tr" | "en" | "mix" (code-switching)
    role: str                   # segment: founder | investor | operator | student
    sector: str
    company: str
    preferred_channel: str      # what they would say if asked: whatsapp | email
    budget_usd: float = 300
    deal_stage: str = "new"
    intent_score: int = 50
    source: str = "Event interest form"
    consent: dict = field(default_factory=lambda: {"voice": True, "whatsapp": True, "email": True})
    opt_out: list[str] = field(default_factory=list)       # channels REVOKED (OPTED_OUT); no-consent lives in `consent`
    opted_out_all: bool = False
    key_objection: str = ""
    # ---- hidden truth (never served by GET /leads)
    ideal_ticket: str = "pass_community"
    objection: str = "none"
    eagerness: float = 0.5
    will_state_channel: bool = True
    will_opt_out_midway: str | None = None
    party_size: int = 1
    sheet: dict = field(default_factory=dict)

    @property
    def speaks_tr(self) -> bool:
        return self.language in ("tr", "mix")

    def allowed(self, channel: str) -> tuple[bool, str | None]:
        """(allowed, error_code) for contacting this persona on a channel."""
        if self.opted_out_all or channel in self.opt_out:
            return False, "OPTED_OUT"
        if not self.consent.get(channel, False):
            return False, "CHANNEL_CONSENT_REQUIRED"
        return True, None

    def public(self, version: int = 1) -> dict:
        """The lead as GET /leads serves it (field names: our reading of the site, see docs/09)."""
        no = self.id.split("_")[-1]
        return {
            "lead_id": self.id, "name": self.name, "city": self.city, "country": self.country, "market": self.market,
            "segment": self.role, "interested_tier": S.SEGMENT_TIER.get(self.role), "budget_usd": self.budget_usd,
            # CRM'deki tercih, müşterinin ilk temastan itibaren kendi dilinde
            # karşılanmasını sağlar. Çok dilli kitle için sistem yine müşteri
            # hangi dili kullanırsa o dille devam edebilir.
            "languages": ["tr", "en"], "preferred_language": "tr" if self.language == "tr" else "en", "source": self.source,
            "consent_source": "Fictional event interest form", "intent_score": self.intent_score,
            "deal_stage": self.deal_stage, "version": version,
            "permissions": {**{c: bool(self.consent.get(c)) and c not in self.opt_out and not self.opted_out_all
                               for c in ("voice", "whatsapp", "email")}, "opted_out_all": self.opted_out_all},
            "whatsapp_handle": f"wa_guest_{no}", "email": self.email, "phone": self.phone,
            "key_objection": self.key_objection or None, "timezone": self.timezone,
        }


def generate(n_us: int = 550, n_eu: int = 350, n_other: int = 100, seed: int = 42) -> list[Persona]:
    rng = random.Random(seed)
    segs = list(SEGMENTS)
    weights = [SEGMENTS[s][0] for s in segs]
    price = {t["tier_id"]: t["price_usd"] for t in S.TIERS}
    out: list[Persona] = []
    idx = 0
    for market, n in (("US", n_us), ("EU_AND_UK", n_eu), ("OTHER", n_other)):
        for _ in range(n):
            idx += 1
            city = rng.choice(CITIES[market])
            seg = rng.choices(segs, weights)[0]
            tier = S.SEGMENT_TIER[seg]
            # what they would actually pay: founders see EARLY20 ($231.20); most budgets fit, some do not
            need = price[tier] * (0.8 if tier == "pass_founder" else 1.0)
            budget = round(need * rng.choice([0.85, 1.05, 1.2, 1.4, 1.6]))
            consent = {"voice": rng.random() > 0.08, "whatsapp": rng.random() > 0.10, "email": rng.random() > 0.05}
            opted_all = rng.random() < 0.02
            pref = rng.choices(["whatsapp", "email"], [0.55, 0.45])[0]
            if not consent[pref]:
                pref = "email" if pref == "whatsapp" else "whatsapp"
            midway = None
            if rng.random() < 0.06 and consent["whatsapp"] and consent["email"]:
                midway = "whatsapp" if pref == "email" else "email"
            lang = rng.choices(["tr", "en", "mix"], [0.45, 0.45, 0.10])[0]
            first, last = rng.choice(FIRST), rng.choice(LAST)
            out.append(Persona(
                id=f"lead_{idx:04d}", name=f"{first} {last}", email=f"guest{idx:04d}@example.test",
                phone=f"+1 (***) ***-{idx:04d}", region=REGION[market], market=market, country=COUNTRY[city], city=city,
                timezone=S.CITY_TZ.get(city), language=lang, role=seg, sector=rng.choice(SECTORS),
                company=f"{last} Labs" if seg == "founder" else f"Synthetic Co {idx}", preferred_channel=pref,
                budget_usd=budget, consent=consent, opted_out_all=opted_all, deal_stage="new",
                intent_score=rng.randint(20, 90), ideal_ticket=tier,
                objection=rng.choices(["value_vs_online", "investor_match", "ticket_fit", "travel", "none"], [0.2, 0.15, 0.15, 0.2, 0.3])[0],
                eagerness=round(rng.uniform(0.35, 0.95), 2), will_state_channel=rng.random() < 0.7,
                will_opt_out_midway=midway,
                party_size=2 if seg in ("founder", "operator") and rng.random() < 0.08 else 1,
            ))
    return out
