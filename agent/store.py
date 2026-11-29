"""Durable agent state (SQLite).

* processed_events: event_id dedup with processing -> done status (at-least-once safe)
* leads: per-lead working memory (stage, profile, last quote, history, touches)
* orders: one row per lead (PRIMARY KEY) -> "single order" enforced at the storage layer too
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY, status TEXT NOT NULL, ts REAL);
CREATE TABLE IF NOT EXISTS leads (lead_id TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL);
CREATE TABLE IF NOT EXISTS orders (lead_id TEXT PRIMARY KEY, order_id TEXT, quote_id TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id TEXT, kind TEXT, detail TEXT, ts REAL);
"""


def idem_key(*parts: Any) -> str:
    """Deterministic Idempotency-Key: the same logical write always yields the same key."""
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:40]


def new_lead_state(lead_id: str) -> dict[str, Any]:
    return {
        "lead_id": lead_id,
        "stage": "NEW",              # NEW CALLED QUOTED FOLLOWING_UP CONFIRMED LOST DO_NOT_CONTACT
        "profile": {"role": None, "stated_channel": None, "last_inbound_channel": None, "party_size": None},
        "opt_out": [],
        "quote": None,               # last server quote (authoritative price)
        "quotes": [],                # all quote amounts we may mention
        "history": [],               # [{channel, dir, text, ts}]
        "threads": {},               # channel -> sandbox thread_id
        "last_inbound": {},          # channel -> {message_id, in_reply_to}
        "last_outbound": {},         # channel -> sandbox message_id
        "touches": 0,
        "order_id": None,
        "call_done": False,
        "next_action_day": None,  # sandbox campaign day for the next non-pushy follow-up
        "cadence_step": 0,
    }


class Store:
    def __init__(self, path: str = ":memory:"):
        self._lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        self._lead_locks: dict[str, threading.RLock] = {}

    # --- per-lead mutual exclusion (events for one lead are serialized)
    def lead_lock(self, lead_id: str) -> threading.RLock:
        with self._lock:
            return self._lead_locks.setdefault(lead_id, threading.RLock())

    # --- events
    def claim_event(self, event_id: str) -> bool:
        """Atomically claim an event. False if it was already completed or is in progress."""
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO processed_events(event_id, status, ts) VALUES (?, 'processing', ?) "
                "ON CONFLICT(event_id) DO NOTHING", (event_id, time.time()))
            return cur.rowcount == 1

    def finish_event(self, event_id: str) -> None:
        with self._lock:
            self.db.execute("UPDATE processed_events SET status='done' WHERE event_id=?", (event_id,))

    def release_event(self, event_id: str) -> None:
        """Processing failed -> allow a redelivery to retry it."""
        with self._lock:
            self.db.execute("DELETE FROM processed_events WHERE event_id=? AND status='processing'", (event_id,))

    # --- leads
    def get_lead(self, lead_id: str) -> dict[str, Any]:
        with self._lock:
            row = self.db.execute("SELECT data FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        return json.loads(row[0]) if row else new_lead_state(lead_id)

    def save_lead(self, state: dict[str, Any]) -> None:
        with self._lock:
            self.db.execute(
                "INSERT INTO leads(lead_id, data, updated) VALUES (?, ?, ?) "
                "ON CONFLICT(lead_id) DO UPDATE SET data=excluded.data, updated=excluded.updated",
                (state["lead_id"], json.dumps(state, ensure_ascii=False), time.time()))

    def all_leads(self) -> list[dict[str, Any]]:
        with self._lock:
            return [json.loads(r[0]) for r in self.db.execute("SELECT data FROM leads")]

    # --- orders
    def order_for(self, lead_id: str) -> str | None:
        with self._lock:
            row = self.db.execute("SELECT order_id FROM orders WHERE lead_id=?", (lead_id,)).fetchone()
        return row[0] if row else None

    def record_order(self, lead_id: str, order_id: str, quote_id: str) -> None:
        with self._lock:
            self.db.execute("INSERT OR IGNORE INTO orders(lead_id, order_id, quote_id, ts) VALUES (?,?,?,?)",
                            (lead_id, order_id, quote_id, time.time()))

    # --- kv / audit
    def get_kv(self, k: str, default: str | None = None) -> str | None:
        with self._lock:
            row = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return row[0] if row else default

    def set_kv(self, k: str, v: str) -> None:
        with self._lock:
            self.db.execute("INSERT INTO kv(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))

    def audit(self, lead_id: str, kind: str, detail: str = "") -> None:
        with self._lock:
            self.db.execute("INSERT INTO audit(lead_id, kind, detail, ts) VALUES (?,?,?,?)",
                            (lead_id, kind, detail, time.time()))

    def audit_rows(self, lead_id: str | None = None) -> list[dict]:
        with self._lock:
            q = "SELECT lead_id, kind, detail, ts FROM audit" + (" WHERE lead_id=?" if lead_id else "") + " ORDER BY id"
            rows = self.db.execute(q, (lead_id,) if lead_id else ()).fetchall()
        return [{"lead_id": r[0], "kind": r[1], "detail": r[2], "ts": r[3]} for r in rows]

    def audit_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self.db.execute("SELECT kind, COUNT(*) FROM audit GROUP BY kind").fetchall())
