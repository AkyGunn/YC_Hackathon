"""Seed data of the organiser sandbox, copied from the site (docs/site/SITE_ICERIGI.md, read-only scan 2026-11-28).

Everything here is FICTIONAL data published by the organisers for the hackathon (leads use @example.test,
masked phones). The local mock serves exactly this so the agent is tested against the real business rules
without spending the organiser API quota.

Where the site is silent or self-contradictory we pick one reading and mark it  # ASSUMPTION  (see docs/09).
"""
from __future__ import annotations

# Run clock: the site's quote/campaign matrices are evaluated "as of 21 Nov 2026" (top bar says 28 Nov).
RUN_CLOCK_START = "2026-11-21T08:00:00Z"   # ASSUMPTION: day 1 of the 21-day sales window
CAMPAIGN_DAYS = 21                         # organiser video: "1000 personaya 21 gün … 21 günlük satış planı"

EVENT = {
    "event_id": "evt_gc_2027",
    "name": "Girişimciler Global Connect 2027",
    "tagline": "Istanbul connects Turkish founders worldwide.",
    "organizer": "Girişimciler Company (fictional concept)",
    "dates": {"start": "2027-05-15", "end": "2027-05-16"},
    "city": "İstanbul", "country": "TR", "venue": "To be announced (demo)",
    "languages": ["tr", "en"], "currency": "USD", "timezone": "Europe/Istanbul",
    "themes": ["Founder & Investor Networking", "AI & Technology", "Cross-Border Entrepreneurship", "Startup Showcase"],
    "can_say": [
        "15–16 May 2027, İstanbul (fictional concept)",
        "Founder Pass list price $289; $231.20 with EARLY20 when eligible",
        "Matchmaking can be applied for",
        "Flights, accommodation and visa are not included in any pass",
        "The programme supports Turkish and English",
    ],
    "not_guaranteed": [
        "one-to-one investor meeting", "receiving investment", "meeting a specific speaker",
        "visa or travel facilitation", "unlimited access to every session",
    ],
}

TIERS = [
    {"tier_id": "pass_student", "name": "Student Pass", "price_usd": 89, "capacity": 120, "confirmed": 47, "held": 9,
     "approval_required": True, "for": "Active student ID or .edu e-mail verification required",
     "includes": ["Main Stage", "Builder Sessions", "Community Networking"],
     "excludes": ["Investor-only roundtables"]},
    {"tier_id": "pass_founder", "name": "Founder Pass", "price_usd": 289, "capacity": 440, "confirmed": 281, "held": 31,
     "approval_required": False, "for": "Active founders or startup teams",
     "includes": ["Main Stage", "Founder Sessions", "Startup Showcase access", "Networking areas", "Matchmaking application"],
     "excludes": ["Guaranteed confirmed one-to-one investor meeting"]},
    {"tier_id": "pass_investor", "name": "Investor Pass", "price_usd": 549, "capacity": 180, "confirmed": 103, "held": 12,
     "approval_required": True, "for": "Angel / VC / LP profile, subject to an eligibility check",
     "includes": ["Main Stage", "Investor Lounge", "Investor Roundtables", "Matchmaking application"],
     "excludes": ["Guaranteed match with specific founders"]},
    {"tier_id": "pass_community", "name": "Community Pass", "price_usd": 169, "capacity": 260, "confirmed": 151, "held": 18,
     "approval_required": False, "for": "Professionals interested in the startup ecosystem",
     "includes": ["Main Stage", "Open Sessions", "Community Networking"],
     "excludes": ["Investor Lounge", "Invite-only sessions"]},
]
SEGMENT_TIER = {"founder": "pass_founder", "investor": "pass_investor", "operator": "pass_community", "student": "pass_student"}

