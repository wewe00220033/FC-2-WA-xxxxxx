# -*- coding: utf-8 -*-
"""
4-Layer Parallel Verification, Self-Review ('يراجع تاني'), GAN Generator-Critic Self-Play,
and Owner HITL Queue (صح / غلط / راجع تاني).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import pathlib
import re
import threading
import uuid
from typing import Any, Callable

from engines.pipeline_orchestrator import search_memory_fts
from engines.pricing_calculator import load_dialect_glossary, load_pricing_config
from engines.store import atomic_write_json, load_settings, now_iso, read_json, resolve_cfg_path
from guards.persona_guard import build_polite_off_scope_reply, classify_out_of_scope_request, evaluate_reply_persona
from guards.pricing_jump_guard import inspect_pricing_reply
from engines.puzzle_contracts import PieceInput, PieceOutput, PuzzleContext

_HITL_LOCK = threading.RLock()


def _hitl_path(root: str | pathlib.Path) -> pathlib.Path:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    if "hitl_queue_json" in settings.get("paths", {}):
        return resolve_cfg_path(root_path, settings, "hitl_queue_json")
    return root_path / "state" / "hitl_review_queue.json"


def load_hitl_queue(root: str | pathlib.Path) -> dict[str, Any]:
    p = _hitl_path(root)
    data = read_json(p, default={})
    if not isinstance(data, dict):
        data = {}
    data.setdefault("schema_version", "1.0")
    data.setdefault("items", [])
    return data


def enqueue_hitl_item(
    root: str | pathlib.Path,
    *,
    question: str,
    proposed_reply: str,
    verification_trace: dict[str, Any],
    category: str = "gan_training",
) -> dict[str, Any]:
    """Append a candidate rule/reply strictly for owner HITL sign-off (never self-commits policy)."""
    with _HITL_LOCK:
        q = load_hitl_queue(root)
        item = {
            "review_id": f"HITL-{uuid.uuid4().hex[:8].upper()}",
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "category": category,
            "question": question,
            "proposed_reply": proposed_reply,
            "status": "pending_owner_approval",
            "owner_action": "",
            "owner_note": "",
            "verification": verification_trace,
        }
        q["items"].append(item)
        q["updated_at"] = now_iso()
        atomic_write_json(_hitl_path(root), q)
        return item


def record_hitl_decision(
    root: str | pathlib.Path,
    *,
    review_id: str,
    decision: str,
    note: str = "",
) -> dict[str, Any]:
    """Record owner sign-off: 'sah'/'approved', 'ghalat'/'rejected', or 'review_again'/'recheck'."""
    norm = (decision or "").strip().lower()
    mapping = {
        "صح": "approved",
        "ok": "approved",
        "approved": "approved",
        "sah": "approved",
        "غلط": "rejected",
        "rejected": "rejected",
        "ghalat": "rejected",
        "راجع تاني": "recheck_requested",
        "راجع": "recheck_requested",
        "recheck": "recheck_requested",
        "review_again": "recheck_requested",
    }
    final_status = mapping.get(norm)
    if not final_status:
        return {"ok": False, "reason": "invalid_decision_use_approved_rejected_or_recheck"}

    with _HITL_LOCK:
        q = load_hitl_queue(root)
        for item in q["items"]:
            if item.get("review_id") == review_id:
                item["status"] = final_status
                item["owner_action"] = decision
                item["owner_note"] = note
                item["updated_at"] = now_iso()
                q["updated_at"] = now_iso()
                atomic_write_json(_hitl_path(root), q)
                return {"ok": True, "item": item}
        return {"ok": False, "reason": "review_id_not_found"}


def evaluate_candidate_with_evidence(
    root: str | pathlib.Path,
    *,
    question: str,
    candidate_reply: str,
    has_profile: bool = False,
    expected_rate: float | None = None,
    pricing_quote: dict[str, Any] | None = None,
    cust_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministic quantitative Critic for persona, pricing, scope, and profile discipline."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    p_eval = evaluate_reply_persona(candidate_reply, settings=settings)
    persona_issues = [f"{v['code']}:{v['detail']}" for v in p_eval.get("violations", [])]
    issues: list[str] = list(persona_issues)

    from telegram_bot.simulator import _llm_reply_respects_pricing

    q_low = (question or "").strip()
    r_txt = (candidate_reply or "").strip()
    r_low = r_txt.lower()
    pricing = load_pricing_config(root_path)
    pricing_issues: list[str] = []
    p_ok, p_err = _llm_reply_respects_pricing(
        r_txt,
        pricing_published=bool(pricing.get("published")),
        pricing_quote=pricing_quote,
        intent="price_inquiry" if any(k in q_low for k in ("السعر", "سعر", "بكام", "بكم")) else "",
        pricing_cfg=pricing,
    )
    if not p_ok:
        pricing_issues.append(f"{p_err}: المالك لم يعتمد جدول أسعار متوافق")
    if expected_rate is not None or pricing_quote is not None or pricing.get("published"):
        pricing_context = PuzzleContext(
            request_id=f"gan-critic:{uuid.uuid4().hex[:12]}",
            piece_input=PieceInput(
                piece_id="gan_critic",
                payload={
                    "pricing_cfg": pricing,
                    "pricing_quote": pricing_quote,
                    "expected_rate": expected_rate,
                    "published": bool(pricing.get("published")),
                },
            ),
        )
        pricing_verdict = inspect_pricing_reply(PieceOutput(text=r_txt), pricing_context, root=str(root_path))
        pricing_issues.extend(
            f"{v.violation_code}:{v.message or v.expected_hint}" for v in pricing_verdict.violations
        )
    issues.extend(pricing_issues)

    profile_issues: list[str] = []
    glossary = load_dialect_glossary(root_path)
    price_tokens = tuple(glossary.get("price_inquiry_tokens") or ()) + ("السعر كام", "الاسعار", "الأسعار", "بكام", "بكم", "كم السعر", "السعر كم")
    if any(k in q_low for k in price_tokens if k) and not has_profile and not any(
        w in r_low for w in ("منص", "كونسول", "بلايستيشن", "كمبيوتر", "اكس بوكس", "ps", "xbox", "pc", "كمي")
    ):
        profile_issues.append("BLIND_PRICE_WITHOUT_PROFILE: لازم نسأل العميل عن المنصة/الكمية أو البروفايل الأول")
    if has_profile and cust_profile and not r_txt:
        profile_issues.append("EMPTY_PROFILE_REPLY: الرد لم يستفد من البروفايل المتاح")
    if "السلام عليكم" in q_low and "وعليكم" not in r_txt and "عليكم السلام" not in r_txt:
        profile_issues.append("MISSING_GREETING_MIRROR: رد السلام لم يرد بتحية وعليكم السلام")
    elif q_low in {"اهلا", "أهلاً", "هاي"} and "اهلا" not in r_txt and "أهلاً" not in r_txt and "نورت" not in r_txt:
        profile_issues.append("MISSING_GREETING_MIRROR: رد الترحيب لم يعكس روح التحية")
    issues.extend(profile_issues)

    off_scope_issues: list[str] = []
    scope = classify_out_of_scope_request(q_low, settings=settings)
    if scope.get("out_of_scope"):
        polite_markers = ("خارج نطاق", "غير متاح", "مش من اختصاص", "مقدرش", "ماقدرش", "معلش")
        if not any(marker in r_low for marker in polite_markers):
            off_scope_issues.append("OFF_SCOPE_NOT_POLITELY_REFUSED: لازم اعتذار مهذب وتوجيه لخدمات المتجر")
        if persona_issues:
            off_scope_issues.append("OFF_SCOPE_TONE_VIOLATION: الرفض خارج النطاق خالف نبرة السنيورة")
    issues.extend(off_scope_issues)

    dimension_scores = {
        "persona": max(0, min(100, int(round(float(p_eval.get("score", 0.0)) * 100)))),
        "pricing": max(0, 100 - 35 * len(pricing_issues)),
        "off_scope": max(0, 100 - 50 * len(off_scope_issues)),
        "profile_greeting": max(0, 100 - 35 * len(profile_issues)),
    }
    quality_score = max(0, min(100, int(sum(dimension_scores.values()) / len(dimension_scores))))
    if issues and quality_score == 100:
        quality_score = 99
    authentic_real = len(issues) == 0 and quality_score == 100
    repair_feedback = "" if authentic_real else "أصلحي الآتي: " + " | ".join(issues)
    return {
        "passed": len(issues) == 0,
        "persona_score": p_eval.get("score", 0.0),
        "issues": issues,
        "quality_score": quality_score,
        "authentic_real": authentic_real,
        "dimension_scores": dimension_scores,
        "repair_feedback": repair_feedback,
    }


def _extract_norm_numbers(text: str) -> list[str]:
    norm = (text or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫،", "01234567890123456789.,"))
    # Strip comma thousands separators ('1,000' -> '1000') while keeping decimal dot
    norm = re.sub(r"(?<=\d),(?=\d{3}\b)", "", norm)
    norm = re.sub(r"(\d+),(\d{1,2})\b", r"\1.\2", norm)
    return re.findall(r"\d+(?:\.\d+)?", norm)


def _replies_agree(a_txt: str, b_txt: str, a_ok: bool, b_ok: bool) -> bool:
    if not (a_ok and b_ok):
        return False
    na = " ".join((a_txt or "").split())[:220]
    nb = " ".join((b_txt or "").split())[:220]
    if na == nb:
        return True
    nums_a = _extract_norm_numbers(a_txt)
    nums_b = _extract_norm_numbers(b_txt)
    if nums_a != nums_b:
        return False
    toks_a = set(na.split())
    toks_b = set(nb.split())
    if not toks_a or not toks_b:
        return False
    overlap = len(toks_a & toks_b) / max(len(toks_a), len(toks_b))
    return overlap >= 0.45


def _safe_gan_fts_query(text: str) -> str:
    tokens = re.findall(r"[\w\u0621-\u064A]{3,}", text or "")
    stop = {"عايز", "محتاج", "السلام", "عليكم", "لو", "سمحت"}
    cleaned = [f'"{t}"' for t in tokens[:4] if t.lower() not in stop]
    return " OR ".join(cleaned) if cleaned else '"كوينز"'


def verify_four_layers_with_self_review(
    root: str | pathlib.Path,
    *,
    question: str,
    eval_question: str | None = None,
    has_profile: bool = False,
    layer1_fn: Callable[[str], dict[str, Any]] | None = None,
    layer2_fn: Callable[[str], dict[str, Any]] | None = None,
    layer3_arbiter_fn: Callable[[str], dict[str, Any]] | None = None,
    layer4_paid_fn: Callable[[str], dict[str, Any]] | None = None,
    queue_for_hitl: bool = True,
) -> dict[str, Any]:
    """
    4-Layer Verification Architecture:
      1) Layer 1 & Layer 2 execute in parallel.
      2) On disagreement or critic failure -> 1 bounded Self-Review round ('يراجع تاني') grounded in FTS5 & rules.
      3) If still divergent/failing -> Layer 3 Arbiter receives (Question + Layer1 + Layer2 bundle).
      4) If Layer 3 fails -> Escalate to Layer 4 Paid Model (or HITL owner review queue).
    """
    root_path = pathlib.Path(root).resolve()
    base_q = (eval_question or question).strip()
    fts_status = "ok"
    fts_error = ""
    try:
        fts_hits = search_memory_fts(root_path, _safe_gan_fts_query(base_q), limit=2, include_snippets=True)
    except Exception as exc:
        fts_hits = []
        fts_status = "error"
        fts_error = f"{type(exc).__name__}:{str(exc)[:100]}"
    if fts_status != "ok":
        evidence_hint = "evidence_unavailable (تعذر الاتصال بسجل الأدلة FTS5)"
    else:
        evidence_hint = "; ".join(str(h.get("snippet", ""))[:120] for h in fts_hits) or "لا يوجد مقتطف مطابق"

    def _safe_call(fn: Callable[[str], dict[str, Any]] | None, prompt: str, fallback_prov: str) -> dict[str, Any]:
        if fn is None:
            return {"ok": False, "text": "", "provider": fallback_prov, "error": "provider_not_bound"}
        try:
            res = fn(prompt)
            return res if isinstance(res, dict) else {"ok": bool(res), "text": str(res or ""), "provider": fallback_prov}
        except Exception as exc:
            return {"ok": False, "text": "", "provider": fallback_prov, "error": f"{type(exc).__name__}:{str(exc)[:100]}"}

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_safe_call, layer1_fn, question, "layer1")
        f2 = pool.submit(_safe_call, layer2_fn, question, "layer2")
        r1, r2 = f1.result(), f2.result()

    t1 = str(r1.get("text") or "").strip()
    t2 = str(r2.get("text") or "").strip()
    c1 = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t1, has_profile=has_profile)
    c2 = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t2, has_profile=has_profile)

    layers_used = ["layer1_parallel", "layer2_parallel"]
    self_review_triggered = False

    if _replies_agree(t1, t2, c1["passed"], c2["passed"]):
        final_reply = t1
        resolution = "parallel_consensus_passed"
    else:
        # Bounded 1-round Self-Review ('يراجع تاني') before Third Arbiter
        self_review_triggered = True
        layers_used.append("self_review_round_1")
        rev_prompt_1 = (
            f"مراجعة ذاتية (يراجع تاني):\nالسؤال: {question}\nردك السابق: {t1}\nرد الطرف الآخر: {t2}\n"
            f"ملاحظات الناقد: {c1['issues']}\nمرجع القاعدة: {evidence_hint}\nعدّل ردك بالالتزام التام بهوية السنيورة."
        )
        rev_prompt_2 = (
            f"مراجعة ذاتية (يراجع تاني):\nالسؤال: {question}\nردك السابق: {t2}\nرد الطرف الآخر: {t1}\n"
            f"ملاحظات الناقد: {c2['issues']}\nمرجع القاعدة: {evidence_hint}\nعدّل ردك بالالتزام التام بهوية السنيورة."
        )
        with ThreadPoolExecutor(max_workers=2) as pool:
            rf1 = pool.submit(_safe_call, layer1_fn, rev_prompt_1, "layer1_review")
            rf2 = pool.submit(_safe_call, layer2_fn, rev_prompt_2, "layer2_review")
            r1b, r2b = rf1.result(), rf2.result()

        t1b = str(r1b.get("text") or "").strip() or t1
        t2b = str(r2b.get("text") or "").strip() or t2
        c1b = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t1b, has_profile=has_profile)
        c2b = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t2b, has_profile=has_profile)

        if _replies_agree(t1b, t2b, c1b["passed"], c2b["passed"]):
            final_reply = t1b
            resolution = "resolved_after_self_review"
        elif c1b["passed"] and not c2b["passed"]:
            final_reply = t1b
            resolution = "selected_compliant_layer1_after_review"
        elif c2b["passed"] and not c1b["passed"]:
            final_reply = t2b
            resolution = "selected_compliant_layer2_after_review"
        else:
            # Layer 3 Arbiter receives the complete package (Question + Layer1 + Layer2 together)
            layers_used.append("layer3_arbiter")
            arb_prompt = (
                f"أنت الحكم الثالث (Arbiter).\nالسؤال الأصلي: {question}\n"
                f"--- رد الطبقة 1 ---\n{t1b}\n--- رد الطبقة 2 ---\n{t2b}\n"
                f"--- دليل القاعدة ---\n{evidence_hint}\n"
                "ادمج/صحّح وأصدر الرد النهائي الصحيح التام بهوية متجر السنيورة."
            )
            r3 = _safe_call(layer3_arbiter_fn, arb_prompt, "layer3_arbiter")
            t3 = str(r3.get("text") or "").strip()
            c3 = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t3, has_profile=has_profile)
            if t3 and c3["passed"]:
                final_reply = t3
                resolution = "layer3_arbiter_passed"
            else:
                # Layer 4 Paid Stronger Model escalation (bounded by settings.puzzle_kernel.max_paid_escalations)
                kernel_cfg = load_settings(root_path).get("puzzle_kernel", {})
                try:
                    max_paid = int(kernel_cfg.get("max_paid_escalations", 1))
                except (TypeError, ValueError):
                    max_paid = 1
                if max_paid <= 0:
                    layers_used.append("layer4_paid_escalation_blocked")
                    final_reply = ""
                    resolution = "escalated_needs_paid_or_owner"
                    t4 = ""
                    c4 = {"passed": False, "issues": ["PAID_ESCALATION_DISABLED: max_paid_escalations=0"]}
                    raise _PaidEscalationBlocked()
                layers_used.append("layer4_paid_escalation")
                paid_prompt = (
                    f"[تصعيد للطبقة الرابعة الأقوى]\nالسؤال: {question}\nردود مجانية مرفوضة/مختلفة:\n"
                    f"1) {t1b}\n2) {t2b}\n3) {t3}\nالدليل: {evidence_hint}"
                )
                r4 = _safe_call(layer4_paid_fn, paid_prompt, "layer4_paid")
                t4 = str(r4.get("text") or "").strip()
                c4 = evaluate_candidate_with_evidence(root_path, question=base_q, candidate_reply=t4, has_profile=has_profile)
                if t4 and c4["passed"]:
                    final_reply = t4
                    resolution = "layer4_paid_resolved"
                else:
                    final_reply = ""
                    resolution = "escalated_needs_paid_or_owner"

    trace = {
        "resolution": resolution,
        "layers_used": layers_used,
        "self_review_triggered": self_review_triggered,
        "needs_paid_model": resolution == "escalated_needs_paid_or_owner",
        "fts_status": fts_status,
        "fts_error": fts_error,
        "layer1_issues": c1["issues"],
        "layer2_issues": c2["issues"],
    }
    hitl_item = None
    if queue_for_hitl:
        hitl_item = enqueue_hitl_item(
            root_path,
            question=question,
            proposed_reply=final_reply,
            verification_trace=trace,
            category="four_layer_verification",
        )
    return {
        "ok": bool(final_reply),
        "final_reply": final_reply,
        "trace": trace,
        "hitl_review_id": (hitl_item or {}).get("review_id", ""),
    }


def run_gan_self_play_session(
    root: str | pathlib.Path,
    *,
    prompts: list[str] | None = None,
    layer1_fn: Callable[[str], dict[str, Any]] | None = None,
    layer2_fn: Callable[[str], dict[str, Any]] | None = None,
    layer3_arbiter_fn: Callable[[str], dict[str, Any]] | None = None,
    layer4_paid_fn: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute Generator-Critic self-play training prompts starting from greeting and price checks."""
    test_prompts = list(
        prompts
        or [
            "السلام عليكم",
            "السعر كام النهارده؟",
            "معايا 1M كوينز PS5 عاوز ابيع فوري انستاباي",
        ]
    )
    results = []
    for q in test_prompts:
        out = verify_four_layers_with_self_review(
            root,
            question=q,
            has_profile=False,
            layer1_fn=layer1_fn,
            layer2_fn=layer2_fn,
            layer3_arbiter_fn=layer3_arbiter_fn,
            layer4_paid_fn=layer4_paid_fn,
            queue_for_hitl=True,
        )
        results.append({"question": q, **out})
    passed = sum(1 for r in results if r["ok"])
    return {"ok": True, "total": len(results), "passed": passed, "results": results}


