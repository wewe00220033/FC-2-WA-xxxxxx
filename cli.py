# -*- coding: utf-8 -*-
"""Unified CLI for WhatsApp_Bridge_Concept memory, decisions, entities, arbiter, and tools."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.decision_arbiter import JudgeVote, evaluate_consensus, probe_configured_judges  # noqa: E402
from engines.decision_ledger import add_decision, revise_decision, rollback_decision  # noqa: E402
from engines.dossier_sync import ensure_knowledge_schemas, sync_index_and_handoff  # noqa: E402
from engines.entity_manager import (  # noqa: E402
    ensure_archive_structure,
    reclassify_entity,
    register_or_update_entity,
)
from engines.qa_logger import (  # noqa: E402
    append_qa_turn,
    parse_antigravity_transcript_turns,
    rebuild_qa_from_turns,
)
from engines.tools_catalog import upsert_tool_entry  # noqa: E402
from engines.knowledge_miner import mine_msgstore_knowledge  # noqa: E402
from engines.pipeline_orchestrator import build_sequential_queues, run_queue_batch, search_memory_fts  # noqa: E402
from engines.bot_brain_builder import rebuild_bot_brain  # noqa: E402
from engines.loop_reviewer import ensure_daemons_running, run_review_cycle  # noqa: E402
from engines.w4b_decrypt import decrypt_and_export_w4b  # noqa: E402
from telegram_bot.simulator import generate_smart_reply  # noqa: E402
from guards.integrity_guard import validate_project, validate_public_repo_ready  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WhatsApp_Bridge_Concept CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ver = sub.add_parser("verify", help="Run all integrity guards")
    p_ver.add_argument("--public-repo", action="store_true", help="Also verify .gitignore, file sizes, and public GitHub hygiene")
    sub.add_parser("sync", help="Rebuild INDEX, HANDOFF, PROGRESS, and RESUME")
    sub.add_parser("init-archive", help="Ensure configured archive and knowledge folders exist")
    sub.add_parser("probe-judges", help="Check readiness of Gemini Decision 1 & Jev AI config")

    p_qa = sub.add_parser("log-qa", help="Append verbatim Q&A turn to Rayeh Gay log")
    p_qa.add_argument("--user", required=True)
    p_qa.add_argument("--assistant", required=True)
    p_qa.add_argument("--source", default="voice+chat")

    p_tr = sub.add_parser("sync-transcript", help="Rebuild Rayeh Gay log verbatim from Antigravity transcript_full.jsonl")
    p_tr.add_argument("--transcript", required=True)

    p_dec = sub.add_parser("add-decision", help="Create a new tracked decision")
    p_dec.add_argument("--id", required=True)
    p_dec.add_argument("--title", required=True)
    p_dec.add_argument("--items", nargs="+", required=True)
    p_dec.add_argument("--reason", default="")
    p_dec.add_argument("--dossier", default="")

    p_rev = sub.add_parser("revise-decision", help="Add new revision (oldest-first) to decision")
    p_rev.add_argument("--id", required=True)
    p_rev.add_argument("--items", nargs="+", required=True)
    p_rev.add_argument("--reason", required=True)

    p_rb = sub.add_parser("rollback-decision", help="Rollback decision to an older version")
    p_rb.add_argument("--id", required=True)
    p_rb.add_argument("--to-version", type=int, required=True)
    p_rb.add_argument("--reason", default="")

    p_ent = sub.add_parser("register-entity", help="Register or update a contact/group entity")
    p_ent.add_argument("--identifier", required=True)
    p_ent.add_argument("--type", required=True, dest="entity_type")
    p_ent.add_argument("--category", required=True)
    p_ent.add_argument("--name", default="")
    p_ent.add_argument("--notes", default="")

    p_re = sub.add_parser("reclassify-entity", help="Move an entity to a new category keeping its ID")
    p_re.add_argument("--id", required=True)
    p_re.add_argument("--category", required=True)
    p_re.add_argument("--reason", default="")

    p_tool = sub.add_parser("add-tool", help="Add or update an external tool/reference entry")
    p_tool.add_argument("--id", required=True)
    p_tool.add_argument("--name", required=True)
    p_tool.add_argument("--category", required=True)
    p_tool.add_argument("--pricing", required=True)
    p_tool.add_argument("--source", required=True)
    p_tool.add_argument("--url", default="")
    p_tool.add_argument("--role", required=True)
    p_tool.add_argument("--adopt", required=True)
    p_tool.add_argument("--risk", default="")

    p_arb = sub.add_parser("arbitrate-check", help="Evaluate dual-judge consensus from two normalized votes")
    p_arb.add_argument("--choice-a", required=True)
    p_arb.add_argument("--prob-a", type=float, required=True)
    p_arb.add_argument("--conf-a", type=float, required=True)
    p_arb.add_argument("--choice-b", required=True)
    p_arb.add_argument("--prob-b", type=float, required=True)
    p_arb.add_argument("--conf-b", type=float, required=True)

    p_dec_w4b = sub.add_parser("decrypt-w4b", help="Decrypt WhatsApp Business crypt15 DBs locally using 64-digit key")
    p_dec_w4b.add_argument("--key-env", default="WA_64_KEY", help="Environment variable holding 64-digit hex key")
    p_dec_w4b.add_argument("--interactive", action="store_true", help="Prompt securely for 64-digit key in local terminal")
    p_dec_w4b.add_argument("--export", action="store_true", help="Also run WhatsApp-Chat-Exporter to HTML/JSON")

    p_mine = sub.add_parser("mine-knowledge", help="Extract safe business/FAQ/group analytics from decrypted msgstore.db")
    p_mine.add_argument("--register-groups", type=int, default=12, help="Max FC/coin trade groups to register with WA IDs")
    p_mine.add_argument("--register-contacts", type=int, default=20, help="Max high-activity coin contacts to register as unclassified")

    p_bq = sub.add_parser("build-queues", help="Merge @lid chats via jid_map and build sequential text_queue + media_queue")
    p_bq.add_argument("--force", action="store_true", help="Rebuild queue_chats even when progress already exists")

    p_qb = sub.add_parser("run-queue-batch", help="Run dry-run queue batch diagnostics (live execution uses infinite_worker)")
    p_qb.add_argument("--queue", default="text_queue", choices=["text_queue", "media_queue"])
    p_qb.add_argument("--batch-size", type=int, default=10)
    p_qb.add_argument("--dry-run", action="store_true", help="Keep strict dry-run mode (zero live API calls)")

    p_sm = sub.add_parser("search-memory", help="Search compacted chat memories in SQLite FTS5")
    p_sm.add_argument("--query", required=True)
    p_sm.add_argument("--limit", type=int, default=10)

    sub.add_parser("bot-brain", help="Rebuild smart QA playbook, persona style, menu catalog, and glossary auto-discoveries")
    sub.add_parser("menu-sync", help="Generate/sync structured business menu catalog without live cash prices")

    p_lc = sub.add_parser("loop-cycle", help="Run one self-review cycle (brain, sync, guard, optional GitHub push)")
    p_lc.add_argument("--no-push", action="store_true")
    p_lc.add_argument("--ensure-daemons", action="store_true", help="Also ensure worker/bot background processes are running")

    p_sl = sub.add_parser("smoke-live", help="Run fast foreground check for voice, vision (Doko+Shelby), chat organizer, bot, and repo guard")
    p_sl.add_argument("--voice-sample", default="", help="Optional path to .opus/.ogg audio sample")
    p_sl.add_argument("--image-sample", default="", help="Optional path to .jpg/.png image sample")
    p_sl.add_argument("--skip-live-api", action="store_true", help="Run offline smoke checks without external API calls")

    sub.add_parser("consolidate-memory", help="Run zero-LLM Nod-style entity memory dedup and promotion pass")
    sub.add_parser("skills-list", help="List active learned skills (progressive disclosure index)")
    p_sr = sub.add_parser("skill-report", help="Record learned skill success/failure (auto-demotes at threshold)")
    p_sr.add_argument("--id", required=True)
    p_sr.add_argument("--outcome", required=True, choices=["success", "failure"])

    p_bs = sub.add_parser("bot-sim", help="Test Telegram bot smart reply locally without network")
    p_bs.add_argument("--user-id", type=int, default=999001)
    p_bs.add_argument("--text", required=True)
    p_bs.add_argument("--live-llm", action="store_true")

    p_pp = sub.add_parser("prompts-pack", help="Verify or sync PROMPTS_PACK.md manifest & thresholds")
    p_pp.add_argument("--sync", action="store_true", help="Refresh manifest and threshold numbers from settings.json")

    p_ta = sub.add_parser("tools-audit", help="Validate tools_catalog.json evidence and sync TOOLS_AUDIT_AND_TARGETS.md")
    p_ta.add_argument("--mark-reviewed", action="store_true", help="Stamp last_reviewed_at for all tools in catalog")
    p_ta.add_argument("--sync", action="store_true", help="Rewrite auto-summary block inside TOOLS_AUDIT_AND_TARGETS.md")

    p_wg = sub.add_parser("whapa-groups", help="Read-only WhatsApp groups & traders inventory via msgstore.db + wa.db")
    p_wg.add_argument("--limit", type=int, default=25)
    p_wg.add_argument("--all", action="store_true", help="Include non-trader groups as well")

    p_ml = sub.add_parser("memory-lint", help="Archive stale uncorroborated temporal facts (>60 days) without deleting")
    p_ml.add_argument("--days", type=int, default=60)
    p_ml.add_argument("--apply", action="store_true", help="Persist archive transitions (default dry-run)")

    p_bo = sub.add_parser("backfill-organizer", help="Organize completed chats missing ai_organized_json (dry-run default)")
    p_bo.add_argument("--limit", type=int, default=20)
    p_bo.add_argument("--apply", action="store_true")
    p_bo.add_argument("--live", action="store_true", help="Use live Doko/Shelby providers when --apply is set")
    p_bo.add_argument("--parallel", action="store_true", help="Run ChatGPT_Doko and ChatGPT_Shelby concurrently in separate lanes")
    p_bo.add_argument("--include-pending-media", action="store_true", help="Also organize stored text of pending media_queue chats")

    p_ro = sub.add_parser("run-organizer", help="Continuous dual-provider Doko+Shelby organizer worker for external PowerShell")
    p_ro.add_argument("--batch-size", type=int, default=30)
    p_ro.add_argument("--max-batches", type=int, default=0, help="0 = run until all organizable chats finish")
    p_ro.add_argument("--include-pending-media", action="store_true")
    p_ro.add_argument("--watch-sec", type=int, default=0, help="0 = exit cleanly once all organizable chats are organized")
    p_ro.add_argument("--no-export-md", action="store_true")

    sub.add_parser("net-usage", help="Show cumulative measured HTTP TX/RX bandwidth per provider (bytes/KB/MB)")

    p_ab = sub.add_parser("ask-brain", help="Interactive terminal Q&A ('1+1=2 Teacher Mode') backed by FTS5, pricing & profiles")
    p_ab.add_argument("--question", required=True)
    p_ab.add_argument("--user-id", type=int, default=1)
    p_ab.add_argument("--live-llm", action="store_true")
    p_ab.add_argument("--ephemeral", action="store_true", help="Do not persist profile changes for ad-hoc probe")

    p_dp = sub.add_parser("sync-dual-profiles", help="Build File 1 (Immutable Raw) + File 2 (Smart Mutable Profile) safely RO from DB")
    p_dp.add_argument("--limit", type=int, default=100)
    p_dp.add_argument("--after-seq", type=int, default=0, help="Pagination cursor: sync chats with seq_num > N")
    p_dp.add_argument("--all", action="store_true", help="Paginate cleanly through ALL eligible chats instead of stopping after --limit")
    p_dp.add_argument("--include-pending", action="store_true")

    p_ic = sub.add_parser("investigate-claim", help="Cross-check phone/email/username/friend claim across profiles for tampering or boycott cues")
    p_ic.add_argument("--phone", default="")
    p_ic.add_argument("--email", default="")
    p_ic.add_argument("--username", default="")
    p_ic.add_argument("--claim", default="")

    p_sp = sub.add_parser("set-pricing", help="Validate manual tiered pricing with Stop Guard ('ستوب رقم غلط!') and save")
    p_sp.add_argument("--sell-ref", type=float, required=True)
    p_sp.add_argument("--small", type=float, default=None)
    p_sp.add_argument("--mid", type=float, default=None)
    p_sp.add_argument("--large", type=float, required=True)
    p_sp.add_argument("--vip-on", action="store_true")
    p_sp.add_argument("--vip-price", type=float, default=None)
    p_sp.add_argument("--min-margin", type=float, default=25.0)
    p_sp.add_argument("--flat", action="store_true")
    p_sp.add_argument("--fee-vf", type=float, default=None, help="Vodafone Cash fee percent")
    p_sp.add_argument("--fee-wallets", type=float, default=None, help="Other wallets fee percent")
    p_sp.add_argument("--fee-instapay", type=float, default=None, help="InstaPay fee percent")
    p_sp.add_argument("--fee-usdt", type=float, default=None, help="Binance USDT fee percent")
    p_sp.add_argument("--fee-traders", type=float, default=None, help="Traders/Suppliers fee percent")

    p_cp = sub.add_parser("calc-payout", help="Calculate payout with manual rates & transfer fees for 50K..50M")
    p_cp.add_argument("--amount", required=True)
    p_cp.add_argument("--method", default="", help="Transfer method; omit it to get gross-only pricing without assuming any wallet")
    p_cp.add_argument("--vip", action="store_true")

    p_vm = sub.add_parser("vip-members", help="Add or remove specific customer IDs in VIP pricing list")
    p_vm.add_argument("--add", nargs="*", default=[])
    p_vm.add_argument("--remove", nargs="*", default=[])

    p_gv = sub.add_parser("gan-verify", help="Run 4-layer verification with Self-Review ('يراجع تاني') & enqueue HITL item")
    p_gv.add_argument("--question", required=True)
    p_gv.add_argument("--live", action="store_true")

    sub.add_parser("hitl-list", help="List HITL queue items awaiting owner sign-off (صح / غلط / راجع تاني)")
    p_hd = sub.add_parser("hitl-decide", help="Approve, reject, or request recheck on a HITL review item")
    p_hd.add_argument("--id", required=True)
    p_hd.add_argument("--decision", required=True, help="approved|rejected|recheck|صح|غلط|راجع تاني")
    p_hd.add_argument("--note", default="")

    p_ps = sub.add_parser("pack-shards", help="Export compact .jsonl.zst / .jsonl.gz shards (<20MB) + cloud-vision offload manifest")
    p_ps.add_argument("--max-mb", type=float, default=20.0)

    p_os = sub.add_parser("order-start", help="Start customer order tracking & 5-minute auto-followup timer")
    p_os.add_argument("--customer", required=True)
    p_os.add_argument("--speed", default="instant", choices=["instant", "normal"])
    p_os.add_argument("--delay-sec", type=int, default=300)

    sub.add_parser("order-due", help="Check overdue customer orders needing follow-up nudge")

    p_oa = sub.add_parser("order-audit", help="Inspect order coin audit log or verify observed coin balance drift")
    p_oa.add_argument("--order-id", required=True)
    p_oa.add_argument("--observed", type=int, default=None)

    sub.add_parser("evals", help="Run offline evals matrix (15 glossary negatives, 10 prompt injections, 29 intents, persona 100%%, memory lint)")

    p_cc = sub.add_parser("context-card", help="Resolve role-isolated context card + intent via the puzzle pipeline")
    p_cc.add_argument("--actor-id", default="zizo")
    p_cc.add_argument("--role", choices=["owner", "delegate", "customer"], default="owner")
    p_cc.add_argument("--message", default="")
    p_cc.add_argument("--record", action="store_true", help="Persist the interaction in state/context_brain.db (owner/delegate)")

    p_rp = sub.add_parser("reset-providers", help="Reset excluded status on persona-guarded LLM providers")
    p_rp.add_argument("--provider", default="", help="Optional provider name (doko|shelby); empty resets all")

    sub.add_parser("audit-org", help="Audit organized memories")
    p_st = sub.add_parser("sync-temporal", help="Sync temporal facts from organized memories")
    p_st.add_argument("--limit", type=int, default=6000)
    p_ri = sub.add_parser("rebuild-index", help="Rebuild public and local identity indexes")
    p_ri.add_argument("--upgrade-tracked", action="store_true")
    p_ri.add_argument("--no-memories", action="store_true")
    p_emt = sub.add_parser("export-missing-transcripts", help="Export transcripts missing from organized memories")
    p_emt.add_argument("--dry-run", action="store_true")

    p_evd = sub.add_parser("export-voice-drive", help="Export remaining voice media into a Google Drive/Colab bundle (no secrets)")
    p_evd.add_argument("--out-dir", default="")
    p_evd.add_argument("--kind", default="voice")
    p_evd.add_argument("--limit", type=int, default=0)
    p_evd.add_argument("--batch-size", type=int, default=500)
    p_evd.add_argument("--dry-run", action="store_true")

    p_ivd = sub.add_parser("import-voice-drive", help="Import Colab transcription outputs back into media_items (idempotent)")
    p_ivd.add_argument("--input-dir", required=True)

    p_br = sub.add_parser("build-rag", help="Build derived Hybrid RAG SQLite FTS5 index with Arabizi normalization")
    p_br.add_argument("--max-transcripts", type=int, default=500)
    p_br.add_argument("--no-knowledge", action="store_true")
    p_br.add_argument("--no-bitemporal", action="store_true")
    p_br.add_argument("--db-path", default="")

    p_sr = sub.add_parser("search-rag", help="Search derived Hybrid RAG index across Arabic and Arabizi queries")
    p_sr.add_argument("--query", required=True)
    p_sr.add_argument("--top-k", type=int, default=5)
    p_sr.add_argument("--source-types", nargs="*", default=None)
    p_sr.add_argument("--entity-id", default="")

    p_sp_run = sub.add_parser("self-play", help="Run bounded Sprint 13 self-play & adversarial probes inside an isolated sandbox")
    p_sp_run.add_argument("--live", action="store_true", help="Allow bounded LLM calls within max_mb_net_budget")
    p_sp_run.add_argument("--max-episodes", type=int, default=None)
    p_sp_run.add_argument("--no-probes", action="store_true")
    p_sp_run.add_argument("--probe-rag", action="store_true")
    p_sp_run.add_argument("--enqueue-hitl", action="store_true")

    p_fsm = sub.add_parser("sales-fsm", help="Inspect or step the deterministic Sales Closer FSM")
    p_fsm.add_argument("--customer", required=True)
    p_fsm.add_argument("--text", default="")
    p_fsm.add_argument("--intent", default="")
    p_fsm.add_argument("--write", action="store_true")
    p_fsm.add_argument("--status-only", action="store_true")

    args = parser.parse_args(argv)

    if args.cmd == "verify":
        res = validate_public_repo_ready(ROOT) if args.public_repo else validate_project(ROOT)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "sync":
        from engines.menu_catalog import sync_business_menu_catalog
        from engines.prompts_pack import sync_prompts_pack
        from engines.tools_audit import run_tools_audit

        sync_business_menu_catalog(ROOT)
        sync_prompts_pack(ROOT)
        run_tools_audit(ROOT, sync=True)
        print(json.dumps(sync_index_and_handoff(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "init-archive":
        out = {
            "archive_dirs": ensure_archive_structure(ROOT),
            "knowledge_schemas": ensure_knowledge_schemas(ROOT),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "probe-judges":
        print(json.dumps(probe_configured_judges(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "log-qa":
        print(json.dumps(append_qa_turn(ROOT, user_text=args.user, assistant_text=args.assistant, source=args.source), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "sync-transcript":
        turns = parse_antigravity_transcript_turns(args.transcript)
        print(json.dumps(rebuild_qa_from_turns(ROOT, turns_payload=turns), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "add-decision":
        print(json.dumps(add_decision(ROOT, decision_id=args.id, title=args.title, items=args.items, reason=args.reason, dossier_slug=args.dossier), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "revise-decision":
        print(json.dumps(revise_decision(ROOT, decision_id=args.id, new_items=args.items, reason=args.reason), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "rollback-decision":
        print(json.dumps(rollback_decision(ROOT, decision_id=args.id, target_version=args.to_version, reason=args.reason), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "register-entity":
        print(json.dumps(register_or_update_entity(ROOT, identifier=args.identifier, entity_type=args.entity_type, category=args.category, display_name=args.name, notes=args.notes), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "reclassify-entity":
        print(json.dumps(reclassify_entity(ROOT, entity_id=args.id, new_category=args.category, reason=args.reason), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "add-tool":
        print(json.dumps(upsert_tool_entry(
            ROOT,
            tool_id=args.id,
            name=args.name,
            category=args.category,
            pricing_model=args.pricing,
            source_platform=args.source,
            url=args.url,
            role_in_project=args.role,
            adopt_or_replicate=args.adopt,
            risk_note=args.risk,
        ), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "arbitrate-check":
        res = evaluate_consensus(
            ROOT,
            vote_a=JudgeVote("gemini_decision_1", args.choice_a, args.prob_a, args.conf_a),
            vote_b=JudgeVote("jev_ai", args.choice_b, args.prob_b, args.conf_b),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "decrypt-w4b":
        raw_key = getpass.getpass("Enter 64-digit key (hidden): ") if args.interactive else os.environ.get(args.key_env, "")
        if not raw_key:
            print(json.dumps({"ok": False, "error": "Missing 64-digit key (use --interactive or WA_64_KEY)"}, ensure_ascii=False))
            return 2
        res = decrypt_and_export_w4b(ROOT, hex_key=raw_key, run_export=args.export)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "mine-knowledge":
        res = mine_msgstore_knowledge(ROOT, register_top_groups=args.register_groups, register_top_contacts=args.register_contacts)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "build-queues":
        res = build_sequential_queues(ROOT, force=args.force)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "run-queue-batch":
        # Safety lock: always dry_run=True until explicit live phase approval
        res = run_queue_batch(ROOT, queue_name=args.queue, batch_size=args.batch_size, dry_run=True)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "search-memory":
        res = search_memory_fts(ROOT, args.query, limit=args.limit)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "bot-brain":
        from engines.menu_catalog import sync_business_menu_catalog

        res = rebuild_bot_brain(ROOT)
        res["menu_catalog"] = sync_business_menu_catalog(ROOT)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "menu-sync":
        from engines.menu_catalog import sync_business_menu_catalog

        print(json.dumps(sync_business_menu_catalog(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "loop-cycle":
        if args.ensure_daemons:
            ensure_daemons_running(ROOT)
        res = run_review_cycle(ROOT, auto_push=not args.no_push)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "smoke-live":
        from engines.chat_organizer import organize_chat_with_providers
        from engines.vision_router import VisionRouter
        from voice_transcriber.bridge_worker import get_voice_quota_status, process_voice_item_guarded

        out: dict[str, object] = {"voice": {}, "vision": {}, "chat_organizer": {}, "bot_sim": {}, "public_guard": {}}
        out["voice"]["config"] = get_voice_quota_status()

        voice_p = pathlib.Path(args.voice_sample) if args.voice_sample else None
        if voice_p is None:
            cand_v = sorted((ROOT / "extracted" / "w4b" / "Media").rglob("*.opus"))
            voice_p = next((p for p in cand_v if 8000 <= p.stat().st_size <= 80000), None)
        if not args.skip_live_api and voice_p and voice_p.is_file():
            v_res = process_voice_item_guarded(voice_p, allow_api_calls=True)
            out["voice"]["sample_test"] = {
                "file": voice_p.name,
                "status": v_res.get("status"),
                "model": v_res.get("model"),
                "preview": (v_res.get("polished") or v_res.get("raw") or "")[:160],
                "error": v_res.get("error", ""),
            }

        img_p = pathlib.Path(args.image_sample) if args.image_sample else None
        if img_p is None:
            cand_i = sorted((ROOT / "extracted" / "w4b" / "Media").rglob("*.jpg"))
            img_p = next((p for p in cand_i if 8000 <= p.stat().st_size <= 350000), None)
        vr = VisionRouter.from_project(ROOT)
        if not args.skip_live_api and img_p and img_p.is_file():
            for prov_name in ("doko", "shelby"):
                vis_res = vr.analyze_image(img_p, preferred_provider=prov_name)
                out["vision"][prov_name] = {
                    "file": img_p.name,
                    "status": vis_res.get("status"),
                    "provider": vis_res.get("provider"),
                    "model": vis_res.get("model"),
                    "latency_ms": vis_res.get("latency_ms"),
                    "preview": (vis_res.get("text") or "")[:160],
                    "error": vis_res.get("error", ""),
                }

        if not args.skip_live_api:
            sample_msgs = [
                {"msg_id": 1, "from_me": False, "text_data": "السلام عليكم عاوز ابيع مليون كوينز PS5 انستاباي فوري"},
                {"msg_id": 2, "from_me": True, "text_data": "وعليكم السلام يا غالي تحت امرك ابعتلي صورة الدفع والبيانات ونبدأ فوراً"},
            ]
            sample_comp = {"primary_topic": "coins_fc", "raw_messages_count": 2, "decision_cues": ["مليون كوينز PS5 انستاباي فوري"]}
            for prov_name in ("doko", "shelby"):
                org_res = organize_chat_with_providers(
                    seq_num=0,
                    chat_row_id=0,
                    combined_messages=sample_msgs,
                    compacted=sample_comp,
                    media_notes=[],
                    allow_api_calls=True,
                    ask_fn=lambda pr, _p=prov_name: vr.ask_text_with_failover(pr, preferred_provider=_p),
                )
                out["chat_organizer"][prov_name] = {
                    "status": org_res.get("status"),
                    "provider": org_res.get("provider"),
                    "model": org_res.get("model"),
                    "summary_preview": str((org_res.get("organized") or {}).get("summary_ar") or "")[:160],
                    "role_guess": (org_res.get("organized") or {}).get("role_guess"),
                    "error": org_res.get("error", ""),
                }

        sim = generate_smart_reply(ROOT, user_id=999002, user_text="معايا 500K كوينز PS5 عاوز ابيع فوري انستاباي", use_llm=False)
        out["bot_sim"] = {"intent": sim.get("intent"), "slots": sim.get("slots"), "missing_slots": sim.get("missing_slots"), "fence_token": sim.get("fence_token")}
        out["provider_health"] = vr.get_health_snapshot()
        out["public_guard"] = validate_public_repo_ready(ROOT)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "consolidate-memory":
        from engines.entity_memory import consolidate_entity_memories
        print(json.dumps(consolidate_entity_memories(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "skills-list":
        from engines.entity_memory import list_active_skills_index
        print(json.dumps({"active_skills": list_active_skills_index(ROOT)}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "skill-report":
        from engines.entity_memory import report_skill_outcome
        print(json.dumps(report_skill_outcome(ROOT, skill_id=args.id, success=(args.outcome == "success")), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "bot-sim":
        res = generate_smart_reply(ROOT, user_id=args.user_id, user_text=args.text, use_llm=args.live_llm)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "prompts-pack":
        from engines.prompts_pack import inspect_prompts_pack, sync_prompts_pack
        from guards.prompts_pack_guard import validate_prompts_pack
        if args.sync:
            sync_prompts_pack(ROOT)
        out_pp = {"inspect": inspect_prompts_pack(ROOT), "guard": validate_prompts_pack(ROOT)}
        print(json.dumps(out_pp, ensure_ascii=False, indent=2))
        return 0 if out_pp["guard"]["ok"] else 1
    if args.cmd == "tools-audit":
        from engines.tools_audit import run_tools_audit
        ta_res = run_tools_audit(ROOT, mark_reviewed=args.mark_reviewed, sync=args.sync)
        print(json.dumps(ta_res, ensure_ascii=False, indent=2))
        return 0 if ta_res["ok"] else 1
    if args.cmd == "whapa-groups":
        from engines.store import load_settings, resolve_cfg_path
        from engines.whapa_readonly import extract_groups_and_traders
        ext = resolve_cfg_path(ROOT, load_settings(ROOT), "extracted_dir") / "w4b" / "decrypted"
        res = extract_groups_and_traders(ext / "msgstore.db", ext / "wa.db", trader_only=not args.all, limit=args.limit, mask_phones=True)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "memory-lint":
        from engines.bitemporal_memory import run_memory_lint
        print(json.dumps(run_memory_lint(ROOT, stale_days=args.days, dry_run=not args.apply), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "backfill-organizer":
        from engines.backfill_organizer import backfill_completed_chats
        print(
            json.dumps(
                backfill_completed_chats(
                    ROOT,
                    limit=args.limit,
                    apply=args.apply,
                    allow_api_calls=args.live,
                    parallel_providers=args.parallel,
                    include_pending_media_text=args.include_pending_media,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    if args.cmd == "run-organizer":
        from engines.backfill_organizer import run_organizer_daemon
        res = run_organizer_daemon(
            ROOT,
            batch_size=args.batch_size,
            max_batches=args.max_batches,
            include_pending_media_text=args.include_pending_media,
            export_transcripts=not args.no_export_md,
            watch_seconds=args.watch_sec,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "net-usage":
        from engines.net_meter import get_network_usage_summary
        print(json.dumps(get_network_usage_summary(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "ask-brain":
        res = generate_smart_reply(
            ROOT,
            user_id=args.user_id,
            user_text=args.question,
            use_llm=args.live_llm,
            persist_profile=not args.ephemeral,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "sync-dual-profiles":
        from engines.profile_dual_store import sync_dual_profiles_from_db
        res = sync_dual_profiles_from_db(
            ROOT,
            limit=args.limit,
            only_ai_done=not args.include_pending,
            start_seq_after=args.after_seq,
            sync_all=args.all,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "investigate-claim":
        from engines.profile_dual_store import investigate_identity_claim
        res = investigate_identity_claim(ROOT, phone=args.phone, email=args.email, username=args.username, text_claim=args.claim)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "set-pricing":
        from engines.pricing_calculator import save_manual_pricing
        payload_sp: dict[str, object] = {
            "flat_mode": args.flat,
            "merchant_sell_per_1m": args.sell_ref,
            "tier_small_50k_to_under_500k": args.small,
            "tier_mid_500k_to_under_1m": args.mid,
            "tier_large_1m_to_50m": args.large,
            "min_margin_per_1m": args.min_margin,
            "vip": {"enabled": args.vip_on, "price_per_1m": args.vip_price},
        }
        fee_map = {
            "vodafone_cash": args.fee_vf,
            "other_wallets": args.fee_wallets,
            "instapay": args.fee_instapay,
            "binance_usdt": args.fee_usdt,
            "traders_suppliers": args.fee_traders,
        }
        tf_set = {k: v for k, v in fee_map.items() if v is not None}
        if tf_set:
            tf_set["extraction_status"] = "owner_manual_entry"
            payload_sp["transfer_fees_pct"] = tf_set
        res = save_manual_pricing(ROOT, payload_sp)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("saved") else 1
    if args.cmd == "calc-payout":
        from engines.pricing_calculator import calculate_payout
        method_arg = str(args.method or "").strip() or None
        res = calculate_payout(ROOT, amount_input=args.amount, transfer_method=method_arg, is_vip=args.vip)
        if res.get("transfer_method_missing"):
            res["cli_note"] = (
                "لم يتم تمرير --method، فده الإجمالي (gross_amount) فقط؛ "
                "الصافي (net_payout) بيتحسب بعد اختيار وسيلة التحويل صراحةً."
            )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "vip-members":
        from engines.pricing_calculator import update_vip_members
        res = update_vip_members(ROOT, add_ids=args.add, remove_ids=args.remove)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "gan-verify":
        from engines.gan_trainer import verify_four_layers_with_self_review
        if args.live:
            from engines.vision_router import VisionRouter
            vr = VisionRouter.from_project(ROOT)
            l1 = lambda pr: vr.ask_text_with_failover(pr, allowed_providers=["doko"])
            l2 = lambda pr: vr.ask_text_with_failover(pr, allowed_providers=["shelby"])
            l3 = lambda pr: vr.ask_text_with_failover(pr, preferred_provider="shelby")
        else:
            def _sim_layer_1(pr: str) -> dict[str, object]:
                out_s = generate_smart_reply(ROOT, user_id=9901, user_text=pr, use_llm=False, persist_profile=False)
                return {**out_s, "ok": True, "text": out_s["reply"]}

            def _sim_layer_2(pr: str) -> dict[str, object]:
                out_s = generate_smart_reply(ROOT, user_id=9902, user_text=pr, use_llm=False, persist_profile=False)
                return {**out_s, "ok": True, "text": out_s["reply"]}

            l1 = _sim_layer_1
            l2 = _sim_layer_2
            l3 = None
        res = verify_four_layers_with_self_review(ROOT, question=args.question, layer1_fn=l1, layer2_fn=l2, layer3_arbiter_fn=l3)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "hitl-list":
        from engines.gan_trainer import load_hitl_queue
        print(json.dumps(load_hitl_queue(ROOT), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "hitl-decide":
        from engines.gan_trainer import record_hitl_decision, rerun_hitl_recheck
        res = record_hitl_decision(ROOT, review_id=args.id, decision=args.decision, note=args.note)
        if res.get("ok") and (res.get("item") or {}).get("status") == "recheck_requested":
            def _recheck_q(pr_txt: str) -> str:
                base = pr_txt.split("\n[ملاحظة المالك لإعادة المراجعة:", 1)[0]
                if "\nالسؤال: " in base:
                    base = base.split("\nالسؤال: ", 1)[1].split("\nردك السابق:", 1)[0]
                return base.strip() or pr_txt
            re_out = rerun_hitl_recheck(
                ROOT,
                review_id=args.id,
                layer1_fn=lambda pr: {"ok": True, "text": generate_smart_reply(ROOT, user_id=9901, user_text=_recheck_q(pr), use_llm=False, persist_profile=False)["reply"]},
                layer2_fn=lambda pr: {"ok": True, "text": generate_smart_reply(ROOT, user_id=9902, user_text=_recheck_q(pr), use_llm=False, persist_profile=False)["reply"]},
            )
            res["recheck_result"] = re_out
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "pack-shards":
        from engines.archive_packer import build_cloud_vision_offload_plan, pack_chats_for_github
        s_res = pack_chats_for_github(ROOT, max_shard_mb=args.max_mb)
        c_res = build_cloud_vision_offload_plan(ROOT)
        print(json.dumps({"shards": s_res, "cloud_vision_plan": c_res}, ensure_ascii=False, indent=2))
        return 0 if s_res.get("ok") else 1
    if args.cmd == "order-start":
        from engines.order_ops import register_order_intent
        res = register_order_intent(ROOT, customer_id=args.customer, transfer_speed=args.speed, followup_delay_sec=args.delay_sec)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "order-due":
        from engines.order_ops import check_due_followups
        res = check_due_followups(ROOT)
        print(json.dumps({"due_count": len(res), "items": res}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "order-audit":
        from engines.order_ops import audit_coin_drift, get_order_audit_history
        if args.observed is not None:
            res = audit_coin_drift(ROOT, order_id=args.order_id, current_observed_balance=args.observed)
        else:
            res = get_order_audit_history(ROOT, order_id=args.order_id)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "evals":
        from evals.run_evals import run_all_evals
        res = run_all_evals(ROOT)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "context-card":
        if args.role == "customer":
            from engines.context_intent_brain import build_context_card
            card = build_context_card(ROOT, actor_id=args.actor_id, role="customer", message=args.message)
            res = {"ok": True, "intent": card["intent"], "context_card": card}
        else:
            from engines.puzzle_pipeline import resolve_owner_context_puzzle
            res = resolve_owner_context_puzzle(ROOT, actor_id=args.actor_id, role=args.role, message=args.message, record=args.record)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "audit-org":
        from engines.chat_organizer import audit_organized_memories
        res = audit_organized_memories(ROOT)
        print(json.dumps({"ok": True, **res}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "sync-temporal":
        from engines.profile_dual_store import sync_temporal_facts_from_memories
        res = sync_temporal_facts_from_memories(ROOT, limit=args.limit)
        print(json.dumps({"ok": True, **res}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "rebuild-index":
        from engines.profile_dual_store import rebuild_identity_index, upgrade_tracked_smart_profiles
        upgrade = upgrade_tracked_smart_profiles(ROOT) if args.upgrade_tracked else None
        index = rebuild_identity_index(ROOT, sync_all_from_memories=not args.no_memories)
        res = {
            "ok": bool(index) and (upgrade is None or upgrade.get("ok", False)),
            "index_count": index.get("profiles_total", 0),
            "db_identities_count": index.get("db_identities_count", 0),
            "memories_indexed": index.get("memories_indexed", 0),
            "upgrade": upgrade,
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "export-missing-transcripts":
        from engines.chat_organizer import export_missing_transcripts_from_memories
        res = export_missing_transcripts_from_memories(ROOT, dry_run=args.dry_run)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "export-voice-drive":
        from engines.drive_media_bundle import export_voice_drive_bundle
        res = export_voice_drive_bundle(
            ROOT,
            out_dir=(args.out_dir.strip() or None),
            kind=args.kind,
            limit=args.limit,
            batch_size=args.batch_size,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "import-voice-drive":
        from engines.drive_media_bundle import import_voice_drive_outputs
        res = import_voice_drive_outputs(ROOT, input_dir=args.input_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "reset-providers":
        from guards.persona_guard import reset_provider_persona_status
        res = reset_provider_persona_status(ROOT, args.provider.strip() or None)
        print(json.dumps({"ok": True, "providers": res.get("providers", {})}, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "build-rag":
        from engines.hybrid_rag import build_hybrid_rag_index
        res = build_hybrid_rag_index(
            ROOT,
            max_transcripts=args.max_transcripts,
            include_knowledge=not args.no_knowledge,
            include_bitemporal=not args.no_bitemporal,
            db_path=args.db_path.strip() or None,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "search-rag":
        from engines.hybrid_rag import search_hybrid_rag
        res = search_hybrid_rag(
            ROOT,
            args.query,
            top_k=args.top_k,
            source_types=args.source_types,
            entity_id=args.entity_id,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "self-play":
        from engines.self_play import run_self_play_suite
        res = run_self_play_suite(
            ROOT,
            allow_llm=args.live,
            max_episodes=args.max_episodes,
            include_probes=not args.no_probes,
            enqueue_failures_hitl=args.enqueue_hitl,
            probe_rag=args.probe_rag,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "sales-fsm":
        from engines.sales_state_machine import get_sales_state, step_sales_fsm
        if args.status_only:
            res = {"ok": True, **get_sales_state(ROOT, customer_id=args.customer)}
        else:
            res = step_sales_fsm(
                ROOT,
                customer_id=args.customer,
                user_text=args.text,
                intent=args.intent,
                write=True if args.write else None,
            )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