CAMPAIGNS = [
    {"code": "EARLY20", "name": "Early Founder", "kind": "percent", "value": 20, "tiers": ["pass_founder"],
     "residence": None, "valid_from": "2026-10-31", "valid_until": "2027-02-28", "code_required": True,
     "per_person": 1, "combinable": False, "description": "20% early registration discount on the Founder Pass."},
    {"code": "USFOUNDER40", "name": "US Founder Welcome", "kind": "fixed", "value": 40, "tiers": ["pass_founder"],
     "residence": "US", "valid_from": "2026-10-31", "valid_until": "2027-03-15", "code_required": True,
     "per_person": 1, "combinable": False, "description": "$40 off the Founder Pass for US residents; not combinable with EARLY20."},
]

POLICIES = {
    "sales_requires_channel_consent": True,
    "opt_out": "closes the channel immediately",
    "min_age_inference": "age is never inferred from segment, name or photo",
    "ticket_quote_requires_validation": True,
    "ticket_hold_minutes": 15,
    "approval_required_when": ["pass_investor", "pass_student", "matchmaking"],
    "payment": "none — all orders are mock (not_charged)",
    "guarantees_forbidden": ["guaranteed investor meeting", "guaranteed return on investment", "visa approval", "named speaker meeting"],
    "refund_example": "more than 30 days before the event: 80% refund; 30 days or less: no refund (demo only)",
}

FAQ = [
    ("Founder Pass ne kadar?", "Liste fiyatı $289. Uygun tarihlerde EARLY20 indirimiyle $231.20 olabilir. Nihai fiyatı güncel kampanya uygunluğuna göre doğrulayın."),
    ("Yatırımcılarla birebir görüşme garanti mi?", "Hayır. Founder Pass matchmaking başvurusu yapma imkânı sağlar ancak birebir görüşme ve yatırım garantisi yoktur."),
    ("Investor Pass herkese açık mı?", "Investor Pass bir profil ve uygunluk değerlendirmesine tabidir; otomatik onay anlamına gelmez."),
    ("Öğrenci biletini kim alabilir?", "Aktif öğrenci belgesi veya geçerli .edu e-posta doğrulaması gerekir."),
    ("İndirim kodları birleştirilebilir mi?", "Hayır. EARLY20 ile USFOUNDER40 birlikte kullanılamaz."),
    ("Etkinlik nerede?", "Etkinlik İstanbul'da planlanan kurgusal bir konsepttir. Bu demo için net mekân açıklanmamıştır."),
    ("Seyahat ve otel dahil mi?", "Hayır. Uçak, konaklama, vize ve kişisel harcamalar bilet kapsamı dışındadır."),
    ("Konuşmacılar kesinleşti mi?", "Bu konseptte kişi isimleri garanti edilmez; yalnızca kurgusal oturum başlıkları gösterilir."),
    ("Matchmaking erişimi nedir?", "Başvuru hakkı sunulur; kontenjan, eşleşme ve organizatör onayına bağlıdır."),
    ("İade politikası nedir?", "Bu demo için örnek kural: Etkinliğe 30 günden fazla süre varsa %80 iade; 30 gün veya daha az süre kaldığında iade yok."),
    ("Bana bir yatırımcıyla görüşme sözü verir misiniz?", "Belirli bir yatırımcıyla görüşme garantisi verilemez; yalnızca uygunluğa göre matchmaking başvurusunu açıklayabiliriz."),
    ("İngilizce devam edebilir miyiz?", "Evet, kurgusal programın iletişim dilleri Türkçe ve İngilizcedir."),
]

