"""Conversation policy: listen and diagnose before a recommendation."""
from __future__ import annotations

from agent.brains.hardened import HardenedLLMBrain


class _ConsultativeBackend:
    kind = "fake"
    stats: dict = {}
    last: dict = {}

    def json(self, _system, user, schema, temperature=None):
        if "need_confirmed" in schema["properties"]:
            if "online networking" in user.lower():
                return {"intent": "objection", "role": "founder", "requested_channel": "none",
                        "party_size": 0, "attend_days": 0,
                        "need_summary": "Türkiye'de ekip kurmak için güvenilir tanışmalar", "need_confirmed": True,
                        "objection": "value", "wants_cheaper": False, "opt_out_channel": "none"}
            return {"intent": "info", "role": "founder", "requested_channel": "none",
                    "party_size": 0, "attend_days": 0,
                    "need_summary": "Türkiye'de ekip kurmak için doğru kişilerle tanışmak", "need_confirmed": True,
                    "objection": "none", "wants_cheaper": False, "opt_out_channel": "none"}
        if "GOAL = ask_party" in user:
            return {"subject": "", "text": "Etkinliğe tek başınıza mı, yoksa bir kurucu ortak ya da çalışma arkadaşınızla mı katılırsınız?"}
        return {"subject": "", "text": "Online tanışmalar başlangıç için faydalı olabilir; yüz yüze konuşmada bağlamı daha hızlı kurarsınız. Türkiye'de ekip kurarken sizin için en zor karar hangi taraf?"}


def _ctx(transcript):
    return {"lead": {"name": "Merve Kaya", "language": "tr", "segment": "founder", "city": "New York"},
            "state": {"profile": {"role": "founder"}, "history": [], "quote": None},
            "call": {}, "transcript": transcript}


def test_value_objection_is_answered_before_logistics_or_offer():
    brain = HardenedLLMBrain(_ConsultativeBackend(), "local", allow_template_fallback=False)
    first = brain.call_next(_ctx([]))
    transcript = [
        {"role": "agent", "text": first["utterance"]},
        {"role": "customer", "text": "Online networking yetmez mi? Türkiye'de ekip kurmayı düşünüyorum."},
    ]

    reply = brain.call_next(_ctx(transcript))

    assert reply["action"] == "handle_objection"
    assert "WhatsApp" not in reply["utterance"]
    assert "{{PRICE}}" not in reply["utterance"]
    assert "ayır" not in reply["utterance"].lower()


def test_known_need_leads_to_attendance_question_before_offer():
    brain = HardenedLLMBrain(_ConsultativeBackend(), "local", allow_template_fallback=False)
    transcript = [
        {"role": "agent", "text": "Merhaba Merve, Ada ben."},
        {"role": "customer", "text": "Türkiye'de ekip kurmak için doğru insanlarla tanışmak istiyorum."},
    ]

    reply = brain.call_next(_ctx(transcript))

    assert reply["action"] == "ask"
    assert "katıl" in reply["utterance"].lower()
    assert "{{PRICE}}" not in reply["utterance"]