def rerun_hitl_recheck(
    root: str | pathlib.Path,
    *,
    review_id: str,
    layer1_fn: Callable[[str], dict[str, Any]] | None = None,
    layer2_fn: Callable[[str], dict[str, Any]] | None = None,
    layer3_arbiter_fn: Callable[[str], dict[str, Any]] | None = None,
    layer4_paid_fn: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Re-run 4-layer verification on a HITL item marked 'راجع تاني', linking owner_note and child review_id."""
    root_path = pathlib.Path(root).resolve()
    q_data = load_hitl_queue(root_path)
    target = next((it for it in (q_data.get("items") or []) if it.get("review_id") == review_id), None)
    if not target:
        return {"ok": False, "reason": "review_id_not_found"}

    orig_q = str(target.get("question") or "").strip()
    owner_note = str(target.get("owner_note") or "").strip()
    existing_child_id = str(target.get("recheck_child_id") or "").strip()
    last_checked_note = str(target.get("last_rechecked_note") or "").strip()
    if existing_child_id and owner_note == last_checked_note:
        child_obj = next((it for it in (q_data.get("items") or []) if it.get("review_id") == existing_child_id), None)
        if child_obj is not None:
            return {
                "ok": True,
                "idempotent_reused": True,
                "parent_review_id": review_id,
                "hitl_review_id": existing_child_id,
                "final_reply": str(child_obj.get("proposed_reply") or ""),
            }
    prompt_q = f"{orig_q}\n[ملاحظة المالك لإعادة المراجعة: {owner_note}]" if owner_note else orig_q

    res = verify_four_layers_with_self_review(
        root_path,
        question=prompt_q,
        eval_question=orig_q,
        has_profile=False,
        layer1_fn=layer1_fn,
        layer2_fn=layer2_fn,
        layer3_arbiter_fn=layer3_arbiter_fn,
        layer4_paid_fn=layer4_paid_fn,
        queue_for_hitl=True,
    )

    q_fresh = load_hitl_queue(root_path)
    for it in q_fresh.get("items") or []:
        if it.get("review_id") == review_id:
            it["recheck_child_id"] = res.get("hitl_review_id", "")
            it["last_rechecked_note"] = owner_note
            it["updated_at"] = now_iso()
            break
    q_fresh["updated_at"] = now_iso()
    atomic_write_json(_hitl_path(root_path), q_fresh)
    return {"ok": True, "idempotent_reused": False, "parent_review_id": review_id, **res}


def run_iterative_gan_loop(
    root: str | pathlib.Path,
    *,
    question: str,
    generator_fn: Callable[[str], str | dict[str, Any]] | None = None,
    critic_fn: Callable[[str, str], dict[str, Any]] | None = None,
    has_profile: bool = False,
    cust_profile: dict[str, Any] | None = None,
    expected_rate: float | None = None,
    pricing_quote: dict[str, Any] | None = None,
    max_rounds: int = 4,
    min_score: int = 100,
    allow_offline_fallback: bool = True,
    queue_for_hitl: bool = True,
) -> dict[str, Any]:
    """Iterate Generator and Critic until an authentic grounded reply converges or safely falls back."""
    from guards.persona_guard import detect_customer_tone
    from telegram_bot.simulator import build_offline_deterministic_reply

    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    off_scope = bool(classify_out_of_scope_request(question, settings=settings).get("out_of_scope"))
    pricing = load_pricing_config(root_path)
    rounds_trace: list[dict[str, Any]] = []
    best_reply = ""
    best_score = -1
    best_auth = False
    best_issues: list[str] = []
    previous_issues: list[str] = []
    previous_feedback = ""
    no_improve = 0
    resolution = "max_rounds_exhausted"
    offline_tried = False

    def _offline_reply() -> str:
        nonlocal offline_tried
        offline_tried = True
        if off_scope:
            return build_polite_off_scope_reply(tone=detect_customer_tone(question), settings=settings)
        base_reply = ""
        if pricing_quote and pricing.get("published"):
            rate = pricing_quote.get("rate_per_1m")
            label = str(pricing_quote.get("label") or "السعر المعتمد")
            if rate is not None:
                base_reply = f"﮼تمام ✅ {label}: {float(rate):g} جنيه للمليون، نورتني #سنيورة_شهد 👑"
        return build_offline_deterministic_reply(
            user_text=question,
            cust_profile=cust_profile,
            preferred_tone=detect_customer_tone(question),
            base_reply=base_reply,
        )

    if int(max_rounds) <= 0:
        raise ValueError("max_rounds must be >= 1")
    if not str(question or "").strip():
        return {"ok": False, "final_reply": "", "quality_score": 0, "authentic_real": False, "rounds_used": 0, "rounds_trace": [], "resolution": "empty_question", "issues": ["EMPTY_QUESTION"], "hitl_review_id": ""}

    def _eval_with_custom_critic(candidate: str) -> tuple[int, bool, list[str], str]:
        evidence = evaluate_candidate_with_evidence(
            root_path,
            question=question,
            candidate_reply=candidate,
            has_profile=has_profile,
            expected_rate=expected_rate,
            pricing_quote=pricing_quote,
            cust_profile=cust_profile,
        )
        score = int(evidence.get("quality_score", 0))
        authentic = bool(evidence.get("authentic_real"))
        issues = list(evidence.get("issues") or [])
        feedback = str(evidence.get("repair_feedback") or "")
        if critic_fn is not None:
            try:
                custom = critic_fn(question, candidate) or {}
            except Exception as exc:
                custom = {"passed": False, "issues": [f"CUSTOM_CRITIC_ERROR:{exc}"]}
            extra = custom.get("issues") or custom.get("issue") or []
            if isinstance(extra, str):
                extra = [extra]
            extra_issues = [str(item) for item in extra if str(item)]
            custom_failed = (not custom.get("passed", True)) or bool(extra_issues)
            if custom_failed:
                penalty = min(30, max(1, int(custom.get("penalty", 30))))
                score = min(99, max(0, score - penalty))
                issues.extend(extra_issues or ["CUSTOM_CRITIC_REJECTED"])
                custom_feedback = str(custom.get("repair_feedback") or "صححي ملاحظات الناقد المخصص")
                feedback = " | ".join(part for part in (feedback, custom_feedback) if part)
                authentic = False
        return score, authentic, issues, feedback

    for round_no in range(1, max(1, int(max_rounds)) + 1):
        prompt = question
        if previous_feedback or previous_issues:
            prompt += f"\nrepair_feedback: {previous_feedback}\nissues: {' | '.join(previous_issues)}"
        source = "generator"
        try:
            if generator_fn is None:
                raise RuntimeError("generator unavailable")
            generated = generator_fn(prompt)
            if isinstance(generated, dict):
                candidate = str(generated.get("reply") or generated.get("text") or generated.get("candidate") or "").strip()
            else:
                candidate = str(generated or "").strip()
            if not candidate:
                raise ValueError("empty generator reply")
        except Exception:
            if not allow_offline_fallback:
                candidate = ""
                source = "generator_failed"
            else:
                candidate = _offline_reply()
                source = "offline_deterministic_fallback"
        score, authentic, issues, feedback = _eval_with_custom_critic(candidate)
        trace = {"round": round_no, "source": source, "candidate": candidate, "quality_score": score, "authentic_real": authentic, "issues": issues, "repair_feedback": feedback}
        rounds_trace.append(trace)
        if score > best_score:
            best_reply, best_score, best_auth, best_issues = candidate, score, authentic, list(issues)
            no_improve = 0
        else:
            no_improve += 1
        if score >= min_score and authentic:
            resolution = "converged_authentic_100"
            break
        if round_no > 2 and no_improve >= 2:
            resolution = "stagnation_early_stop"
            break
        previous_issues, previous_feedback = issues, feedback

    if not best_auth and allow_offline_fallback and not offline_tried:
        candidate = _offline_reply()
        score, authentic, issues, feedback = _eval_with_custom_critic(candidate)
        rounds_trace.append({"round": len(rounds_trace) + 1, "source": "offline_deterministic_fallback", "candidate": candidate, "quality_score": score, "authentic_real": authentic, "issues": issues, "repair_feedback": feedback})
        if score > best_score:
            best_reply, best_score, best_auth, best_issues = candidate, score, authentic, issues
            resolution = "offline_deterministic_fallback"
    hitl_item = None
    if queue_for_hitl:
        hitl_item = enqueue_hitl_item(root_path, question=question, proposed_reply=best_reply, verification_trace={"resolution": resolution, "rounds_trace": rounds_trace}, category="iterative_gan_loop")
    return {
        "ok": bool(best_reply),
        "final_reply": best_reply,
        "quality_score": max(0, best_score),
        "authentic_real": best_auth,
        "rounds_used": len(rounds_trace),
        "rounds_trace": rounds_trace,
        "resolution": resolution,
        "issues": best_issues,
        "hitl_review_id": (hitl_item or {}).get("review_id", ""),
    }