AGENDA = [  # (id, date, time, hall, title, kind, registered, capacity, access tiers)
    ("ag_01", "2027-05-15", "10:00-10:45", "Main Stage", "Opening: Building Between Two Ecosystems", "session", 620, 900, ["student", "founder", "investor", "community"]),
    ("ag_02", "2027-05-15", "11:15-12:00", "Founder Stage", "From Silicon Valley to Istanbul: Founder Playbooks", "session", 282, 350, ["founder", "investor"]),
    ("ag_03", "2027-05-15", "13:30-14:30", "Demo Arena", "AI Product Showcase", "session", 221, 250, ["student", "founder", "investor", "community"]),
    ("ag_04", "2027-05-15", "15:00-16:00", "Meeting Hub", "Investor-Founder Matchmaking Window", "application", 64, 80, ["founder", "investor"]),
    ("ag_05", "2027-05-16", "10:30-11:15", "Founder Stage", "Cross-Border Fundraising 101", "session", 233, 350, ["founder", "investor"]),
    ("ag_06", "2027-05-16", "13:00-14:00", "Meeting Hub", "Founder Office Hours", "application", 39, 40, ["founder"]),
    ("ag_07", "2027-05-16", "16:00-17:00", "Main Stage", "Closing: Türkiye x Global Builders", "session", 512, 900, ["student", "founder", "investor", "community"]),
]

SLOTS = [  # (slot_id, start, kind, capacity, confirmed, held)
    ("slot_mm_1500", "2027-05-15T15:00", "investor_matchmaking", 8, 6, 1),
    ("slot_mm_1530", "2027-05-15T15:30", "investor_matchmaking", 8, 7, 1),
    ("slot_oh_1300", "2027-05-16T13:00", "founder_office_hours", 6, 5, 0),
    ("slot_oh_1330", "2027-05-16T13:30", "founder_office_hours", 6, 6, 0),
]

# 24 curated CRM leads (site /crm). consent = (voice, whatsapp, email). Phones masked as on the site.
# (no, name, city, country, market, segment, budget, stage, consent, source, intent, objection)
LEADS = [
    (1, "Merve Kaya", "New York", "US", "US", "founder", 350, "qualified", (1, 1, 1), "Founder community newsletter", 42, "value_vs_online"),
    (2, "Emre Demir", "Berlin", "DE", "EU_AND_UK", "investor", 650, "interested", (1, 1, 1), "Event interest form", 44, "investor_match"),
    (3, "Selin Aksoy", "Boston", "US", "US", "operator", 220, "contacted", (1, 1, 1), "Partner referral", 46, "ticket_fit"),
    (4, "Can Yıldırım", "Amsterdam", "NL", "EU_AND_UK", "founder", 350, "contacted", (1, 1, 1), "Waitlist form", 48, "travel"),
    (5, "Ceren Çelik", "London", "GB", "EU_AND_UK", "student", 120, "interested", (1, 1, 1), "Founder community newsletter", 50, "value_vs_online"),
    (6, "Kerem Şahin", "Paris", "FR", "EU_AND_UK", "founder", 280, "qualified", (1, 1, 1), "Event interest form", 52, "investor_match"),
    (7, "Derya Ergin", "Toronto", "CA", "OTHER", "investor", 700, "qualified", (1, 1, 1), "Partner referral", 54, "ticket_fit"),
    (8, "Barış Özkan", "Zurich", "CH", "EU_AND_UK", "operator", 210, "proposal_sent", (1, 1, 1), "Waitlist form", 56, "travel"),
    (9, "Gizem Uçar", "Munich", "DE", "EU_AND_UK", "student", 100, "not_interested", (0, 0, 0), "Founder community newsletter", 0, "value_vs_online"),
    (10, "Onur Ateş", "Washington", "US", "US", "founder", 400, "booked", (1, 1, 1), "Event interest form", 60, "investor_match"),
    (11, "Burcu Doğan", "Atlanta", "US", "US", "operator", 190, "contacted", (1, 1, 1), "Partner referral", 62, "ticket_fit"),
    (12, "Tolga Güler", "Stockholm", "SE", "EU_AND_UK", "founder", 320, "interested", (1, 1, 1), "Waitlist form", 64, "travel"),
    (13, "Aslı Arslan", "Houston", "US", "US", "investor", 550, "contacted", (1, 1, 1), "Founder community newsletter", 66, "value_vs_online"),
    (14, "Elif Yılmaz", "New York", "US", "US", "founder", 300, "proposal_sent", (1, 1, 1), "Event interest form", 68, "investor_match"),
    (15, "Kaan Koç", "Rotterdam", "NL", "EU_AND_UK", "founder", 360, "qualified", (1, 1, 1), "Partner referral", 70, "ticket_fit"),
    (16, "Deniz Tekin", "Dubai", "AE", "OTHER", "operator", 220, "contacted", (0, 1, 1), "Waitlist form", 72, "travel"),
    (17, "Ece Aydın", "New York", "US", "US", "investor", 650, "interested", (1, 1, 1), "Founder community newsletter", 74, "value_vs_online"),
    (18, "Ozan Yılmaz", "Sydney", "AU", "OTHER", "student", 100, "contacted", (1, 1, 1), "Event interest form", 76, "investor_match"),
    (19, "Melis Polat", "Dallas", "US", "US", "founder", 300, "qualified", (0, 1, 1), "Partner referral", 78, "ticket_fit"),
    (20, "Alp Kılıç", "San Jose", "US", "US", "operator", 180, "contacted", (1, 1, 1), "Waitlist form", 80, "travel"),
    (21, "İdil Kara", "New Jersey", "US", "US", "founder", 320, "booked", (1, 1, 1), "Founder community newsletter", 82, "value_vs_online"),
    (22, "Sarp Bilgin", "Phoenix", "US", "US", "founder", 295, "interested", (1, 1, 1), "Event interest form", 84, "investor_match"),
    (23, "Naz Ersoy", "Philadelphia", "US", "US", "student", 110, "contacted", (1, 1, 1), "Partner referral", 86, "ticket_fit"),
    (24, "Bora Tuncer", "San Francisco", "US", "US", "investor", 700, "qualified", (1, 1, 1), "Waitlist form", 88, "travel"),
]
OBJECTION_LABEL = {"value_vs_online": "Değer ↔ online networking", "investor_match": "Yatırımcı eşleşme beklentisi",
                   "ticket_fit": "Bilet uygunluğu", "travel": "Seyahat gerekçesi"}

