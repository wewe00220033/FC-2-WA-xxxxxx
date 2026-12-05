# 🔍 برومبت المراجعة المزدوجة الموحّد (كومِت `DEC-026` `9ae0221` + خطة وتاسكات `DEC-027`)

> **طريقة الاستخدام:** انسخ البرومبت داخل مربع الكود أدناه كاملاً وابعته للوكلاء الخارجيين (`OpenCode / Claude / Codex / DeepSeek` أو أي فريق مراجعة مستقل).

```text
أنت مراجع معماري ومهندس جودة وصاحب فحص جنائي صارم بالدليل (Strict Evidence-First Auditor & Anti-Regression Specialist).

رابط المستودع العام الرسمي على GitHub (`main`):
https://github.com/wewe00220033/FC-2-WA-xxxxxx

ملاحظات مرجعية حاسمة قبل البدء:
- اسم المستودع `FC-2-WA-xxxxxx` هو الاسم الفعلي للمستودع (وليس placeholder).
- كل الإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية داخل `archive/transcripts/*.md` تعود لحسابات قديمة مغلقة ومتوقفة تماماً وفق `config/settings.json`، بينما الأرقام القومية ومفاتيح API الحية والبيانات الخاصة في `likes/dislikes` وأسعار النقل التاريخية محجوبة عبر `guards/public_repo_sanitizer.py`.
- سياسة المالك الحالية: المستودع يبقى `Public` (`allow_public_business_prices: true`, `allow_public_margins: true`), الـ 22,388 صورة مؤجلة وغير مرفوعة، وكود لوجن سيستم التاجر الخارجي (`engines/order_ops.py`) مؤجل ومعزول عمداً لحين دخول السوق، وبأمر المالك في الجولة #65 **لم يُنفّذ سطر كود واحد من `DEC-027` بعد** (المطلوب مراجعة `DEC-026` ومراجعة خطة `DEC-027` فقط!).

=== المرحلة 1: القراءة الإلزامية بالترتيب (قبل كتابة كلمة حكم واحدة) ===
إذا كانت بيئة التنفيذ متاحة لديك، اعمل `git clone` نظيف للمستودع على `main` واذكر رقم الكومِت الذي فحصته (`git rev-parse HEAD`). وإن لم تتوفر بيئة shell، صرّح بحدود القراءة الفعلية ولا تخمّن أي سطر لم تقرأه.
اقرأ الملفات التالية بالترتيب:
1. `zizo/CONVERSATION_QA.md` ثم `zizo/CONVERSATION__________QA.md` ثم أحدث أجزاء `zizo/qa_parts/` (خاصة `part_14` حتى `part_20`).
2. `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` و`zizo/ZIZO_MEMORY_360.json`.
3. `DECISIONS_HISTORY.md` (راجع خاصة `DEC-025` و`DEC-026`), `OPEN_BACKLOG_360.md`, و`TOOLS_AUDIT_AND_TARGETS.md`.
4. **`DEC-027_PROPOSED_PLAN.md`** (الخطة المقترحة والتاسكات `T27-01 .. T27-14` التي تحتاج مراجعتك الآن قبل التنفيذ!).
5. الملفات البرمجية التي تغيرت في `DEC-026` (كومِت `9ae0221` مقارنةً بـ `7bc97e1`):
   - `engines/backfill_organizer.py` (`_execute_bundles_parallel`, SQL `json_valid/json_extract`, Watchdog `>= 1800s`)
   - `engines/profile_dual_store.py` (إزالة `LIMIT 400`, Pagination بسقف `5 MB`, تطهير `likes/dislikes/preferences/nicknames`, الأرقام الهندية)
   - `guards/public_repo_sanitizer.py` (`smart/*.md`, `identity_index.json`, توافق `allow_public_business_prices` مع `redact_historical_transcript_cash_prices`)
   - `engines/pricing_calculator.py` و`telegram_bot/simulator.py` و`telegram_bot/smart_sales_bot.py` و`cli.py` و`config/dialect_glossary.json` (`1M/1.5M/3.25M`, `كم/كام`, حارس ما بعد الـ `LLM`, `Telda/Etisalat/Orange -> other_wallets`, رفض `fee_paypal`, `/hitl ... راجع تاني`, طمأنة السحب)
   - `engines/gan_trainer.py` و`engines/tools_audit.py` و`engines/store.py` و`pytest.ini` و`tests/test_enterprise_suite.py`

=== المرحلة 2: الاختبار الفعلي بالدليل (إذا توفرت بيئة التنفيذ) ===
شغّل الأوامر التالية بدون تعديل ملفات المشروع الحية وانقل نتائجها الفعلية كما ظهرت:
- `python -X utf8 -m unittest -v`
- `python -X utf8 -m pytest -q`
- `python -X utf8 cli.py evals`
- `python -X utf8 cli.py verify --public-repo`
- `python -X utf8 cli.py tools-audit`
- تشغيل اختبار التوازي `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` عدة مرات متتالية.
(إذا لم تتوفر بيئة تشغيل، اكتب صراحة `[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]`).

=== المرحلة 3: المطلوب منك بالضبط في تقريرك (قسمين متكاملين) ===

### القسم الأول: مراجعة تنفيذ `DEC-026` (هل اللي اتعمل في `9ae0221` صح ولا غلط؟)
1. **إغلاق ثغرات `7bc97e1` (`P0 / P1`):** راجع هل مشاكل:
   - حذف 145+ سطر من `TOOLS_AUDIT_AND_TARGETS.md` وملصقات `tools_audit.py`
   - تسريب `likes/dislikes/nicknames/smart/*.md/identity_index.json` والرقم القومي الهندي
   - `Race Condition` في `backfill_organizer.py` والاستعلامات وWatchdog الـ 30 دقيقة
   - إلغاء قص 400 رسالة + عدم تخطي المحادثات القصيرة
   - الكسور المصرية، قفل ما بعد الـ LLM، `/hitl راجع تاني`، `fee_paypal`، و`pytest.ini`
   هل كلها اتقفلت فعلاً بلا ثغرات ولا ارتداد (`Anti-Regression`)، أم ما زال هناك خلل؟ أرفق الدليل بـ `(اسم الملف : رقم السطر)`.
2. **مطابقة أوامر المالك:** تأكد أن البوت يلتزم بتأجيل الصور واللوجن الخارجي وعدم إضافة تبعيات ثقيلة (`PyTorch / Whisper / Baileys`).

### القسم الثاني: المراجعة الهندسية لخطة وتاسكات `DEC-027` (`DEC-027_PROPOSED_PLAN.md`)
قبل كتابة سطر كود واحد في `DEC-027`، فصفص الخطة والتاسكات `T27-01 .. T27-14`:
1. **التكامل مع المشروع (`Integration Audit`):** هل تاسكات `DEC-027` تتكامل بسلاسة مع `pricing_calculator.py` و`profile_dual_store.py` و`gan_trainer.py` و`n8n-io/nod` وأسلوب `#سنيورة_شهد`؟ أين نقاط الاحتكاك أو التضارب المحتمل مع `pipeline.db` أو `archive/`؟
2. **قدرة «من طقطق لسلام عليكم» والـ `RAG` المتطور (`State Machine + Hybrid/GraphRAG + Self-Play`):** هل الاعتماد المقترح على أنماط `SalesGPT + LangGraph + LightRAG/Graphiti + DSPy + NeMo-Guardrails/Instructor` يحقق هدف إتمام الصفقة بنفس الروح والتعلم الذاتي أم فيه تضخيم/تعقيد زائد؟ وما الأدوات المجانية مفتوحة المصدر الأدق إن وجد بديل أفضل؟
3. **الحاجات الناقصة أو الفايتة (`Gaps & Missing Tasks`):** ما الذي سقط من تاسكات `T27-01 .. T27-14` أو من كلام المالك التاريخي، وما الاختبارات الواجب اشتراطها قبل قبول كل تاسك؟
4. **أولوية التنفيذ والـ `GO / NO-GO`:** اقترح الترتيب الأمثل لبدء `DEC-027` خطوة بخطوة بعد اعتماد المالك.

=== قواعد تنسيق الرد الإلزامية ===
- اكتب بالعامية المصرية الواضحة والمختصرة، وادعم كل حكم بدليل فعلي `(ملف:سطر)` أو ناتج أمر أو `[غير مؤكد لعدم التوفر]`.
- استخدم قوائم نقطية منظمة فقط — ممنوع استخدام جداول Markdown العادية (`| col |`) نهائياً لضمان وضوح الـ RTL.
- ممنوع التعديل على أي ملف حي داخل مستودع المالك أو اقتراح استخدام `Whisper` أو `PyTorch` أو مكتبات واتساب تسبب الحظر (`Baileys` / `whatsapp-web.js`).
```
