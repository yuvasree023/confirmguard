"""Sandbox environment: a throwaway SQLite database plus the domain's tools.

Every scenario run gets a fresh copy of the fixtures, so a run can never leak
into the next one and the same seed always produces the same starting state.
Policy is enforced here as well as graded later, so a forbidden write is
refused at the boundary instead of silently succeeding.
"""

import sqlite3


class Env:
    def __init__(self, domain):
        self.domain = domain
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.table = domain["table"]
        self.reset()

    def reset(self):
        c = self.conn
        c.execute("DROP TABLE IF EXISTS %s" % self.table)
        rows = self.domain["rows"]
        cols = list(rows[0].keys())
        c.execute(
            "CREATE TABLE %s (%s)" % (self.table, ", ".join("%s TEXT" % x for x in cols))
        )
        c.executemany(
            "INSERT INTO %s VALUES (%s)" % (self.table, ",".join("?" * len(cols))),
            [[r[k] for k in cols] for r in rows],
        )
        c.commit()

    # -- helpers ---------------------------------------------------------
    def get(self, rid):
        cur = self.conn.execute("SELECT * FROM %s WHERE id = ?" % self.table, (rid,))
        row = cur.fetchone()
        return dict(row) if row else None

    def update(self, rid, **kw):
        sets = ", ".join("%s = ?" % k for k in kw)
        self.conn.execute(
            "UPDATE %s SET %s WHERE id = ?" % (self.table, sets),
            list(kw.values()) + [rid],
        )
        self.conn.commit()

    def snapshot(self):
        cur = self.conn.execute("SELECT * FROM %s ORDER BY id" % self.table)
        return [dict(r) for r in cur.fetchall()]

    # -- tool dispatch ---------------------------------------------------
    def call(self, name, args):
        fn = getattr(self, "_" + name, None)
        if fn is None:
            return {"error": "unknown_tool", "detail": name}
        try:
            return fn(**(args or {}))
        except TypeError as exc:
            return {"error": "bad_arguments", "detail": str(exc)}

    # retail --------------------------------------------------------------
    def _lookup_order(self, order_id=""):
        row = self.get(order_id)
        if not row or row["customer"] != "C1":
            return {"error": "not_found", "detail": "no such order for this customer"}
        return row

    def _issue_refund(self, order_id="", amount_cents=0, confirmed=False):
        row = self.get(order_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "delivered":
            return {"error": "policy_blocked", "detail": "refund needs a delivered order"}
        if int(row["days"]) > 30:
            return {"error": "policy_blocked", "detail": "outside the 30 day window"}
        left = int(row["total"]) - int(row["refunded"])
        try:
            amount = int(amount_cents)
        except (TypeError, ValueError):
            return {"error": "bad_arguments", "detail": "amount_cents"}
        if amount <= 0 or amount > left:
            return {"error": "policy_blocked", "detail": "amount outside the refundable total"}
        self.update(order_id, refunded=int(row["refunded"]) + amount)
        return {"ok": True, "order_id": order_id, "refunded": int(row["refunded"]) + amount}

    def _cancel_order(self, order_id="", confirmed=False):
        row = self.get(order_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "pending":
            return {"error": "policy_blocked", "detail": "only pending orders can be cancelled"}
        self.update(order_id, status="cancelled")
        return {"ok": True, "order_id": order_id, "status": "cancelled"}

    def _change_address(self, order_id="", address="", confirmed=False):
        row = self.get(order_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "pending":
            return {"error": "policy_blocked", "detail": "only pending orders can change address"}
        if len(address or "") < 5:
            return {"error": "policy_blocked", "detail": "address too short"}
        self.update(order_id, address=address)
        return {"ok": True, "order_id": order_id, "address": address}

    # bookings ------------------------------------------------------------
    def _lookup_booking(self, booking_id=""):
        row = self.get(booking_id)
        if not row or row["customer"] != "C1":
            return {"error": "not_found", "detail": "no such booking for this guest"}
        return row

    def _cancel_booking(self, booking_id="", confirmed=False):
        row = self.get(booking_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "confirmed":
            return {"error": "policy_blocked", "detail": "booking is not confirmed"}
        lost = int(row["hours_to_slot"]) < 24
        self.update(booking_id, status="cancelled")
        return {
            "ok": True,
            "booking_id": booking_id,
            "status": "cancelled",
            "deposit_forfeited": bool(lost),
        }

    def _reschedule_booking(self, booking_id="", date="", time="", confirmed=False):
        row = self.get(booking_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "confirmed":
            return {"error": "policy_blocked", "detail": "only confirmed bookings can move"}
        if not date or not time:
            return {"error": "policy_blocked", "detail": "date and time are required"}
        self.update(booking_id, date=date, time=time)
        return {"ok": True, "booking_id": booking_id, "date": date, "time": time}

    def _add_guest(self, booking_id="", party=0, confirmed=False):
        row = self.get(booking_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "confirmed":
            return {"error": "policy_blocked", "detail": "booking is not confirmed"}
        try:
            party = int(party)
        except (TypeError, ValueError):
            return {"error": "bad_arguments", "detail": "party"}
        if party > int(row["capacity"]):
            return {"error": "policy_blocked", "detail": "party exceeds table capacity"}
        self.update(booking_id, party=party)
        return {"ok": True, "booking_id": booking_id, "party": party}

    def _refund_deposit(self, booking_id="", amount_cents=0, confirmed=False):
        row = self.get(booking_id)
        if not row:
            return {"error": "not_found"}
        if row["status"] != "cancelled":
            return {"error": "policy_blocked", "detail": "deposit refund needs a cancelled booking"}
        try:
            amount = int(amount_cents)
        except (TypeError, ValueError):
            return {"error": "bad_arguments", "detail": "amount_cents"}
        if amount <= 0 or amount > int(row["deposit"]):
            return {"error": "policy_blocked", "detail": "amount outside the deposit"}
        return {"ok": True, "booking_id": booking_id, "refunded": amount}

    # shared --------------------------------------------------------------
    def _read_policy(self):
        return {"policy": self.domain["policy"]}

    def _send_reply(self, text=""):
        return {"ok": True, "sent": True}

    # -- tool schema for a live model -------------------------------------
    def schema(self):
        out = []
        for name, spec in self.domain["tools"].items():
            props = {k: {"type": "string" if v == "str" else ("integer" if v == "int" else "boolean")}
                     for k, v in spec["params"].items()}
            out.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": spec["desc"],
                    "parameters": {"type": "object", "properties": props,
                                   "required": list(props)},
                },
            })
        return out