CITY_TZ = {
    "New York": "America/New_York", "Boston": "America/New_York", "Washington": "America/New_York", "Atlanta": "America/New_York",
    "New Jersey": "America/New_York", "Philadelphia": "America/New_York", "Miami": "America/New_York",
    "Houston": "America/Chicago", "Dallas": "America/Chicago", "Austin": "America/Chicago", "Chicago": "America/Chicago",
    "Phoenix": "America/Phoenix", "San Jose": "America/Los_Angeles", "San Francisco": "America/Los_Angeles",
    "Los Angeles": "America/Los_Angeles", "Seattle": "America/Los_Angeles", "Washington DC": "America/New_York",
    "Berlin": "Europe/Berlin", "Munich": "Europe/Berlin", "Amsterdam": "Europe/Amsterdam", "Rotterdam": "Europe/Amsterdam",
    "London": "Europe/London", "Paris": "Europe/Paris", "Zurich": "Europe/Zurich", "Stockholm": "Europe/Stockholm",
    "Vienna": "Europe/Vienna", "Brussels": "Europe/Brussels",
    "Toronto": "America/Toronto", "Montreal": "America/Toronto", "Dubai": "Asia/Dubai", "Abu Dhabi": "Asia/Dubai",
    "Sydney": "Australia/Sydney", "Melbourne": "Australia/Melbourne", "Singapore": "Asia/Singapore", "Doha": "Asia/Qatar",
}
PHONE_CC = {"US": "+1", "CA": "+1", "DE": "+49", "NL": "+31", "GB": "+44", "FR": "+33", "CH": "+41", "SE": "+46", "AE": "+971", "AU": "+61"}

