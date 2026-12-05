# 🔍 برومبت المراجعة المزدوجة الموحّد (كومِت تقفيل `T27-00b` + خطة `DEC-027` المنقّحة `v2`)

> **طريقة الاستخدام:** انسخ البرومبت داخل مربع الكود أدناه كاملاً وابعته للوكلاء الخارجيين (`OpenCode / Claude / Codex / DeepSeek` أو أي فريق مراجعة مستقل).

```text
أنت مراجع معماري ومهندس جودة وصاحب فحص جنائي صارم بالدليل (Strict Evidence-First Auditor & Anti-Regression Specialist).

رابط المستودع العام الرسمي على GitHub (`main`):
https://github.com/wewe00220033/FC-2-WA-xxxxxx

ملاحظات مرجعية حاسمة قبل البدء:
- اسم المستودع `FC-2-WA-xxxxxx` هو الاسم الفعلي للمستودع (وليس placeholder).
- كل الإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية داخل `archive/transcripts/*.md` تعود لحسابات قديمة مغلقة ومتوقفة تماماً وفق `config/settings.json`، بينما الأرقام القومية ومفاتيح API الحية والبيانات الشخصية الخاصة في `whatsapp_nicknames/likes/dislikes/preferences` وأسعار النقل التاريخية محجوبة عبر `guards/public_repo_sanitizer.py`.
- سياسة المالك الحالية: المستودع يبقى `Public` (`allow_public_business_prices: true`, `allow_public_margins: true` مع أولوية حجب أسعار النقل التاريخية), الـ 22,388 صورة مؤجلة وغير مرفوعة، وكود لوجن سيستم التاجر الخارجي (`engines/order_ops.py`) مؤجل ومعزول عمداً لحين دخول السوق (فلا تدرج ربطه كفجوة معطّلة)، وميزات `DEC-027` الجديدة (`sales_state_machine`, `workspaces/models`, `hybrid_rag`, `self_play`) ما زالت **مجمّدة التنفيذ (`0` سطر كود جديد)** — وما أُضيف بعد `6657230` (عبر `28db3da`, `82f78b4`, وتقفيل `T27-00b` على `HEAD`) هو فقط إغلاق كل ملاحظات المراجعين ومختبرات الـ Dry-Run على `T27-00` وتنقيح خطة `DEC-027_PROPOSED_PLAN.md` (`v2`).

=== المرحلة 1: القراءة الإلزامية بالترتيب (قبل كتابة كلمة حكم واحدة) ===
إذا كانت بيئة التنفيذ متاحة لديك، اعمل `git clone` نظيف للمستودع على `main` واذكر رقم الكومِت الذي فحصته (`git rev-parse HEAD` — مع التحقق بـ `git diff --stat 6657230..HEAD` من بقاء ميزات `DEC-027` مجمّدة `0` سطر كود). وإن لم تتوفر بيئة shell، صرّح بحدود القراءة الفعلية ولا تخمّن أي سطر لم تقرأه.
اقرأ الملفات التالية بالترتيب:
1. `zizo/CONVERSATION_QA.md` ثم `zizo/CONVERSATION__________QA.md` ثم أحدث أجزاء `zizo/qa_parts/` (خاصة `part_19`, `part_20`, `part_21`).
2. `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` و`zizo/ZIZO_MEMORY_360.json`.
3. `DECISIONS_HISTORY.md` (راجع خاصة `DEC-026` ومراجعتها `v2`), `OPEN_BACKLOG_360.md`, و`TOOLS_AUDIT_AND_TARGETS.md` (`59` أداة).
4. **`DEC-027_PROPOSED_PLAN.md`** (النسخة المنقحة `v2` بعد دمج كل ملاحظات المراجعين الـ 8!).
5. الملفات المعدّلة في البوابة التمهيدية `T27-00` / `T27-00b`:
   - `engines/pricing_calculator.py` (`load_dialect_glossary`, `3 مليون و ربع`, `"مليون"` المنفردة مع `prefer_latest=True`)
   - `telegram_bot/simulator.py` (توريث اتجاه البيع/الشراء عند التصحيح مثل `"عايز أبيع 2M"` ← `"خليها 1M كوينز"`, حجب LLM عن الوسائل المرفوضة `PayPal / pay pal`, وإغلاق ثغرات `_llm_reply_respects_pricing` كاملة: `price_inquiry`, `all(...)`, تقييد الشريحة والاتجاه النشط، مسح الأرقام العائمة، وفصل ضريبة/رسوم `EA 5%` عن الخصم الترويجي غير المعتمد)
   - `engines/profile_dual_store.py` + `guards/public_repo_sanitizer.py` (دعم صيغ `7-7`/`4-4-6`/`8-6` والفواصل `.` و`/` والمحارف الخفية `BiDi / zero-width` والفارسية والهندية، توليد `privacy_salt` تلقائياً بـ `HMAC-SHA256` في `config/local_paths.json`, `_strip_private_pref_pii` على `whatsapp_nicknames/likes/dislikes/preferences`, ترقيم `start_seq_after`/`sync_all`, ودعم صيغتي `merged_lids_json`: `dict` و`list`)
   - `guards/persona_guard.py` + `config/settings.json` (كشف `"ر و ب و ت"` و`"بـ وت"` و`"A.I / a i / R.O.B.O.T / بووت / برنامج كمبيوتر / نظام آلي / GPT / LLM / chatbot / موديل لغوي"` مع الدمج)
   - `telegram_bot/smart_sales_bot.py` + `engines/gan_trainer.py` (`/calc Telda/كاش/اتصالات كاش/pay pal`, وIdempotency لـ `/hitl ... راجع تاني`)
   - `engines/backfill_organizer.py` (`work-stealing startup grace` ضد سباق البداية على الدفعات الصغيرة + قفل `failed_by` + تأخير الدفعات `15..120s + jitter`)
   - `tests/test_enterprise_suite.py` (`test_t27_00_slot_override_llm_guard_glossary_nid_pagination_and_persona`)

=== المرحلة 2: الاختبار الفعلي بالدليل (إذا توفرت بيئة التنفيذ) ===
شغّل الأوامر التالية بدون تعديل ملفات المشروع الحية وانقل نتائجها الفعلية كما ظهرت:
- `python -X utf8 -m unittest -v` (المتوقع تطابق العدد مع `pytest`: `72`)
- `python -X utf8 -m pytest -q`
- `python -X utf8 cli.py evals`
- `python -X utf8 cli.py verify --public-repo`
- `python -X utf8 cli.py tools-audit`
- تشغيل اختبار التوازي `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` **`35` مرة متتالية**.
(إذا لم تتوفر بيئة تشغيل، اكتب صراحة `[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]`).

=== المرحلة 3: المطلوب منك بالضبط ===
1. **تحقق إغلاق `T27-00` / `T27-00b` عبر الدليل والتنفيذ:** هل أُغلقت بالفعل كل الثغرات والحواف المرصودة في `8352d25` (اتجاه الصفقة في التصحيح، حارس السعر بعد الـ LLM على الأرقام غير المسبوقة وشرائح الجدول وضريبة `5%`, `privacy_salt` التلقائي + الرقم القومي بالنقاط والشرطة والـ `BiDi`, صيغة `merged_lids_json` كـ `dict`، وكفاءة `work-stealing` على `35/35` تشغيل توازي بدون أي ارتداد)؟
2. **الاعتماد النهائي لخطة `DEC-027_PROPOSED_PLAN.md` (`v2`):** هل أصبحت المرحلة 1 جاهزة للانطلاق الفوري (`GO`) فور حسم سؤال المالك (`BIZ-BUY-CLIENT`)؟

=== قواعد تنسيق الرد الإلزامية ===
- اكتب بالعامية المصرية الواضحة والمختصرة، وادعم كل حكم بدليل فعلي `(ملف:سطر)` أو ناتج أمر أو `[غير مؤكد لعدم التوفر]`.
- استخدم قوائم نقطية منظمة فقط — ممنوع استخدام جداول Markdown العادية (`| col |`).
- ممنوع التعديل على أي ملف حي داخل مستودع المالك أو اقتراح `Whisper` أو `PyTorch` أو `Baileys` / `whatsapp-web.js` أو ربط `order_ops.py` الآن.
```
