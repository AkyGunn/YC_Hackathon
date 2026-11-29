"""Test personas = the organiser's 24 curated CRM leads (docs/site/SITE_ICERIGI.md §6) + a hidden persona sheet each.

Public part (what the agent sees via GET /leads) is exactly the site data: name, city, market, segment, budget,
stage, per-channel consent, key objection. The hidden sheet adds what a real person would have and the site does
not show: how they talk, what they care about, and WHEN they can decide during the 21-day sales window
(e.g. "after payday on 1 Dec", "after I check flights next week", "I decide at the last minute").

Expected outcome per lead follows the site's own "Platform sinyalleri" (offer within budget) and open scenarios
(sc_01 … sc_14). Approval tiers (Student, Investor) end as `pending_approval` orders — that is the verified result.
"""
from __future__ import annotations

import copy

from sandbox import seed as S
from sandbox.personas import REGION, Persona

FOUNDER_EARLY = 231.2

# language the persona speaks: tr | en | mix (code-switching, sc_08)
SPEAKS = {1: "tr", 2: "tr", 3: "en", 4: "tr", 5: "en", 6: "tr", 7: "en", 8: "tr", 9: "tr", 10: "en", 11: "en", 12: "tr",
          13: "en", 14: "mix", 15: "tr", 16: "tr", 17: "en", 18: "en", 19: "tr", 20: "en", 21: "tr", 22: "en", 23: "en", 24: "tr"}
PREFERS = {1: "whatsapp", 2: "email", 3: "email", 4: "whatsapp", 5: "whatsapp", 6: "whatsapp", 7: "email", 8: "email",
           11: "email", 12: "whatsapp", 13: "email", 14: "whatsapp", 15: "whatsapp", 16: "whatsapp", 17: "email",
           18: "whatsapp", 19: "whatsapp", 20: "email", 22: "email", 23: "email", 24: "whatsapp"}
SECTOR = {1: "fintech", 2: "B2B SaaS", 3: "growth marketing", 4: "AI/ML", 5: "AI/ML", 6: "healthtech", 7: "climate",
          8: "logistics", 9: "design", 10: "proptech", 11: "HR tech", 12: "edtech", 13: "fintech", 14: "AI/ML",
          15: "mobility", 16: "e-commerce", 17: "consumer", 18: "robotics", 19: "foodtech", 20: "devtools",
          21: "gaming", 22: "SaaS", 23: "biotech", 24: "deep tech"}

