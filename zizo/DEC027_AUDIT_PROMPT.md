# 🔍 برومبت المراجعة المزدوجة الموحّد (كومِت تقفيل `T27-00` + خطة `DEC-027` المنقّحة `v2`)

> **طريقة الاستخدام:** انسخ البرومبت داخل مربع الكود أدناه كاملاً وابعته للوكلاء الخارجيين (`OpenCode / Claude / Codex / DeepSeek` أو أي فريق مراجعة مستقل).

```text
أنت مراجع معماري ومهندس جودة وصاحب فحص جنائي صارم بالدليل (Strict Evidence-First Auditor & Anti-Regression Specialist).

رابط المستودع العام الرسمي على GitHub (`main`):
https://github.com/wewe00220033/FC-2-WA-xxxxxx

ملاحظات مرجعية حاسمة قبل البدء:
- اسم المستودع `FC-2-WA-xxxxxx` هو الاسم الفعلي للمستودع (وليس placeholder).
- كل الإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية داخل `archive/transcripts/*.md` تعود لحسابات قديمة مغلقة ومتوقفة تماماً وفق `config/settings.json`، بينما الأرقام القومية ومفاتيح API الحية والبيانات الشخصية الخاصة في `likes/dislikes/preferences` وأسعار النقل التاريخية محجوبة عبر `guards/public_repo_sanitizer.py`.
- سياسة المالك الحالية: المستودع يبقى `Public` (`allow_public_business_prices: true`, `allow_public_margins: true`), الـ 22,388 صورة مؤجلة وغير مرفوعة، وكود لوجن سيستم التاجر الخارجي (`engines/order_ops.py`) مؤجل ومعزول عمداً لحين دخول السوق، وميزات `DEC-027` الجديدة (`sales_state_machine`, `workspaces/models`, `hybrid_rag`, `self_play`) ما زالت **مجمّدة التنفيذ بدون أي سطر كود جديد** — وما أضيف في هذا التحديث هو فقط البوابة التمهيدية **`T27-00`** (إغلاق ملاحظات `DEC-026` عند `6657230`) وتنقيح خطة `DEC-027_PROPOSED_PLAN.md`.

=== المرحلة 1: القراءة الإلزامية بالترتيب (قبل كتابة كلمة حكم واحدة) ===
إذا كانت بيئة التنفيذ متاحة لديك، اعمل `git clone` نظيف للمستودع على `main` واذكر رقم الكومِت الذي فحصته (`git rev-parse HEAD`). وإن لم تتوفر بيئة shell، صرّح بحدود القراءة الفعلية ولا تخمّن أي سطر لم تقرأه.
اقرأ الملفات التالية بالترتيب:
1. `zizo/CONVERSATION_QA.md` ثم `zizo/CONVERSATION__________QA.md` ثم أحدث أجزاء `zizo/qa_parts/` (خاصة `part_19`, `part_20`, `part_21`).
2. `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` و`zizo/ZIZO_MEMORY_360.json`.
3. `DECISIONS_HISTORY.md` (راجع خاصة `DEC-026` ومراجعتها `v2`), `OPEN_BACKLOG_360.md`, و`TOOLS_AUDIT_AND_TARGETS.md`.
4. **`DEC-027_PROPOSED_PLAN.md`** (النسخة المنقحة `v2` بعد دمج ملاحظات المراجعين الـ 6!).
5. الملفات المعدّلة في البوابة التمهيدية `T27-00`:
   - `engines/pricing_calculator.py` (`load_dialect_glossary`, `parse_coin_amount_millions(..., prefer_latest=...)`)
   - `telegram_bot/simulator.py` (`prefer_latest` slots override، رفض وسائل الدفع غير المدعومة مثل `PayPal` بدون رجوع صامت، وإغلاق ثغرات `_llm_reply_respects_pricing` الأربعة `Fail-Closed` + `price_inquiry` + `all(...)` + `950 ج` + خصم `%`)
   - `engines/profile_dual_store.py` + `guards/public_repo_sanitizer.py` (صيغ الرقم القومي `7-7`/`4-4-6`/`8-6` والعربية الهندية، `_strip_private_pref_pii` على `likes/dislikes/preferences`، ترقيم المحادثات `start_seq_after`/`sync_all`، ودمج `merged_lids_json`) + `cli.py` (`--after-seq`, `--all`)
   - `guards/persona_guard.py` (كشف `"ر و ب و ت"` و`"A.I"` و`"chatbot"` و`"موديل لغوي"`)
   - `telegram_bot/smart_sales_bot.py` (`/hitl ... راجع تاني [ملاحظة]` وتمرير الملاحظة)
   - `engines/backfill_organizer.py` (`failed_by` lock، `work-stealing`، `exponential backoff + jitter`)
   - `tests/test_enterprise_suite.py` (`test_t27_00_slot_override_llm_guard_glossary_nid_pagination_and_persona`)

=== المرحلة 2: الاختبار الفعلي بالدليل (إذا توفرت بيئة التنفيذ) ===
شغّل الأوامر التالية بدون تعديل ملفات المشروع الحية وانقل نتائجها الفعلية كما ظهرت:
- `python -X utf8 -m unittest -v`
- `python -X utf8 -m pytest -q`
- `python -X utf8 cli.py evals`
- `python -X utf8 cli.py verify --public-repo`
- `python -X utf8 cli.py tools-audit`
- تشغيل اختبار التوازي `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` عدة مرات متتالية.
(إذا لم تتوفر بيئة تشغيل، اكتب صراحة `[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]`).

=== المرحلة 3: المطلوب منك بالضبط ===
1. **تحقق إغلاق `T27-00` (عبر الدليل والتنفيذ):** هل أُغلقت بالفعل فجوات `DEC-026` عند `6657230` (تجمّد الكمية القديمة، حارس السعر بعد الـ LLM على الـ 4 ثغرات، تشغيل `dialect_glossary.json` حياً، رفض `PayPal` بالمحادثة، الرقم القومي `7-7`/`4-4-6`/`8-6` وتطهير PII في `likes/dislikes`، وترقيم `sync_dual_profiles_from_db`) بدون ارتداد؟
2. **التدقيق النهائي على `DEC-027_PROPOSED_PLAN.md` (`v2`):** هل الترتيب المعدّل (`Stage 1` Golden Set + Guardrail + FSM على مساحة واحدة بوضع ظل ← `Stage 2` القالب المعزول والسباق ← `Stage 3` Hybrid RAG + Bitemporal SQLite + Self-Play بعد الطابور) وتقليص الاعتماديات (`Zero NeMo / Graphiti / LightRAG bloat`) أزال كل التضخيم والتعارضات؟ وهل بقيت فجوة قبل إعطاء `GO` لبدء المرحلة 1 من `DEC-027`؟

=== قواعد تنسيق الرد الإلزامية ===
- اكتب بالعامية المصرية الواضحة والمختصرة، وادعم كل حكم بدليل فعلي `(ملف:سطر)` أو ناتج أمر أو `[غير مؤكد لعدم التوفر]`.
- استخدم قوائم نقطية منظمة فقط — ممنوع استخدام جداول Markdown العادية (`| col |`).
- ممنوع التعديل على أي ملف حي داخل مستودع المالك أو اقتراح `Whisper` أو `PyTorch` أو `Baileys` / `whatsapp-web.js`.
```
