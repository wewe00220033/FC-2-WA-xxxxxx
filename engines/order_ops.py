# -*- coding: utf-8 -*-
"""
Customer Operations Engine:
1) 5-Minute Auto-Follow-Up Timer & Preserved Transfer Schedule Replies
2) Progressive Account Intake (Email -> Password -> 6 Bold vs Used Gray Backup Codes Check)
3) Coin Balance Monitoring & Anti-Fraud Drift Audit ('Coin Drift Audit')
"""

from __future__ import annotations

import pathlib
import re
import sqlite3
import time
import uuid
from typing import Any

from engines.domain_registry import get_order_ops_spec
from engines.store import load_settings, now_iso, resolve_cfg_path

_DEFAULT_OPS_SPEC = get_order_ops_spec(None)
EA_BACKUP_CODES_URL = _DEFAULT_OPS_SPEC["ea_backup_codes_url"]
SAVED_TRANSFER_REPLIES: dict[str, str] = dict(_DEFAULT_OPS_SPEC["saved_replies"])


def _ops_db_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "order_ops_db" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "order_ops_db")
    return root_path / "state" / "order_ops.db"


def _open_ops_db(root: str | pathlib.Path) -> sqlite3.Connection:
    dbp = _ops_db_path(root)
    dbp.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbp), timeout=15.0)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=10000;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS customer_orders (
            order_id TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            state TEXT NOT NULL,
            transfer_speed TEXT NOT NULL DEFAULT 'instant',
            followup_due_ts REAL NOT NULL,
            followup_count INTEGER NOT NULL DEFAULT 0,
            email TEXT NOT NULL DEFAULT '',
            has_password INTEGER NOT NULL DEFAULT 0,
            codes_verified INTEGER NOT NULL DEFAULT 0,
            initial_coins INTEGER NOT NULL DEFAULT 0,
            internal_withdrawn_coins INTEGER NOT NULL DEFAULT 0,
            last_observed_coins INTEGER NOT NULL DEFAULT 0,
            drift_flagged INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS coin_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            coins_value INTEGER NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
        """
    )
    term_states = tuple(s for s in get_order_ops_spec(root)["terminal_states"] if re.fullmatch(r"[a-z0-9_]+", s))
    if not term_states:
        term_states = ("completed", "closed", "cancelled", "expired")
    term_sql = ", ".join(f"'{s}'" for s in term_states)
    desired_where = f"lower(state) NOT IN ({term_sql})"
    create_idx_sql = f"CREATE UNIQUE INDEX IF NOT EXISTS idx_customer_one_active_order ON customer_orders(customer_id) WHERE {desired_where}"
    existing_idx = con.execute(
        "SELECT sql FROM sqlite_master WHERE type='index' AND name='idx_customer_one_active_order'"
    ).fetchone()
    if existing_idx and str(existing_idx[0] or "").split("WHERE", 1)[-1].strip().lower() != desired_where.lower():
        con.execute("DROP INDEX IF EXISTS idx_customer_one_active_order")
    try:
        con.execute(create_idx_sql)
    except sqlite3.IntegrityError:
        dup_customers = con.execute(
            f"""
            SELECT customer_id, MAX(rowid) AS keep_rowid
            FROM customer_orders
            WHERE {desired_where}
            GROUP BY customer_id
            HAVING COUNT(*) > 1
            """
        ).fetchall()
        for cid, keep_rowid in dup_customers:
            stale_rows = con.execute(
                f"SELECT order_id FROM customer_orders WHERE customer_id = ? AND {desired_where} AND rowid != ?",
                (cid, keep_rowid),
            ).fetchall()
            for (stale_oid,) in stale_rows:
                con.execute(
                    "UPDATE customer_orders SET state = 'closed', followup_due_ts = 0, updated_at = ? WHERE order_id = ?",
                    (now_iso(), stale_oid),
                )
                con.execute(
                    "INSERT INTO coin_audit_log (order_id, event_type, coins_value, note, created_at) VALUES (?, 'legacy_duplicate_reconciled', 0, 'closed older duplicate active order', ?)",
                    (stale_oid, now_iso()),
                )
        con.commit()
        con.execute(create_idx_sql)
    return con


def is_terminal_state(root: str | pathlib.Path | None, state: str) -> bool:
    """Return True if an order state is terminal per config/settings.json."""
    spec = get_order_ops_spec(root)
    return str(state or "").strip().lower() in set(spec["terminal_states"])


def close_order(
    root: str | pathlib.Path,
    *,
    order_id: str,
    state: str = "completed",
    note: str = "",
) -> dict[str, Any]:
    """Mark an order as completed/closed/cancelled cleanly and record an audit note."""
    target_state = str(state or "completed").strip().lower()
    spec = get_order_ops_spec(root)
    if target_state not in set(spec["terminal_states"]):
        target_state = "completed"
    con = _open_ops_db(root)
    try:
        cur = con.execute(
            "UPDATE customer_orders SET state = ?, followup_due_ts = 0, updated_at = ? WHERE order_id = ?",
            (target_state, now_iso(), order_id),
        )
        if cur.rowcount == 0:
            return {"ok": False, "reason": "order_not_found"}
        con.execute(
            "INSERT INTO coin_audit_log (order_id, event_type, coins_value, note, created_at) VALUES (?, ?, 0, ?, ?)",
            (order_id, f"order_{target_state}", str(note or ""), now_iso()),
        )
        con.commit()
        return {"ok": True, "order_id": order_id, "state": target_state}
    finally:
        con.close()


def cancel_order(root: str | pathlib.Path, *, order_id: str, note: str = "") -> dict[str, Any]:
    """Cancel an active customer order explicitly."""
    return close_order(root, order_id=order_id, state="cancelled", note=note)


def register_order_intent(
    root: str | pathlib.Path,
    *,
    customer_id: str | int,
    transfer_speed: str = "unselected",
    followup_delay_sec: int = 300,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Start order session when customer agrees to sell/send and arm max-5-minute follow-up timer."""
    ts_now = time.time() if now_ts is None else float(now_ts)
    bounded_delay = min(300, max(1, int(followup_delay_sec)))
    ops_spec = get_order_ops_spec(root)
    replies = ops_spec["saved_replies"]
    speed_key = str(transfer_speed or "").strip().lower() or "unselected"
    if speed_key not in replies or speed_key == "followup_5m":
        speed_key = "unselected"
    oid = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    con = _open_ops_db(root)
    try:
        try:
            con.execute(
                """
                INSERT INTO customer_orders (
                    order_id, customer_id, state, transfer_speed, followup_due_ts, updated_at
                ) VALUES (?, ?, 'awaiting_customer_send', ?, ?, ?)
                """,
                (oid, str(customer_id), speed_key, ts_now + bounded_delay, now_iso()),
            )
            con.commit()
        except sqlite3.IntegrityError:
            existing = find_open_order_for_customer(root, customer_id=customer_id)
            if existing:
                ex_speed = str(existing.get("transfer_speed") or "unselected")
                return {
                    "ok": True,
                    "order_id": existing["order_id"],
                    "state": existing["state"],
                    "followup_due_in_sec": bounded_delay,
                    "initial_reply": "﮼تمام ✅ في انتظارك تبعثلي البيانات عشان نبدأ فوراً يا غالي — #سنيورة_شهد 👑",
                    "transfer_speed": ex_speed,
                    "transfer_speed_missing": ex_speed == "unselected",
                    "transfer_info_reply": replies.get(ex_speed, replies["unselected"]),
                    "reused_open_order": True,
                }
            raise
    finally:
        con.close()
    return {
        "ok": True,
        "order_id": oid,
        "state": "awaiting_customer_send",
        "followup_due_in_sec": bounded_delay,
        "initial_reply": "﮼تمام ✅ في انتظارك تبعثلي البيانات عشان نبدأ فوراً يا غالي — #سنيورة_شهد 👑",
        "transfer_speed": speed_key,
        "transfer_speed_missing": speed_key == "unselected",
        "transfer_info_reply": replies.get(speed_key, replies["unselected"]),
    }


def get_active_customer_order(root: str | pathlib.Path, *, customer_id: str | int) -> dict[str, Any] | None:
    """Return the newest non-terminal order for a customer, if one exists."""
    ops_spec = get_order_ops_spec(root)
    term = ops_spec["terminal_states"]
    placeholders = ", ".join("?" for _ in term)
    con = _open_ops_db(root)
    try:
        row = con.execute(
            f"""
            SELECT * FROM customer_orders
            WHERE customer_id = ?
              AND lower(state) NOT IN ({placeholders})
            ORDER BY updated_at DESC, rowid DESC
            LIMIT 1
            """,
            (str(customer_id), *term),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def find_open_order_for_customer(root: str | pathlib.Path, *, customer_id: str | int) -> dict[str, Any] | None:
    """Backward-compatible alias for callers using the previous helper name."""
    return get_active_customer_order(root, customer_id=customer_id)


def check_due_followups(
    root: str | pathlib.Path,
    *,
    now_ts: float | None = None,
    reschedule_sec: int = 300,
    max_followups: int = 3,
) -> list[dict[str, Any]]:
    """Find customer orders overdue >= 5 minutes without payload and return polite nudge messages (capped at max_followups)."""
    ts_now = time.time() if now_ts is None else float(now_ts)
    ops_spec = get_order_ops_spec(root)
    due_states = ops_spec["followup_due_states"]
    due_placeholders = ", ".join("?" for _ in due_states)
    replies = ops_spec["saved_replies"]
    ea_url = ops_spec["ea_backup_codes_url"]
    con = _open_ops_db(root)
    due_out: list[dict[str, Any]] = []
    try:
        rows = con.execute(
            f"""
            SELECT order_id, customer_id, state, followup_count
            FROM customer_orders
            WHERE lower(state) IN ({due_placeholders})
              AND followup_due_ts > 0 AND followup_due_ts <= ?
            ORDER BY followup_due_ts ASC
            """,
            (*due_states, ts_now),
        ).fetchall()
        for r in rows:
            cnt = int(r["followup_count"]) + 1
            exhausted = cnt >= max(1, int(max_followups))
            next_due = 0.0 if exhausted else (ts_now + max(1, int(reschedule_sec)))
            con.execute(
                "UPDATE customer_orders SET followup_count = ?, followup_due_ts = ?, updated_at = ? WHERE order_id = ?",
                (cnt, next_due, now_iso(), r["order_id"]),
            )
            due_out.append(
                {
                    "order_id": r["order_id"],
                    "customer_id": r["customer_id"],
                    "state": r["state"],
                    "followup_attempt": cnt,
                    "followup_exhausted": exhausted,
                    "message": replies.get("followup_5m", SAVED_TRANSFER_REPLIES["followup_5m"]),
                }
            )
        if due_out:
            con.commit()
    finally:
        con.close()
    return due_out


def advance_account_intake(
    root: str | pathlib.Path,
    *,
    order_id: str,
    email: str = "",
    has_password: bool = False,
    now_ts: float | None = None,
    followup_delay_sec: int = 300,
) -> dict[str, Any]:
    """Guide progressive account intake: email -> password (+ EA codes guide link) -> 6 fresh backup codes."""
    ts_now = time.time() if now_ts is None else float(now_ts)
    next_due = ts_now + min(300, max(1, int(followup_delay_sec)))
    ea_url = get_order_ops_spec(root)["ea_backup_codes_url"]
    con = _open_ops_db(root)
    try:
        row = con.execute("SELECT * FROM customer_orders WHERE order_id = ?", (order_id,)).fetchone()
        if not row:
            return {"ok": False, "reason": "order_not_found"}

        cur_email = email.strip() or str(row["email"] or "")
        pw_ok = bool(has_password) or bool(row["has_password"])
        if cur_email and not pw_ok:
            new_state = "need_password"
            reply = "﮼تمام ✅ استلمت الإيميل، ابعتلي دلوقتي الباسورد والأكواد الـ 6 الجداد."
        elif cur_email and pw_ok and not bool(row["codes_verified"]):
            new_state = "need_codes"
            reply = (
                "﮼تمام ✅ استلمنا الإيميل والباسورد، باقي الـ 6 أكواد الاحتياطية الجداد فقط.\n"
                f"لو مش عارف تجيبهم ادخل بنفس الإيميل والباسورد هنا: {ea_url}\n"
                "وابعتلي الـ 6 أكواد السوداء الغامقة (Bold) لسه مولّدها دلوقتي."
            )
        elif cur_email and pw_ok and bool(row["codes_verified"]):
            new_state = str(row["state"])
            reply = "﮼تمام ✅ حسابك والأكواد مستلمة ومفعّلة بالفعل، جاري المتابعة #سنيورة_شهد 👑"
        else:
            new_state = str(row["state"])
            reply = "ابعتلي الإيميل الأول يا فندم عشان نبدأ."

        con.execute(
            "UPDATE customer_orders SET email = ?, has_password = ?, state = ?, followup_due_ts = ?, updated_at = ? WHERE order_id = ?",
            (cur_email, 1 if pw_ok else 0, new_state, next_due, now_iso(), order_id),
        )
        con.commit()
        return {"ok": True, "order_id": order_id, "state": new_state, "reply": reply}
    finally:
        con.close()


def evaluate_backup_codes_submission(
    root: str | pathlib.Path,
    *,
    order_id: str,
    codes: list[dict[str, Any]],
    login_opened: bool | None = None,
) -> dict[str, Any]:
    """
    Validate 6 distinct EA backup codes (must be fresh dark/bold unused; gray/used or login_opened=False triggers
    strict rejection requiring newly generated fresh codes). External login verification happens on trader portal.
    """
    seen_codes: set[str] = set()
    distinct_valid: list[dict[str, Any]] = []
    has_invalid = False
    for c in codes:
        code_str = str(c.get("code") or "").strip()
        style = str(c.get("style", "bold_dark")).lower()
        used = bool(c.get("used"))
        if used or style == "gray_light" or not code_str or code_str in seen_codes:
            has_invalid = True
            continue
        seen_codes.add(code_str)
        distinct_valid.append(c)

    fresh_count = len(distinct_valid)
    if login_opened is False or has_invalid or fresh_count == 0 or (login_opened is not True and fresh_count < 6):
        return {
            "accepted": False,
            "reason": "STALE_OR_FAILED_BACKUP_CODES",
            "reply": (
                "للاسف الأكواد غير مكتملة أو جربتها ومش شغالة، واضح إن فيها أكواد مستخدمة (رمادي فاتح) "
                "أو مكررة أو ناقصة — ادخل جدد الـ 6 أكواد السوداء الغامقة الجديدة دلوقتي وابعتلي الستة كاملين فوراً عشان نبدأ."
            ),
        }

    con = _open_ops_db(root)
    try:
        cur = con.execute(
            "UPDATE customer_orders SET codes_verified = 1, state = 'codes_verified', followup_due_ts = 0, updated_at = ? WHERE order_id = ?",
            (now_iso(), order_id),
        )
        if cur.rowcount == 0:
            return {"accepted": False, "reason": "order_not_found"}
        con.commit()
    finally:
        con.close()
    reply_msg = (
        "﮼تمام ✅ الأكواد شغالة وفتحت الحساب، بنراجع الرصيد الآن وهبلغك فوراً #سنيورة_شهد 👑"
        if login_opened is True
        else "﮼تمام ✅ تم استلام الـ 6 أكواد بالشكل الصحيح، جاري تمريرها لسيستم التاجر للرد والتأكيد — #سنيورة_شهد 👑"
    )
    return {
        "accepted": True,
        "fresh_unused_count": fresh_count,
        "reply": reply_msg,
    }


def record_coin_snapshot(
    root: str | pathlib.Path,
    *,
    order_id: str,
    coins_balance: int,
    is_initial: bool = False,
    note: str = "",
) -> dict[str, Any]:
    """Record exact account coin balance with timestamp at intake or periodic verification."""
    val = max(0, int(coins_balance))
    con = _open_ops_db(root)
    try:
        row = con.execute("SELECT initial_coins, state FROM customer_orders WHERE order_id = ?", (order_id,)).fetchone()
        if not row:
            return {"ok": False, "reason": "order_not_found"}
        has_init_event = bool(
            con.execute(
                "SELECT 1 FROM coin_audit_log WHERE order_id = ? AND event_type = 'initial_balance_recorded' LIMIT 1",
                (order_id,),
            ).fetchone()
        )
        if is_initial or (not has_init_event and int(row["initial_coins"]) == 0):
            con.execute(
                "UPDATE customer_orders SET initial_coins = ?, last_observed_coins = ?, state = 'coins_held', updated_at = ? WHERE order_id = ?",
                (val, val, now_iso(), order_id),
            )
            ev = "initial_balance_recorded"
        else:
            con.execute(
                "UPDATE customer_orders SET last_observed_coins = ?, updated_at = ? WHERE order_id = ?",
                (val, now_iso(), order_id),
            )
            ev = "periodic_balance_check"
        con.execute(
            "INSERT INTO coin_audit_log (order_id, event_type, coins_value, note, created_at) VALUES (?, ?, ?, ?, ?)",
            (order_id, ev, val, note, now_iso()),
        )
        con.commit()
        return {"ok": True, "order_id": order_id, "event": ev, "coins_balance": val}
    finally:
        con.close()


def record_internal_withdrawal(
    root: str | pathlib.Path,
    *,
    order_id: str,
    amount_withdrawn: int,
    note: str = "",
) -> dict[str, Any]:
    amt = max(0, int(amount_withdrawn))
    con = _open_ops_db(root)
    try:
        cur = con.execute(
            "UPDATE customer_orders SET internal_withdrawn_coins = internal_withdrawn_coins + ?, updated_at = ? WHERE order_id = ?",
            (amt, now_iso(), order_id),
        )
        if cur.rowcount == 0:
            return {"ok": False, "reason": "order_not_found"}
        con.execute(
            "INSERT INTO coin_audit_log (order_id, event_type, coins_value, note, created_at) VALUES (?, 'internal_withdrawal', ?, ?, ?)",
            (order_id, amt, note, now_iso()),
        )
        con.commit()
        return {"ok": True, "order_id": order_id, "withdrawn_added": amt}
    finally:
        con.close()


def audit_coin_drift(root: str | pathlib.Path, *, order_id: str, current_observed_balance: int) -> dict[str, Any]:
    """Compare observed live account balance vs (initial - internal_withdrawn) to prove coin tampering/double-sell."""
    obs = max(0, int(current_observed_balance))
    con = _open_ops_db(root)
    try:
        row = con.execute("SELECT * FROM customer_orders WHERE order_id = ?", (order_id,)).fetchone()
        if not row:
            return {"ok": False, "reason": "order_not_found"}
        init_b = int(row["initial_coins"])
        withdrawn = int(row["internal_withdrawn_coins"])
        expected = max(0, init_b - withdrawn)
        missing = expected - obs
        drift_detected = missing > 0
        con.execute(
            "UPDATE customer_orders SET last_observed_coins = ?, drift_flagged = ?, updated_at = ? WHERE order_id = ?",
            (obs, 1 if drift_detected else int(row["drift_flagged"]), now_iso(), order_id),
        )
        con.execute(
            "INSERT INTO coin_audit_log (order_id, event_type, coins_value, note, created_at) VALUES (?, ?, ?, ?, ?)",
            (order_id, "drift_detected" if drift_detected else "drift_clean", missing if drift_detected else obs, f"expected={expected}, observed={obs}", now_iso()),
        )
        con.commit()

        if drift_detected:
            reply = (
                f"يا فندم حسابك استلمناه وفيه {init_b:,} كوينز وسجل السحب عندنا {withdrawn:,} فقط، "
                f"ودلوقتي الرصيد بقى {obs:,} — في فرق ناقص {missing:,} كوينز ما اتسحبش من سيستم المتجر؛ "
                "راجع مين معاه الحساب أو اتصفر/اتباع لتاجر تاني من طرفك."
            )
            return {
                "ok": True,
                "drift_detected": True,
                "initial_coins": init_b,
                "internal_withdrawn_coins": withdrawn,
                "expected_coins": expected,
                "observed_coins": obs,
                "missing_coins": missing,
                "reply": reply,
            }
        return {
            "ok": True,
            "drift_detected": False,
            "initial_coins": init_b,
            "internal_withdrawn_coins": withdrawn,
            "expected_coins": expected,
            "observed_coins": obs,
            "missing_coins": 0,
        }
    finally:
        con.close()


def get_order_audit_history(root: str | pathlib.Path, *, order_id: str) -> dict[str, Any]:
    """Return full customer order state and chronological timestamped coin audit events."""
    con = _open_ops_db(root)
    try:
        row = con.execute("SELECT * FROM customer_orders WHERE order_id = ?", (order_id,)).fetchone()
        if not row:
            return {"ok": False, "reason": "order_not_found"}
        logs = con.execute(
            "SELECT id, event_type, coins_value, note, created_at FROM coin_audit_log WHERE order_id = ? ORDER BY id ASC",
            (order_id,),
        ).fetchall()
        return {
            "ok": True,
            "order": dict(row),
            "audit_log": [dict(r) for r in logs],
        }
    finally:
        con.close()