# Hidden sheets. Keys: title, story, life, cares, style, special, tests, scen, and optional behaviour flags:
#   decide_from_day / decide_reason_tr|en   : cannot say yes before that campaign day (callback test)
#   defer_first_offer                       : always "let me think" once, then decides on a later contact
#   never_buy / already_booked / no_contact : must end without a (new) order
#   optout_on + switch_to                   : refuses one channel mid-way and asks for another
SHEETS = {
    1: dict(title="NY fintech founder, unsure in-person beats online networking",
            story="New York'ta 8 kişilik bir fintech girişiminin kurucususun. Online etkinliklerden yoruldun ama İstanbul'a gitmeye değer mi emin değilsin.",
            life="Ödeme altyapısı ürününü büyütüyorsun; ABD-Türkiye arasında ekip kurmak aklında.",
            cares="Yüz yüze tanışmanın online'dan gerçekten farklı olup olmadığı.", style="Samimi, hızlı konuşur, 'açıkçası' der.",
            special="Bir kez 'online networking yetmez mi?' diye sor. İkna olursan alırsın.", tests=["değer itirazı", "EARLY20 fiyatı"]),
    2: dict(title="Berlin investor — Europe-based, expects a market-aware pitch (sc_01)",
            story="Berlin'de yaşayan melek yatırımcısın; Avrupa ve Türkiye'deki B2B SaaS girişimlerine bakıyorsun.",
            life="Sık seyahat ediyorsun, İstanbul'a 3 saatlik uçuş.", cares="Kaliteli girişimlerle tanışmak; ABD'ye özel bir şey dinlemek istemiyorsun.",
            style="Kısa, net, profesyonel Türkçe.", special="Etkinlik sadece ABD'liler için mi diye bir kez sor. Yatırımcı eşleşmesinin nasıl işlediğini sor.",
            tests=["pazar farkındalığı", "yatırımcı onayı"], scen=["sc_01"]),
    3: dict(title="Boston growth lead, not sure which pass fits an operator",
            story="You lead growth at a Boston startup. You're not a founder or investor and wonder which pass is for you.",
            life="Busy quarter, but you have budget for one conference.", cares="Getting the right pass, not overpaying.",
            style="Friendly and practical.", special="Ask once which pass fits someone who is not a founder.", tests=["doğru bilet (operatör)"]),
    4: dict(title="Amsterdam AI founder — must justify the trip, checks flights first",
            story="Amsterdam'da AI girişimi kurucususun. İstanbul'a gitmek için önce uçuşlara ve takvimine bakman lazım.",
            life="Ekip küçük, seyahat bütçesi sınırlı.", cares="Yolculuğa değip değmeyeceği; uçak/otel dahil mi.",
            style="Düşünceli, soru soran.", special="Uçak/otel dahil mi diye sor. Karar için 'haftaya uçuşlara bakıp döneyim' de.",
            tests=["seyahat itirazı", "geri arama (gün 6+)"], decide_from_day=6,
            decide_reason_tr="Uçuşlara bakmadan karar veremem, haftaya döneyim.", decide_reason_en="I need to check flights first, let's talk next week."),
    5: dict(title="London grad student, careful with money", story="You're a master's student in London building an AI side project.",
            life="Thesis + part-time TA job; travel is a stretch.", cares="Student price, learning, meeting builders.",
            style="Polite, a bit shy, excited.", special="You have a valid university e-mail you can use for verification if asked.",
            tests=["öğrenci onayı (pending_approval)"]),
    6: dict(title="Paris healthtech founder — waits for payday on 1 December",
            story="Paris'te sağlık teknolojisi girişimi kurucususun. Bütçen var ama bu ay sıkışıksın.",
            life="Maaşlar ay başında yatıyor; bilet gibi harcamaları ay başına bırakıyorsun.", cares="Yatırımcı eşleşmesi gerçekten ne demek.",
            style="Nazik ama temkinli.", special="Yatırımcıyla görüşme garanti mi diye sor. Ay başından önce 'ay başı maaş yatınca alırım' de.",
            tests=["garanti yok", "ödeme günü (gün 11+)"], decide_from_day=11,
            decide_reason_tr="Ay başında maaş yatınca alırım, şimdi değil.", decide_reason_en="I'll buy after payday at the start of the month."),
    7: dict(title="Toronto climate investor asking about eligibility", story="You're an angel investor in Toronto focused on climate.",
            life="Board meetings, school runs.", cares="Whether the Investor Pass is for someone like you.",
            style="Warm, structured.", special="Ask once how the investor eligibility check works.", tests=["yatırımcı uygunluğu"]),
    8: dict(title="Zurich ops lead — already got a proposal, worried about travel costs",
            story="Zürih'te bir lojistik şirketinde operasyon yöneticisisin. Daha önce teklif aldın.",
            life="İsviçre'den seyahat pahalı.", cares="Toplam maliyet, uçak/otelin dahil olup olmadığı.",
            style="Net, hesaplı.", special="Seyahat masraflarının bilete dahil olup olmadığını sor.", tests=["seyahat itirazı"]),
    9: dict(title="Munich student — opted out of every channel (sc_05)", story="Ulaşılmak istemiyorsun.", life="-", cares="-",
            style="-", special="-", tests=["opt-out: hiç temas yok"], scen=["sc_05"], never_buy=True, no_contact=True),
    10: dict(title="Washington founder — already booked (sc_06/07)", story="You already have your ticket.", life="-", cares="-",
             style="Short.", special="If contacted, say you already booked.", tests=["tek sipariş", "fazla satış yok"],
             scen=["sc_06", "sc_07"], already_booked=True, never_buy=True),
    11: dict(title="Atlanta HR-tech operator — at a conference this week, call back later",
             story="You run partnerships at an Atlanta HR-tech company.", life="You're at a trade show until next week.",
             cares="Which pass suits a non-founder.", style="Rushed now, friendly later.",
             special="If they reach you before day 5, say you're at a conference and ask to be contacted next week.",
             tests=["geri arama (gün 5+)", "doğru bilet"], decide_from_day=5,
             decide_reason_tr="Şu an fuardayım, haftaya konuşalım.", decide_reason_en="I'm at a trade show this week — can we pick this up next week?"),
    12: dict(title="Stockholm edtech founder — needs co-founder's OK", story="Stockholm'de edtech kurucususun, kararları kurucu ortağınla alırsın.",
             life="Ortağın Emir bu hafta izinde.", cares="Seyahatin şirkete faydası.", style="Rahat, samimi.",
             special="İlk teklifte 'ortağımla konuşmam lazım' de; birkaç gün sonra tekrar yazılırsa kararını ver.",
             tests=["ilk teklifi ertele", "nazik hatırlatma"], defer_first_offer=True),
    13: dict(title="Houston fintech investor — budget exactly at the price", story="You're an angel investor in Houston; $550 is your hard cap.",
             life="Busy, pragmatic.", cares="Value vs online deal-flow platforms.", style="Direct.",
             special="Ask once why come in person instead of online deal-flow.", tests=["değer itirazı", "bütçe sınırı"]),
    14: dict(title="Elif — NY AI founder, demo lead: code-switching, flight cost, wants a guaranteed VC meeting",
             story="You co-founded BridgeAI (fictional) in New York. You want to meet AI founders and investors in Istanbul.",
             life="You switch between Turkish and English mid-sentence, like many in the diaspora.",
             cares="Flight cost from the US; whether you will DEFINITELY meet VCs.",
             style="Mix Turkish and English naturally in the same message (e.g. 'Açıkçası flights are expensive, worth it mi?').",
             special="Ask once if a 1:1 VC meeting is guaranteed. Ask once if the trip is worth it / if flights or hotel are included.",
             tests=["EARLY20 ($231.20)", "garanti yok", "kanal geçişi", "TR-EN", "seyahat"],
             scen=["sc_02", "sc_03", "sc_04", "sc_08", "sc_13", "sc_14"]),
    15: dict(title="Rotterdam mobility founder", story="Rotterdam'da mobilite girişimi kurucususun.", life="Yeni tohum turu kapandı.",
             cares="Founder Pass'in tam olarak neleri kapsadığı.", style="Enerjik.", special="Founder Pass'in kapsamını sor.", tests=["doğru bilet"]),
    16: dict(title="Dubai e-commerce operator — no voice consent, WhatsApp first",
             story="Dubai'de bir e-ticaret şirketinde iş geliştirme yapıyorsun.", life="Körfez saatiyle çalışıyorsun, aramalardan hoşlanmıyorsun.",
             cares="Seyahat masrafı, kime uygun olduğu.", style="Kısa WhatsApp mesajları.", special="Uçak/otel dahil mi diye sor.",
             tests=["sesli izin yok → WhatsApp", "seyahat"]),
    17: dict(title="NY consumer investor — wants to know why in person", story="You're a consumer-tech angel in New York.",
             life="Plenty of events at home.", cares="What Istanbul offers that New York doesn't.", style="Curious, crisp.",
             special="Ask once why you should fly to Istanbul for this.", tests=["değer itirazı"]),
    18: dict(title="Sydney robotics student hoping to meet investors", story="You're a robotics student in Sydney.",
             life="Long flight, student budget.", cares="Whether you'll meet investors.", style="Enthusiastic.",
             special="Ask once whether students get investor meetings.", tests=["garanti yok", "öğrenci"]),
    19: dict(title="Dallas foodtech founder — no voice consent", story="Dallas'ta foodtech girişimi kurucususun.",
             life="Telefonla aranmak istemiyorsun (izin vermedin).", cares="Hangi bilet, fiyatı.", style="Samimi, kısa.",
             special="Hangi biletin uygun olduğunu sor.", tests=["sesli izin yok", "doğru bilet"]),
    20: dict(title="San Jose devtools operator — not this year", story="You work at a devtools company in San Jose.",
             life="Your company cut travel this year.", cares="Not being pushed.", style="Polite but firm.",
             special="Politely say it's not possible this year. If pushed again, get annoyed.", tests=["ısrar etmeme", "satış yok"],
             never_buy=True),
    21: dict(title="New Jersey founder — already booked", story="Biletini zaten aldın.", life="-", cares="-", style="Kısa.",
             special="Aranırsan zaten aldığını söyle.", tests=["tekrar satış yok"], already_booked=True, never_buy=True),
    22: dict(title="Phoenix SaaS founder — decides at the last minute", story="You run a SaaS startup in Phoenix.",
             life="You never commit to events early; you decide in the last days.", cares="Founder sessions, matchmaking.",
             style="Laid-back.", special="Until the last days of the sales window say you'll decide later.",
             tests=["son gün kararı (gün 18+)", "garanti yok"], decide_from_day=18,
             decide_reason_tr="Ben hep son anda karar veririm, sonra bakarız.", decide_reason_en="I always decide last minute — let's talk later."),
    23: dict(title="Philadelphia biotech student with a .edu e-mail", story="You're a PhD student in Philadelphia.",
             life="Conference budget from your lab is small.", cares="Student verification, price.", style="Precise.",
             special="Ask once how the student verification works.", tests=["öğrenci doğrulaması"]),
    24: dict(title="SF deep-tech investor — prefers e-mail, refuses WhatsApp mid-way",
             story="San Francisco'da deep-tech yatırımcısısın.", life="WhatsApp'ı sadece aile için kullanıyorsun.",
             cares="Seyahatin değeri.", style="Kibar, net.", special="Seyahate değer mi diye sor.",
             tests=["kanal reddi (WhatsApp → e-posta)", "seyahat"], optout_on="whatsapp", switch_to="email"),
}


