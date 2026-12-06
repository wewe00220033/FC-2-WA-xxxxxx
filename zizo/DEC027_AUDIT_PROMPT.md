# 🔍 برومبت المراجعة المزدوجة الموحّد (كومِت تقفيل `T27-00b` + خطة `DEC-027` المنقّحة `v2`)

> **طريقة الاستخدام:** انسخ البرومبت داخل مربع الكود أدناه كاملاً وابعته للوكلاء الخارجيين (`OpenCode / Claude / Codex / DeepSeek` أو أي فريق مراجعة مستقل).

```text
أنت مراجع معماري ومهندس جودة وصاحب فحص جنائي صارم بالدليل (Strict Evidence-First Auditor & Anti-Regression Specialist).

رابط المستودع العام الرسمي على GitHub (`main`):
https://github.com/wewe00220033/FC-2-WA-xxxxxx

ملاحظات مرجعية حاسمة قبل البدء:
- اسم المستودع `FC-2-WA-xxxxxx` هو الاسم الفعلي للمستودع (وليس placeholder).
- كل الإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية داخل `archive/transcripts/*.md` تعود لحسابات قديمة مغلقة ومتوقفة تماماً وفق `config/settings.json`، بينما الأرقام القومية ومفاتيح API الحية والبيانات الشخصية الخاصة في `whatsapp_nicknames/likes/dislikes/preferences` وأسعار النقل التاريخية محجوبة عبر `guards/public_repo_sanitizer.py`.
- سياسة المالك الحالية: المستودع يبقى `Public` (`allow_public_business_prices: true`, `allow_public_margins: true` مع أولوية حجب أسعار النقل التاريخية), الـ 22,388 صورة مؤجلة وغير مرفوعة، وكود لوجن سيستم التاجر الخارجي (`engines/order_ops.py`) مؤجل ومعزول عمداً لحين دخول السوق، وبروفايلات تيليجرام الحية `tg_*` معزولة في `state/live_profiles/` والأسعار الحية في `state/pricing_live.json` (محجوبة في `.gitignore`)، وميزات `DEC-027` الجديدة (`sales_state_machine`, `workspaces/models`, `hybrid_rag`, `self_play`) ما زالت **مجمّدة التنفيذ (`0` سطر كود جديد)** — وما أُضيف بعد `6657230` (عبر `28db3da`, `82f78b4`, `db7190e`, وتقفيل `T27-00c` على `HEAD`) هو إغلاق كافة ملاحظات المراجعين ومراجعة EGM الباردة ومواءمة الوثائق (`5,265/5,265` منظم اكتمل).

=== المرحلة 1: القراءة الإلزامية بالترتيب (قبل كتابة كلمة حكم واحدة) ===
إذا كانت بيئة التنفيذ متاحة لديك، اعمل `git clone` نظيف للمستودع على `main` واذكر رقم الكومِت الذي فحصته (`git rev-parse HEAD` — مع التحقق بـ `git diff --stat 6657230..HEAD` من بقاء ميزات `DEC-027` مجمّدة `0` سطر كود). وإن لم تتوفر بيئة shell، صرّح بحدود القراءة الفعلية ولا تخمّن أي سطر لم تقرأه.
اقرأ الملفات التالية بالترتيب:
1. `zizo/CONVERSATION_QA.md` ثم `zizo/CONVERSATION__________QA.md` ثم أحدث أجزاء `zizo/qa_parts/` (خاصة `part_19`..`part_24`).
2. `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` و`zizo/ZIZO_MEMORY_360.json`.
3. `DECISIONS_HISTORY.md` (راجع خاصة `DEC-026` ومراجعتها `v2`), `OPEN_BACKLOG_360.md`, و`TOOLS_AUDIT_AND_TARGETS.md` (`64` أداة بعد دمج ترشيحات `OSS Scout`).
4. **`DEC-027_PROPOSED_PLAN.md`** (النسخة المنقحة `v3` بعد دمج كل ملاحظات المراجعين وكشّاف المصادر المفتوحة!).
5. الملفات المعدّلة في البوابة التمهيدية `T27-00` / `T27-00b` / `T27-00c`:
   - `engines/pricing_calculator.py` (`load_dialect_glossary`, `root=root` في `calculate_payout`, فصل `state/pricing_live.json` المحجوب عن قالب `config/pricing_live.json`)
   - `telegram_bot/simulator.py` (توريث الاتجاه عند التصحيح، حجب `PayPal`، إغلاق `"السعر 950"` و`USDT/EUR/GBP` و`photo_analysis` في `_llm_reply_respects_pricing`، تقييد الـ `wrap_untrusted` على `hist/profile/fts`، إعادة استخدام `VisionRouter`، وفصل رفض الأسعار عن الحظر الدائم)
   - `engines/profile_dual_store.py` + `guards/public_repo_sanitizer.py` (فصل `tg_*` في `state/live_profiles/` + فهرس `O(1)` SQLite `state/identity_index.db` + رفض `baseline_tampered` + توسيع `Tatweel/BiDi/1-6-7/3-4-3-4/.jsonl.zst/by_nickname` وجداول `Edition/PRIM/SEC/لي/💵` + توليد `privacy_salt`)
   - `guards/persona_guard.py` + `guards/integrity_guard.py` + `config/settings.json` (مهلة `persona_cooldown_sec` + كشف المتفرقة + فحص `tg_*` و`privacy_salt` و`.gitignore` الكامل)
   - `telegram_bot/smart_sales_bot.py` (`cmd_head` لأوامر `@BotName` + `/reset_providers` + `else` في `/set_pricing` + تحصين `caption` الصور بـ `wrap_untrusted` + `offset` دائم + قفل `msvcrt` واحترام `stale_turn`)
   - `engines/bot_brain_builder.py` + `engines/net_meter.py` + `engines/pipeline_orchestrator.py` + `engines/backfill_organizer.py` (`ai_organized_chats` بدون `LIMIT 40` + `canonical_jid` الحقيقي + قراءة `RO` في `net_meter` + منع `deadlock` و`refusal` في `vision_router`)

=== المرحلة 2: الاختبار الفعلي بالدليل (إذا توفرت بيئة التنفيذ) ===
شغّل الأوامر التالية بدون تعديل ملفات المشروع الحية وانقل نتائجها الفعلية كما ظهرت:
- `python -X utf8 -m unittest -v` (المتوقع تطابق العدد مع `pytest`: `74`)
- `python -X utf8 -m pytest -q`
- `python -X utf8 cli.py evals`
- `python -X utf8 cli.py verify --public-repo`
- `python -X utf8 cli.py tools-audit`
- تشغيل اختبار التوازي `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` **`35` مرة متتالية**.
(إذا لم تتوفر بيئة تشغيل، اكتب صراحة `[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]`).

=== المرحلة 3: المطلوب منك بالضبط ===
1. **تحقق إغلاق `T27-00..T27-00c` عبر الدليل والتنفيذ:** هل أُغلقت بالفعل كل الثغرات المرصودة في `8352d25` و`db7190e` (عزل `tg_*` و`state/pricing_live.json` في `.gitignore`، تحصين الصور وسياق الـ LLM بـ `wrap_untrusted`، ثغرة `"السعر 950"` و`USDT`، إبعاد رفض الأسعار عن الحظر الدائم، إصلاح `LIMIT 40` و`calculate_payout(root=root)` و`canonical_jid` و`O(1)` SQLite `identity_index.db` ورفض صور `Shelby`؟)
2. **الاعتماد النهائي لخطة `DEC-027_PROPOSED_PLAN.md` (`v3` المحدّثة):** هل أصبحت المرحلة 1 جاهزة للانطلاق الفوري (`GO`) فور حسم سؤال المالك (`BIZ-BUY-CLIENT`)؟

=== قواعد تنسيق الرد الإلزامية ===
- اكتب بالعامية المصرية الواضحة والمختصرة، وادعم كل حكم بدليل فعلي `(ملف:سطر)` أو ناتج أمر أو `[غير مؤكد لعدم التوفر]`.
- استخدم قوائم نقطية منظمة فقط — ممنوع استخدام جداول Markdown العادية (`| col |`).
- ممنوع التعديل على أي ملف حي داخل مستودع المالك أو اقتراح `Whisper` أو `PyTorch` أو `Baileys` / `whatsapp-web.js` أو ربط `order_ops.py` الآن.
```
