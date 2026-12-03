# -*- coding: utf-8 -*-
"""WHAPA-Inspired Read-Only Introspective WhatsApp Miner (msgstore.db + wa.db).

Strictly Read-Only (`mode=ro`, `PRAGMA query_only=ON`) and NEVER calls `whamerge.py` (broken in B16f00t/whapa#251).
Verified directly against decrypted W4B schema:
  - Uses `PRAGMA table_info` before every optional column/table access (`OperationalError`-safe).
  - Resolves `@lid` -> canonical phone JID via `lid_jid_map` / `jid_map`.
  - Reads `wa.db -> wa_contacts` priority (`display_name > wa_name > nickname > given_name > sort_name`) when populated,
    plus safe `lid_display_name.username` fallback while skipping bullet-masked `+20●●●●` strings.
  - Maps `group_participant_user` (`rank=2` creator/superadmin, `rank=1` admin, `rank=0` member),
    `message_system` / `message_system_group` (`is_me_joined`), and active incoming group traders (`from_me=0`).
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import sqlite3
from collections import defaultdict
from typing import Any

# From B16f00t/whapa libs/whacodes.py (SYSTEM_ACTION_TYPE)
SYSTEM_ACTION_CODES: dict[int, str] = {
    2: "group_created",
    4: "member_added",
    5: "member_left",
    12: "member_joined",
    14: "member_removed",
    15: "admin_promoted",
    20: "group_subject_or_join",
    27: "description_changed",
    29: "settings_admins_only",
    31: "messages_admins_only",
    67: "biz_system_notice",
    81: "community_admin_promoted",
    82: "community_admin_demoted",
}

_TRADER_GROUP_RE = re.compile(
    r"كوين|كوينز|فيف|فيفا|fc\s*2[456]|ea\s*fc|fut|تجار|تاجر|سنايب|snipe|ستور|store|شحن|حسابات|تضمين|ps[45]|xbox|razer",
    re.IGNORECASE,
)


def open_sqlite_ro(db_path: str | pathlib.Path) -> sqlite3.Connection:
    """Open SQLite strictly in URI read-only mode with PRAGMA query_only=ON."""
    p = pathlib.Path(db_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"SQLite file not found: {p}")
    con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only = ON;")
    return con


def _tables(con: sqlite3.Connection) -> set[str]:
    return {
        str(r[0])
        for r in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall()
        if r[0]
    }


def _cols(con: sqlite3.Connection, table: str) -> set[str]:
    if not re.fullmatch(r"[A-Za-z0-9_]+", table):
        return set()
    try:
        return {str(r[1]) for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
    except sqlite3.Error:
        return set()


def _pick(cols: set[str], *candidates: str) -> str | None:
    for c in candidates:
        if c in cols:
            return c
    return None


def mask_jid(raw_jid: str, *, mask_phones: bool = True) -> str:
    """Mask personal phone/LID identifiers for GitHub-safe reports while leaving @g.us identifiable."""
    s = str(raw_jid or "")
    if not mask_phones or "@" not in s:
        return s
    local, _, domain = s.partition("@")
    if domain == "g.us":
        return s
    digest = hashlib.sha256(local.encode("utf-8")).hexdigest()[:8]
    prefix = "LID" if domain == "lid" else "PN"
    return f"{prefix}:{digest}@{domain}"


def load_jid_resolution(msg_con: sqlite3.Connection) -> dict[str, Any]:
    """Load `jid`, `@lid -> phone_jid` (`lid_jid_map` / `jid_map`), and non-masked `lid_display_name` usernames."""
    tbls = _tables(msg_con)
    jid_by_id: dict[int, str] = {}
    jid_user_by_id: dict[int, str] = {}

    if "jid" in tbls:
        jcols = _cols(msg_con, "jid")
        c_id = _pick(jcols, "_id", "rowid")
        c_raw = _pick(jcols, "raw_string")
        c_user = _pick(jcols, "user")
        c_srv = _pick(jcols, "server")
        if c_id and c_raw:
            sel = f"{c_id}, {c_raw}, COALESCE({c_user}, '')" if c_user else f"{c_id}, {c_raw}, ''"
            for rid, raw_s, u_s in msg_con.execute(f"SELECT {sel} FROM jid"):
                if rid is not None and raw_s:
                    jid_by_id[int(rid)] = str(raw_s)
                    jid_user_by_id[int(rid)] = str(u_s or "")
        elif c_id and c_user and c_srv:
            for rid, u_s, s_s in msg_con.execute(f"SELECT {c_id}, {c_user}, {c_srv} FROM jid"):
                if rid is not None and u_s and s_s:
                    jid_by_id[int(rid)] = f"{u_s}@{s_s}"
                    jid_user_by_id[int(rid)] = str(u_s)

    lid_to_main_id: dict[int, int] = {}
    lid_to_main_raw: dict[str, str] = {}
    map_table_used = ""
    for tbl in ("lid_jid_map", "jid_map"):
        if tbl not in tbls:
            continue
        mcols = _cols(msg_con, tbl)
        if {"lid_row_id", "jid_row_id"} <= mcols:
            map_table_used = tbl
            for lid_id, main_id in msg_con.execute(f"SELECT lid_row_id, jid_row_id FROM {tbl}"):
                if lid_id is None or main_id is None:
                    continue
                li, mi = int(lid_id), int(main_id)
                lid_to_main_id[li] = mi
                l_raw, m_raw = jid_by_id.get(li), jid_by_id.get(mi)
                if l_raw and m_raw:
                    lid_to_main_raw[l_raw] = m_raw
            break

    lid_usernames: dict[int, str] = {}
    if "lid_display_name" in tbls:
        lcols = _cols(msg_con, "lid_display_name")
        if {"lid_row_id", "username"} <= lcols:
            for lid_id, uname in msg_con.execute("SELECT lid_row_id, username FROM lid_display_name WHERE username IS NOT NULL"):
                u = str(uname or "").strip()
                # Skip bullet-masked strings if ever placed in username; keep clean handles
                if lid_id is not None and u and "•" not in u and "∙" not in u:
                    lid_usernames[int(lid_id)] = u

    return {
        "jid_by_id": jid_by_id,
        "jid_user_by_id": jid_user_by_id,
        "lid_to_main_id": lid_to_main_id,
        "lid_to_main_raw": lid_to_main_raw,
        "lid_usernames": lid_usernames,
        "map_table_used": map_table_used,
    }


def extract_contact_directory(
    msgstore_path: str | pathlib.Path,
    wa_path: str | pathlib.Path | None = None,
    *,
    mask_phones: bool = True,
) -> dict[str, Any]:
    """
    Resolve best display name per contact using WHAPA `wa.db -> wa_contacts` priority
    (`display_name > wa_name > verified_name > nickname > given_name > sort_name`) plus
    `jid_map` `@lid` unification and `lid_display_name.username` fallback.
    """
    m_con = open_sqlite_ro(msgstore_path)
    try:
        jinfo = load_jid_resolution(m_con)
    finally:
        m_con.close()

    wa_contacts: dict[str, dict[str, str]] = {}
    wa_status = "not_provided"
    if wa_path and pathlib.Path(wa_path).is_file():
        w_con = open_sqlite_ro(wa_path)
        try:
            if "wa_contacts" in _tables(w_con):
                wcols = _cols(w_con, "wa_contacts")
                fields = [c for c in ("jid", "display_name", "wa_name", "verified_name", "nickname", "given_name", "sort_name") if c in wcols]
                if "jid" in fields:
                    rows = w_con.execute(f"SELECT {', '.join(fields)} FROM wa_contacts").fetchall()
                    wa_status = f"ok_rows={len(rows)}"
                    for r in rows:
                        rec = dict(zip(fields, r))
                        j = str(rec.get("jid") or "")
                        if j:
                            wa_contacts[j] = {k: str(v or "") for k, v in rec.items()}
                else:
                    wa_status = "missing_jid_column"
            else:
                wa_status = "wa_contacts_table_missing"
        finally:
            w_con.close()

    contacts: dict[int, dict[str, Any]] = {}
    for rid, raw in jinfo["jid_by_id"].items():
        if raw.endswith("@g.us"):
            continue
        real_id = jinfo["lid_to_main_id"].get(rid, rid)
        real_raw = jinfo["jid_by_id"].get(real_id, raw)
        wrec = wa_contacts.get(real_raw) or wa_contacts.get(raw) or {}

        chosen_name = ""
        source = "jid_fallback"
        for col in ("display_name", "wa_name", "verified_name", "nickname", "given_name", "sort_name"):
            val = (wrec.get(col) or "").strip()
            if val and "∙" not in val and "•" not in val:
                chosen_name, source = val, f"wa_contacts.{col}"
                break
        if not chosen_name and rid in jinfo["lid_usernames"]:
            chosen_name = jinfo["lid_usernames"][rid]
            source = "lid_display_name.username"
        if not chosen_name:
            chosen_name = mask_jid(real_raw, mask_phones=mask_phones)
        contacts[rid] = {
            "jid_row_id": rid,
            "resolved_jid": mask_jid(real_raw, mask_phones=mask_phones),
            "raw_jid": mask_jid(raw, mask_phones=mask_phones),
            "display_name": chosen_name,
            "name_source": source,
            "was_lid_merged": real_id != rid,
        }

    return {
        "wa_db_status": wa_status,
        "map_table_used": jinfo["map_table_used"],
        "lid_mappings_count": len(jinfo["lid_to_main_id"]),
        "total_non_group_jids": len(contacts),
        "contacts": contacts,
    }


def extract_groups_and_traders(
    msgstore_path: str | pathlib.Path,
    wa_path: str | pathlib.Path | None = None,
    *,
    trader_only: bool = True,
    limit: int = 50,
    mask_phones: bool = True,
) -> dict[str, Any]:
    """
    Read-only extraction of WhatsApp groups, current members/admins (`group_participant_user`),
    participation/join flags (`chat.participation_status` + `message_system`), and most active senders.
    """
    cdir = extract_contact_directory(msgstore_path, wa_path, mask_phones=mask_phones)
    contacts_map: dict[int, dict[str, Any]] = cdir["contacts"]

    con = open_sqlite_ro(msgstore_path)
    schema_report: dict[str, Any] = {
        "wa_db_status": cdir["wa_db_status"],
        "map_table_used": cdir["map_table_used"],
        "missing_optional": [],
    }
    try:
        tbls = _tables(con)
        jinfo = load_jid_resolution(con)
        jid_by_id = jinfo["jid_by_id"]

        if "chat" not in tbls or "jid" not in tbls:
            return {"status": "SKIPPED_UNSUPPORTED_SCHEMA", "schema_report": schema_report, "groups": []}

        c_cols = _cols(con, "chat")
        has_subj = "subject" in c_cols
        has_part_status = "participation_status" in c_cols
        has_member_cnt = "group_member_count" in c_cols
        if not has_part_status:
            schema_report["missing_optional"].append("chat.participation_status")

        sel_chat = [
            "c._id AS chat_row_id",
            "c.jid_row_id AS group_jid_row_id",
            "j.raw_string AS group_jid",
            ("COALESCE(c.subject, '')" if has_subj else "''") + " AS subject",
            ("c.participation_status" if has_part_status else "NULL") + " AS participation_status",
            ("c.group_member_count" if has_member_cnt else "0") + " AS group_member_count",
        ]
        groups: dict[int, dict[str, Any]] = {}
        chat_to_gid: dict[int, int] = {}
        for r in con.execute(
            f"SELECT {', '.join(sel_chat)} FROM chat c JOIN jid j ON j._id = c.jid_row_id WHERE j.raw_string LIKE '%@g.us'"
        ):
            gid = int(r["group_jid_row_id"])
            cid = int(r["chat_row_id"])
            subj = str(r["subject"] or "").strip()
            is_trader = bool(_TRADER_GROUP_RE.search(subj))
            if trader_only and not is_trader:
                continue
            chat_to_gid[cid] = gid
            groups[gid] = {
                "chat_row_id": cid,
                "group_jid_row_id": gid,
                "group_jid": str(r["group_jid"]),
                "subject": subj,
                "is_trader_keyword_match": is_trader,
                "participation_status": r["participation_status"],
                "group_member_count": int(r["group_member_count"] or 0),
                "admins": [],
                "member_count_in_table": 0,
                "incoming_messages_count": 0,
                "top_active_senders": [],
                "system_events": {},
            }

        # Group participants & rank-based admins
        if "group_participant_user" in tbls:
            gcols = _cols(con, "group_participant_user")
            if {"group_jid_row_id", "user_jid_row_id"} <= gcols:
                has_rank = "rank" in gcols
                has_pend = "pending" in gcols
                qcols = ["group_jid_row_id", "user_jid_row_id"] + (["rank"] if has_rank else []) + (["pending"] if has_pend else [])
                for row in con.execute(f"SELECT {', '.join(qcols)} FROM group_participant_user"):
                    gid = int(row["group_jid_row_id"])
                    if gid not in groups:
                        continue
                    uid = int(row["user_jid_row_id"])
                    rank_val = int(row["rank"]) if has_rank and row["rank"] is not None else None
                    groups[gid]["member_count_in_table"] += 1
                    if rank_val is not None and rank_val > 0:
                        cinfo = contacts_map.get(uid, {})
                        groups[gid]["admins"].append({
                            "user_jid": cinfo.get("resolved_jid") or mask_jid(jid_by_id.get(uid, f"jid:{uid}"), mask_phones=mask_phones),
                            "display_name": cinfo.get("display_name", ""),
                            "rank_raw": rank_val,
                            "role": "creator_or_superadmin" if rank_val >= 2 else "admin",
                        })
            else:
                schema_report["missing_optional"].append("group_participant_user.columns")
        else:
            schema_report["missing_optional"].append("group_participant_user")

        # Incoming message activity inside matched groups (from_me = 0)
        if "message" in tbls and groups:
            mcols = _cols(con, "message")
            if {"chat_row_id", "sender_jid_row_id", "from_me"} <= mcols:
                target_cids = list(chat_to_gid.keys())
                # Query in chunks to respect SQLite variable limits cleanly
                sender_counts: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
                for start in range(0, len(target_cids), 400):
                    batch_cids = target_cids[start : start + 400]
                    ph = ",".join("?" for _ in batch_cids)
                    sql = (
                        f"SELECT chat_row_id, sender_jid_row_id, COUNT(*) AS cnt "
                        f"FROM message WHERE chat_row_id IN ({ph}) AND COALESCE(from_me, 0) = 0 "
                        f"AND sender_jid_row_id IS NOT NULL GROUP BY chat_row_id, sender_jid_row_id"
                    )
                    for cid_v, s_uid, cnt_v in con.execute(sql, batch_cids):
                        gid = chat_to_gid.get(int(cid_v))
                        if gid is not None:
                            real_uid = jinfo["lid_to_main_id"].get(int(s_uid), int(s_uid))
                            sender_counts[gid][real_uid] += int(cnt_v)
                            groups[gid]["incoming_messages_count"] += int(cnt_v)
                for gid, sc_map in sender_counts.items():
                    top_s = sorted(sc_map.items(), key=lambda x: -x[1])[:8]
                    groups[gid]["top_active_senders"] = [
                        {
                            "sender_jid": (contacts_map.get(uid) or {}).get("resolved_jid") or mask_jid(jid_by_id.get(uid, f"jid:{uid}"), mask_phones=mask_phones),
                            "display_name": (contacts_map.get(uid) or {}).get("display_name", ""),
                            "incoming_messages": cnt,
                        }
                        for uid, cnt in top_s
                    ]
            else:
                schema_report["missing_optional"].append("message.sender_jid_row_id")

        # Group system events summary (`message_system` action_type distribution)
        if "message_system" in tbls and "message" in tbls and groups:
            mscols = _cols(con, "message_system")
            if {"message_row_id", "action_type"} <= mscols:
                target_cids = list(chat_to_gid.keys())
                for start in range(0, len(target_cids), 400):
                    batch_cids = target_cids[start : start + 400]
                    ph = ",".join("?" for _ in batch_cids)
                    sql = (
                        f"SELECT m.chat_row_id, ms.action_type, COUNT(*) "
                        f"FROM message_system ms JOIN message m ON m._id = ms.message_row_id "
                        f"WHERE m.chat_row_id IN ({ph}) GROUP BY m.chat_row_id, ms.action_type"
                    )
                    for cid_v, act_v, cnt_v in con.execute(sql, batch_cids):
                        gid = chat_to_gid.get(int(cid_v))
                        if gid is not None and act_v is not None:
                            label = SYSTEM_ACTION_CODES.get(int(act_v), f"action_{int(act_v)}")
                            groups[gid]["system_events"][label] = groups[gid]["system_events"].get(label, 0) + int(cnt_v)
            else:
                schema_report["missing_optional"].append("message_system.columns")

        ordered_groups = sorted(
            groups.values(),
            key=lambda g: (-int(g["incoming_messages_count"]), -int(g["member_count_in_table"])),
        )[: max(1, int(limit))]
        return {
            "status": "OK",
            "schema_report": schema_report,
            "matched_groups_count": len(groups),
            "returned_groups_count": len(ordered_groups),
            "groups": ordered_groups,
        }
    finally:
        con.close()
