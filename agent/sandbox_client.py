"""Adapter to the hackathon sandbox API.

This is the ONLY module that knows endpoint paths and JSON field names. When the
organisers publish the real schema, adapt the methods here; the orchestrator,
brain and guardrails do not change.

Safety: the client refuses base URLs that look like real communication providers
(contacting a real person = disqualification). All writes carry an Idempotency-Key
and are retried with the SAME key on network errors / 5xx.
"""
from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

log = logging.getLogger("sandbox")

FORBIDDEN_HOST_FRAGMENTS = ("twilio", "graph.facebook", "whatsapp.com", "sendgrid", "mailgun", "smtp",
                            "amazonaws.com/ses", "vonage", "plivo", "messagebird", "postmarkapp")

# Until the organisers provide the sandbox URL, only loopback is safe. A denylist
# of messaging vendors is insufficient: an arbitrary host could still contact people.
# The organiser published this host in the Developer Workspace.  It is kept as
# an explicit allow-list entry rather than accepting arbitrary HTTPS endpoints;
# this client must never become a general-purpose outbound messenger.
ALLOWED_SANDBOX_HOSTS = {"localhost", "127.0.0.1", "::1", "hackathon.girisimciler.co"}


@dataclass
class Resp:
    status: int
    body: Any

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class SandboxClient:
    def __init__(self, base_url: str, token: str | None = None, http: httpx.Client | None = None,
                 retries: int = 3):
        parsed = urlparse(base_url)
        host = (parsed.hostname or "").lower()
        url_text = parsed.netloc.lower() + parsed.path.lower()
        is_mock_transport = http is not None and host == "test"
        approved_external_hosts = {x.strip().lower() for x in os.getenv("SANDBOX_ALLOWED_HOSTS", "").split(",") if x.strip()}
        # An explicit host allow-list is deliberately stricter than a boolean:
        # enabling a future smoke test must not turn this client into a generic
        # HTTP sender capable of reaching an unrelated service.
        if (parsed.scheme not in ("http", "https") or (host not in ALLOWED_SANDBOX_HOSTS and not is_mock_transport and host not in approved_external_hosts)
                or any(f in url_text for f in FORBIDDEN_HOST_FRAGMENTS)):
            raise ValueError(f"Refusing non-sandbox base URL {base_url!r} (real-person contact = disqualification)")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.http = http or httpx.Client(base_url=base_url, headers=headers, timeout=30.0)
        if http is not None and token:
            self.http.headers.update(headers)
        self.retries = retries
        self.is_mock_transport = is_mock_transport
        # The public contract is served below /api/v1.  Keep callers unaware
        # of the transport prefix so this file remains the only adapter.
        self.api_prefix = "" if parsed.path.rstrip("/").endswith("/api/v1") else "/api/v1"

    # ------------------------------------------------------------------ core
    def _req(self, method: str, path: str, json: Any = None, params: dict | None = None,
             idem: str | None = None) -> Resp:
        if path.startswith("/") and not path.startswith("/_mock"):
            # A configured base URL may already end in /api/v1.  In that
            # case a leading slash would make httpx discard the base path.
            path = self.api_prefix + path if self.api_prefix else path.lstrip("/")
        headers = {"Idempotency-Key": idem} if idem else {}
        delay = 0.3
        for attempt in range(self.retries + 1):
            try:
                r = self.http.request(method, path, json=json, params=params, headers=headers)
                try:
                    body = r.json()
                except ValueError:
                    body = r.text
                code = ((body.get("error") or {}).get("code") if isinstance(body, dict) else None)
                retryable = r.status_code in (429, 503) or r.status_code >= 500 or code == "IDEMPOTENCY_IN_PROGRESS"
                if retryable and attempt < self.retries:
                    raw_wait = r.headers.get("Retry-After")
                    try:
                        wait = float(raw_wait) if raw_wait is not None else delay
                    except ValueError:
                        wait = delay
                    # A malformed or very large header should not wedge the
                    # worker forever. The next poll/event can resume it.
                    wait = max(0.0, min(wait, float(os.getenv("SANDBOX_MAX_RETRY_AFTER", "30"))))
                    log.warning("%s %s returned %s/%s; retrying in %.1fs", method, path, r.status_code, code or "", wait)
                    time.sleep(wait)
                    delay = min(delay * 2, 10.0)
                    continue
                return Resp(r.status_code, body)
            except httpx.TransportError as e:
                if attempt >= self.retries:
                    log.error("%s %s failed after retries: %s", method, path, e)
                    return Resp(599, {"error": str(e)})
                time.sleep(delay)
                delay = min(delay * 2, 10.0)
        return Resp(599, {"error": "unreachable"})

    # ------------------------------------------------------------------ reads
    def connection_check(self) -> list[dict[str, Any]]:
        """Verify credentials and the published read-only contract.

        This deliberately never returns response bodies: the dashboard only
        needs endpoint/status evidence, and a diagnostic view must not leak a
        bearer token or a lead/persona record into browser logs.
        """
        checks = []
        for path in ("/event", "/tickets", "/campaigns"):
            r = self._req("GET", path)
            error = None
            if not r.ok:
                if isinstance(r.body, dict):
                    raw_error = r.body.get("error")
                    error = ((raw_error.get("code") or raw_error.get("message"))
                             if isinstance(raw_error, dict) else raw_error)
                    error = error or r.body.get("detail") or r.body.get("message")
                elif isinstance(r.body, str):
                    error = r.body[:160]
            checks.append({"path": path, "status": r.status, "ok": r.ok,
                           "error": str(error)[:160] if error else None})
        return checks

    def event(self) -> Resp:
        """Read the published event contract."""
        return self._req("GET", "/event")

    def tickets(self) -> Resp:
        """Read current ticket classes and inventory."""
        return self._req("GET", "/tickets")

    def campaigns(self) -> Resp:
        """Read currently active campaign conditions."""
        return self._req("GET", "/campaigns")

    def scenarios(self) -> list[dict]:
        """Return only organiser-published, open test scenarios."""
        r = self._req("GET", "/scenarios")
        if not r.ok or not isinstance(r.body, dict):
            return []
        return [x for x in r.body.get("data", r.body.get("scenarios", [])) if isinstance(x, dict)]

    def personas(self, params: dict[str, Any] | None = None) -> list[dict]:
        """Read organiser-owned synthetic personas, optionally filtered."""
        r = self._req("GET", "/personas", params=params or {})
        if not r.ok:
            return []
        if isinstance(r.body, list):
            rows = r.body
        elif isinstance(r.body, dict):
            rows = r.body.get("data", r.body.get("personas", []))
        else:
            rows = []
        return [x for x in rows if isinstance(x, dict)]

    def messages(self, lead_id: str) -> list[dict]:
        """Read this team's synthetic message history for one permitted lead."""
        r = self._req("GET", "/messages", params={"lead_id": lead_id})
        if not r.ok or not isinstance(r.body, dict):
            return []
        return [x for x in r.body.get("data", r.body.get("messages", [])) if isinstance(x, dict)]

    def timeline(self, lead_id: str, limit: int = 100) -> list[dict]:
        """Read the sandbox's unified lead history (messages, calls, CRM, commerce)."""
        r = self._req("GET", f"/leads/{lead_id}/timeline", params={"limit": min(max(1, limit), 200), "order": "asc"})
        if not r.ok or not isinstance(r.body, dict):
            return []
        return [x for x in r.body.get("data", []) if isinstance(x, dict)]

    def order(self, order_id: str) -> Resp:
        """Read the authoritative order state; never infer it from dialogue."""
        return self._req("GET", f"/orders/{order_id}")

    def policies(self) -> dict:
        # The published Developer Workspace exposes event/tickets/campaigns,
        # while early local fixtures exposed a single /policies resource.
        # Support both without making production startup depend on a mock-only
        # endpoint.
        r = self._req("GET", "/event")
        if not r.ok:
            r = self._req("GET", "/policies")
        if not r.ok:
            return {"tickets": []}
        tickets = self._req("GET", "/tickets")
        catalog = []
        ticket_rows = (tickets.body.get("data", tickets.body.get("tickets", []))
                       if tickets.ok and isinstance(tickets.body, dict) else [])
        for t in ticket_rows:
            tier_id = t.get("tier_id", t.get("id"))
            if not tier_id:
                continue
            catalog.append({"type": tier_id, "name": t.get("name", tier_id),
                            "description": t.get("for", ""), "includes": t.get("includes", []),
                            "list_price": {"USD": t.get("price_usd", t.get("base_price_usd", 0))}})
        return {**(r.body if isinstance(r.body, dict) else {}), "tickets": catalog}

    def events(self, cursor: str | None, limit: int = 200) -> tuple[list[dict], str | None]:
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["after"] = cursor
        r = self._req("GET", "/events", params=params)
        if not r.ok:
            return [], cursor
        raw = r.body.get("data", r.body.get("events", []))
        events = []
        for e in raw:
            typ = e.get("event_type", e.get("type"))
            data = e.get("data") or {}
            if typ == "message.received":
                message = e.get("message") or {}
                data = {**data, "channel": e.get("channel") or data.get("channel"),
                        "text": message.get("text", data.get("text", "")),
                        "thread_id": e.get("thread_id") or message.get("thread_id") or data.get("thread_id"),
                        "message_id": message.get("message_id") or data.get("message_id"),
                        "in_reply_to": message.get("in_reply_to") or data.get("in_reply_to")}
            events.append({"event_id": e.get("event_id"), "lead_id": e.get("lead_id"), "type": typ, "data": data})
        return events, r.body.get("next_cursor", cursor)

    def lead(self, lead_id: str) -> dict:
        body = self._req("GET", f"/leads/{lead_id}").body
        return self._normalise_lead(body)

    def leads(self, cursor: str | None = None, limit: int = 100) -> dict:
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        body = self._req("GET", "/leads", params=params).body
        if not isinstance(body, dict):
            return {"leads": []}
        return {"leads": [self._normalise_lead(x) for x in body.get("data", body.get("leads", []))],
                "next_cursor": body.get("next_cursor")}

    def campaign_day(self) -> int | None:
        """Return the sandbox campaign day when the v1 run clock is available."""
        r = self._req("GET", "/runs/current")
        if not r.ok or not isinstance(r.body, dict):
            return None
        try:
            return int((r.body.get("clock") or {}).get("day"))
        except (TypeError, ValueError):
            return None

    def runs(self) -> list[dict]:
        """Return this team's dev runs; used only to select a reset target."""
        r = self._req("GET", "/runs")
        if not r.ok or not isinstance(r.body, dict):
            return []
        return [row for row in r.body.get("data", r.body.get("runs", [])) if isinstance(row, dict)]

    @staticmethod
    def _normalise_lead(lead: Any) -> dict:
        if not isinstance(lead, dict):
            return {}
        permissions = lead.get("permissions") or {}
        languages = lead.get("languages") or []
        language = lead.get("preferred_language") or (languages[0] if len(languages) == 1 else "en")
        return {**lead, "id": lead.get("lead_id", lead.get("id")),
                "language": language,
                "crm_segment": lead.get("segment"),
                "region": {"EU_AND_UK": "EU"}.get(lead.get("market"), lead.get("market", "OTHER")),
                "preferred_channel": lead.get("preferred_channel"),
                "opt_out": [c for c, allowed in permissions.items() if not allowed]}

    # ------------------------------------------------------------------ writes
    def update_lead(self, lead_id: str, idem: str, status: str | None = None, note: str | None = None,
                    quote_id: str | None = None, fields: dict | None = None) -> Resp:
        stages = {"new": "new", "contacted": "contacted", "quoted": "proposal_sent",
                  "following_up": "proposal_sent", "won": "proposal_sent", "lost": "not_interested",
                  "do_not_contact": "not_interested"}
        body: dict[str, Any] = {"notes": note} if note else {}
        if status in stages:
            body["deal_stage"] = stages[status]
        if fields and fields.get("preferred_language"):
            body["preferred_language"] = fields["preferred_language"]
        if fields and fields.get("next_action_day"):
            body["next_action"] = f"campaign_day_{fields['next_action_day']}"
        return self._req("PATCH", f"/leads/{lead_id}", json=body, idem=idem)

    def reset_run(self, run_id: str) -> Resp:
        """Irreversibly reset one team-owned dev run to its published seed."""
        return self._req("POST", f"/runs/{run_id}/reset", json={})

    def quote(self, lead_id: str, ticket_type: str, idem: str, quantity: int = 1) -> Resp:
        body = {"lead_id": lead_id, "tier_id": ticket_type, "quantity": quantity}
        r = self._req("POST", "/quotes", json=body, idem=idem)
        # Campaign eligibility is returned by the server. Requote using only
        # the server's best eligible campaign: the agent never invents a code
        # or discount, but a customer should receive the valid price they can
        # actually purchase at.
        if r.ok and isinstance(r.body, dict) and r.body.get("eligible_campaigns"):
            choices = [c for c in r.body["eligible_campaigns"]
                       if c.get("code") and float(c.get("discount_usd") or 0) > 0]
            if choices:
                best = max(choices, key=lambda c: float(c.get("discount_usd") or 0))
                body = {**body, "campaign_code": best["code"]}
                discounted = self._req("POST", "/quotes", json=body, idem=f"{idem}-campaign-{best['code']}")
                if discounted.ok:
                    r = discounted
        if r.ok and isinstance(r.body, dict):
            q = r.body
            q = {**q, "ticket_type": q.get("tier_id"), "ticket_name": q.get("tier_id"),
                 "amount": q.get("final_price_usd"), "list_price": q.get("base_price_usd"), "currency": "USD"}
            return Resp(r.status, q)
        return r

    def start_call(self, lead_id: str, idem: str, persona_id: str | None = None,
                   scenario_id: str | None = None) -> Resp:
        return self.start_simulation(lead_id, idem, persona_id=persona_id,
                                     scenario_id=scenario_id, mode="ai_to_ai_voice")

    def start_simulation(self, lead_id: str, idem: str, persona_id: str | None = None,
                         scenario_id: str | None = None, mode: str = "ai_to_ai_voice") -> Resp:
        """Start one explicit organiser simulation using the published contract."""
        body = {"lead_id": lead_id, "mode": mode}
        # The public API makes these optional, but supplying a known open
        # scenario is useful for a deliberate, reproducible smoke test.
        if persona_id:
            body["persona_id"] = persona_id
        if scenario_id:
            body["scenario_id"] = scenario_id
        r = self._req("POST", "/simulations/start", json=body, idem=idem)
        if r.ok and isinstance(r.body, dict):
            return Resp(r.status, {**r.body, "customer_utterance": (r.body.get("next") or {}).get("text", "")})
        return r

    def simulation(self, run_id: str) -> Resp:
        """Read simulation status, transcript, events and evaluation."""
        return self._req("GET", f"/simulations/{run_id}")

    def call_turn(self, sim_id: str, text: str, idem: str) -> Resp:
        r = self._req("POST", f"/simulations/{sim_id}/turns", json={"text": text}, idem=idem)
        if r.ok and isinstance(r.body, dict):
            return Resp(r.status, {**r.body, "customer_utterance": (r.body.get("next") or {}).get("text", ""),
                                   "done": r.body.get("state") != "in_progress"})
        return r

    def end_call(self, sim_id: str) -> Resp:
        return self._req("POST", f"/simulations/{sim_id}/end", json={})

    def send_message(self, lead_id: str, channel: str, text: str, idem: str,
                     subject: str | None = None, thread_id: str | None = None,
                     in_reply_to: str | None = None) -> Resp:
        body = {"lead_id": lead_id, "channel": channel, "text": text}
        if subject:
            body["subject"] = subject
        if thread_id:
            body["thread_id"] = thread_id
        if in_reply_to:
            body["in_reply_to"] = in_reply_to
        response = self._req("POST", "/messages", json=body, idem=idem)
        # The public contract calls subject/thread fields optional.  Some
        # sandbox revisions reject an otherwise valid first contact when a
        # stale or unsupported optional field is present.  A 422 has not
        # created a delivery, so retry exactly once with the required payload
        # only; never retry 403/409 or resend after a queued/delivered result.
        if response.status == 422 and len(body) > 3:
            minimal = {"lead_id": lead_id, "channel": channel, "text": text}
            return self._req("POST", "/messages", json=minimal, idem=idem + "-minimal")
        return response

    def confirm_order(self, lead_id: str, quote_id: str, idem: str, approval_id: str | None = None) -> Resp:
        hold = self._req("POST", "/ticket-holds", json={"quote_id": quote_id}, idem=idem + "-hold")
        if not hold.ok:
            return hold
        body = {"quote_id": quote_id, "hold_id": hold.body.get("hold_id")}
        if approval_id:
            body["approval_id"] = approval_id
        # The local mock exposes this development helper to record a synthetic
        # customer's explicit approval. It is deliberately unavailable to a
        # real sandbox, which must supply an approval_id in its event contract.
        if self.is_mock_transport:
            approval = self._req("POST", "/dev/customer-approval", json={"lead_id": lead_id, "quote_id": quote_id})
            if approval.ok:
                body["approval_id"] = approval.body.get("approval_id")
        return self._req("POST", "/orders/confirm", json=body, idem=idem)

    def create_ticket_hold(self, quote_id: str, idem: str) -> Resp:
        """Reserve a quoted ticket for the organiser-defined hold window."""
        return self._req("POST", "/ticket-holds", json={"quote_id": quote_id}, idem=idem)

    def webhook_subscription(self, endpoint: str, secret: str, events: list[str], idem: str) -> Resp:
        """Register a signed HTTPS webhook endpoint for this team."""
        body = {"url": endpoint, "secret": secret, "events": events}
        return self._req("POST", "/webhook-subscriptions", json=body, idem=idem)

    def request_eligibility(self, lead_id: str, ticket_type: str, idem: str, note: str | None = None) -> Resp:
        body: dict[str, Any] = {"lead_id": lead_id, "tier_id": ticket_type}
        if note:
            body["note"] = note[:500]
        return self._req("POST", "/eligibility-requests", json=body, idem=idem)

    def log_activity(self, lead_id: str, kind: str, summary: str, idem: str, due_at: str | None = None) -> Resp:
        body: dict[str, Any] = {"lead_id": lead_id, "type": kind, "summary": summary[:4000]}
        if due_at:
            body["due_at"] = due_at
        return self._req("POST", "/activities", json=body, idem=idem)

    def evaluate_dev(self, agent_version: str, scenario_id: str | None = None) -> Resp:
        body: dict[str, Any] = {"agent_version": agent_version[:100]}
        if scenario_id:
            body["scenario_id"] = scenario_id
        return self._req("POST", "/dev/evaluate", json=body,
                         idem=f"evaluate-{agent_version[:80]}-{scenario_id or 'all'}")
