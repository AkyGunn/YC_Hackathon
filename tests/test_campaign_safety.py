"""Local-only regressions for campaign pricing and follow-up timing."""
from __future__ import annotations

import json

import httpx

from agent.brain import RuleBrain
from agent.config import Config
from agent.orchestrator import SalesAgent
from agent.sandbox_client import Resp, SandboxClient
from agent.store import Store, new_lead_state


def test_quote_uses_best_server_eligible_campaign_only():
    """The adapter can apply a campaign, but only one returned by the server."""
    requests: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        requests.append(payload)
        if "campaign_code" not in payload:
            return httpx.Response(200, json={
                "quote_id": "q_base", "tier_id": "pass_founder", "quantity": 1,
                "base_price_usd": 289, "final_price_usd": 289,
                "eligible_campaigns": [
                    {"code": "EARLY20", "discount_usd": 57.8},
                    {"code": "WELCOME", "discount_usd": 40},
                ],
            })
        assert payload["campaign_code"] == "EARLY20"
        return httpx.Response(200, json={
            "quote_id": "q_early", "tier_id": "pass_founder", "quantity": 1,
            "base_price_usd": 289, "final_price_usd": 231.2,
            "campaign_code": "EARLY20", "eligible_campaigns": [],
        })

    http = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")
    quote = SandboxClient("http://test", http=http).quote("lead_001", "pass_founder", "quote-key")

    assert quote.ok
    assert quote.body["amount"] == 231.2
    assert quote.body["campaign_code"] == "EARLY20"
    assert len(requests) == 2


class _LocalCampaignClient:
    """Small in-memory collaborator: no HTTP and no external sandbox."""

    def policies(self):
        return {"tickets": []}

    def campaign_day(self):
        return 1

    def update_lead(self, *_args, **_kwargs):
        return Resp(200, {})


