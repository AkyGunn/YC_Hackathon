from agent import persona as P

MOCK = [{"type": t, "name": n, "list_price": {"USD": p}} for t, n, p in
        [("STANDARD", "Standard Pass", 250), ("FOUNDER", "Founder Pass", 400), ("INVESTOR", "Investor Pass", 900),
         ("STUDENT", "Student Pass", 60), ("TEAM", "Team Pack (3 people)", 1000)]]


def test_party_size():
    assert P.infer_party_size("We'd be 2 people.") == 2
    assert P.infer_party_size("dört kişi gelirsek?") == 4
    assert P.infer_party_size("Hello there") is None


def test_ticket_for_groups():
    P.configure_catalog(MOCK)
    assert P.ticket_for("founder", None) == ("FOUNDER", 1)
    assert P.ticket_for("founder", 2) == ("FOUNDER", 2)
    assert P.ticket_for("team_founder", 3) == ("TEAM", 1)
    assert P.ticket_for("team_founder", 4) == ("FOUNDER", 4)


def test_catalog_driven_mapping_unknown_names():
    m = P.configure_catalog([{"type": "GA", "name": "General Admission", "list_price": {"USD": 200}},
                             {"type": "VIP", "name": "VIP Investor Lounge", "list_price": {"USD": 900}},
                             {"type": "STU", "name": "Öğrenci", "list_price": {"USD": 50}},
                             {"type": "FND", "name": "Startup Founder Week Pass", "list_price": {"USD": 450}}])
    assert m["investor"] == "VIP" and m["student"] == "STU" and m["founder"] == "FND" and m["corporate"] == "GA"
    P.configure_catalog(MOCK)


def test_role_inference_tr_en():
    assert P.infer_role("I'm an angel investor, mostly fintech deals.") == "investor"
    assert P.infer_role("Yüksek lisans öğrencisiyim") == "student"
    assert P.infer_role("Kurucuyum, ekibimden 3 kişiyle gelmek isterim.") == "team_founder"
    assert P.infer_role("Büyük bir SaaS şirketinde iş geliştirme tarafındayım.") == "corporate"


def test_mentioning_a_role_is_not_a_role_claim():
    assert P.has_explicit_role_claim("Will I get to meet investors there?") is False
    assert P.has_explicit_role_claim("I'm an angel investor focused on climate.") is True
    assert P.has_explicit_role_claim("Kurucuyum, yatırımcılarla tanışmak istiyorum.") is True
