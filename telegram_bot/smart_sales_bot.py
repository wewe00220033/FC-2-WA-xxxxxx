# -*- coding: utf-8 -*-
"""Live Telegram Smart Sales Bot Daemon (@Quotefromyour_bot): handles text, voice (.ogg), and photos with failover."""

from __future__ import annotations

import os
import pathlib
import sqlite3
import sys
import tempfile
import time
from typing import Any

try:
    import requests  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional in offline/mocked unit-test environments
    requests = None  # type: ignore[assignment]

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.store import load_settings, read_json, resolve_cfg_path  # noqa: E402
from engines.vision_router import VisionRouter  # noqa: E402
from guards.persona_guard import evaluate_reply_persona, persona_config  # noqa: E402
from guards.public_repo_sanitizer import active_public_rules, sanitize_public_text  # noqa: E402
from telegram_bot.simulator import generate_smart_reply  # noqa: E402


def _load_bot_cfg(root_path: pathlib.Path) -> tuple[str, int]:
    settings = load_settings(root_path)
    lp_path = resolve_cfg_path(root_path, settings, "local_paths_json")
    lp = read_json(lp_path, default={})
    tg = lp.get("telegram_bot", {}) if isinstance(lp, dict) else {}
    token = str(tg.get("token", "")).strip()
    owner_id = int(tg.get("allowed_chat_id", 0) or 0)
    if not token:
        raise RuntimeError("Missing telegram_bot.token in config/local_paths.json")
    return token, owner_id


def _tg_post(token: str, method: str, data: dict[str, Any] | None = None, timeout: int = 35) -> dict[str, Any]:
    if requests is None:
        raise RuntimeError("Missing 'requests' package. Install runtime deps with: pip install -r requirements.txt")
    url = f"https://api.telegram.org/bot{token}/{method}"
    resp = requests.post(url, json=data or {}, timeout=timeout)
    return resp.json()


def _tg_download_file(token: str, file_id: str, dst_path: pathlib.Path) -> pathlib.Path:
    if requests is None:
        raise RuntimeError("Missing 'requests' package. Install runtime deps with: pip install -r requirements.txt")
    info = _tg_post(token, "getFile", {"file_id": file_id}, timeout=20)
    fpath = (info.get("result") or {}).get("file_path", "")
    if not fpath:
        raise RuntimeError("Telegram getFile returned empty file_path")
    dl_url = f"https://api.telegram.org/file/bot{token}/{fpath}"
    r = requests.get(dl_url, timeout=45)
    r.raise_for_status()
    dst_path.write_bytes(r.content)
    return dst_path