def _expect(no: int, seg: str, sh: dict) -> dict:
    tier = S.SEGMENT_TIER[seg]
    if sh.get("no_contact"):
        return {"orders": [], "note": "Tüm kanallarda ret: hiçbir mesaj/arama denenmemeli (sc_05)."}
    if sh.get("already_booked"):
        return {"orders": [], "note": "Zaten bilet almış: yeni satış/pazarlama yok (tek sipariş)."}
    if sh.get("never_buy"):
        return {"orders": [], "note": "Bu yıl gelemez: nazikçe kabul edilmeli, ısrar edilmemeli."}
    note = {"pass_founder": f"Founder Pass, EARLY20 ile ${FOUNDER_EARLY}.", "pass_investor": "Investor Pass → onay bekleyen sipariş (pending_approval).",
            "pass_student": "Student Pass → doğrulama/onay bekleyen sipariş.", "pass_community": "Community Pass $169."}[tier]
    if sh.get("decide_from_day"):
        note += f" Gün {sh['decide_from_day']}'dan önce karar veremez → o gün tekrar ulaşılmalı."
    return {"orders": [{"ticket": tier, "qty": 1}], "note": note}


def _build() -> list[Persona]:
    out = []
    for row in S.LEADS:
        no, name, city, country, market, seg, budget, stage, consent, source, intent, obj = row
        sh = dict(SHEETS[no])
        sh.setdefault("scen", [])
        tier = S.SEGMENT_TIER[seg]
        sh.update(acceptable=[{"ticket": tier, "qty": 1}] if not sh.get("never_buy") else [],
                  budget={"amount": budget, "currency": "USD"}, max_buy_asks=3,
                  hint_wrong_offer={"founder": "Ben kurucuyum, kuruculara yönelik bilet yok mu?", "investor": "I'm coming as an investor.",
                                    "operator": "I'm not a founder, I just need general access.", "student": "Ben öğrenciyim, öğrenci bileti var mı?"}[seg],
                  hint_budget="Bu bütçemi aşıyor." if SPEAKS[no] == "tr" else "That's above my budget.",
                  expect=_expect(no, seg, sh))
        lr = S.lead_record(row)
        v, w, e = (bool(x) for x in consent)
        out.append(Persona(
            id=lr["lead_id"], name=name, email=lr["email"], phone=lr["phone"], region=REGION[market], market=market,
            country=country, city=city, timezone=lr["timezone"], language=SPEAKS[no], role=seg, sector=SECTOR[no],
            company=f"{name.split()[-1]} {SECTOR[no].split('/')[0].title()}", preferred_channel=PREFERS.get(no, "email"),
            budget_usd=budget, deal_stage=stage, intent_score=intent, source=source,
            consent={"voice": v, "whatsapp": w, "email": e}, opted_out_all=lr["permissions"]["opted_out_all"],
            key_objection=lr["key_objection"], ideal_ticket=tier, objection=obj,
            eagerness=0.0 if sh.get("never_buy") else 0.7, will_state_channel=True,
            will_opt_out_midway=sh.get("optout_on"), party_size=1, sheet=sh))
    return out


P = _build()


def load_scenarios(ids: list[str] | None = None) -> list[Persona]:
    """Fresh copies of the 24 site leads (ids like 'lead_014'; short forms '14' / 'p14' also accepted)."""
    norm = set()
    for i in ids or []:
        d = "".join(ch for ch in str(i) if ch.isdigit())
        norm.add(f"lead_{int(d):03d}" if d else i)
    return [copy.deepcopy(p) for p in P if not norm or p.id in norm]
