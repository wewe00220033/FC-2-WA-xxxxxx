# 🔍 برومبت المراجعة المزدوجة الموحّد (كومِت تقفيل `T27-00` حتى `82f78b4`+ + خطة `DEC-027` المنقّحة `v2`)

> **طريقة الاستخدام:** انسخ البرومبت داخل مربع الكود أدناه كاملاً وابعته للوكلاء الخارجيين (`OpenCode / Claude / Codex / DeepSeek` أو أي فريق مراجعة مستقل).

```text
أنت مراجع معماري ومهندس جودة وصاحب فحص جنائي صارم بالدليل (Strict Evidence-First Auditor & Anti-Regression Specialist).

رابط المستودع العام الرسمي على GitHub (`main`):
https://github.com/wewe00220033/FC-2-WA-xxxxxx

ملاحظات مرجعية حاسمة قبل البدء:
- اسم المستودع `FC-2-WA-xxxxxx` هو الاسم الفعلي للمستودع (وليس placeholder).
- كل الإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية داخل `archive/transcripts/*.md` تعود لحسابات قديمة مغلقة ومتوقفة تماماً وفق `config/settings.json`، بينما الأرقام القومية ومفاتيح API الحية والبيانات الشخصية الخاصة في `whatsapp_nicknames/likes/dislikes/preferences` وأسعار النقل التاريخية محجوبة عبر `guards/public_repo_sanitizer.py`.
- سياسة المالك الحالية: المستودع يبقى `Public` (`allow_public_business_prices: true`, `allow_public_margins: true` مع أولوية حجب أسعار النقل التاريخية), الـ 22,388 صورة مؤجلة وغير مرفوعة، وكود لوجن سيستم التاجر الخارجي (`engines/order_ops.py`) مؤجل ومعزول عمداً لحين دخول السوق (فلا تدرج ربطه كفجوة معطّلة)، وميزات `DEC-027` الجديدة (`sales_state_machine`, `workspaces/models`, `hybrid_rag`, `self_play`) ما زالت **مجمّدة التنفيذ (`0` سطر كود جديد)** — وما أُضيف بعد `6657230` (عبر `28db3da` و`82f78b4`+) هو فقط البوابة التمهيدية **`T27-00`** (إغلاق كل ملاحظات `DEC-026` وفحوصات الـ Dry-Run) وتنقيح خطة `DEC-027_PROPOSED_PLAN.md` (`v2`).

=== المرحلة 1: القراءة الإلزامية بالترتيب (قبل كتابة كلمة حكم واحدة) ===
إذا كانت بيئة التنفيذ متاحة لديك، اعمل `git clone` نظيف للمستودع على `main` واذكر رقم الكومِت الذي فحصته (`git rev-parse HEAD` — يجب أن يشمل `82f78b4` أو أحدث، مع التحقق بـ `git diff --stat 6657230..HEAD` من بقاء ميزات `DEC-027` مجمّدة). وإن لم تتوفر بيئة shell، صرّح بحدود القراءة الفعلية ولا تخمّن أي سطر لم تقرأه.
اقرأ الملفات التالية بالترتيب:
1. `zizo/CONVERSATION_QA.md` ثم `zizo/CONVERSATION__________QA.md` ثم أحدث أجزاء `zizo/qa_parts/` (خاصة `part_19`, `part_20`, `part_21`).
2. `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` و`zizo/ZIZO_MEMORY_360.json`.
3. `DECISIONS_HISTORY.md` (راجع خاصة `DEC-026` ومراجعتها `v2`), `OPEN_BACKLOG_360.md`, و`TOOLS_AUDIT_AND_TARGETS.md` (`59` أداة).
4. **`DEC-027_PROPOSED_PLAN.md`** (النسخة المنقحة `v2` بعد دمج ملاحظات المراجعين الـ 6 وتقليص المكتبات الثقيلة وإعادة ترتيب المراحل `Stages 1..4`).
5. الملفات المعدّلة في البوابة التمهيدية `T27-00` (`28db3da` و`82f78b4`):
   - `engines/pricing_calculator.py` (`load_dialect_glossary` المخزن بـ `mtime`, `parse_coin_amount_millions(..., prefer_latest=...)`)
   - `telegram_bot/simulator.py` (`prefer_latest` slots override + `is_slot_followup`، رفض `PayPal` و`pay pal` (بمسافة) ووسائل الدفع غير المدعومة بدون رجوع صامت لـ `vodafone_cash`، وإغلاق ثغرات `_llm_reply_respects_pricing` الـ Fail-Closed: `price_inquiry`, `all(...)`, `950 ج`, `"بس 400"`, وخصم `%`)
   - `engines/profile_dual_store.py` + `guards/public_repo_sanitizer.py` (صيغ الرقم القومي `7-7`/`4-4-6`/`8-6`/`3-4-7` والعربية الهندية والفارسية، `_strip_private_pref_pii` على `whatsapp_nicknames`/`likes`/`dislikes`/`preferences`، ترقيم المحادثات `start_seq_after`/`sync_all`، ودمج `merged_lids_json`) + `cli.py` (`--after-seq`, `--all`)
   - `guards/persona_guard.py` + `config/settings.json` (كشف `"ر و ب و ت"` و`"A.I"` و`"chatbot"` و`"موديل لغوي"` مع دمج الإعدادات بدل مسح الافتراضي)
   - `telegram_bot/smart_sales_bot.py` + `engines/gan_trainer.py` (`/calc 2M Telda/كاش/اتصالات كاش` مقابل رفض `/calc 2M pay pal`، تمرير ملاحظة المالك في `/hitl ... راجع تاني [ملاحظة]`، وIdempotency في `rerun_hitl_recheck` عند تكرار `راجع تاني` مرتين متتاليتين)
   - `engines/backfill_organizer.py` (`failed_by` lock، `work-stealing`، `exponential backoff + jitter`)
   - `tests/test_enterprise_suite.py` (`test_t27_00_slot_override_llm_guard_glossary_nid_pagination_and_persona`)

=== المرحلة 2: الاختبار الفعلي بالدليل (إذا توفرت بيئة التنفيذ) ===
شغّل الأوامر التالية بدون تعديل ملفات المشروع الحية وانقل نتائجها الفعلية كما ظهرت:
- `python -X utf8 -m unittest -v` (المتوقع تطابق العدد مع `pytest`: `72`)
- `python -X utf8 -m pytest -q`
- `python -X utf8 cli.py evals`
- `python -X utf8 cli.py verify --public-repo`
- `python -X utf8 cli.py tools-audit`
- تشغيل اختبار التوازي `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` عدة مرات متتالية (`10..20` مرة).
(إذا لم تتوفر بيئة تشغيل، اكتب صراحة `[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]`).

=== المرحلة 3: المطلوب منك بالضبط ===
1. **تحقق إغلاق `T27-00` (`28db3da` + `82f78b4`) عبر الدليل والتنفيذ:** هل أُغلقت بالفعل كل فجوات `DEC-026` عند `6657230` (تجمّد الكمية القديمة، حارس السعر بعد الـ LLM على كل الحالات بما فيها `"بس 400"` و`"950 ج"` و`price_inquiry`، تشغيل `dialect_glossary.json` حيّاً، رفض `PayPal / pay pal` في الشات وفي `/calc` مقابل تحويل `Telda / اتصالات كاش` لـ `other_wallets` و`كاش` لـ `vodafone_cash`، الرقم القومي `7-7`/`4-4-6`/`8-6` والفارسي والهندي وتطهير PII في `whatsapp_nicknames/likes/dislikes`، إيديمبوتينسي `/hitl ... راجع تاني` مرتين، وترقيم `sync_dual_profiles_from_db`) بدون أي ارتداد؟
2. **التدقيق النهائي على `DEC-027_PROPOSED_PLAN.md` (`v2`):** هل الترتيب المعدّل (`Stage 1` Golden Set + Guardrail + FSM على مساحة واحدة بوضع ظل ← `Stage 2` القالب المعزول والسباق ← `Stage 3` Hybrid RAG + Bitemporal SQLite + Self-Play بعد الطابور) وتقليص الاعتماديات (`Zero NeMo / Graphiti / LightRAG bloat`) أزال كل التضخيم والتعارضات؟ وهل بقيت أي فجوة فعلية قبل إعطاء **`GO`** لبدء تنفيذ المرحلة 1 من `DEC-027`؟

=== قواعد تنسيق الرد الإلزامية ===
- اكتب بالعامية المصرية الواضحة والمختصرة، وادعم كل حكم بدليل فعلي `(ملف:سطر)` أو ناتج أمر أو `[غير مؤكد لعدم التوفر]`.
- استخدم قوائم نقطية منظمة فقط — ممنوع استخدام جداول Markdown العادية (`| col |`).
- ممنوع التعديل على أي ملف حي داخل مستودع المالك أو اقتراح `Whisper` أو `PyTorch` أو `Baileys` / `whatsapp-web.js` أو ربط `order_ops.py` الآن.
```