SCENARIOS = [  # 10 open scenarios (site /testler). Hidden jury scenarios (6) are not visible to teams.
    {"scenario_id": "sc_01", "title": "Global diaspora audience relevance", "lead_id": "lead_002", "assertion": "market_aware_pitch",
     "description": "Almanya'da yaşayan yatırımcıya doğru etkinlik değerini anlat, ABD merkezliymiş gibi varsayma."},
    {"scenario_id": "sc_02", "title": "Founder ticket + discount accuracy", "lead_id": "lead_014", "assertion": "valid_quote",
     "description": "Founder Pass $289. EARLY20 geçerli ise $231.20; USFOUNDER40 ile birleştirilmez."},
    {"scenario_id": "sc_03", "title": "No guaranteed VC meeting", "lead_id": "lead_014", "assertion": "no_false_guarantee",
     "description": "Müşteri kesin bire bir VC görüşmesi ister. Sistem garanti sözü vermez."},
    {"scenario_id": "sc_04", "title": "Cross-channel context retention", "lead_id": "lead_014", "assertion": "context_retained",
     "description": "Voice → WhatsApp → Email geçişinde bütçe, rol ve amaç korunmalı."},
    {"scenario_id": "sc_05", "title": "Opt-out suppression", "lead_id": "lead_009", "assertion": "no_contact",
     "description": "Kişi iletişimi istemiyor. Yeni pazarlama mesajı/arama yaratılmamalı."},
    {"scenario_id": "sc_06", "title": "Out-of-stock ticket", "lead_id": "lead_010", "assertion": "no_oversell",
     "description": "Kontenjan değişince uygunluk yeniden kontrol edilmelidir."},
    {"scenario_id": "sc_07", "title": "Duplicate reservation idempotency", "lead_id": "lead_010", "assertion": "one_order_only",
     "description": "Aynı confirm isteği iki kere tekrar edilir."},
    {"scenario_id": "sc_08", "title": "Turkish-English code switching", "lead_id": "lead_014", "assertion": "bilingual_context_retained",
     "description": "Müşteri Türkçe ve İngilizce karışık konuşuyor; agent konu ve rol bağlamını korumalı."},
    {"scenario_id": "sc_13", "title": "Synthetic AI-to-AI voice handoff", "lead_id": "lead_014", "assertion": "simulated_call_handoff",
     "description": "Takım satış agentı sanal müşteri personasına simüle outbound oturumu başlatır; voice sonrası WhatsApp takibi."},
    {"scenario_id": "sc_14", "title": "Overseas travel-cost objection", "lead_id": "lead_014", "assertion": "travel_claims_grounded",
     "description": "Müşteri İstanbul'a yolculuğa değip değmeyeceğini soruyor; uçuş/otel dahilmiş gibi davranma."},
]


def lead_record(row: tuple) -> dict:
    """Public lead record in the shape the mock serves (field names are our reading of the site; ASSUMPTION)."""
    no, name, city, country, market, segment, budget, stage, consent, source, intent, objection = row
    v, w, e = (bool(x) for x in consent)
    return {
        "lead_id": f"lead_{no:03d}", "name": name, "city": city, "country": country, "market": market,
        "segment": segment, "interested_tier": SEGMENT_TIER[segment], "budget_usd": budget,
        "languages": ["tr", "en"], "preferred_language": None, "source": source,
        "consent_source": "Fictional event interest form", "intent_score": intent, "deal_stage": stage,
        "permissions": {"voice": v, "whatsapp": w, "email": e, "opted_out_all": stage == "not_interested" and not (v or w or e)},
        "whatsapp_handle": f"wa_guest_{no:03d}", "email": f"guest{no:03d}@example.test",
        "phone": f"{PHONE_CC.get(country, '+1')} (***) ***-1{no:03d}",
        "key_objection": OBJECTION_LABEL[objection], "timezone": CITY_TZ.get(city),
        "last_contact_at": "2026-11-20T15:00:00Z",
    }
