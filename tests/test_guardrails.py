from agent import guardrails as G
from agent.store import idem_key

CATALOG = [{"type": "FOUNDER", "list_price": {"USD": 400, "EUR": 370}}]
QUOTE = {"quote_id": "q1", "ticket_type": "FOUNDER", "ticket_name": "Founder Pass", "amount": 360.0, "list_price": 400, "currency": "USD"}


def allowed():
    return G.allowed_amounts(CATALOG, [QUOTE])


def test_price_placeholder_filled_from_quote():
    txt = G.fill_price("The {{TICKET}} is {{PRICE}} for you.", QUOTE)
    assert txt == "The Founder Pass is $360 for you."
    assert G.check_outbound(txt, allowed()) == []


def test_invented_price_blocked():
    assert any(i.startswith("unquoted_price") for i in G.check_outbound("Special deal: $299 today!", allowed()))
    assert any(i.startswith("unquoted_price") for i in G.check_outbound("Fiyat sadece 315 civarı", allowed()))
    assert any(i.startswith("unquoted_price") for i in G.check_outbound("Sizin için 299 dolar", allowed()))


def test_list_price_allowed():
    assert G.check_outbound("List price is $400, your quote is $360.", allowed()) == []


def test_unfilled_placeholder_blocked():
    assert "unfilled_placeholder" in G.check_outbound("Price: {{PRICE}}", allowed())


def test_guarantee_language_blocked_tr_en():
    assert G.check_outbound("We guarantee you'll meet investors", allowed())
    assert G.check_outbound("Yatırım alacaksınız, garanti!", allowed())
    assert G.check_outbound("Pitch is an application; organisers select.", allowed()) == []


def test_explicit_yes_double_key():
    assert G.explicit_yes("Yes, please go ahead and reserve it.")
    assert G.explicit_yes("Evet, uygun. Lütfen ayırın.")
    assert not G.explicit_yes("OK, fair enough.")
    assert not G.explicit_yes("Tamam, anlaşılır.")
    assert not G.explicit_yes("Yes but let me think about it")
    assert not G.explicit_yes("Biraz düşüneyim, belki evet")


def test_order_gate():
    st = {"quote": QUOTE, "order_id": None}
    assert G.can_confirm_order(st, True, "Yes, let's do it")[0]
    assert not G.can_confirm_order(st, False, "Yes, let's do it")[0]          # LLM disagrees
    assert not G.can_confirm_order(st, True, "maybe later")[0]                # rules disagree
    assert not G.can_confirm_order({"quote": None, "order_id": None}, True, "yes")[0]
    assert not G.can_confirm_order({"quote": QUOTE, "order_id": "o1"}, True, "yes")[0]  # single order


def test_opt_out_detection_and_channel_gate():
    assert G.detect_opt_out("Please stop messaging me on whatsapp.")
    assert G.detect_opt_out("Lütfen bana whatsapp üzerinden yazmayı bırakın.")
    assert not G.detect_opt_out("Can you send me the details?")
    assert not G.channel_allowed(["whatsapp"], "whatsapp")
    assert G.channel_allowed(["whatsapp"], "email")


def test_channel_mention():
    assert G.mentioned_channel("WhatsApp is best for me.") == "whatsapp"
    assert G.mentioned_channel("Bana en iyi e-posta üzerinden ulaşırsınız.") == "email"
    assert G.mentioned_channel("Konferans arasında konuşuruz") is None


def test_idempotency_key_deterministic():
    assert idem_key("lead_1", "order", "q1") == idem_key("lead_1", "order", "q1")
    assert idem_key("lead_1", "order", "q1") != idem_key("lead_1", "order", "q2")


def test_real_messaging_services_are_refused():
    """Red line: contacting a real person = disqualification. The client refuses real provider hosts outright."""
    import pytest
    from agent.sandbox_client import SandboxClient
    for url in ("https://api.twilio.com", "https://graph.facebook.com/v19.0", "https://api.sendgrid.com", "smtp://mail.example.org", "https://example.org"):
        with pytest.raises(Exception):
            SandboxClient(url)