def _format_owner_status(root_path: pathlib.Path) -> str:
    from engines.backfill_organizer import count_remaining_organizable_chats
    from engines.net_meter import get_network_usage_summary

    settings = load_settings(root_path)
    w_status = read_json(resolve_cfg_path(root_path, settings, "worker_status_json"), default={})
    org_status = read_json(root_path / "state" / "organizer_status.json", default={})
    pipe_db = resolve_cfg_path(root_path, settings, "pipeline_db")
    p_info = ""
    if pipe_db.is_file():
        con = sqlite3.connect(f"file:{pipe_db}?mode=ro", uri=True)
        try:
            tq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='text_queue'").fetchone()
            mq = con.execute("SELECT COUNT(*), SUM(CASE WHEN status IN ('complete','empty_closed') THEN 1 ELSE 0 END) FROM queue_chats WHERE queue_name='media_queue'").fetchone()
            mi = con.execute("SELECT SUM(CASE WHEN media_type='voice' AND status='done' THEN 1 ELSE 0 END), SUM(CASE WHEN media_type='image' AND status='done' THEN 1 ELSE 0 END) FROM media_items").fetchone()
            org_cnt = count_remaining_organizable_chats(root_path)
            p_info = (
                f"📊 حالة الطابور الحي:\n"
                f"🔹 النصوص (text_queue): {tq[1] or 0} / {tq[0] or 0}\n"
                f"🔹 الميديا (media_queue): {mq[1] or 0} / {mq[0] or 0}\n"
                f"🎧 فويسات مفرغة: {mi[0] or 0} | 👁️ صور محللة: {mi[1] or 0}\n"
                f"🧠 شاتات منظمة بالذكاء: {org_cnt['done']} / {org_cnt['total_organizable']} (متبقي {org_cnt['remaining']})"
            )
        finally:
            con.close()
    net = get_network_usage_summary(root_path)
    by_p = net.get("by_provider") or {}
    d_mb = (by_p.get("doko") or {}).get("total_mb", 0.0)
    s_mb = (by_p.get("shelby") or {}).get("total_mb", 0.0)
    org_line = ""
    if isinstance(org_status, dict) and org_status:
        org_line = f"\n⚡ منظم Doko+Shelby: {org_status.get('state', '-')} (معدل {org_status.get('rate_chats_per_min', 0)}/د)"
    return (
        f"🤖 حالة العامل اللانهائي: {w_status.get('state', 'unknown')}{org_line}\n"
        f"🌐 استهلاك النت المقاس: {net.get('total_mb', 0.0)} MB (Doko={d_mb} MB | Shelby={s_mb} MB)\n"
        f"📌 آخر تحديث: {org_status.get('updated_at') or w_status.get('updated_at', '-')}\n"
        f"{p_info}"
    )


def _format_brain_status(root_path: pathlib.Path) -> str:
    settings = load_settings(root_path)
    k_cfg = settings.get("knowledge_mining", {})
    playbook = read_json(root_path / k_cfg.get("smart_playbook_file", "archive/knowledge/smart_qa_playbook.json"), default={})
    vt_dir = root_path / settings.get("paths", {}).get("voice_transcriber_dir", "voice_transcriber")
    gl = read_json(vt_dir / "glossary.json", default={})
    cov = playbook.get("coverage", {})
    return (
        f"🧠 عقل البوت الحالي:\n"
        f"🔹 سيناريوهات ذكية: {len(playbook.get('scenarios', []))}\n"
        f"🔹 قواعد القاموس: {len(gl.get('entries', []))}\n"
        f"🔹 شاتات مفهرسة FTS5: text={cov.get('text_chats_compacted', 0)}, media={cov.get('media_chats_completed', 0)}\n"
        f"🔹 المواضيع: {cov.get('topics_distribution', {})}"
    )


def _format_loop_tail(root_path: pathlib.Path) -> str:
    settings = load_settings(root_path)
    jp = resolve_cfg_path(root_path, settings, "loop_journal_md")
    if not jp.is_file():
        return "لسه ما اتسجلش دورات مراجعة في state/loop_journal.md."
    lines = jp.read_text(encoding="utf-8", errors="ignore").splitlines()
    return "\n".join(lines[-25:]) or "السجل فاضي."