def test_next_week_callback_is_scheduled_from_the_current_campaign_day():
    agent = SalesAgent(_LocalCampaignClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    state = new_lead_state("lead_004")

    agent.schedule_follow_up(state, "Haftaya uçuşlara bakıp döneyim.", reason="customer_deferred")

    assert state["next_action_day"] == 6
    assert state["cadence_step"] == 1


def test_explicit_campaign_day_is_honoured_without_persona_specific_calendar_logic():
    class DayThreeClient(_LocalCampaignClient):
        def campaign_day(self):
            return 3

    agent = SalesAgent(DayThreeClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    state = new_lead_state("unknown_lead")

    agent.schedule_follow_up(state, "Please email me on campaign day 15.", reason="customer_requested_day")

    assert state["next_action_day"] == 15


def test_payday_does_not_assume_a_fixture_specific_calendar_day():
    class DayThreeClient(_LocalCampaignClient):
        def campaign_day(self):
            return 3

    agent = SalesAgent(DayThreeClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    state = new_lead_state("unknown_lead")

    agent.schedule_follow_up(state, "Maaş yatınca tekrar konuşalım.", reason="customer_deferred")

    assert state["next_action_day"] == 10


def test_relative_days_are_not_mistaken_for_a_campaign_day():
    class DayTenClient(_LocalCampaignClient):
        def campaign_day(self):
            return 10

    agent = SalesAgent(DayTenClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    state = new_lead_state("unknown_lead")

    agent.schedule_follow_up(state, "3 gün sonra tekrar yazın.", reason="customer_deferred")

    assert state["next_action_day"] == 14


def test_repeated_timing_cue_is_rescheduled_even_when_classifier_says_other():
    class DayEightClient(_LocalCampaignClient):
        def campaign_day(self):
            return 8

    agent = SalesAgent(DayEightClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    agent.lead = lambda _lead_id: {"id": "unknown_lead", "language": "tr", "segment": "founder"}
    state = new_lead_state("unknown_lead")
    state["stage"] = "QUOTED"
    state["profile"]["role"] = "founder"
    state["quote"] = {"ticket_type": "FOUNDER", "quantity": 1, "quote_id": "q1"}
    agent.s.save_lead(state)

    agent.on_message("unknown_lead", "whatsapp", "Ay başında maaş yatınca alırım, şimdi değil.")

    assert agent.s.get_lead("unknown_lead")["next_action_day"] == 15


def test_pending_approval_copy_does_not_claim_confirmation():
    text = RuleBrain().compose({
        "lead": {"language": "en", "name": "Ada Test"}, "channel": "email",
        "ticket": "pass_student", "order_id": "order_demo",
    }, "pending")["text"].lower()

    assert "eligibility check" in text
    assert " is confirmed" not in text


def test_agent_never_auto_downsells_a_role_specific_pass():
    agent = SalesAgent(_LocalCampaignClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    assert agent._cheaper({"profile": {"role": "founder"}, "quote": {"ticket_type": "pass_founder"}}) is None


def test_quote_does_not_silently_reduce_a_party_above_contract_limit():
    agent = SalesAgent(_LocalCampaignClient(), Store(":memory:"), RuleBrain(), Config(workers=1))
    state = new_lead_state("unknown_lead")

    assert agent.get_quote(state, "FOUNDER", qty=12) is None
    assert any(row["kind"] == "quote_blocked_quantity_limit" for row in agent.s.audit_rows("unknown_lead"))


def test_crm_segment_changes_the_opening_from_role_question_to_outcome_question():
    """A published CRM segment avoids the repetitive 'what do you do?' opener."""
    lead = {"name": "Merve Demir", "language": "tr", "segment": "founder"}
    decision = RuleBrain().call_next({
        "lead": lead,
        "call": {},
        "state": {"profile": {"role": "founder", "role_source": "crm"}},
        "transcript": [],
    })

    text = decision["utterance"].lower()
    assert "ne iş" not in text
    assert "hangi sonuç" in text
    assert decision["role"] == "founder"


def test_rule_offer_mentions_only_the_server_verified_placeholder():
    text = RuleBrain()._offer_line({"language": "tr"}, "FOUNDER", "tr", spoken=True)

    assert "{{PRICE}}" in text
    assert "doğruladığı fiyat" in text
    assert "indirim" not in text.lower()


def test_live_catalog_description_overrides_local_pass_copy():
    from agent import persona as P
    P.configure_catalog([{
        "type": "FOUNDER", "name": "Builder Access",
        "description": "Access to organiser-defined founder programming.",
        "list_price": {"USD": 300},
    }])

    text = P.value_prop("FOUNDER", "en")

    assert "organiser-defined founder programming" in text
    assert "mentor office hours" not in text


def test_short_price_question_without_question_mark_is_not_ignored():
    result = RuleBrain().classify({}, "Hangi bilet, fiyatı")

    assert result["intent"] == "question"


def test_existing_ticket_is_a_terminal_non_sales_reply():
    decision = RuleBrain().call_next({
        "lead": {"name": "Onur Ateş", "language": "tr", "segment": "founder"},
        "call": {"offers": []},
        "state": {"profile": {"role": "founder"}},
        "transcript": [{"role": "customer", "text": "Biletimi zaten aldım, teşekkürler."}],
    })

    assert decision["action"] == "end"
    assert decision["existing_purchase"] is True
    assert "tekrar satış" in decision["utterance"]


def test_rule_brain_answers_online_networking_objection_instead_of_ending():
    decision = RuleBrain().call_next({
        "lead": {"name": "Merve Kaya", "language": "tr", "segment": "founder"},
        "call": {"offers": ["FOUNDERx1"]},
        "state": {"profile": {"role": "founder"}},
        "transcript": [
            {"role": "agent", "text": "Founder Pass size uygun."},
            {"role": "customer", "text": "Aynı networking'i online yapamaz mıyım?"},
        ],
    })

    assert decision["action"] == "handle_objection"
    assert "Online tanışmalar" in decision["utterance"]


def test_rule_brain_does_not_claim_investor_meeting_outcome():
    decision = RuleBrain().call_next({
        "lead": {"name": "Elif Yılmaz", "language": "tr", "segment": "founder"},
        "call": {"offers": ["FOUNDERx1"]},
        "state": {"profile": {"role": "founder"}},
        "transcript": [
            {"role": "agent", "text": "Founder Pass size uygun."},
            {"role": "customer", "text": "Yatırımcılarla kesin görüşebilecek miyim?"},
        ],
    })

    assert decision["action"] == "handle_objection"
    assert "başvurularla" in decision["utterance"]
