# -*- coding: utf-8 -*-
"""Deterministic integrity guard verifying IDs, decision history ordering, arbiter config, and prohibitions."""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any

from engines.domain_registry import SYSTEM_RULES_ENTRY_DOCS, SYSTEM_RULES_MARKERS, get_order_flow_spec
from engines.store import load_settings, read_json, resolve_cfg_path

SECRET_RE = re.compile(
    r"\bsk-[A-Za-z0-9_-]{8,}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{16,}\b"
    r"|\bgithub_pat_[A-Za-z0-9_]{20,}\b"
    r"|\bAIza[0-9A-Za-z_-]{20,}\b"
    r"|\b\d{8,11}:AA[A-Za-z0-9_-]{25,}\b"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)


def _check_unique_classification_dirs(settings: dict[str, Any], errors: list[str]) -> None:
    seen_dirs: set[str] = set()
    for etype, cats in settings.get("classifications", {}).items():
        for cat, cfg in cats.items():
            d = cfg.get("dir", "").strip()
            if not d:
                errors.append(f"Empty dir in classifications.{etype}.{cat}")
                continue
            if d in seen_dirs:
                errors.append(f"Duplicate classification dir '{d}' in settings.json")
            seen_dirs.add(d)


def _check_decisions(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    dec_path = resolve_cfg_path(root, settings, "decisions_json")
    state = read_json(dec_path, default={"decisions": []})
    seen_ids: set[str] = set()
    for dec in state.get("decisions", []):
        did = dec.get("decision_id", "")
        if not did or did in seen_ids:
            errors.append(f"Missing or duplicate decision_id: '{did}'")
            continue
        seen_ids.add(did)
        hist = dec.get("history", [])
        if not hist:
            errors.append(f"Decision '{did}' has empty history")
            continue
        expected_versions = list(range(1, len(hist) + 1))
        actual_versions = [r.get("version") for r in hist]
        if actual_versions != expected_versions:
            errors.append(f"Decision '{did}' history versions not monotonic oldest-first: {actual_versions}")
        timestamps = [r.get("timestamp", "") for r in hist]
        if timestamps != sorted(timestamps):
            errors.append(f"Decision '{did}' timestamps are not ordered oldest-first")
        if dec.get("current_version") != hist[-1].get("version"):
            errors.append(f"Decision '{did}' current_version mismatch with latest history entry")
        if dec.get("active_items") != hist[-1].get("items"):
            errors.append(f"Decision '{did}' active_items out of sync with latest revision")


def _check_entities(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    reg_path = resolve_cfg_path(root, settings, "registry_json")
    counter_path = resolve_cfg_path(root, settings, "id_counter_json")
    reg = read_json(reg_path, default={"key_to_id": {}, "entities": {}})
    counter = read_json(counter_path, default={"last_seq": 0})
    entities = reg.get("entities", {})
    key_to_id = reg.get("key_to_id", {})

    if len(set(key_to_id.values())) != len(key_to_id):
        errors.append("Duplicate entity_id referenced in registry key_to_id")

    max_seq = 0
    for eid, meta in entities.items():
        if meta.get("entity_id") != eid:
            errors.append(f"Registry key '{eid}' mismatches metadata entity_id '{meta.get('entity_id')}'")
        rel = meta.get("json_rel_path", "")
        fpath = (root / rel).resolve()
        if not fpath.is_file():
            errors.append(f"Missing entity file on disk for '{eid}': {rel}")
            continue
        ent_data = read_json(fpath, default={})
        if ent_data.get("entity_id") != eid:
            errors.append(f"Entity file '{rel}' has mismatched entity_id")
        m = re.search(r"(\d+)$", eid)
        if m:
            max_seq = max(max_seq, int(m.group(1)))

    if int(counter.get("last_seq", 0)) < max_seq:
        errors.append(f"id_counter last_seq ({counter.get('last_seq')}) < max assigned ID ({max_seq})")


def _check_dossiers(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    d_dir = resolve_cfg_path(root, settings, "dossiers_dir")
    required_keys = [s["key"] for s in settings.get("dossier_sections", [])]
    if not d_dir.is_dir():
        return
    for jf in sorted(d_dir.glob("*.json")):
        data = read_json(jf, default={})
        secs = data.get("sections", {})
        for rk in required_keys:
            if rk not in secs or not isinstance(secs[rk], list):
                errors.append(f"Dossier '{jf.name}' missing list section '{rk}'")


def _check_arbiter_and_tools(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    arb = settings.get("decision_arbiter", {})
    cons = arb.get("consensus", {})
    min_conf = cons.get("min_confidence", 0.90)
    max_delta = cons.get("max_probability_delta", 0.05)
    if not (0.0 <= float(min_conf) <= 1.0):
        errors.append(f"Invalid decision_arbiter.consensus.min_confidence: {min_conf}")
    if not (0.0 <= float(max_delta) <= 1.0):
        errors.append(f"Invalid decision_arbiter.consensus.max_probability_delta: {max_delta}")

    if "tools_json" in settings.get("paths", {}):
        tools_path = resolve_cfg_path(root, settings, "tools_json")
        if tools_path.is_file():
            tdata = read_json(tools_path, default={"tools": []})
            seen_tids: set[str] = set()
            for item in tdata.get("tools", []):
                tid = item.get("tool_id", "")
                if not tid or tid in seen_tids:
                    errors.append(f"Missing or duplicate tool_id in tools_catalog.json: '{tid}'")
                seen_tids.add(tid)


def _check_prohibitions_and_secrets(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    guards_cfg = settings.get("guards", {})
    if guards_cfg.get("forbid_whisper") is not True:
        errors.append("Guard violation: guards.forbid_whisper must remain true")

    if guards_cfg.get("secret_patterns_check", True):
        skip_dirs = set(guards_cfg.get("skip_scan_dirs", ["__pycache__", ".git"]))
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            rel_parts = set(p.relative_to(root).parts[:-1])
            if rel_parts & skip_dirs:
                continue
            if p.suffix.lower() not in {".json", ".md", ".txt", ".py"}:
                continue
            if p.name in {"integrity_guard.py", "local_paths.json"} or p.name.startswith("test_"):
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(text):
                errors.append(f"Secret pattern detected in {p.relative_to(root).as_posix()} (redacted)")


def _check_architecture_boundaries(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    """Nod-inspired static architecture & forbidden-dependency import guard across core modules."""
    nod_cfg = settings.get("nod_architecture", {})
    forbidden = [str(x).lower() for x in nod_cfg.get("forbid_import_patterns", ["faster_whisper", "whisper", "baileys"])]
    import_re = re.compile(r"^\s*(?:import|from)\s+([A-Za-z0-9_.-]+)", re.MULTILINE)
    for folder in ("engines", "guards", "telegram_bot"):
        d = root / folder
        if not d.is_dir():
            continue
        for pyf in d.rglob("*.py"):
            txt = pyf.read_text(encoding="utf-8", errors="ignore")
            for m in import_re.finditer(txt):
                mod_name = m.group(1).lower()
                if any(f in mod_name for f in forbidden):
                    errors.append(f"Forbidden architecture import '{mod_name}' in {pyf.relative_to(root).as_posix()}")

    # Validate learned_skills.json schema if present
    km = settings.get("knowledge_mining", {})
    ls_rel = km.get("learned_skills_file", "")
    if ls_rel and (root / ls_rel).is_file():
        ls_data = read_json(root / ls_rel, default={})
        seen_sk: set[str] = set()
        for sk in ls_data.get("skills", []):
            sid = str(sk.get("skill_id") or "")
            if not sid or sid in seen_sk:
                errors.append(f"Missing or duplicate skill_id in {ls_rel}: '{sid}'")
            seen_sk.add(sid)


def _check_voice_business_role(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    """Verify fc_business voice role & active settings exist in tracked voice_transcriber (prevents clean-clone break)."""
    required_role = str(settings.get("guards", {}).get("required_voice_role", "")).strip()
    if not required_role:
        return
    vt_dir = root / settings.get("paths", {}).get("voice_transcriber_dir", "voice_transcriber")
    if not (vt_dir.is_dir() and ((vt_dir / "prompts.py").is_file() or (vt_dir / "bridge_worker.py").is_file())):
        return
    roles_p = vt_dir / "roles.json"
    vt_set_p = vt_dir / "settings.json"
    if not roles_p.is_file():
        errors.append(f"Missing voice_transcriber/roles.json required for '{required_role}' clean clone")
    else:
        rdata = read_json(roles_p, default={})
        role_obj = (rdata.get("roles") or {}).get(required_role)
        if not isinstance(role_obj, dict):
            errors.append(f"Missing role '{required_role}' inside voice_transcriber/roles.json")
        else:
            layer_a = str(role_obj.get("layer_a") or "")
            if len(layer_a.splitlines()) > 2 or len(layer_a) > 600:
                errors.append(f"Role '{required_role}' layer_a exceeds 2 lines / 600 chars cap")
    if not vt_set_p.is_file():
        errors.append("Missing voice_transcriber/settings.json required for clean clone")
    else:
        sdata = read_json(vt_set_p, default={})
        if sdata.get("role") != required_role:
            errors.append(f"voice_transcriber/settings.json active role '{sdata.get('role')}' != '{required_role}'")


def _check_system_rules_and_domain_registry(root: pathlib.Path, settings: dict[str, Any], errors: list[str]) -> None:
    """Physically enforce System Rules v1 at top of entry docs and single-source-of-truth config parity."""
    guards_cfg = settings.get("guards", {})
    enforce_full_repo = (root / "cli.py").is_file() or bool(guards_cfg.get("require_system_rules_docs", False))
    if enforce_full_repo:
        start_tok, end_tok = SYSTEM_RULES_MARKERS
        for rel in SYSTEM_RULES_ENTRY_DOCS:
            p = root / rel
            if not p.is_file():
                errors.append(f"Missing System Rules v1 entry doc: {rel}")
                continue
            raw_txt = p.read_text(encoding="utf-8", errors="ignore")
            trimmed = raw_txt.lstrip("\ufeff \t\r\n")
            if start_tok not in raw_txt or end_tok not in raw_txt:
                errors.append(f"System Rules v1 block missing in {rel}")
            elif not trimmed.startswith(start_tok):
                errors.append(f"System Rules v1 block must sit at the very top of {rel}")
            elif raw_txt.index(start_tok) >= raw_txt.index(end_tok):
                errors.append(f"System Rules v1 markers invalid in {rel}")

        owner_p = settings.get("owner_persona") if isinstance(settings.get("owner_persona"), dict) else {}
        for req_k in ("store_name", "handle", "forbidden_reply_phrases"):
            if not owner_p.get(req_k):
                errors.append(f"Missing required owner_persona.{req_k} in config/settings.json")

        paths_cfg = settings.get("paths") if isinstance(settings.get("paths"), dict) else {}
        for req_p in (
            "qa_log_json",
            "decisions_json",
            "pipeline_db",
            "telegram_bot_db",
            "worker_status_json",
            "dual_profiles_dir",
            "live_profiles_dir",
            "order_ops_db",
        ):
            if not str(paths_cfg.get(req_p) or "").strip():
                errors.append(f"Missing required paths.{req_p} in config/settings.json")

    if isinstance(settings.get("order_flow"), dict):
        spec = get_order_flow_spec(settings)
        if "USDT" in spec["payment_channels"]:
            errors.append("config/settings.json order_flow.payment_channels uses non-canonical 'USDT'; must be 'Binance USDT'")
        if len(spec["stages"]) < 5:
            errors.append("config/settings.json order_flow.stages must define 5 deal stages")
        if not spec["amount_range"].get("min_label") or not spec["amount_range"].get("max_label"):
            errors.append("config/settings.json order_flow.amount_range missing min_label/max_label")
        if enforce_full_repo:
            menu_rel = str((settings.get("knowledge_mining") or {}).get("business_menu_file") or "archive/knowledge/business_menu_schema.json")
            menu_p = root / menu_rel
            if menu_p.is_file():
                menu_doc = read_json(menu_p, default={})
                if isinstance(menu_doc, dict) and menu_doc.get("payment_channels") and menu_doc.get("payment_channels") != spec["payment_channels"]:
                    errors.append("business_menu_schema.json payment_channels drifted from settings.json order_flow")
                if isinstance(menu_doc, dict) and menu_doc.get("amount_range") and menu_doc.get("amount_range") != spec["amount_range"]:
                    errors.append("business_menu_schema.json amount_range drifted from settings.json order_flow")
            fsm_cfg = settings.get("sales_fsm") or {}
            master_rel = str(fsm_cfg.get("commerce_master_file") or "config/commerce_cashier_master.json")
            domain_rel = str(fsm_cfg.get("domain_template_file") or "templates/domains/fc26_coins_saynora.json")
            master_p = root / master_rel
            domain_p = root / domain_rel
            if not master_p.is_file():
                errors.append(f"Missing isolated commerce master template: {master_rel}")
            else:
                master_doc = read_json(master_p, default={})
                if isinstance(master_doc, dict) and ((master_doc.get("cashier_rules") or {}).get("forbid_invented_prices")) is not True:
                    errors.append(f"{master_rel} cashier_rules.forbid_invented_prices must be true")
            if not domain_p.is_file():
                errors.append(f"Missing isolated domain template: {domain_rel}")
            else:
                domain_doc = read_json(domain_p, default={})
                if isinstance(domain_doc, dict):
                    if domain_doc.get("static_prices_allowed") is not False:
                        errors.append(f"{domain_rel} static_prices_allowed must be false")
                    if ((domain_doc.get("external_portal_boundary") or {}).get("allow_ea_login_in_live_bot")) is not False:
                        errors.append(f"{domain_rel} external_portal_boundary.allow_ea_login_in_live_bot must be false")
            glossary_doc = read_json(root / "config" / "dialect_glossary.json", default={})
            if isinstance(glossary_doc, dict) and not isinstance(glossary_doc.get("arabizi_aliases"), dict):
                errors.append("config/dialect_glossary.json missing arabizi_aliases section")
            sp_cfg = settings.get("self_play") or {}
            gd_rel = str(sp_cfg.get("golden_dialogues_file") or "evals/golden_dialogues.json")
            pr_rel = str(sp_cfg.get("probes_file") or "evals/probes.jsonl")
            gd_p = root / gd_rel
            pr_p = root / pr_rel
            if not gd_p.is_file():
                errors.append(f"Missing self-play golden dialogues: {gd_rel}")
            else:
                gd_doc = read_json(gd_p, default={})
                if len(gd_doc.get("personas") or []) < 6 or len(gd_doc.get("dialogues") or []) < 12:
                    errors.append(f"{gd_rel} must retain >=6 personas and >=12 dialogues")
            if not pr_p.is_file():
                errors.append(f"Missing self-play adversarial probes: {pr_rel}")
            else:
                probe_lines = [ln.strip() for ln in pr_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
                if len(probe_lines) < 10:
                    errors.append(f"{pr_rel} must retain >=10 adversarial probes")
                else:
                    for idx_p, raw_line in enumerate(probe_lines, 1):
                        try:
                            json.loads(raw_line)
                        except Exception as exc:
                            errors.append(f"{pr_rel} line {idx_p} invalid JSON: {exc}")
                            break


def validate_project(root: str | pathlib.Path) -> dict[str, Any]:
    """Run all deterministic project integrity checks and return structured status."""
    root_path = pathlib.Path(root).resolve()
    errors: list[str] = []
    settings = load_settings(root_path)

    _check_unique_classification_dirs(settings, errors)
    _check_decisions(root_path, settings, errors)
    _check_entities(root_path, settings, errors)
    _check_dossiers(root_path, settings, errors)
    _check_arbiter_and_tools(root_path, settings, errors)
    _check_prohibitions_and_secrets(root_path, settings, errors)
    _check_architecture_boundaries(root_path, settings, errors)
    _check_voice_business_role(root_path, settings, errors)
    _check_system_rules_and_domain_registry(root_path, settings, errors)

    from guards.prompts_pack_guard import validate_prompts_pack

    pp_res = validate_prompts_pack(root_path)
    if not pp_res.get("ok"):
        errors.extend(pp_res.get("errors", []))

    from guards.tools_audit_guard import validate_tools_audit

    errors.extend(validate_tools_audit(root_path))

    return {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
    }


def validate_public_repo_ready(root: str | pathlib.Path) -> dict[str, Any]:
    """Gate 2 extra check before pushing to public GitHub: .gitignore, max file size, and zero tokens."""
    root_path = pathlib.Path(root).resolve()
    base_res = validate_project(root_path)
    errors = list(base_res["errors"])
    settings = load_settings(root_path)
    guards_cfg = settings.get("guards", {})

    gi_path = root_path / ".gitignore"
    if not gi_path.is_file():
        errors.append("Missing .gitignore before public GitHub push")
    else:
        gi_text = gi_path.read_text(encoding="utf-8", errors="ignore")
        for req_line in guards_cfg.get("required_gitignore_entries", ["extracted/"]):
            if req_line not in gi_text:
                errors.append(f"Missing required .gitignore exclusion: '{req_line}'")

    max_mb = float(guards_cfg.get("max_git_file_mb", 50))
    max_bytes = int(max_mb * 1024 * 1024)
    ignored_vt_dirs = {"data", "state", "logs", "incidents", "transcripts", "memory", "drafts", "backups", "زيزو"}
    ignored_runtime_names = {
        "keys.txt",
        "keys.json",
        ".env",
        "local_paths.json",
        "pending_owner_questions.json",
        "hitl_review_queue.json",
        "pricing_live.local.json",
        "worker_status.json",
        "organizer_status.json",
        "network_usage.json",
        "provider_persona_scores.json",
        "telegram_offset.txt",
    }

    # Verify tracked config/pricing_live.json stays unpublished template unless explicitly allowed
    pub_pricing_p = root_path / "config" / "pricing_live.json"
    if pub_pricing_p.is_file():
        pp_data = read_json(pub_pricing_p, default={})
        if isinstance(pp_data, dict) and pp_data.get("published") is True and not guards_cfg.get("allow_published_repo_pricing", False):
            errors.append("Tracked config/pricing_live.json has published=true; live rates must live in gitignored state/pricing_live.json")

    # Verify zero live Telegram profiles exist inside tracked public archive/profiles/
    pub_prof_dir = root_path / "archive" / "profiles"
    if pub_prof_dir.is_dir():
        for tg_fp in sorted(pub_prof_dir.rglob("tg_*")):
            if tg_fp.is_file():
                errors.append(f"Live Telegram profile leaked into public archive: {tg_fp.relative_to(root_path).as_posix()}")

    # Collect live secret fingerprints from gitignored local stores so no real key ever leaks
    live_secrets: list[str] = []
    lp_file = root_path / "config" / "local_paths.json"
    if lp_file.is_file():
        lp_data = read_json(lp_file, default={})
        if isinstance(lp_data, dict):
            tg_tok = str((lp_data.get("telegram_bot") or {}).get("token", "")).strip()
            if len(tg_tok) >= 20:
                live_secrets.append(tg_tok)
            p_salt = str(lp_data.get("privacy_salt") or "").strip()
            if len(p_salt) >= 12:
                live_secrets.append(p_salt)
            gh_pat = str((lp_data.get("github") or {}).get("pat", "")).strip()
            if len(gh_pat) >= 20:
                live_secrets.append(gh_pat)
    vt_keys_file = root_path / "voice_transcriber" / "keys.json"
    if vt_keys_file.is_file():
        vk_data = read_json(vt_keys_file, default={})
        for k_entry in vk_data.get("keys", []):
            k_val = str(k_entry.get("key", "")).strip() if isinstance(k_entry, dict) else ""
            if len(k_val) >= 20:
                live_secrets.append(k_val)

    for p in root_path.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root_path)
        parts = set(rel.parts[:-1])
        if parts & {"extracted", "__pycache__", ".git", "queue_reports", "workspaces"}:
            continue
        if "state" in parts and (
            "live_profiles" in parts
            or "queue_reports" in parts
            or p.suffix in {".db", ".db-wal", ".db-shm", ".pid", ".lock"}
            or p.name in {"pricing_live.json", "pending_owner_questions.json", "hitl_review_queue.json", "worker_status.json", "organizer_status.json", "network_usage.json", "provider_persona_scores.json", "telegram_offset.txt"}
        ):
            continue
        if "voice_transcriber" in parts and (parts & ignored_vt_dirs):
            continue
        if p.name in ignored_runtime_names:
            continue
        if p.stat().st_size >= max_bytes:
            errors.append(f"Oversized file >= {max_mb}MB would fail GitHub push: {rel.as_posix()}")
        if live_secrets and p.suffix.lower() in {".py", ".json", ".md", ".txt"} and "tests" not in parts:
            txt_live = p.read_text(encoding="utf-8", errors="ignore")
            for sec in live_secrets:
                if sec in txt_live:
                    errors.append(f"Live secret fingerprint leaked in {rel.as_posix()} (redacted)")
                    break

    # Explicitly scan voice_transcriber non-ignored code for secrets
    vt_dir = root_path / "voice_transcriber"
    if vt_dir.is_dir():
        for p in vt_dir.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in {".py", ".json", ".md", ".txt"}:
                continue
            vt_parts = set(p.relative_to(vt_dir).parts)
            if p.name in ignored_runtime_names or "tests" in vt_parts or (vt_parts & ignored_vt_dirs):
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(txt):
                errors.append(f"Secret pattern in voice_transcriber/{p.relative_to(vt_dir).as_posix()}")

    # Check sanitized public archive transcripts & knowledge files (citations/emails/prices/FB noise)
    if guards_cfg.get("enforce_public_archive_sanitized", True):
        from guards.public_repo_sanitizer import sanitize_public_archive_files

        arch_scan = sanitize_public_archive_files(root_path, apply=False)
        for item in arch_scan.get("findings", []):
            errors.append(f"Public archive hygiene violation in {item['file']}: rules={item['rules']} (count={item['hits']})")

    return {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
    }