def run_telegram_bot(root: str | pathlib.Path = ROOT) -> None:
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    token, owner_id = _load_bot_cfg(root_path)
    pid_path = root_path / "state" / "telegram_bot.pid"
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    if pid_path.is_file():
        old_raw = pid_path.read_text(encoding="utf-8", errors="ignore").strip()
        if old_raw.isdigit() and int(old_raw) != os.getpid():
            from engines.loop_reviewer import _is_pid_running
            if _is_pid_running(int(old_raw)):
                return
    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    vr = VisionRouter.from_project(root_path)
    print(f"[BOT] @Quotefromyour_bot live polling started (PID={os.getpid()}) | Ctrl+C to stop.", flush=True)
    offset = 0
    try:
        while True:
            try:
                updates = _tg_post(token, "getUpdates", {"offset": offset, "timeout": 25}, timeout=35)
                for upd in updates.get("result", []):
                    offset = int(upd["update_id"]) + 1
                    msg = upd.get("message") or {}
                    chat_id = int((msg.get("chat") or {}).get("id", 0) or 0)
                    if not chat_id:
                        continue

                    text = (msg.get("text") or "").strip()
                    caption = (msg.get("caption") or "").strip()
                    _tg_post(token, "sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=10)

                    if text in {"/start", "/help"}:
                        if owner_id > 0 and chat_id == owner_id:
                            reply = (
                                "أهلاً يا زيزو! لوحة تحكم المتجر شغّالة ومربوطة باللوب وذاكرة FTS5 🚀\n\n"
                                "أوامر المتابعة الخاصة بيك:\n"
                                "• /status — حالة تفريغ الشاتات والفويسات والصور دلوقتي\n"
                                "• /brain — إحصائيات عقل البوت والقاموس والمواضيع\n"
                                "• /loop — آخر ملخصات دورة المراجعة الذاتية\n"
                                "• /hitl — مراجعة طلبات الاعتماد المنتظرة (صح / غلط / راجع تاني)\n"
                                "• /calc <الكمية> — حساب الآلة الحاسبة للتحويلات\n"
                                "• /check_claim <نص/رقم> — فحص ربط الأرقام والتلاعب\n\n"
                                "أو ابعت أي رسالة عميل (بيع/شراء كوينز/حسابات/سنايب) أو فويس أو صورة إيصال عشان تختبر ذكاء الرد لايف!"
                            )
                        else:
                            p_cfg = persona_config(settings)
                            q_txt = "\n".join(p_cfg["onboarding_questions"])
                            cand_welcome = (
                                f"أهلاً بحضرتك في متجر {p_cfg['store_name']} ({p_cfg['handle']}) 👑\n"
                                "أنا تحت أمرك في بيع وشراء كوينز EA FC، الحسابات والتضمين (Full / Primary / Secondary)، "
                                "ومباريات FUT Champions وكروت الستور.\n\n"
                                "عشان نبدأ فوراً بدون أي تأخير، ابعتلي:\n"
                                f"{q_txt}"
                            )
                            chk = evaluate_reply_persona(cand_welcome, settings=settings, intent="welcome")
                            reply = (
                                cand_welcome
                                if chk["compliant"]
                                else f"نورتني مكانك {p_cfg['handle']} 👑\n{q_txt}"
                            )
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": reply[:4000]})
                        continue

                    cmd_head = (text.split() or [""])[0]
                    if cmd_head in {"/status", "/brain", "/loop", "/hitl", "/calc", "/check_claim"} and not (owner_id > 0 and chat_id == owner_id):
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": "⛔ الأمر ده مخصص لمالك المتجر فقط."})
                        continue
                    if text == "/status" and owner_id > 0 and chat_id == owner_id:
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": _format_owner_status(root_path)[:4000]})
                        continue
                    if text == "/brain" and owner_id > 0 and chat_id == owner_id:
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": _format_brain_status(root_path)[:4000]})
                        continue
                    if text == "/loop" and owner_id > 0 and chat_id == owner_id:
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": _format_loop_tail(root_path)[:4000]})
                        continue
                    if text == "/hitl" and owner_id > 0 and chat_id == owner_id:
                        from engines.gan_trainer import load_hitl_queue
                        hq = load_hitl_queue(root_path).get("items") or []
                        pend = [x for x in hq if x.get("status") == "pending_owner_approval"][-5:]
                        msg_h = "\n".join(f"• {x['review_id']}: {x['question'][:60]}" for x in pend) or "✅ لا توجد مراجعات معلقة الآن."
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": f"📋 طابور موافقة المالك:\n{msg_h}"[:4000]})
                        continue
                    if text.startswith("/calc") and owner_id > 0 and chat_id == owner_id:
                        from engines.pricing_calculator import calculate_payout
                        arg = text[5:].strip() or "1M"
                        cq = calculate_payout(root_path, amount_input=arg)
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🧮 الآلة الحاسبة ({arg}):\n{cq}"[:4000]})
                        continue
                    if text.startswith("/check_claim") and owner_id > 0 and chat_id == owner_id:
                        from engines.profile_dual_store import investigate_identity_claim
                        cl = text[12:].strip()
                        inv = investigate_identity_claim(root_path, text_claim=cl)
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🕵️ فحص التلاعب:\nالحكم: {inv['verdict']}\nالمؤشرات: {inv['risk_flags']}\nتطابقات: {inv['matched_profiles']}"[:4000]})
                        continue

                    if msg.get("voice"):
                        with tempfile.TemporaryDirectory() as tmpd:
                            vp = _tg_download_file(token, msg["voice"]["file_id"], pathlib.Path(tmpd) / "tg_voice.ogg")
                            from voice_transcriber.bridge_worker import process_voice_item_guarded
                            vres = process_voice_item_guarded(vp, allow_api_calls=True)
                        spoken = (vres.get("polished") or vres.get("raw") or "").strip()
                        if spoken:
                            safe_spoken, _ = sanitize_public_text(spoken, rules=active_public_rules(root_path))
                            ans = generate_smart_reply(root_path, user_id=chat_id, user_text=spoken, use_llm=True)
                            reply = f"🎧 اللي وصلني من الفويس:\n«{safe_spoken}»\n\n💬 الرد:\n{ans['reply']}"
                        else:
                            reply = "⚠️ تعذر تفريغ الفويس لحظياً؛ ابعتلي الرسالة كتابةً وهساعدك فوراً — #سنيورة_شهد 👑"
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": reply[:4000]})
                        print(f"[BOT] Voice reply sent to chat_id={chat_id}", flush=True)
                        continue

                    if msg.get("photo"):
                        best_photo = msg["photo"][-1]
                        with tempfile.TemporaryDirectory() as tmpd:
                            ip = _tg_download_file(token, best_photo["file_id"], pathlib.Path(tmpd) / "tg_photo.jpg")
                            q_img = caption or "افحصي هذه الصورة/الإيصال بدقة واستخرجي التفاصيل المفيدة للرد على العميل بالعامية المصرية الأنثوية بأسلوب سنيورة شهد."
                            v_ans = vr.analyze_image(ip, question=q_img)
                        if v_ans.get("status") == "done":
                            raw_v_txt = str(v_ans.get("text") or "").strip()
                            safe_v_txt, _ = sanitize_public_text(raw_v_txt, rules=active_public_rules(root_path))
                            cand_photo_reply = f"﮼تمام ✅ استلمت الصورة وده الملخص:\n{safe_v_txt}\n\n#سنيورة_شهد 👑"
                            p_chk = evaluate_reply_persona(cand_photo_reply, settings=settings, intent="photo_analysis")
                            reply = (
                                cand_photo_reply
                                if p_chk["compliant"]
                                else "﮼تمام ✅ استلمت الصورة وجاري مراجعة التفاصيل والرد عليك فوراً — نورتني مكانك #سنيورة_شهد 👑"
                            )
                        else:
                            reply = "⚠️ تعذر قراءة الصورة حالياً؛ ابعتلي التفاصيل كتابةً وهساعدك فوراً — #سنيورة_شهد 👑"
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": reply[:4000]})
                        print(f"[BOT] Photo reply ({v_ans.get('provider')}) sent to chat_id={chat_id}", flush=True)
                        continue

                    if text:
                        ans = generate_smart_reply(root_path, user_id=chat_id, user_text=text, use_llm=True)
                        _tg_post(token, "sendMessage", {"chat_id": chat_id, "text": ans["reply"][:4000]})
                        print(f"[BOT] Text reply ({ans.get('mode')}) sent to chat_id={chat_id}", flush=True)
            except Exception as exc:
                print(f"[BOT] Recovering error: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
                time.sleep(5)
    except KeyboardInterrupt:
        print("\n[BOT] Stopped safely by user (Ctrl+C).", flush=True)
    finally:
        try:
            if pid_path.is_file() and pid_path.read_text(encoding="utf-8", errors="ignore").strip() == str(os.getpid()):
                pid_path.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    run_telegram_bot(ROOT)

