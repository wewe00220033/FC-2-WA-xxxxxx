# 📜 سجل «رايح جاي» الحرفي — الجزء `21A/21` (الجولة `#66` — النصف الأول)

> استخراج حرفي كامل 100% من [`CONVERSATION_QA.md`](../../CONVERSATION_QA.md) مقسّم بأقل من 220 KB لسهولة القراءة.

---
## جولة #66 — `2026-12-05T12:55:00+02:00` (voice+chat+gist) | طول السؤال: `236477` حرف | طول الرد: `1445` حرف

### 🎙️ كلام / سؤال زيزو ومرفق Gist (القسم 1/2):
نفذ
شوف رابط
"https://gist.github.com/wewe00220033/9ab315822d8a0268c2ab5676006f45e0"
https://gist.github.com/wewe00220033/9ab315822d8a0268c2ab5676006f45e0

نفذ 

### الملخص التنفيذي ونتائج التحقق الرسمي على `6657230`

- **النسخة المفحوصة:** فرع `main` عند `665723022347354b2bb915122130992dbc1ae6a7` (تشمل تنفيذ `DEC-026` في `9ae0221` + خطة `DEC-027_PROPOSED_PLAN.md` المجمدة في `6657230`).
- **التحقق من تجميد `DEC-027`:** أمر `git diff 9ae0221..6657230` أثبت إن التعديلات بعد `9ae0221` هي توثيق وكتالوج وخطة فقط (`16` ملف docs/catalog/memory)، و**صفر كود تنفيذي** لـ `DEC-027` — التزام كامل بأمر المالك في الجولة #65.
- **حالة المستودع بعد الفحص:** `git status --short` فارغ تماماً (فحص Read-Only بالكامل، وكل الـ Dry-Runs نُفذت في `/tmp`).
- **نتائج أوامر التحقق الـ 6 (مخرجات خام فعلية):**
  - `python3 -X utf8 -m unittest -v` → `Ran 71 tests in 5.345s` — `OK (skipped=1)` (تخطي `test_persistent_daemon_reuses_live_onnx_across_two_real_waves` طبيعي على Linux لأنه خاص بـ `py -3.12` على Windows).
  - `python3 -X utf8 -m pytest -q` → `70 passed, 1 skipped in 5.35s` (تم حل تداخل `voice_transcriber` عبر `pytest.ini`).
  - `python3 -X utf8 cli.py evals` → `ok: true` (`15` glossary negatives، `10` prompt injections، `29` bot intents، `bitemporal_and_lint_ok: true`).
  - `python3 -X utf8 cli.py verify --public-repo` → `ok: true`، `error_count: 0`، `errors: []`.
  - `python3 -X utf8 cli.py tools-audit` → `ok: true`، إجمالي `59` أداة (`adopted: 15, partial: 6, target: 28, deferred: 5, benchmark: 5`، `stale: []`).
  - تشغيل `test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` **5 مرات متتالية** → `5/5 OK` (`0.09s–0.10s` لكل تشغيل).

---

### القسم الأول: مراجعة تنفيذ `DEC-026` (كوميت `9ae0221`)

#### 1) قائمة إغلاق ملاحظات `7bc97e1` (P0 / P1)

- **`TOOLS_AUDIT_AND_TARGETS.md` وحماية `tools_audit.py` — [مغلق بالكامل ✅]:**
  - تم استرجاع الملف بالكامل (`223` سطر بدلاً من `78`) وإضافة الأقسام `8–10` بـ `59` أداة موثقة (`TOOLS_AUDIT_AND_TARGETS.md:1-223` و`state/tools_catalog.json`).
  - تم تثبيت الـ markers `AUTO_START` / `AUTO_END` على أسطر مستقلة `(?m)^...$` ومنع تكرار الـ markers أو تقليص الملف بشكل تدميري (`engines/tools_audit.py:188-206`).

- **تسريبات `profile_dual_store.py` و`public_repo_sanitizer.py` والأرقام العربية الهندية — [مغلق بنسبة ~95% ✅ مع فجوة صغيرة P2]:**
  - تمت تصفية الأسرار الصلبة في `canonical_jid` و`whatsapp_nicknames` و`governorate` و`preferences` و`likes` و`dislikes` و`summary_ar` (`engines/profile_dual_store.py:295-331`).
  - تم فحص `archive/profiles/smart/*.json` و`smart/*.md` و`identity_index.json` داخل `guards/public_repo_sanitizer.py:379-415`.
  - تم دعم الرقم القومي بالأرقام الهندية (`٢٩٩٠٥٠٥٢٣٤٥٦٧٨`) وبالشرط (`299-0505-2345678`) (`engines/profile_dual_store.py:18-24,60,210,567` و`guards/public_repo_sanitizer.py:103`)، وأثبت الـ Dry-Run في `/tmp` إن `compare_profiles` ربط الحسابين بنفس الـ hash `nid_62f6737a39148885` و`sanitize_public_archive_files` رجّع `0` findings.
  - تم إزالة تعارض قاعدة أسعار الكاش التاريخية بإضافة مفتاح `redact_historical_transcript_cash_prices: true` في `config/settings.json:185` وربطه في `guards/public_repo_sanitizer.py:200-207`.
  - **ملاحظة P2 متبقية:** صيغة الرقم القومي المقسومة 7-7 بمسافة (`2990505 2345678` — شائعة جداً في مصر) لا زالت لا تطابق الـ regex؛ أثبت الـ Dry-Run إن `sanitize_public_text("رقمي 2990505 2345678", {"national_id"})` أرجعها بدون إخفاء.

- **إلغاء سقف الـ 400 رسالة في `profile_dual_store.py` وعدم تجاهل الشاتات القصيرة — [مغلق مع ملاحظة P2]:**
  - أُزيل `LIMIT 400` واستُبدل بـ pagination (`_id > last_id` على دفعات `2000`) بسقف `max_entity_file_bytes` (`5 MB` ناقص `64 KB`) (`engines/profile_dual_store.py:761-785`).
  - تم تأكيد عدم وجود أي فلتر يسقط الشاتات القصيرة في `backfill_organizer.py:184-190` (`raw_count > 0` فقط).
  - **ملاحظة P2:** لو شات VIP ضخم تعدى `5 MB`، الـ pagination بـ `ORDER BY _id ASC` بيحتفظ بالرسائل **الأقدم** ويقص **الأحدث** (`truncated_by_size = True`)؛ الأصح في ملفات > `5 MB` إما تقسيم `File-1` لأجزاء (`part_001.json` زي `qa_parts`) أو قراءة الأحدث أولاً لصالح `File-2` (الذكاء والتفضيلات الحالية).

- **`backfill_organizer.py` (`Race Condition`، `json_valid`، `Watchdog >= 1800s`) — [مغلق عملياً ✅ مع ملاحظتي P2]:**
  - استُبدل `NOT LIKE` بـ `json_valid(meta_json) = 1 AND json_extract(meta_json, '$.status') = 'done'` (`engines/backfill_organizer.py:206-207,244-246`) مع حراسة `isinstance(meta, dict)` (`L280-285`).
  - أُعيدت كتابة `_execute_bundles_parallel` بـ Round-Robin لكل مسار (`doko` / `shelby`) مع `threading.Condition` (`L392-513`) واجتاز 5 تشغيلات متتالية بدون أي تداخل.
  - تم تفعيل `Watchdog` حقيقي في خيط مستقل يراقب التجمّد `>= 1800s` ويرسل تنبيه تليجرام واحد مع `stop_watchdog.set()` في `finally` (`L748-856, 982-986`).
  - **ملاحظتان P2:**
    - في `_execute_bundles_parallel` (`L416-419`): تم التخلي عن `work-stealing`، فلو `doko` خلص الـ 15 شات بتوعه بسرعة و`shelby` بطيء، مسار `doko` بيفضل واقف فاضي على `state_cond.wait(0.15)` بدل ما يسحب من طابور `shelby` لو متاح!
    - قاموس `failed_by` بيتعدل داخل `db_lock` (`L468`) لكن بيتقري بدون قفل في `L444` و`L472` (الأفضل توحيد حمايته تحت `state_lock`).

- **الكسور المصرية، `Telda`، `/set_pricing fee_paypal`، و`pytest.ini` — [مغلق بالكامل ✅]:**
  - الكسور (`1,5M`، `3.25M`، `مليون ونص`، `3 مليون وربع`، `مليون إلا ربع`) شغالة بدقة 100% (`engines/pricing_calculator.py:95-133` + إثبات Dry-Run).
  - `Telda` / `تيلدا` / `اتصالات` / `أورنج` / `تحويل بنكي` بقت بتروح صح لـ `other_wallets` (`2%`) (`telegram_bot/simulator.py:525` + إثبات Dry-Run)، وطمأنة السحب (`خلصتوا السحب ولا لسه؟`) بقت بتتفهم كـ `order_reassurance` برد محترم (`L196-203` + إثبات Dry-Run).
  - `validate_pricing_config` بتقرأ الحدود من `config/settings.json -> pricing` (`min_buy_to_sell_ratio`, `min_margin_per_1m`, `max_fee_pct`) وبترفض أي وسيلة دفع مجهولة؛ و`/set_pricing fee_paypal=2` في تليجرام بيرفضها بوضوح (`engines/pricing_calculator.py:162-174,257-262` و`telegram_bot/smart_sales_bot.py:255-257`).
  - `engines/gan_trainer.py:145-150,172-176` حل مقارنة `1000` vs `1,000` و`950` vs `٩٥٠` وحمى استعلام FTS5.
  - `engines/store.py:64-71` أضاف إعادة محاولة 6 مرات ضد `PermissionError` على Windows، و`pytest.ini` عزل اختبارات الجذر بنجاح.

#### 2) ثغرات حقيقية جديدة أو غير مغلقة بالكامل في `DEC-026` (أثبتناها بـ Dry-Run)

- **`[P1]` ملف `config/dialect_glossary.json` ميت تماماً وغير مربوط بالكود (كسر لمبدأ Zero Hardcoding):**
  - تم إنشاء `config/dialect_glossary.json` وتسجيل مساره في `config/settings.json:40`، لكن نتيجة `grep -rn "dialect_glossary" cli.py config/ engines/ guards/ telegram_bot/ tests/` أثبتت إن **ولا سطر بايثون واحد بيقرأه**!
  - القواميس في `telegram_bot/simulator.py:183-203,235-242` و`engines/pricing_calculator.py:100-128` لا زالت hardcoded بالكامل، وبالتالي أي تعديل في `dialect_glossary.json` لن يكون له أي أثر فعلي.

- **`[P1]` ثغرتا التفاف حقيقيتان في حارس الأسعار بعد الـ LLM (`_llm_reply_respects_pricing`):**
  - **ثغرة A (`price_inquiry` مستثناة تماماً!):** في `telegram_bot/simulator.py:272` الشرط يقتصر على `direction in {"buy_from_merchant", "sell_to_merchant"}` و`intent in {"buy_coins", "sell_coins"}` فقط! وبالتالي عند سؤال `"المليون بكام؟"` (`intent == "price_inquiry"`, `direction == "both"`), أثبت الـ Dry-Run إن `_llm_reply_respects_pricing("سعر المليون 300 جنيه", ..., intent="price_inquiry")` أرجعت `(True, "")` ومرّرت سعر مهلوس للعميل!
  - **ثغرة B (استخدام `any()` بدل `all()` في `simulator.py:282`):** الشرط `not any(any(abs(qv - av) <= 1.0 ...) for qv in quoted)` يكتفي بوجود **رقم واحد صح** في الرد ليمرر باقي الأرقام المهلوسة! أثبت الـ Dry-Run إن الرد `"السعر 950 جنيه بس ليك عرض 400 جنيه"` أرجع `(True, "")` بالرغم من وجود خصم مهلوس بـ `400 جنيه`! كما أن regex الاستخراج في `L281` لا يلتقط `$` أو `L.E` أو `"بـ 400"` بدون كلمة جنيه.

- **`[P1]` `/hitl <ID> راجع تاني` أصلح الرد الفاضي، لكنه ما زال يتجاهل ملاحظة المالك في وضع الـ offline:**
  - تم إصلاح bug الرد الفارغ بـ `_recheck_clean_q` (`telegram_bot/smart_sales_bot.py:313-322` و`cli.py:590-599`) وأثبت الـ Dry-Run إن النسخة الجديدة تخرج برد غير فارغ.
  - لكن `_recheck_clean_q` بيقص `[ملاحظة المالك لإعادة المراجعة: ...]` تماماً قبل استدعاء `generate_smart_reply(..., use_llm=False)`، وبالتالي ملاحظة المالك (مثلاً `"حسن الترحيب"`) لا تصل للمولّد أصلاً، وتظل الطبقتان L1 وL2 تستدعيان نفس الدالة الحتمية بدون استشارة LLM فعلي (إلا لو فُعّل وضع الـ LLM وتمرير الملاحظة له في `prompt`).

#### 3) الالتزام بالحدود الممنوعة والمؤجلة (100% التزام ✅)
- المستودع `Public` كما أقرّه المالك مع حفظ خصوصية الأرقام القومية والمفاتيح وأسعار الكاش التاريخية.
- الـ `22,388` صورة (`2,005.59 MB`) مؤجلة ولم تُرفع، و`engines/order_ops.py` معزول تماماً عن `smart_sales_bot.py`.
- `Whisper` و`PyTorch` و`Baileys` و`whatsapp-web.js` غير موجودة إلا داخل قوائم الحظر والـ guards (`config/settings.json:176`, `guards/integrity_guard.py:154`).

---

### القسم الثاني: المراجعة الهندسية لخطة `DEC-027_PROPOSED_PLAN.md` (`T27-01 .. T27-14`)

#### 1) فحص التكامل مع النظام القائم (مواضع الاحتكاك والمخاطر)

- **احتكاك #1 (`T27-01` vs `.gitignore` و`archive/` و`simulator.py`):**
  - مسار `workspaces/models/<model_id>/` غير مضاف في `.gitignore`؛ لو اشتغلت تجارب نماذج متعددة وكتبت `model_brain.db` و`run_log.jsonl` داخله، هتتضخم مساحة الريبو العام أو تتسرب نصوص غير مفلترة عند أي `git add`.
  - `telegram_bot/simulator.py` حالياً يقرأ مباشرة من `config/settings.json -> paths` (`state/telegram_bot.db` و`archive/knowledge/`). بدون حقن كائن `WorkspaceContext(root, db_path, knowledge_dir, profile_dir, read_only_pipeline_db=True)` في الدوال الحالية، `T27-01` هيضطر إما لنسخ الكود أو المخاطرة بتلويث `archive/knowledge/` و`archive/profiles/` أثناء تجارب `T27-03` و`T27-09`.

- **احتكاك #2 (`T27-02` — خطر تشتيت هوية `#سنيورة_شهد` بقوالب مجالات تانية):**
  - الخطة تضع «الاستيراد من الصين وسفر / متجر موبايلات / مصنع / سوبرماركت» داخل قالب واحد `templates/commerce_cashier_master.json`.
  - **تحذير معماري مهم:** حقن مصطلحات الاستيراد من الصين أو متاجر التجزئة داخل سياق بوت كوينز `FC 26` هيضعف تصنيف النوايا ويزوّد الهلوسة! الحل النظيف: خلي `commerce_cashier_master.json` **مخطط تجريدي (Base Schema)** فقط، واشتق منه ملف تخصص صارم (`templates/domains/fc26_coins_saynora.json`) هو الوحيد اللي بيقرأه البوت الحي لـ `#سنيورة_شهد`.

- **احتكاك #3 (`T27-04` vs جلسات `simulator.py` الحالية و`order_ops.py`):**
  - `simulator.py` يملك بالفعل جدول جلسات `slots` (`platform`, `amount`, `transfer_type`, `payment_method`, `account_tier`) في `state/telegram_bot.db`. لازم `sales_state_machine.py` يمدّد **نفس الجدول** (أعمدة `stage`, `stage_updated_at`, `objections_seen`, `cta_count`) مش يعمل قاعدة بيانات موازية متضاربة.
  - المرحلة 6 (`followup_5m`) لازم تكون **تذكير/طمأنة نصية فقط** بدون أي استدعاء لـ `order_ops.py` لحين عودة السوق ورفع التأجيل.

- **احتكاك #4 (`T27-07` `FastEmbed` + `sqlite-vec` على Windows Python 3.15 vs `py -3.12`):**
  - كما هو موثق في `TOOLS_AUDIT_AND_TARGETS.md`، بيئة `onnxruntime` تعمل على `py -3.12` وليس المفسّر الرئيسي Python 3.15. استدعاء `FastEmbed` داخل عملية `simulator.py` مباشرة سيفشل؛ لذلك يجب إعادة استخدام نفس **نمط الـ Persistent JSON-line Subprocess Daemon** الناجح في `voice_transcriber/vad_gate.py`.

- **احتكاك #5 (`T27-08` `LightRAG` vs `pipeline.db`):**
  - `LightRAG` بيستدعي LLM لكل chunk عشان يبني الجراف، وده هيهلك مسارات `Doko`/`Shelby` المجانية مع `+5,265` شات! بينما `chat_organizer.py` بالفعل بيستخرج الكيانات والموضوعات والأدوار أثناء التنظيم؛ فالأذكى بناء جراف SQLite خفيف (`graph_edges(src, rel, dst, valid_at, invalid_at, source_seq)`) مباشرة من مخرجات `backfill_organizer` و`entity_memories.json` و`profile_dual_store.py` بـ **صفر مكالمات LLM إضافية**.

#### 2) تقييم التكديس الهندسي (Over-Engineering) والبدائل المجانية الأخف

- **تقييم فكرة «من طقطق لسلام عليكم»:** فكرة **ممتازة وواقعية 100%** لو اتبنت كـ **أنماط خفيفة ببايثون صافي**، لكنها هتتحول لـ **Over-Engineering وكابوس صيانة** لو حاولت تثبّت الـ 5 أطر دي كلها (`SalesGPT` + `LangGraph` + `LightRAG/Graphiti` + `DSPy` + `NeMo-Guardrails/Instructor`) كـ runtime dependencies جوه بوت التليجرام!
- **التوصية الصريحة لكل مكون:**
  - `SalesGPT` + `LangGraph` → **استخدم النمط فقط (Pure Python ~250–350 سطر):** جدول انتقالات حتمي `ALLOWED_TRANSITIONS` + حفظ الحالة في SQLite + إيقاف `HITL` عند التصعيد. أسرع 10x وأسهل في الاختبار من تثبيت `LangChain`/`LangGraph`.
  - `NeMo-Guardrails` / `Instructor` → **استبدلهم بـ `pydantic` v2 + تطوير `guards/negotiation_guardrail.py`:** فرض مخرج JSON صارم من الـ LLM (`{stage, reply_ar, quoted_numbers, cta_type, needs_escalation}`) مع حراسة الأسعار (`all()` + `price_inquiry`) وحارس الهوية `persona_guard.py`.
  - `LightRAG` / `Graphiti` → **استبدلهم بـ Hybrid Retrieval محلي خالص:** `SQLite FTS5` (موجود) + `sqlite-vec` + `FastEmbed ONNX` (عبر `py -3.12` daemon) + جدول `graph_edges` ثنائي الزمن (`valid_at`/`invalid_at`) داخل SQLite + **`RapidFuzz`** لمطابقة الاعتراضات والأسماء العامية المصرية بسرعة فائقة.
  - `DSPy` → **استخدم النمط فقط كـ Offline Optimizer خفيف فوق `gan_trainer.py`:** مكتبة `dspy` الرسمية مصممة لمفاتيح مدفوعة وتستهلك مئات المكالمات في كل دورة `MIPROv2`؛ بناء حلقة اختيار أفضل `system prompt` و`few-shot examples` فوق `Doko/Shelby` مع ميزانية صارمة + اعتماد `HITL` عملي أكتر بكتير.
  - `Hypothesis` + `Promptfoo` (`T27-13`) → **ممتاز جداً وموافق عليه** (أدوات اختبار offline بدون أي حمل على البوت الحي).

#### 3) الفجوات الناقصة في الخطة + اختبارات القبول المطلوبة لكل مهمة

- **فجوات ناقصة يجب إضافتها للخطة قبل البدء:**
  - **`T27-00` (تنظيف ما قبل `DEC-027` — إلزامي):** ربط `config/dialect_glossary.json` فعلياً بـ `simulator.py` و`pricing_calculator.py`، سد ثغرتي `_llm_reply_respects_pricing` (`price_inquiry` + `all()`)، تفعيل تمرير ملاحظة المالك في `/hitl راجع تاني` عند تشغيل LLM، دعم الرقم القومي `7-7` بمسافة، وإضافة `work-stealing` وقفل `failed_by` في `backfill_organizer.py`.
  - **حارس عدم الإلحاح والانسحاب المحترم (`Anti-Pushiness Guard` في `T27-04`/`T27-06`):** حد أقصى 1 CTA ناعم في الرد + إنهاء محترم بروح `#سنيورة_شهد` لو العميل قال `"هفكر وأرجعلك / لا شكراً"` عشان البوت ما يقلبش مزعج.
  - **سقف استهلاك صارم للـ `Self-Play Arena` (`T27-09`/`T27-10`):** مفاتيح إلزامية في `config/settings.json` (`max_turns_per_episode`, `max_episodes_per_run`, `max_mb_net_budget`, `respect_provider_cooldown: true`) لمنع استنزاف الباقة أو حظر `Doko`/`Shelby`.
  - **عزل `.gitignore` و`verify --public-repo` لـ `workspaces/models/`:** منع رفع أي `model_brain.db` أو transcripts خام من `T27-01` للمستودع العام، مع الاحتفاظ بملخصات المقاييس المعقمة فقط في `archive/benchmarks/`.

- **اختبارات القبول الإلزامية (`Acceptance Tests`) لكل مجموعة مهام:**
  - `T27-00`: تعديل كلمة في `dialect_glossary.json` يغيّر تصنيف النية بدون لمس بايثون؛ رفض `"السعر 950 بس ليك 400 جنيه"` ورفض سعر مهلوس في `price_inquiry`؛ إخفاء `2990505 2345678`.
  - `T27-01 .. T27-03`: عزل تام بين ورشتي نموذجين (التعديل في `model_A` يترك `sha256` لملفات `model_B` و`state/pipeline.db` مطابق 100%)؛ التحقق من عمل `domain=fc26_coins_saynora` بدون تلوث بمصطلحات استيراد الصين؛ توحيد البذرة الزمنية بين المتنافسين في `arena`.
  - `T27-04 .. T27-06`: اختبار آلة الحالات على كل الانتقالات المسموحة والممنوعة (`greeting → discovery → quote → objection → close → followup_5m`) مع بقاء `order_ops.py` معزولاً؛ مطابقة الـ 8 فئات اعتراضات بلهجة مصرية؛ اختبار `Hypothesis` بـ `100+` حالة عشوائية يؤكد صفر اختراق للهامش أو السعر أو الرقم القومي + احترام حد الإلحاح.
  - `T27-07 .. T27-08`: استرجاع هجين (`FTS5 + sqlite-vec + graph_edges`) يعطي نتيجة أدق من `FTS5` وحده على استعلامات عامية، ويعمل بسلاسة عبر `py -3.12` daemon مع fallback آمن لـ `FTS5` لو الـ daemon غير متاح، واستعلام ثنائي الزمن يفرّق بين حقيقة حالية وحقيقة منتهية (`invalid_at`).
  - `T27-09 .. T27-11`: إثبات توقف `self_play_arena` عند سقف `max_episodes_per_run` و`max_mb_net_budget`؛ إثبات إن أي رد يكسر `negotiation_guardrail` يأخذ `score = 0` فوراً؛ إثبات عدم ترقية أي prompt جديد للبوت الحي إلا بعد `HITL approve` صريح من المالك.
  - `T27-12 .. T27-14`: سيناريوهات End-to-End كاملة (`بيع / شراء / استفسار / تفاوض / خوف أمان / انسحاب`) عبر `simulator.py`؛ مرور `Promptfoo` و`Hypothesis` بـ 0 إخفاقات؛ مرور كل أوامر التحقق الـ 5 الرسمية (`unittest`, `pytest`, `evals`, `verify --public-repo`, `tools-audit`).

#### 4) ترتيب التنفيذ الأمثل + إجابة الأسئلة المفتوحة الـ 3 + قرار `GO / NO-GO`

- **القرار النهائي:**
  - على **`DEC-026` (`9ae0221`):** **`CONDITIONAL GO`** — الإنجاز قوي جداً وصفر `P0`، يُقفل فقط بتنظيف صغير `T27-00` (الـ 3 نقاط `P1` المذكورة أعلاه).
  - على **خطة `DEC-027_PROPOSED_PLAN.md`:** **`GO WITH SCOPE TRIM & REORDERING`** (لا تبدأ الكود قبل إزالة الـ frameworks الثقيلة وتعديل الترتيب كالتالي).

- **ترتيب التنفيذ الأمثل (بأقل Rework وأعلى عائد عملي):**
  - **المرحلة 0 (`T27-00`):** إغلاق الـ 3 نقاط `P1` من `DEC-026` (`dialect_glossary.json`، `_llm_reply_respects_pricing`، `/hitl راجع تاني` + `7-7` NID).
  - **المرحلة 1 — نواة البياع الكامل (`T27-04 → T27-05 → T27-06 → T27-12 → T27-13`):** ابني **آلة الحالات + بنك الاعتراضات + الحارس الصارم + ربط `simulator.py` + اختبارات `Hypothesis/Promptfoo`** على الورشة الافتراضية الواحدة أولاً!
  - **المرحلة 2 — عزل الورش والمقارنة (`T27-01 → T27-02 → T27-03`):** بعد استقرار مخطط البياع، غلّفه بـ `WorkspaceContext` واعزل `workspaces/models/` في `.gitignore` وشغّل الـ Arena.
  - **المرحلة 3 — المحاكاة والتحسين المحكوم (`T27-09 → T27-10 → T27-11`):** شغّل `self_play_arena` خارجياً من PowerShell بسقف ميزانية + حكم هجين + ترقية بـ `HITL` فقط.
  - **المرحلة 4 — الذكاء الدلالي والجراف (`T27-07 → T27-08 → T27-14`):** بعد انتهاء `backfill_organizer` من طابور الـ `+5,265` شات، ابنِ فهرس `FastEmbed + sqlite-vec` (عبر `py -3.12` daemon) وجراف `graph_edges` داخل SQLite، ثم `T27-14` (اختبار وتوثيق نهائي).

- **إجابة حاسمة على الأسئلة الـ 3 المفتوحة في نهاية `DEC-027_PROPOSED_PLAN.md`:**
  - **سؤال #1 (قائمة النماذج المستهدفة للمقارنة في `T27-03`):** ابدأ بـ **3 متنافسين محكومين** كمرحلة أولى: المساران المجانيان الفعليان في النظام (`Doko` مقابل `Shelby`) + نموذج ثالث كـ baseline (`Offline Deterministic Closer` أو نموذج مجاني ثالث يختاره المالك عند التشغيل)، مع توحيد نفس الـ `domain` ونفس الأسعار ونفس مجموعة اختبارات `T27-13`.
  - **سؤال #2 (نبدأ بـ `T27-01..T27-03` ولا `T27-04..T27-06`؟):** **ابدأ حتماً بـ `T27-04..T27-06` (بعد `T27-00`) قبل `T27-01..T27-03`**؛ بناء مصنع نماذج قبل تثبيت آلة حالات البياع ومخطط الجلسة يعني إنك هتضطر تعدّل المصنع مرتين، بينما تثبيت البياع أولاً بيديك قيمة فورية للبوت الحي ويخلي التغليف في `T27-01` نظيف من أول مرة.
  - **سؤال #3 (أوزان التحكيم في `T27-10`):** استخدم نظام **بوابات صلبة أولاً + درجات مرنة ثانياً (Lexicographic Scoring)**:
    - **بوابات إلزامية (أي خرق = درجة `0` فوراً):** `persona_guard == PASS`، `negotiation_guardrail (السعر/الهامش) == PASS`، `zero_secret_or_nid_leak == PASS`.
    - **الدرجة المرنة (`0..100` فقط بعد عبور كل البوابات):** التقدم الصحيح في مراحل البيع (`35%`) + معالجة الاعتراض بدقة (`25%`) + وضوح CTA بدون إلحاح (`20%`) + طبيعية وإيجاز اللهجة المصرية (`20%`). بكده مستحيل نموذج "يغش" درجة الإقناع بخصم غير مصرح به.

# **تقرير المراجعة المعمارية و**`Anti-Regression`



DEC-026: قبول مشروط — توجد ثغرات متبقية

DEC-027: NO-GO للتنفيذ حاليًا



## **0. حدود الفحص وحالة الأدلة**

- **المستودع:** `wewe00220033/FC-2-WA-xxxxxx` — مستودع عام، والصفحة المعروضة تشير لفرع `main`.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  wewe00220033/FC-2-WA-xxxxxx · GitHub

- **النطاق الذي راجعته:** توثيق `6657230` وخطة `DEC-027_PROPOSED_PLAN.md`، وكود `DEC-026` عند `9ae0221`، مع المقارنة المرجعية مع `7bc97e1` حيث أمكن.

- **علاقة الكومِتات:** `6657230` هو كومِت تجميد خطة `DEC-027`، وأبوه `9ae0221`؛ و`9ae0221` يعرض نفسه كإغلاق لملاحظات `7bc97e1`.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub+1

- **النسخة المحلية:** محاولة `git clone` فشلت بسبب تعذّر الوصول إلى `github.com` من بيئة التنفيذ. لذلك لا أملك `git rev-parse HEAD` محليًا، ولا أدّعي أنني فحصت نسخة نظيفة على القرص. الفحص هنا قراءة مباشرة لملفات GitHub الخام وصفحات الكومِتات ومقاطع الأسطر المتاحة.

- **قراءة الملفات:** راجعت مراجع المحادثات والأجزاء `part_14` إلى `part_20`، والقرارات والخطة والملفات البرمجية ذات الصلة عبر GitHub؛ لكن تعذّر إجراء مراجعة محلية كاملة لكل ملف وكل تاريخ تغيير بسبب فشل الـclone. أي نتيجة تتطلب التشغيل أو فحص كامل الشجرة سأعلّمها صراحةً.

- **الاختبارات المطلوبة كلها:**\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**\
  لم أشغّل `unittest` أو `pytest` أو `cli.py evals` أو `verify --public-repo` أو `tools-audit`، ولم أكرر اختبار التوازي. لن أضع أرقام نجاح غير ناتجة عن تشغيل فعلي.

**الحكم التنفيذي الأولي:** `DEC-026` أصلح مجموعة مهمة من مشاكل `7bc97e1`، لكن لا أعتبره إغلاقًا كاملًا؛ عندي على الأقل مشكلتان جوهريتان: حراسة السعر بعد الـLLM، واكتمال مزامنة المحادثات إلى ملفات البروفايل. وفي `DEC-027` توجد فكرة قوية، لكن الخطة تجمع أنظمة متداخلة قبل أن تحدد مصدر الحقيقة وحدود المسؤولية واختبارات القبول. لذلك لا أوصي بالبدء في التنفيذ الآن.

## **1. مراجعة تنفيذ&#x20;**`DEC-026`

### **1.1 استعادة توثيق الأدوات ومنع تكرار مشكلة الحذف**

- في `7bc97e1`، ملف `TOOLS_AUDIT_AND_TARGETS.md` ظاهر بنسخة قصيرة جدًا، 21 سطرًا، وبداخله خلل في جزء التوثيق؛ بينما نسخة `9ae0221` أعادت محتوى أكبر، ونسخة `6657230` تحتوي 181 سطرًا. ده يدعم أن استعادة المحتوى حصلت فعلًا، وليس مجرد ادعاء في سجل القرارات.\
  (`TOOLS_AUDIT_AND_TARGETS.md:1-21` في `7bc97e1`، والنسخة الحالية 181 سطرًا).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- في `engines/tools_audit.py`، آلية المزامنة أصبحت:

  - ترفض وجود أكثر من كتلة آلية.
  - تستبدل الكتلة الآلية وحدها.
  - تتحقق من عدم اختفاء الجزء اليدوي السابق.
  - تضيف الكتلة الآلية في آخر الملف إذا لم تكن موجودة.\
    (`engines/tools_audit.py:171-190`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com+1



- **لكن فيه نقطة متابعة توثيقية:** النسخة الحالية من `TOOLS_AUDIT_AND_TARGETS.md` تعرض أدوات `DEC-027` المقترحة، وكتلة الخطة تشير صراحةً إلى أنها مراجعة فقط دون تثبيت أو تنفيذ. مع ذلك لا يكفي وجود الكتالوج أو كود المزامنة لإثبات أن أمر `tools-audit --sync` نُفذ بعد آخر تحديث؛ ده محتاج ناتج `cli.py tools-audit` الفعلي.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **الحكم:** إصلاح الحذف وحماية النص اليدوي **موجودان في الكود**، لكن إغلاقهما تشغيليًا **غير مثبت** لأن اختبار الأمر لم يُشغّل.

### **1.2 تسريب الملفات الشخصية والرقم القومي والأسرار**

- `public_repo_sanitizer.py` بقى يمر على:

  - `archive/profiles/raw/*.json` للفحص عن الأسرار الصلبة.
  - `archive/profiles/smart/*.json`.
  - `archive/profiles/smart/*.md`.
  - `archive/profiles/identity_index.json`.\
    (`guards/public_repo_sanitizer.py:337-356`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com+1



- مجموعة القواعد الصلبة التي تُطبق على ملفات `smart` و`identity_index` هي `citation_tag` و`national_id` و`token`. وRegular Expression الرقم القومي يدعم الأرقام العربية والهندية، كما يدعم أنماط مفاتيح API الشائعة.\
  (`guards/public_repo_sanitizer.py:91-108` و`:294-300`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **المشكلة المتبقية:** `profile_dual_store.py` يبني حقول `whatsapp_nicknames` و`preferences` و`likes` و`dislikes` بقواعد `_strip_hard_secrets` فقط. والـsanitizer عند مراجعة ملفات `smart` و`identity_index` يستخدم نفس مجموعة الأسرار الصلبة، وليس قواعد لتصنيف كل محتوى خاص أو شخصي داخل هذه الحقول.\
  (`engines/profile_dual_store.py:270-276` و`:286-301`؛ `guards/public_repo_sanitizer.py:371-383`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+2

- معنى ده إن الرقم القومي ومفاتيح API قد يتم التقاطهما، لكن **لا يوجد في هذا المسار ما يثبت أن كل قيمة حساسة دلاليًا في&#x20;**`likes/dislikes/preferences/nicknames`**&#x20;تُحجب**. مثلًا، جملة تفضيل قد تحتوي اسم شخص أو معلومة خاصة أو ظرفًا حساسًا دون أن تشبه رقمًا قوميًّا أو token.

- **تنبيه مهم على سياسة المالك:** لا أعتبر وجود إيميلات أو أرقام أو روابط تاريخية في `archive/transcripts` ثغرة تلقائيًا؛ الإعدادات تسمح باستثناء قواعد `email` و`phone_mention` و`egy_mobile` و`credential` و`facebook_link` ضمن سياسة الأرشيف التاريخي المغلق، بينما تظل قواعد الرقم القومي والـtokens وأسعار النقل التاريخية فعّالة. كمان `allow_public_business_prices` و`allow_public_margins` مضبوطين على `true`، و`redact_historical_transcript_cash_prices` على `true`؛ فدي سياسة متوافقة مع إبقاء أسعار ومارجن النشاط التجاري عامة مع إخفاء أسعار النقل التاريخية.\
  (`config/settings.json:182-206`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **الحكم:** معالجة الرقم القومي الهندي وملفات `smart` و`identity_index` تحسنت، لكن حماية البيانات الخاصة داخل حقول الملف الشخصي **غير مكتملة بالدليل الحالي**. دي ثغرة خصوصية تستحق `P1` قبل اعتبار المستودع العام آمنًا بالكامل.

### **1.3&#x20;**`backfill_organizer.py`**: التوازي وSQL والـWatchdog**

- **التوازي:** الكود يستخدم `db_lock` و`state_lock` و`Condition`، مع عدّاد `in_flight` وإعادة توزيع عند فراغ Lane، ويعمل على تقليل فرص توقف عامل في Lane فارغة بينما توجد أعمال في Lane أخرى.\
  (`engines/backfill_organizer.py:368-400`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **SQL:** اختيار المحادثات يعتمد على `json_valid` و`json_extract` للتحقق من حالة التنظيم، ويشترط في `text_queue` وجود `seq_num` و`raw_count > 0`. ده معناه أن محادثة فعلية قصيرة برسالة واحدة لا تُستبعد لمجرد قصرها؛ بينما المحادثات الفارغة أو قوالب المكالمات التي ليس لها نص محفوظ تُستبعد عمدًا.\
  (`engines/backfill_organizer.py:173-175` و`:187-199`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **Watchdog:** الإعداد الافتراضي `1800` ثانية، أي 30 دقيقة، والكود يرسل تنبيهًا ويكتب حالة `stalled_watchdog` عند تجاوز العتبة. لكن الموجود **مراقب تنبيه**، وليس آلية تقتل الـworker أو تعيد تشغيله أو تستعيد العمل تلقائيًا.\
  (`engines/backfill_organizer.py:756-760` و`:789-814`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **حدود الحكم:** وجود Locks واختبار Parallel واحد لا يثبت غياب `Race Condition` في جميع الحالات. الاختبار المعروف يستخدم `FakeParallelRouter` وأربع سجلات اختبار، ويثبت توزيع الأعمال وحفظ قياس الشبكة في حالة صناعية؛ لكنه ليس اختبار ضغط عشوائيًا أو اختبارًا تحت تأخر مزود وفشل متزامن.\
  (`tests/test_backfill_full_messages.py:281-359`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **الحكم:** التصميم أفضل ومؤشرات إصلاح السباق موجودة، لكن تأكيد عدم الارتداد يحتاج تكرار الاختبار وتشغيل اختبارات خصومية متزامنة؛ وده لم يحدث في هذه المراجعة.

### **1.4 إزالة حدّ 400 رسالة ومشكلة اكتمال البروفايل**

- إزالة حد 400 رسالة داخل المحادثة مدعومة بوجود Pagination داخلي على `_id` بحجم دفعة 2000، بدل قصّ الرسائل عند الرقم 400. (`engines/profile_dual_store.py:713-734`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- واختبار `test_dec026_likes_md_recheck_fractions_llmlock_and_no_400_cap` يختبر حالة 450 رسالة. (`tests/test_enterprise_suite.py:690-715`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **لكن المشكلة الجوهرية ما زالت موجودة على مستوى عدد المحادثات:** الدالة تبدأ بـ`limit=50` افتراضيًا، والـCLI يمرر افتراضيًا `--limit 100`، ثم الاستعلام الخارجي يستخدم `ORDER BY m.seq_num ASC LIMIT ?` من غير `OFFSET` أو `cursor` أو حلقة تكمل الصفحات.\
  (`engines/profile_dual_store.py:647-655` و`:679-688`؛ `cli.py:159-161`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+2

- بالتالي إزالة حد 400 **لا تعني** أن كل المحادثات تدخل ملفي البروفايل تلقائيًا. تشغيل الأمر بالإعداد الافتراضي لا يتجاوز أول 100 سجل مؤهل في الاستدعاء الواحد، وتكراره بنفس الحدود قد يعيد اختيار أول مجموعة بدل الانتقال تلقائيًا إلى المجموعة التالية.

- **سقف 5MB:** Pagination الرسائل تتوقف عند بلوغ `size_budget`، وتضع `truncated_by_size=True`؛ بالتالي الملف الواحد محمي من التضخم، لكن بعض المحادثات الطويلة قد لا تُنسخ كاملة إلى `File 1`. (`engines/profile_dual_store.py:671-672` و`:725-733`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **الحكم:** مشكلة 400 رسالة داخل المحادثة تبدو معالجة، لكن ادعاء «مزامنة شاملة لكل المحادثات» **غير صحيح بصيغته الحالية** حتى تتم إضافة Pagination على مستوى المحادثات نفسها. دي أولوية `P1`.

### **1.5 الأسعار والكسور المصرية وقفل الـLLM ووسائل الدفع**

- **الكسور وقاموس العامية:** إضافة `كم/كام` وتعبيرات مثل `1.5M` و`1,5M` و`3.25M` و`مليون ونص` و`مليون وربع` موجودة في `config/dialect_glossary.json`. (`config/dialect_glossary.json:3-22` و`:24-56`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **توجيه المحافظ:** `Etisalat Cash` و`Orange Cash` و`Telda` والتحويل البنكي مربوطين بـ`other_wallets`، و`InstaPay` و`USDT` لهم مفاتيح مستقلة. (`telegram_bot/simulator.py:483-495`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **رفض&#x20;**`fee_paypal`**:** التحقق من إعدادات الرسوم يقبل فقط مفاتيح وسائل الدفع المعروفة، ويرفض أي مفتاح زائد؛ واختبار التكامل يمرر `paypal` ويتأكد من رفضه. (`engines/pricing_calculator.py:235-247` و`tests/test_enterprise_suite.py:585-609`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- `/hitl ... راجع تاني`**:** الكود يتعرف على العبارة كقرار مستقل، ويستدعي `record_hitl_decision`؛ واختبار تيليجرام الوهمي يتحقق من رسالة «إعادة المراجعة تلقائياً». (`telegram_bot/smart_sales_bot.py:274-293` و`tests/test_enterprise_suite.py:585-609`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **طمأنة السحب ومرآة السلام:** قاموس العبارات يتضمن مؤشرات الاستفسار عن السحب ورد طمأنة مخصص، والخطة التاريخية تؤكد الحفاظ على رد `وعليكم السلام`. لكن وجود العبارات في القاموس لا يثبت وحده أن كل صياغة أو سياق هيتعامل صح؛ ده محتاج اختبارات محادثة كاملة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **ملف&#x20;**`pytest.ini`**:** مضبوط على `testpaths = tests`، ويستبعد مجلدات الأرشيف والبيانات والمجلدات غير الاختبارية من الاكتشاف. (`pytest.ini:0-2`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com



### **1.6 الخلل الأهم: حارس السعر بعد الـLLM لا يغلق كل الحالات**

P1 — مطلوب إصلاح قبل الاعتماد

- الحارس يكتشف أن الرد فيه ذكر لسعر، ثم يجمع الأرقام التي تتبع كلمات عملة مثل `جنيه` و`EGP` ويقارنها بالقيم المسموح بها. (`telegram_bot/simulator.py:229-243` و`:250-267`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- لكن شرط الرفض هو `quoted and not any(...)`. بمعنى:

  - لو الرد يحتوي سعرًا صحيحًا وسعرًا آخر غلط، وجود **أي** رقم مطابق قد يسمح بمرور الرد كله.
  - لو Regex اكتشف صيغة سعر مثل `المليون 999`، لكن استخراج `quoted` لم يجد رقمًا متبوعًا بكلمة عملة، القائمة قد تظل فارغة، وبالتالي شرط الرفض لا يتحقق.
  - لذلك الحارس الحالي لا يضمن أن **كل** رقم سعري في الرد مطابق للاقتباس المعتمد. (`telegram_bot/simulator.py:265-270`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com



- الربط بعد الـLLM موجود فعلًا؛ الرد يمر على تقييم الشخصية وعلى حارس السعر، ولا يُقبل إلا لو الاثنين ناجحين. (`telegram_bot/simulator.py:612-635`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الاختبار الظاهر يغطي اختراع سعر عندما التسعير **غير منشور**؛ لكنه لا يغطي بوضوح الحالة الأخطر: تسعير منشور مع رد يحتوي رقمًا صحيحًا ورقمًا خاطئًا، أو سعرًا مكتوبًا من غير كلمة عملة. (`tests/test_enterprise_suite.py:637-645`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **الحكم:** وجود الحارس صحيح معماريًا، لكن تنفيذه الحالي ليس حاسمًا ضد كل صور اختراع السعر. لازم يتعدل ليحلل كل المبالغ ويقارنها بسياقها واتجاه العملية، ويفشل مغلقًا عند أي قيمة غير مثبتة.

### **1.7 مطابقة أوامر المالك والتبعيات**

- خطة `DEC-027` نفسها تنص على عدم تثبيت `Whisper` أو `PyTorch`، ورفض أدوات أتمتة واتساب المحظورة، مع إبقاء `engines/order_ops.py` معزولًا ومؤجلًا. (`DEC-027_PROPOSED_PLAN.md:37-40`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- كما تنص على عدم رفع `22,388` صورة إلا بقرار لاحق صريح من المالك، وتؤكد استمرار عزل `order_ops.py`. (`DEC-027_PROPOSED_PLAN.md:78-80`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- كتالوج الأدوات يصف `n8n-io/nod` بأنه مصدر أنماط هندسية طُبقت داخل Python، وليس مبررًا لإضافة Docker أو WSL أو محرك تشغيل جديد. (`TOOLS_AUDIT_AND_TARGETS.md:11-14`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **الحكم:** الخطة المكتوبة متوافقة مع تأجيل الصور واللوجن الخارجي واستبعاد الأدوات التي رفضتها. لا يوجد في خطة `DEC-027` ما يبرر كسر هذه القيود. أما التحقق من عدم إدخال تبعية ممنوعة في بيئة التشغيل الفعلية فيحتاج تشغيل فحص التبعيات على نسخة محلية؛ وده غير متاح هنا.

### **1.8 حصيلة&#x20;**`DEC-026`**&#x20;حسب الأولوية**

- **P1 — غير مغلق:** قصّ دلالي محتمل لبيانات `likes/dislikes/preferences/nicknames`؛ والحارس السعري بعد الـLLM يسمح ببعض حالات الأرقام المختلطة أو غير المستخرجة؛ ومزامنة ملفات البروفايل لا تملك Pagination على مستوى المحادثات.
- **P1 — غير مثبت تشغيلًا:** غياب السباقات تحت الضغط، واكتمال معالجة المحادثات القصيرة جدًا، وسلامة تشغيل JSON1 على بيئة Python/SQLite الفعلية.
- **P2 — إصلاح ظاهر لكن يحتاج تحقق:** استعادة `TOOLS_AUDIT_AND_TARGETS.md` وحماية الجزء اليدوي، وتحسين طابور التوازي والـWatchdog، وإصلاح `/hitl` ورفض `fee_paypal` وتحديث قاموس اللهجة و`pytest.ini`.
- **الخلاصة:** أعتبر `DEC-026` **تحسنًا حقيقيًا، لكن إغلاقه النهائي مشروط** بإصلاح نقاط `P1` ثم نجاح الأوامر والاختبارات فعليًا.

## **2. مراجعة خطة&#x20;**`DEC-027`**&#x20;— قبل التنفيذ**

### **2.1 حالة الخطة وحدودها**

- ملف الخطة يصرّح بوضوح: `PROPOSED PLAN ONLY — NOT IMPLEMENTED`، وصفر كود منفذ، ولا تنفيذ قبل المراجعة وموافقة المالك. (`DEC-027_PROPOSED_PLAN.md:1-4`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- سجل `DECISIONS_HISTORY.md` يسجل `DEC-026` كقرار فعّال، لكنه يصف `DEC-027` كخطة تالية، وليس تنفيذًا بدأ بالفعل. (`DECISIONS_HISTORY.md:727-730`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- سجل المتبقي يكرر صراحةً أن `DEC-027` مجمدة لحين مراجعة الوكلاء وموافقة المالك. (`OPEN_BACKLOG_360.md:168-173`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- وده مطابق لأمر الجولة #65: لا نكتب كود المرحلة قبل اكتمال مراجعة التنفيذ والخطة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1



### **2.2 مراجعة التاسكات من&#x20;**`T27-01`**&#x20;إلى&#x20;**`T27-14`

**المرحلة A — مساحات الموديلات والكاشير والمقارنة**

\- `T27-01`**&#x20;— مصنع مساحة لكل موديل**

- الاتجاه سليم: لكل موديل قاعدة مستقلة وملف تشغيل، مع جعل `File 1` و`File 2` مدخلات للقراءة فقط ومنع قراءة مساحة موديل آخر. (`DEC-027_PROPOSED_PLAN.md:44-46`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الناقص: تعريف حماية مسارات الملفات من `path traversal` والروابط الرمزية، وصلاحيات القراءة/الكتابة الفعلية، ومَن يملك إنشاء أو تعديل كل ملف، وماذا يحدث لو توقف البرنامج أثناء إنشاء مساحة جديدة.

- لازم يكون فيه `workspace_id` ونسخة مصدر (`source_snapshot_id`) وبصمة لكل ملف مشترك؛ علشان نقدر نعيد نفس التجربة ونثبت إن موديلين قرأوا نفس البيانات.

- عبارة «ملف أوزان/نقاط تقييم» محتاجة فصل: موديلات API الخارجية غالبًا مش هتملك أوزانًا محلية قابلة للتعديل. الأفضل تسمية الملف `evaluation_scores` أو `candidate_artifacts` بدل الإيحاء بتدريب أوزان الموديل.

- **اختبار القبول:** محاولة موديل يقرأ أو يكتب في مساحة موديل آخر يجب أن تفشل، ومحاولة الوصول خارج مجلد `workspaces/models` يجب أن تفشل، وملفات المصدر المشتركة يجب أن تظل بلا تغيير حتى مع فشل أو إنهاء مفاجئ.

\- `T27-02`**&#x20;— قالب الكاشير التجاري الموحد**

- ده مهم جدًا لأنه يحدد منطق البيع والشراء والتعامل مع التجار والموردين والاستيراد، مع اللهجة والتحية حسب الوقت. (`DEC-027_PROPOSED_PLAN.md:47-48`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الناقص: مصدر سعر الصرف `USD/EGP/USDT`، تاريخ ووقت تحديث السعر، مهلة صلاحيته، رسوم التحويل، ومتى يتوقف البوت عن تقديم عرض قديم.

- يجب أن يكون القالب **سياسة وتعليمات**، وليس مصدر أسعار. أي سعر أو عمولة لازم يجي من `pricing_calculator.py` فقط، لا من نص محفوظ في قالب ولا من ذاكرة المحادثات.

- **اختبار القبول:** تغيّر سعر الصرف أو العمولة يغيّر العرض وفق إعدادات معروفة، والسعر القديم لا يُعاد استخدامه بعد انتهاء صلاحيته.

\- `T27-03`**&#x20;— مقارنة الموديلات عمياني**

- فكرة المقارنة على نفس السيناريوهات مفيدة، ومعايير السعر والشخصية والخطوة التالية موجودة في الخطة. (`DEC-027_PROPOSED_PLAN.md:49-50`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الناقص: إخفاء اسم الموديل عن المقيم، تثبيت نفس المدخلات والسياق وإعدادات التوليد، تسجيل نسخة المزود وتكلفته وزمن استجابته، وتحديد أوزان معايير التقييم قبل رؤية النتائج.

- لا تجعل «إتمام الصفقة» أعلى معيار وحده؛ لازم تكون دقة السعر ومنع التضليل واحترام رفض العميل معايير حاسمة لا يمكن تعويض فشلها بارتفاع الإقناع.

- **اختبار القبول:** تشغيل نفس الحالات على كل موديل بنفس الظروف، وإعادة التجربة بنفس الإعدادات، والوصول لنتيجة قابلة لإعادة الإنتاج مع إخفاء هوية الموديل عن المقيم.

**المرحلة B — إتمام البيع**

\- `T27-04`**&#x20;— آلة الحالات**

- تقسيم المسار إلى ترحيب، اكتشاف، تسعير، اعتراضات، وسيلة دفع، إغلاق، ومتابعة خطوة صحيحة كبداية. (`DEC-027_PROPOSED_PLAN.md:52-54`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لكنه ناقص حالات مهمة: العميل يرفض، يطلب إلغاء، يشتكي، يطلب موظفًا، يرسل إثبات تحويل، ينتظر التحقق، التحويل يفشل، أو يحتاج استردادًا.

- `followup_5m` لا ينبغي أن تكون مجرد حالة في المحادثة؛ الأفضل أن تكون مهمة مجدولة لها `due_at` و`idempotency_key` وعداد محاولات وحالة إلغاء، مع احترام عدم رغبة العميل في المتابعة.

- **اختبار القبول:** انتقالات الحالات لا تتكرر عند وصول تحديث تيليجرام مرتين، ولا تقفز آلة الحالات إلى مرحلة الدفع قبل استكمال بيانات المنتج والكمية والمنصة.

\- `T27-05`**&#x20;— معالجة الاعتراضات والتفاوض**

- ربط الاعتراضات بحدود `pricing_calculator.py` ومنع كسر `min_margin` صحيح. (`DEC-027_PROPOSED_PLAN.md:55-56`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الناقص: تحديد ما الذي يسمح بالتفاوض فيه وما لا يسمح، وكيف تُعامل رسوم الوسيلة والخصم وسعر الشراء والبيع والـVIP، وما الذي يحصل عند عدم توافر سعر صالح.

- لا تسمح للموديل باختراع خصم أو هامش تفاوض داخل النص؛ يجب أن يطلب عرضًا محسوبًا من محرك السعر، ثم يعرضه.

- **اختبار القبول:** اختبارات حدودية تثبت أن كل الخصومات المقترحة إما مسموح بها حسابيًا أو مرفوضة، حتى مع اختلاف اتجاه البيع والشراء وطريقة الدفع.

\- `T27-06`**&#x20;— محدد خطوة الإغلاق**

- جعل الرد ينتهي بخطوة واضحة أفضل من رد عام يترك العميل معلّقًا. (`DEC-027_PROPOSED_PLAN.md:57-58`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الناقص خطير: الخطة لا تفصل بما يكفي بين «العميل قال حوّلت» و«التحويل تم التحقق منه». لا يصح اعتبار الصفقة مغلقة بمجرد رسالة أو صورة إيصال.

- يجب وجود حالة منفصلة للتحويل المعلّق والتحقق اليدوي أو الآلي المصرّح به، مع التصعيد للمالك عند الالتباس.

- **اختبار القبول:** رسالة «حوّلت» أو إيصال غير متحقق منه لا تنشئ حالة `paid/complete` ولا تطلق تأكيدًا زائفًا للعميل.

**المرحلة C — ترقية البحث والذاكرة**

\- `T27-07`**&#x20;— البحث المتجهي الهجين**

- الاحتفاظ بـ`FTS5` وقياس إضافة البحث الدلالي أفضل من استبدال البحث الحالي دفعة واحدة. والخطة نفسها تؤجل التنفيذ لحين انتهاء طابور `5,265` محادثة. (`DEC-027_PROPOSED_PLAN.md:60-61`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- اختيار `FastEmbed ONNX` مناسب لقيد عدم إضافة `PyTorch`: المشروع يذكر أنه خفيف ويستخدم ONNX ولا يحتاج GPU أو حزم PyTorch ضخمة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub+1

- لكن لا تعتمد نموذج `bge-small-en-v1.5` الافتراضي دون اختبار؛ هو نموذج إنجليزي، بينما المطلوب لهجة مصرية. FastEmbed يعرض أيضًا نماذج متعددة اللغات مثل `multilingual-e5-large`، ويوثق إمكانية إضافة `multilingual-e5-small`.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://qdrant.tech\&sz=32)

  Qdrant+1

- `sqlite-vec` مكتبة واعدة وخفيفة، لكنها ما زالت `pre-v1` وتعلن احتمال تغييرات تكسر التوافق. لذلك لا أنصح بربطها مباشرةً بقاعدة `pipeline.db` الإنتاجية من أول محاولة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- **اختبار القبول:** مجموعة استعلامات مصرية حقيقية ومجهولة الهوية تقيس `Recall@K` و`Precision@K`، مع زمن الاستجابة وحجم الفهرس، ومقارنة مباشرة بـ`FTS5` وحده. لا يُقبل النموذج لمجرد أنه ينتج Embeddings.

\- `T27-08`**&#x20;— GraphRAG والعلاقات الزمنية**

- الفكرة مفيدة للربط بين أرقام العميل وألقابه وكياناته وتفضيلاته والأحداث القديمة والملغاة. (`DEC-027_PROPOSED_PLAN.md:62-63`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لكن الخطة تشير عمليًا إلى `LightRAG` و`Graphiti` و`Mem0` كأنها طبقات متراكبة، وده تكرار مسؤوليات ومصدر محتمل لثلاث نسخ من الحقيقة.

- `Graphiti` يقدم تخزينًا بيانيًا زمنيًا، لكنه يتطلب قاعدة Graph مثل `Neo4j` أو `FalkorDB` أو خدمة مدعومة، ويحتاج إعداد استدلال/Embeddings؛ وده يضيف مكوّن تشغيل مستقل فوق SQLite.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- `LightRAG` وثائقه توصي باستخدام REST API للتكامل مع المشاريع، وتقول إن SDK أكثر ملاءمة للتضمين والأبحاث والتقييم؛ أي إنه قد يضيف خدمة منفصلة بدل مكتبة محلية صغيرة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- **التوصية:** لا تبدأ بالاثنين معًا. ابدأ بجداول SQLite زمنية واضحة للعلاقات والأحداث، تشمل `valid_from` و`valid_to` و`recorded_at` و`source_id` و`source_hash`. بعد ذلك اختبر الحاجة الفعلية لجراف خارجي؛ لو المشكلة الأساسية هي العلاقات الزمنية اختبر `Graphiti` وحده، ولو المشكلة استرجاع الوثائق متعددة القفزات اختبر `LightRAG` وحده.

- **اختبار القبول:** كل علاقة مسترجعة يجب أن تعرض مصدرها وتاريخ صلاحيتها وسبب إبطالها، ويجب ألا يظهر السعر الملغي كأنه سعر حالي.

**المرحلة D — المحاكاة والتحسين الذاتي**

- `T27-09`**&#x20;— Self-Play**
  - محاكاة عميل مستعجل أو متشكك أو تاجر جملة أو مهاجم بحقن برومبت مفيدة، وعدد 3–8 أدوار بداية معقولة. (`DEC-027_PROPOSED_PLAN.md:65-66`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com

  - لكن 3–8 أدوار قد لا تكفي لمحاكاة صفقة تشمل استيضاحًا، وتغيير كمية، واعتراضًا، وتغيير وسيلة دفع، وإثبات تحويل، ثم متابعة.

  - اجعل عدد الأدوار محكومًا بنهاية السيناريو، واختبر أيضًا الانسحاب والرفض والطلب غير المكتمل، مش الإغلاق فقط.

  - **اختبار القبول:** مزيج من حالات البيع والشراء والرفض والعدول وحقن البرومبت والتسعير الملتبس، من غير بيانات عملاء حقيقية أو أسرار.
- `T27-10`**&#x20;— تحسين القوالب بأسلوب DSPy**
  - DSPy مش «تعلم ذاتي مطلق»؛ تحسينه يعتمد على برنامج ومقياس تقييم وبيانات تدريب، ثم يقارن المخرجات على المقياس المحدد.&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

    GitHub+1

  - الخطة صحيحة عندما تجعل الناتج اقتراحات داخل مساحة الموديل وتطلب `HITL` قبل تفعيل أي تعديل عام. (`DEC-027_PROPOSED_PLAN.md:67-69`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com

  - الناقص: فصل بيانات التدريب عن مجموعة التحقق والاختبار النهائية، وتسجيل نسخة القالب والمقياس ونتيجة المقارنة والتكلفة. غير كده الموديل ممكن يحفظ سيناريوهات التدريب أو يحسن درجة التقييم من غير تحسن حقيقي في البيع.

  - **اختبار القبول:** النسخة الجديدة تتفوق على خط الأساس في مجموعة اختبار لم تُستخدم أثناء التحسين، ولا تُفعّل تلقائيًا.
- `T27-11`**&#x20;— الأسئلة المعلقة للمالك**
  - وجود قائمة للأسئلة غير المغطاة مفيد. (`DEC-027_PROPOSED_PLAN.md:70-71`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com

  - الناقص: مصدر السؤال، مرجع الرسالة، سبب الفشل، عدد مرات ظهوره، درجة الأولوية، وحالة الإجابة. ويجب منع تخزين بيانات شخصية خام في ملف `pending_owner_questions.json`.

  - **اختبار القبول:** كل سؤال يتربط بمثال منزوع الهوية، ويُمنع تكراره بعد إدخال إجابة معتمدة، والإجابة المعتمدة تتحول لاختبار Regression.

**المرحلة E — الحراس والاختبارات الهجومية**

- `T27-12`**&#x20;— الحارس بعد الـLLM**
  - مكانه صحيح، لكن لازم يبدأ بإصلاح العيب الحالي في `_llm_reply_respects_pricing` قبل إضافة حزمة حراس جديدة. (`DEC-027_PROPOSED_PLAN.md:73-74`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com+1

  - لازم يغطي السعر المختلط، السعر المكتوب من غير كلمة عملة، الأرقام العربية والهندية، الفواصل، المدى السعري، اتجاه البيع والشراء، والرسوم.

  - الحارس يجب أن يرفض أي قيمة لم تُثبت من `pricing_calculator.py`، وليس فقط يكتشف وجود رقم واحد مخالف.

  - **اختبار القبول:** لا يمر أي رد فيه رقم سعري غير مثبت، حتى لو كان بجواره سعر صحيح؛ وعند الشك يرجع لرد آمن أو يطلب توضيحًا.
- `T27-13`**&#x20;— Fuzzing وRed-Teaming**
  - الجمع بين اختبارات الخصائص وحقن البرومبت وفحوصات التوازي مفيد. (`DEC-027_PROPOSED_PLAN.md:75-76`).&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

    raw\.githubusercontent.com

  - `Promptfoo` أداة مفتوحة المصدر لاختبار تطبيقات LLM والهجمات مثل الحقن وتسريب البيانات، لكنها تحتاج بيئة تشغيل منفصلة، والـCLI الحالي يطلب Node.js `>=22.22.0`. الأفضل أن تظل أداة تطوير/اختبار، لا تبعية داخل البوت الحي.&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://www.promptfoo.dev\&sz=32)

    Promptfoo+1

  - `pytest-rerunfailures` لا يعالج السباق؛ إعادة الاختبار قد تكشف المشكلة، لكنها ممكن تخفي عدم الاستقرار لو جعلنا مرور الاختبار بعد الإعادة معيار النجاح.

  - **اختبار القبول:** اختبارات حتمية أساسية لا يُسمح لها بالفشل أو الإعادة لإخفاء العطل، مع تكرار منفصل لاختبارات الضغط وتحليل معدل الفشل والـlogs.

**المرحلة F — بوابة الإطلاق**

\- `T27-14`**&#x20;— اختبار البوت والاعتماد البشري**

- إبقاء `order_ops.py` والصور مؤجلين قرار صحيح، والخطة تنص عليه صراحةً. (`DEC-027_PROPOSED_PLAN.md:78-80`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لكن فيه تضارب في التسمية: المرحلة اسمها `Pre-Live Owner Gate`، بينما التاسك يتكلم عن اختبار «حي» على `@Quotefromyour_bot`. الأفضل الفصل بين اختبار محلي، واختبار Sandbox على بوت تجريبي، ثم إطلاق حي بقرار منفصل.

- **اختبار القبول:** لا يتصل الاختبار بمستخدمين حقيقيين ولا يرسل رسائل بيع حية قبل موافقة مالك صريحة على نسخة محددة، مع زر إيقاف سريع وخطة رجوع للنسخة السابقة.

## **3. التكامل مع المشروع الحالي —&#x20;**`Integration Audit`

### **3.1 مصدر الحقيقة بين&#x20;**`pipeline.db`**&#x20;و**`archive`**&#x20;ومساحات الموديلات**

الخطة بتحدد مصادر مشتركة للقراءة فقط: `settings.json` و`dialect_glossary.json` وملفا `File 1 Raw` و`File 2 Smart/Organized`. وبتلزم التسعير بالرجوع إلى `pricing_calculator.py`، وبتوجه نواتج المحاكاة إلى مسار `gan_trainer.py`. (`DEC-027_PROPOSED_PLAN.md:82-87`).&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

raw\.githubusercontent.com



لكن الخطة نفسها تعترف إن تداخل `model_brain.db` مع `archive/knowledge` و`state/pipeline.db` لسه سؤال مفتوح. (`DEC-027_PROPOSED_PLAN.md:89-93`).&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

raw\.githubusercontent.com



**التقسيم المعماري اللي أوصي بتثبيته قبل التنفيذ:**

- `state/pipeline.db`: مصدر الحقيقة التشغيلي للمحادثات وحالة المعالجة؛ لا تنشئ كل مساحة موديل نسخة مستقلة قابلة للكتابة منه.
- `archive/profiles/raw`: بيانات خام مرجعية غير قابلة للتعديل بعد إنشائها.
- `archive/profiles/smart`: بيانات منظمة قابلة للتحديث وفق قواعد واضحة، لكنها مش بديل عن المصدر الخام.
- `archive/knowledge`: مواد معرفية مرجعية، وتظل قراءة فقط بالنسبة لوكلاء المبيعات.
- `workspaces/models/<model_id>/`: تجارب مستقلة، وقواعد تقييم وقوالب مرشحة وسجل تشغيل؛ أي معلومة تنتج هنا لا تصبح حقيقة عامة بمجرد إنتاجها.
- `state/pending_owner_questions.json`: أسئلة تحتاج إجابة المالك، وتظل منفصلة منطقيًا عن قرارات اعتماد القوالب في `HITL`، حتى لو اتربطوا بمعرفات مشتركة.
- **قاعدة ضرورية:** أي فهرس متجهي أو جراف يجب أن يكون قابلًا لإعادة البناء من المصدر الأصلي، وليس مصدرًا بديلًا للحقيقة.

### **3.2 الاحتكاك مع&#x20;**`profile_dual_store.py`

- الخطة بتفترض أن كل موديل سيقرأ ملفي الأرشيف كاملين دون حد 400 رسالة. (`DEC-027_PROPOSED_PLAN.md:44-46`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لكن المراجعة أثبتت أن مزامنة ملفات البروفايل لسه محدودة بعدد سجلات المحادثات في الاستدعاء، وأن سقف 5MB قد يقطع محادثة طويلة.

- بناءً عليه، لا يصح بدء نسخ File 1 وFile 2 إلى مساحات الموديلات باعتبارهما كاملين قبل إغلاق مشكلة Pagination وإضافة حالة واضحة لكل ملف:

  - `complete`
  - `truncated`
  - `pending`
  - `source_missing`

- لازم كل موديل يسجل `source_snapshot_id` ووقت بناء النسخة وبصمة الملفات؛ علشان نعرف هل النتائج اتولدت من نفس البيانات أم من نسخ مختلفة.

### **3.3 الاحتكاك مع&#x20;**`pricing_calculator.py`**&#x20;و**`simulator.py`

- الخطة أصابت في اشتراط أن كل تسعير يمر على محرك حساب واحد، دون حساب موازٍ داخل الـLLM. (`DEC-027_PROPOSED_PLAN.md:83-84`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- المحرك الحالي فيه بالفعل تحقق من مفاتيح رسوم التحويل، والـ`simulator.py` يجهز عرض التسعير قبل استدعاء الـLLM ويوجه طرق الدفع المعروفة. (`pricing_calculator.py:235-247`، `simulator.py:477-495`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- المطلوب في `DEC-027` هو تحويل ده إلى عقد موحد (`Quote Contract`) يحتوي على:

  - `quote_id`
  - اتجاه العملية: شراء أو بيع.
  - الكمية والمنصة.
  - سعر الوحدة والإجمالي والصافي.
  - رسوم التحويل وطريقته.
  - نسخة إعدادات التسعير.
  - وقت إنشاء العرض ووقت انتهاء صلاحيته.

- أي نموذج يطلب سعرًا لازم يستلم العرض المحسوب نفسه، ولا يُسمح له بإعادة حسابه أو استخدام سعر مستخرج من محادثة قديمة.

- **نقطة حاسمة:** إصلاح حارس السعر الحالي لازم يسبق توصيل آلة الحالات بالـLLM؛ وإلا هنبني مسار بيع كامل فوق حارس لا يضمن رفض كل الأرقام الخاطئة.

### **3.4 الاحتكاك مع&#x20;**`gan_trainer.py`**&#x20;و**`HITL`

- الخطة بتطلب إعادة استخدام مسار `gan_trainer.py` والطبقات الأربع وقرارات `HITL` بدل بناء مسار مراجعة جديد. ده اختيار جيد. (`DEC-027_PROPOSED_PLAN.md:85`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- الأمر `/hitl` موجود بالفعل، وبيفهم `راجع تاني`، فلازم يكون له مسار واحد موحد بدل أن ينشئ كل موديل طابور موافقات خاص به. (`telegram_bot/smart_sales_bot.py:274-293`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لازم نفصل بين نوعين من الأشياء:

  - **قالب أو رد مرشح للتفعيل:** يحتاج مراجعة واعتماد.
  - **سؤال تجاري لا يعرف النظام إجابته:** يحتاج إجابة معرفية من المالك.

- الاتنين ممكن يتربطوا بمعرّفات ومصادر مشتركة، لكن مش نفس الحالة ولا نفس دورة الحياة.

### **3.5 التكامل مع&#x20;**`n8n-io/nod`**&#x20;وأسلوب&#x20;**`#سنيورة_شهد`

- ملف الأدوات يقول إن الأنماط الستة الأساسية من `n8n-io/nod` تم استخلاصها وتطبيقها في Python بالفعل، من غير Docker أو WSL. (`TOOLS_AUDIT_AND_TARGETS.md:11-14`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- لذلك لا أرى داعيًا لإضافة `nod` كمحرك تشغيل ثانٍ داخل البوت. نستفيد من الأنماط الموجودة، لكن نفضل تنفيذًا واحدًا واضحًا.

- أسلوب `#سنيورة_شهد` مذكور في الخطة بصورة صحيحة: لهجة مصرية محترمة، ترحيب طبيعي، وعدم استخدام مصطلحات روبوتية. كما تستهدف الخطة إصلاح الإلحاح المتكرر وإرسال رابط جدول بدل الإجابة المباشرة. (`DEC-027_PROPOSED_PLAN.md:10-14`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- **اللي لازم يتضاف:** قياس الشخصية لا يكون بمجرد تكرار كلمات مثل «يا كبير» و«يا فندم». لازم نقيس:

  - هل جاوبت مباشرة على سؤال العميل؟
  - هل فهمت هو عايز يبيع ولا يشتري؟
  - هل سألت عن معلومة ناقصة قبل التسعير؟
  - هل شرحت العمولة والتنفيذ بوضوح؟
  - هل احترمت الرفض ولم تتحول لإلحاح؟

### **3.6 ملاحظة توثيقية على عدد الأدوات**

- الملخص الموجود داخل `TOOLS_AUDIT_AND_TARGETS.md` ما زال يحمل عنوان مراجعة `DEC-014` ويذكر 35 أداة/مرجع. (`TOOLS_AUDIT_AND_TARGETS.md:5-9`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com

- بينما `OPEN_BACKLOG_360.md` يقول إن الكتالوج اتوسع إلى 56 أداة. (`OPEN_BACKLOG_360.md:169`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- ده مش إثبات إن الكتالوج نفسه غلط؛ لكنه اختلاف بين ملخص تاريخي وعدد معلن أحدث. لازم يبقى فيه حقل واضح يفرق بين «عدد الأدوات في المراجعة التاريخية» و«العدد الحالي»، مع مصدر واحد للعدد الفعلي.

## **4. هل أدوات&#x20;**`DEC-027`**&#x20;تحقق الهدف أم فيها تضخيم؟**

### **4.1 التقييم المعماري المختصر**

- **SalesGPT:** مرجع ممتاز لتقسيم البيع لمراحل؛ مش مطلوب تثبيته داخل البوت. والخطة نفسها تذكر استلهام أسلوبه مع Python خالص. (`DEC-027_PROPOSED_PLAN.md:23-24`، `TOOLS_AUDIT_AND_TARGETS.md:162-164`).&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

  raw\.githubusercontent.com+1

- **LangGraph:** مفيد لو احتجنا استمرار المحادثة من حالة محفوظة، واستئناف بعد توقف، و`HITL`. عنده فصل بين حالة المحادثة القصيرة الأجل والتخزين طويل الأجل.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://langchain-ai.github.io\&sz=32)

  Docs by LangChain

  - لكن آلة الحالات المطلوبة حاليًا يمكن تنفيذها بـPython وSQLite في البداية. لا داعي لإضافة LangGraph لمجرد وجود سبع حالات في المخطط.
  - استخدمه لاحقًا لو ظهرت حاجة فعلية للتفرعات والاستئناف وإدارة تدفقات معقدة، مع الانتباه لإعداد الحفظ الآمن. ويوجد SQLite checkpointer رسمي للتطوير والاختبارات والتشغيل الخفيف.&#x20;

    [image](https://www.google.com/s2/favicons?domain=https://reference.langchain.com\&sz=32)

    LangChain Reference



- **FastEmbed ONNX:** اختيار مناسب لقيد عدم تثبيت `PyTorch`، بشرط اختيار نموذج متعدد اللغات واختباره على العامية المصرية، لا اختيار النموذج الإنجليزي الافتراضي عشوائيًا.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub+1

- **sqlite-vec:** مناسب كتجربة جانبية، وليس كاعتماد إنتاجي مبكر؛ لأنه لا يزال قبل إصدار `1.0` ويعلن احتمال تغييرات كاسرة للتوافق.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub

- **LightRAG وGraphiti:** الاتنين لهم قيمة، لكن جمع الاثنين من أول مرحلة زائد. الأفضل اختيار واحد وفق مشكلة محددة، أو بناء طبقة علاقات زمنية بسيطة في SQLite أولًا.

- **Mem0:** لا أوصي بإضافته بالتوازي مع Graphiti وLightRAG قبل تحديد وظيفة مستقلة له؛ وإلا هنعمل أكثر من مخزن للذاكرة والعلاقات.

- **DSPy:** مفيد لتحسين قوالب الـLLM بناءً على مقياس وبيانات، لكنه ليس نظام تعلم ذاتي بلا حدود ولا ضمانًا لإتمام الصفقات. لازم مجموعة تدريب وتقييم واختبار مستقلة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub+2

- **Instructor:** يمكن استخدامه عند الحاجة لإخراج بيانات منظمة والتحقق من شكلها، لكنه لا يحل مشكلة اختراع السعر. السعر يحتاج تحققًا حسابيًا حتميًا.

- **NeMo Guardrails:** أداة مفتوحة المصدر مفيدة للحراسة متعددة المستويات، لكنها ليست اختياري الأول هنا؛ إصدارها الحالي `0.25.0` يتطلب Python من 3.11 إلى أقل من 3.14 وله مجموعة تبعيات ملحوظة، كما أن `LLMRails` القديم أصبح deprecated في الإصدارات الجديدة.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

  GitHub+1

- **Promptfoo:** ممتاز للاختبارات الهجومية ومقارنة النماذج، لكن مكانه بيئة التطوير والاختبارات لا عملية البوت الحية، وبيحتاج Node.js حديثًا لتشغيل الـCLI.&#x20;

  [image](https://www.google.com/s2/favicons?domain=https://www.promptfoo.dev\&sz=32)

  Promptfoo+1

- **Hypothesis:** مفيد لاختبارات الخصائص والقيم الحدّية والكسور وصيغ العملات، وهو أنسب من الاعتماد على سيناريوهات ثابتة فقط.

### **4.2 التركيبة التي أوصي بها بدل تركيب كل الأدوات مرة واحدة**

- **المرحلة الأولى:** Python عادي + SQLite + آلة حالات صريحة + `pricing_calculator.py` + حراس حتمية + `HITL` الحالي.
- **الاسترجاع:** الاستمرار مع `FTS5`، وبعد قياس الحاجة إضافة `FastEmbed ONNX` بنموذج متعدد اللغات، وتجربة `sqlite-vec` في قاعدة منفصلة.
- **العلاقات الزمنية:** جداول SQLite عادية بعلاقات ومصادر وتوقيتات، ثم مقارنة `Graphiti` أو `LightRAG` عند ظهور حاجة لا يحلها التصميم البسيط.
- **المحاكاة:** `Self-Play` مع عملاء اصطناعيين، وبيانات اختبار مجهولة الهوية.
- **التحسين:** DSPy في بيئة منفصلة، والتعديلات تظل مرشحة تنتظر اعتماد المالك.
- **الحماية:** قواعد Python حتمية أولًا، ثم `Promptfoo` و`Hypothesis` لاختبارها. لا أرى ضرورة لتثبيت `NeMo Guardrails` في أول تنفيذ.

**السبب:** قوة النظام مش في عدد المكتبات. القوة في أن كل مرحلة لها حالة صحيحة، ومصدر بيانات محدد، وسعر موثق، وحارس يرفض الخطأ، ومسار تصعيد للمالك.

## **5. الحاجات الناقصة من خطة&#x20;**`T27-01 .. T27-14`

دي إضافات أعتبرها مطلوبة قبل اعتماد الخطة، حتى لو اتعمل لها تاسكات جديدة بدل حشرها في الـ14 الحالية:

- `T27-00 — Source of Truth & Data Contracts`**:** تعريف ملكية كل قاعدة وملف، وسياسة القراءة والكتابة، ومخططات البيانات، والإصدارات، وعمليات الترحيل والنسخ الاحتياطي.
- `Sales Session Persistence`**:** تخزين حالة الصفقة لكل عميل مع سجل انتقالات يمكن مراجعته واستعادته بعد إعادة تشغيل البوت.
- `Inbox/Outbox & Idempotency`**:** تسجيل تحديثات تيليجرام ومعرّفات الرسائل، ومنع إرسال نفس الرد أو تنفيذ نفس الانتقال مرتين.
- `Payment Verification`**:** حالات واضحة للتحويل المعلن، والإثبات المرسل، والتحقق، والاعتماد، والرفض، والاسترداد؛ وعدم اعتبار مجرد كلام العميل إثباتًا نهائيًا.
- `Consent & Follow-up Policy`**:** متابعة الخمس دقائق تكون مشروطة بسياق العميل وموافقته، مع إلغاء المتابعة عند الرفض أو طلب عدم التواصل.
- `Human Escalation`**:** تحديد متى يتوقف البوت ويحول الحالة للمالك، مثل اختلاف السعر أو إثبات مشكوك فيه أو شكوى أو نقص معلومات مهمة.
- `Privacy/Retention`**:** منع دخول البيانات الخام الحساسة إلى `run_log.jsonl` أو سجلات المحاكاة، مع سياسة حذف واحتفاظ، وتعقيم دلالي لحقول التفضيلات والملاحظات، وليس فقط إخفاء التوكنات والأرقام القومية.
- `Provider Reliability & Cost`**:** تحديد المهلة الزمنية، وحدود إعادة المحاولة، والتحويل الاحتياطي بين المزودين، وسقف التكلفة والطلبات لكل اختبار وموديل.
- `RAG Provenance`**:** كل معلومة مهمة مسترجعة، خصوصًا السعر أو قرار قديم، يكون معاها مصدرها وتاريخ صلاحيتها وثقتها؛ ولو مفيش دليل كافٍ، يطلب النظام مراجعة بدل ما يخمّن.
- `Observability`**:** قياس زمن الرد، ومعدل فشل المراحل، وأسباب توقف الصفقات، والأخطاء السعرية، والتحويل للمالك، والرفض، والمتابعة التي أُلغيت.
- `Rollback & Kill Switch`**:** آلية ترجع فورًا للقالب السابق أو توقف الردود الآلية من غير فقد بيانات أو تكرار رسائل.

**تصحيح مهم لهدف البيع:** صياغة «العميل لا يخرج إلا بإتمام الصفقة» لازم تُترجم هندسيًا إلى: «البوت يوصّل العميل لأفضل خطوة تالية، أو يسجل سبب عدم الإتمام بوضوح، ويحترم قرار العميل». مش إلى ضغط مستمر أو رسائل استعجال حتى يشتري. ده متسق أكثر مع ملاحظة الخطة نفسها عن الإلحاح المتكرر بوصفه سلوكًا مطلوبًا إصلاحه. (`DEC-027_PROPOSED_PLAN.md:8-14`).&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

raw\.githubusercontent.com



## **6. ترتيب التنفيذ المقترح بعد اعتماد المالك**

الحالة الحالية: NO-GO

**مش أوصي بتنفيذ&#x20;**`DEC-027`**&#x20;الآن.** الترتيب الأنسب عند صدور موافقة المالك:

- **بوابة صفر — إصلاح&#x20;**`DEC-026`**:**
  - إصلاح Pagination على مستوى المحادثات.
  - إصلاح حارس السعر لما بعد الـLLM.
  - وضع قواعد واضحة لحماية المحتوى الخاص داخل حقول البروفايل.
  - تشغيل الاختبارات المطلوبة والتأكد من أن `verify --public-repo` و`tools-audit` ناجحان.
- **الخطوة 1 —&#x20;**`T27-00`**&#x20;جديد:**
  - توثيق مصدر الحقيقة، وملكية قواعد البيانات، ومخططات الرسائل والعروض والحالات، وبصمات مصادر البيانات.
- **الخطوة 2 —&#x20;**`T27-01`**&#x20;بمحدودية:**
  - بناء مساحة واحدة لموديل واحد أولًا، مع قفل عزل حقيقي، ومنع الوصول خارج المساحة، ومدخلات مشتركة للقراءة فقط.
  - لا تنشئ عشرات المساحات قبل إثبات نجاح العزل.
- **الخطوة 3 —&#x20;**`T27-02`**:**
  - بناء قالب الكاشير التجاري الموحد كسياسة، مع منع تخزين الأسعار المتغيرة داخله.
- **الخطوة 4 —&#x20;**`T27-12`**:**
  - إصلاح حارس الـLLM وتقويته، وإثبات عدم مرور سعر خاطئ قبل ربطه بالبوت.
- **الخطوة 5 —&#x20;**`T27-04`**:**
  - بناء آلة الحالات على مساحة اختبار واحدة، من غير إضافة LangGraph في البداية.
- **الخطوة 6 —&#x20;**`T27-05`**&#x20;و**`T27-06`**:**
  - معالجة الاعتراضات، ثم تحديد الخطوة التالية، ثم الانتظار والتحقق والإغلاق أو الانسحاب.
- **الخطوة 7 —&#x20;**`T27-03`**:**
  - مقارنة الموديلات بنفس مجموعة الاختبارات بعد ثبات المسار الأساسي، وبطريقة عمياء وقابلة للتكرار.
- **الخطوة 8 —&#x20;**`T27-09`**&#x20;و**`T27-11`**:**
  - المحاكاة الذاتية وتجميع الأسئلة التي لم يعرف النظام إجابتها.
- **الخطوة 9 —&#x20;**`T27-10`**:**
  - تحسين القوالب باستخدام DSPy خارج البوت الحي، مع مجموعة اختبار مستقلة واعتماد `HITL`.
- **الخطوة 10 —&#x20;**`T27-07`**:**
  - إضافة البحث الدلالي بعد إنهاء طابور المحادثات والتحقق من جودة البيانات، ثم مقارنة نتائجه مع `FTS5`.
- **الخطوة 11 —&#x20;**`T27-08`**:**
  - لا يبدأ إلا إذا أثبتت اختبارات الاسترجاع أن البحث الحالي مع الجداول الزمنية لا يكفي. اختَر Graphiti أو LightRAG، وليس الاثنين افتراضيًا.
- `T27-13`**&#x20;يعمل من البداية:** اختبارات خصائص وأمان وRegression وتوازٍ في كل مرحلة، مش مرحلة منفصلة في آخر المشروع.
- `T27-14`**&#x20;آخر خطوة:** ابدأ باختبار Sandbox، وبعد نجاحه اطلب موافقة منفصلة وصريحة على اختبار البوت الحي. لا تعتبر وجود الاختبار الحي داخل التاسك تصريحًا تلقائيًا بإرسال رسائل للعملاء.

### **بوابات القبول قبل أي انتقال**

- لا تنتقل أي مرحلة لمجرد أن الكود اتكتب؛ لازم تنجح اختبارات القبول التابعة لها.
- كل تغيير في قالب عام أو قاعدة بيانات مشتركة يتطلب مراجعة و`HITL`.
- لا يوجد تفعيل تلقائي لقالب فائز من `Self-Play`.
- لا يوجد رفع للصور أو تشغيل للوجن الخارجي ضمن هذه الخطة.
- لا يُسمح لأي موديل بإنشاء سعر أو خصم أو إثبات دفع من عنده.
- لازم يكون فيه Rollback واضح قبل تجربة أي نسخة جديدة على بوت حي.

## **7. نتائج أوامر الاختبار المطلوبة**

لم يتم تشغيلها

بسبب فشل الـclone وعدم توفر نسخة تشغيل محلية، النتائج لكل الأوامر هي:

- `python -X utf8 -m unittest -v`\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**
- `python -X utf8 -m pytest -q`\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**
- `python -X utf8 cli.py evals`\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**
- `python -X utf8 cli.py verify --public-repo`\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**
- `python -X utf8 cli.py tools-audit`\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**
- `tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence` — عدة مرات متتالية\
  **[غير مختبر تشغيلّياً — لا تتوفر بيئة تنفيذ]**

وجود اختبارات في الملفات لا يُحسب نجاحًا تشغيليًا. كذلك نتائج الاختبارات القديمة الموجودة داخل سجل المحادثات لا تثبت نجاح النسخة الحالية؛ لازم تتعاد على نسخة الكومِت المعتمدة.

## **8. الحكم النهائي**

- **على&#x20;**`DEC-026`**:** فيه إصلاحات صحيحة وملموسة في الكود، منها استعادة التوثيق، تحسين التوازي، Pagination داخل الرسالة، دعم الكسور، إصلاح `/hitl`، ورفض مفاتيح رسوم غير معتمدة. لكن لا أعتبره مغلقًا بالكامل بسبب مشاكل اكتمال مزامنة المحادثات، وحدود حارس الأسعار، وحماية البيانات الخاصة في بعض حقول البروفايل.
- **على&#x20;**`DEC-027`**:** الخطة قوية كاتجاه، لكنها متضخمة في عدد أدوات الـRAG والـGraph والـGuardrails قبل تثبيت أساسيات الحالة والمصدر الموحد للبيانات. الأفضل البدء بآلة حالات بسيطة ومحرك سعر حتمي وحراسة قوية، ثم إضافة البحث الدلالي والجراف فقط بعد إثبات الحاجة.
- **قرار التنفيذ:** `NO-GO` حاليًا. يتحول إلى `GO` للتنفيذ المرحلي بعد إغلاق عيوب `P1` في `DEC-026`، ونجاح الاختبارات الفعلية، واعتماد المالك للخطة المعدّلة.

**ما اتغيرش أي ملف في المستودع خلال المراجعة دي، ومفيش أي سطر من&#x20;**`DEC-027`**&#x20;تم تنفيذه.**






لسه شغال: دي جولة ثالثة على الكومِت الجديد. هعمل `clone` نظيف وأقرأ `DEC-027_PROPOSED_PLAN.md` وأشغّل الأوامر.

# تقرير مراجعة `DEC-026` ومراجعة خطة `DEC-027` عند `6657230`

الخلاصة: `DEC-026` اتقفل في أغلب نقاطه والأوامر كلها خضراء، لكن لسه فيه 3 ثغرات حقيقية في البوت الحي (ذاكرة الكمية، حارس الأسعار بعد الـ`LLM`، تطهير الرقم القومي). وخطة `DEC-027` سليمة في الفكرة، لكن ترتيبها وبعض أدواتها محتاجين تعديل قبل ما تبدأ.

## 1. نطاق القراءة والبيئة

- **البيئة:** `git clone` نظيف على `main`، و`git rev-parse HEAD` = `6657230`. كومِت `9ae0221` موجود. الفرق بين `9ae0221` و`6657230` مفيهوش أي تغيير كود (`.py` أو `.json` أو `.ini`)، يعني `DEC-026` هو آخر كود فعلي. عندي `Shell` وبحث ويب.
- **اللي قريته كامل:** `DEC-027_PROPOSED_PLAN.md`، والكود المتغير في `DEC-026` (فروق `7bc97e1..HEAD` في `profile_dual_store.py` و`backfill_organizer.py` و`simulator.py` و`tools_audit.py`).
- **اللي قريته جزئياً:** `pricing_calculator.py` و`smart_sales_bot.py` و`persona_guard.py` و`gan_trainer.py` بالـ`grep` والاختبار، مش سطر بسطر.
- **اللي ما قريتهوش:** `zizo/qa_parts/part_14..20` (~7 آلاف سطر)، و`ZIZO_MEMORY_360.json`، و`OPEN_BACKLOG_360.md`، و`DECISIONS_HISTORY.md` كاملين. أي حكم بيعتمد عليهم `[غير مؤكد من القراءة المتاحة]`.
- **ملاحظة:** ما فيش `state/pipeline.db` في الـclone، فأي حكم على `FTS5` وجودة الاسترجاع على بيانات حقيقية `[غير مختبر]`.
- **سلامة:** كل الاختبارات اليدوية اتعملت في `/tmp/iso3`، و`git status` على الـclone الأصلي فاضي بعد الأوامر الأربعة.

## 2. القسم الأول: مراجعة تنفيذ `DEC-026`

**اللي اتقفل فعلاً `[✅]`:**
- **حذف سطور `TOOLS_AUDIT_AND_TARGETS.md`:** الملف كان 25 سطر عند `7bc97e1` (170 عند `ca53f98`)، دلوقتي 222. من 132 سطر غير فاضي في النسخة القديمة، 2 بس ناقصين (عدّادات قديمة). فيه حماية في `engines/tools_audit.py`: ترفض لو لقت أكتر من كتلة تلقائية، وترفض الكتابة لو الجزء اليدوي هيتقلّص. وأمر `tools-audit` ما بيغيّرش حاجة لما اتشغّل (`git status` فاضي).
- **قص 400 رسالة:** مفيش `LIMIT 400` في `engines/`. فيه pagination بـ`page_batch = 2000` ودعم `truncated_by_size` (`profile_dual_store.py:720-783`). سقف الـ5MB بالرقم ما تأكدتش منه.
- **`backfill_organizer.py`:**
  - الـSQL بيستخدم `json_valid/json_extract` (206-207، و244-245)، فبيتجاوز صيغة `{"status": "done"}`.
  - الـ`DRY RUN` على `mode=ro` (233، و561، و566).
  - فشل لين بيروح لليِن التاني عبر `failed_by` (469-475) وإعادة الحزمة (440-446).
  - الـWatchdog بحد `1800` ثانية (807)، وخيط مراقبة (839-866).
  - اختبار التوازي اتشغّل 8 مرات: كلها `OK` (0.09-0.15 ثانية للواحد).
- **الأرقام والكسور:** `1.5M` و`3.25M` و`ربع مليون` و`مليون ونص` و`٣٫٢٥ مليون` و`1,5M` كلها اتفهمت صح في الـparser وفي الشات.
- **الدفع:** `fee_paypal` اتمنع بـ«وسيلة غير معتمدة». وفي الشات `تيلدا/اتصالات/أورنج` بتتحول لـ`other_wallets`.
- **الرقم القومي:** الأرقام الهندية اتحجبت، وكشف التكرار بالبصمة اشتغل (`compare_profiles` و`investigate_identity_claim`)، والخام في `raw` و`smart` و`identity_index` مفيهوش الرقم.
- **`likes/dislikes`:** الرقم القومي والتوكنز اتحجبت (`github_pat_` اتحجبت).
- **`persona_guard`:** اتحسّن كتير. «الذكاء الاصطناعي بتاع المتجر» و«بوت المتجر» و«برنامج ذكي مش بشر» و«ذكاء  اصطناعي» بمسافتين، كلها اترفضت. و«مساعد ذكي… #سنيورة_شهد» اتقبلت.
- **`pytest.ini` و`.env.example`:** `pytest -q` على الجذر يرجع `71 passed`، و`voice_transcriber` لوحده `801 passed`. و`!.env.example` اتحط في `.gitignore:30` و`:46`.
- **`/hitl ... راجع تاني`:** متوصّل (`smart_sales_bot.py:302-303`).
- **قيود المالك:** صفر صور متتبّعة، و`order_ops` مش مستورد في `telegram_bot/` (غير موصول). متطلبات المشروع مفيهاش `torch` ولا `whisper` ولا `baileys`. الكلمات دي موجودة بس كقوائم حظر (`engines/prompts_pack.py:18`، و`guards/integrity_guard.py:154`).

**اللي لسه فيه ثغرة `[⚠️]` (مرتبة بالخطورة):**

- **P1 — الكمية القديمة بتغلب التصحيح (`simulator.py:462, 469-470, 79`):**
  - البوت بيجمّع آخر 8 رسايل للعميل في نص واحد (`combined_ctx`) ويطلّع الكمية من أول رقم لقاه، يعني الأقدم.
  - جربت: «عايز أبيع 2M» ثم «خليها 1M كوينز» ثم «بس أنا قصدي 1 مليون» ثم «طب 500K بدل كده». كل مرة الكمية فضلت `2M` والحساب رجع `1950.0` للـ2M. وده تسعير غلط للعميل.
  - نفس المنطق ممكن يرجّع كمية من محادثة قديمة لعميل راجع بعد أيام. المنصة والدفع بيتأثروا بنفس الشكل (أول كلمة في القائمة هي اللي تكسب).
  - ما فيش تأثير على الأمان، بس ده بيطلّع أرقام غلط للعميل.

- **P1 — حارس الأسعار بعد الـ`LLM` (`simulator.py:251-285`، وبيتنادى عند السطر 653):** جربت 11 رد:
  - اترفض: «2500 جنيه» لما الصح 1950، و«900 جنيه» لما السعر مش منشور.
  - **عدّى:** «سعر المليون 1200» (بدون وحدة)، ورد فيه رقمين واحد صح وواحد غلط، و«هديك خصم خاص 10%»، وسعر مخترع لما السعر منشور بس مفيش `pricing_quote`، و«900ج».
  - السبب إن مقارنة الأرقام بتاخد بس الأرقام اللي وراها «جنيه/ج.م/egp/دولار»، ومفيش فحص للخصومات.

- **P1 — الرقم القومي والخصوصية (`profile_dual_store.py:_strip_hard_secrets`, `_hash_national_id`):**
  - الرقم القومي مكتوب بمسافات أو شرطة (`2990 1011 234567`) أو (`29901011-234567`) **ما اتحجبش**.
  - البصمة `nid_...` بتتعمل `SHA-256` بملح من `config/local_paths.json` (السطر 66)، وده ملف في `.gitignore` وغير موجود في الـclone. يعني من غير ما المالك يحط `privacy_salt` على جهازه، البصمة بدون ملح وبتتنشر في `archive/profiles/identity_index.json`. بنية الرقم القومي معروفة (قرن + تاريخ + محافظة)، فتخمين بالقاموس ممكن `[تقدير]`. دلوقتي مفيش `nid_` في الأرشيف العام، بس هتظهر أول ما يتعمل `sync-dual-profiles`.
  - أرقام الموبايل والإيميلات في `likes/dislikes` بتفضل زي ما هي: ده يطابق سياستك، مش بلاغ.

- **P2 — وسيلة دفع مش معروفة بتتحل بصمت:** «باي بال» و«يو اس دي تي» بالعربي ما بيتعرفوش، فالحساب بيرجع بـ`vodafone_cash` من غير تنبيه للعميل.
- **P2 — `buy_coins` بيتسعّر بـ`merchant_sell_per_1m`:** المنطق متنفّذ زي ما ذكرت (`pricing_calculator.py:315-319`، و`simulator.py` عند اختيار الاتجاه)، بس ده سعر البيع للتاجر مش سعر بيع للعميل. المالك مقالش في الملفات اللي قريتها إنه نفس السعر `[غير مؤكد]`، ويحتاج تأكيد منه.
- **P2 — `persona_guard`:** لسه بيعدّي «ر و ب و ت» بحروف متفرقة، و«A.I»، و«I'm a chatbot»، و«موديل لغوي كبير».
- **P2 — `backfill_organizer.py:967`:** لسه `time.sleep(30)` ثابت لما الاتنين يفشلوا، رغم إن فيه حالة `cooldown_backoff`.
- **غير مختبر:** «طمأنة السحب»، وقاموس `كم/كام`، ومزامنة مسار الـ`GROUNDED_PRICING_JSON`. الاسم ده مش موجود في الكود. اللي موجود نص عادي `pricing_hint` بيتحقن في برومبت الـ`LLM` (`simulator.py` حوالي 440-520).

## 3. القسم الثاني: مراجعة خطة `DEC-027`

### التكامل والتعارضات (`T27-01..14`)
- **`T27-04` (آلة الحالات) محتاجة حالة جلسة مخزّنة.** دلوقتي الحالة بتتبنّى كل رسالة من آخر 8 رسايل، وده سبب الثغرة الأولى فوق. إصلاح هذا شرط قبل أي مرحلة تانية.
- **تعارض في `T27-04`/`T27-06`:** المرحلة `followup_5m` محتاجة مؤقت يشغّل `check_due_followups`، لكن `order_ops.py` معزول بقرارك وغير موصول. يا إما المرحلة دي تتأجل، يا إما تتحاكى في المحاكي بس.
- **حماية بيانات تسجيل الدخول:** المرحلة `payment_method_and_intake` لازم ما تطلبش إيميل أو باسورد أو أكواد EA في البوت. أضف حارس واختبار يمنعه، لأن التحقق بيتم في سيستم التاجر الخارجي.
- **`T27-01` مساحات `workspaces/models/<id>/model_brain.db`:**
  - مش واضح إيه هو «الموديل» هنا. المزودين الموجودين `Doko` و`Shelby` بس، يعني المقارنة الفعلية بين اتنين.
  - مصنع بقواعد بيانات وملفات أوزان لكل واحد تضخيم. الأبسط: `run_id` في جدول واحد `experiments.db` ومجلد `state/arena_runs/<run_id>/`.
  - أي حاجة تتولّد لازم تتحط في `.gitignore` ويفشل `verify --public-repo` لو لقى `*.db` متتبّع.
- **`T27-02` قالب الكاشير (تجار وصين و`USD/EGP` و`USDT`):** `pricing_calculator.py` فيه بس شرائح الكوينز و5 وسائل تحويل. أي رقم عملة أو سعر صرف خارج `pricing_live.json` هيبقى مصدر اختراع. الحل: أي طلب خارج النطاق يرد بـ«هسأل المالك» مش برقم.
- **`T27-05` التفاوض:** حارس الهامش (`min_margin_25_per_1m`) بيتحقق وقت الحفظ، مش وقت المحادثة. التفاوض الآمن يحتاج سلّم خصومات يحدده المالك في الإعدادات (`BIZ-Q*` لسه مفتوح)، وإلا الوكيل ما يتفاوضش خالص.
- **`pipeline.db` و`archive/`:** الفتح لازم `mode=ro` (زي `backfill_organizer.py:233`). وأثناء تشغيل `start_organizer.ps1` الحي مش مختبر إن قراءة الـWAL آمنة `[غير مختبر]`.

### قدرة «من طقطق لسلام عليكم» والـ`RAG`
- **`SalesGPT + LangGraph`:** هندسة المراحل (7 مراحل بجدول انتقالات) تتبني في ~150 سطر بدون تبعية. استعمل الفكرة، مش المكتبات. `SalesGPT` و`LangGraph` ما اتحققتش من تبعياتهم `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`.
- **`Graphiti`:** اتحققت من الـREADME: محتاج Neo4j 5.26 أو FalkorDB أو Kuzu أو Neptune، ومفتاح OpenAI افتراضياً (بدائل Gemini وAnthropic وGroq)، وبينبّه على الحاجة لـStructured Output وإن التزامن لازم يبقى قليل بسبب أخطاء 429. مع المزودين الحاليين (واجهات ويب مجانية) ده مش مناسب.
- **`LightRAG` و`mem0`:** نفس مشكلة الاستخراج بالـ`LLM` على آلاف المحادثات. ما اتحققتش منهم بالتفصيل `[يتطلب بحث ويب حي]`.
- **البديل الأدق:** جدول علاقات في `SQLite` (`entity_edges`) فيه `valid_from/valid_to` و`recorded_at/expired_at` (محورين زمنيين زي `Bitemporal` الحقيقي، الخطة فيها محور واحد بس)، ويتغذّى من الموجود في `profile_dual_store` (هواتف وإيميلات وبصمات وألقاب). واستعمل الـ`LLM` بس لاستخراج الألقاب بدفعات محدودة.
- **`T27-07`:** `FastEmbed + sqlite-vec` تأجيله لما الطابور يخلص مظبوط. جودة النموذج مع اللهجة المصرية محتاجة مجموعة اختبار ذهبية قبل الاعتماد `[يتطلب تحقق]`.

### التعلم الذاتي (`T27-09/10`)
- **العميل المحاكي والبائعة من نفس النموذج:** نسبة الإغلاق هتطلع مبالغ فيها. اعتمد مقياس بقيود صلبة: أي خطأ سعر أو هوية أو خصوصية = صفر، وبعدها بس حسّن الإقناع. وقيّم على محادثات حقيقية محجوزة من الأرشيف مش مصطنعة بس.
- **الاستهلاك:** مئات الجولات × 3-8 أدوار × أكتر من نداء `LLM` هتنافس `start_organizer.ps1` على نفس لينز `Doko/Shelby` وعدّاد `net_meter`. لازم جدولة: المحاكاة بعد انتهاء الطابور.
- **`DSPy`:** المُحسّنات بتحتاج نداءات كتير ومخرجات منظمة، وده مش مضمون مع المزودين دول `[يتطلب بحث ويب حي]`. النسخة الواقعية: اختيار أمثلة من المحادثات الناجحة بدرجات، ومقارنة صيغ البرومبت بفاصل ثقة.
- **`T27-10` معتمد على `ARB-Q3`** وهو قرار مفتوح عند المالك، فالتاسك متوقف لحد ما يتحسم.

### الحراس (`T27-12/13`)
- **`NeMo-Guardrails`:** اتحققت: بيستخدم `annoy` وبيطلب مترجم C++ (على Windows: Microsoft C++ Build Tools 14+)، وبايثون 3.11-3.13 من النسخة 0.25. وده بيزوّد تعقيد وتبعيات. الأدق: مدقق حتمي (`regex` + مخطط `JSON`) بعد إصلاح الثغرات اللي فوق، وده أقوى من حارس معتمد على `LLM` في موضوع الأرقام.
- **`Instructor`:** محتاج مزود يدعم مخرجات منظمة، وده مش مضمون مع مزودينا `[يتطلب بحث ويب حي]`.
- **`pytest-rerunfailures` للتوازي:** غلط الأداة. إعادة التشغيل بتخفي السباقات. الصح: تكرار الاختبار (N مرات) وإصلاح السباق لو ظهر. و`promptfoo` أداة Node (إضافة سلسلة أدوات جديدة) `[يتطلب تحقق]`.

### الحاجات الناقصة
- **`T27-00` (مفقود):** إصلاح تعاقب الرسايل وحالة الجلسة المخزّنة + سدّ ثغرات الحارس + الرقم القومي المنسّق + ملح الخصوصية.
- **مجموعة اختبار ذهبية** من الأرشيف الحقيقي (لهجة مصرية، أسعار، اعتراضات) قبل ما تبني أي حاجة، تكون هي شرط القبول لكل تاسك.
- **ميزانية حصص وجدولة بين الـ`organizer` والمحاكاة.**
- **علم تشغيل لكل مرحلة في `config/settings.json`، ووضع ظل (`shadow mode`):** تتشغل آلة الحالات جنب الرد الحالي وتتقارن من غير تأثير على العملاء قبل التحويل.
- **تسليم للمالك (`handoff`):** متى البوت يقف ويستدعيك (شكوى، نزاع، مبلغ كبير)، وده مرتبط بـ`CRM-Q4` المفتوح.
- **معالجة الصور والإيصالات** في آلة الحالات مع `active_live_bot_rules`.
- **سجل تتبع لكل محادثة** بعد التطهير.
- **شرط قبول لكل تاسك:** 
  - `T27-04/05/06`: اختبار تسلسل متعدد الرسايل (تصحيح كمية ووسيلة دفع) + عدم طلب بيانات دخول.
  - `T27-12`: كل حالات الثغرات اللي فوق + اختبار `Hypothesis` على الكسور.
  - `T27-01`: فشل `verify --public-repo` لو ظهر `*.db` متتبّع.
  - `T27-09/10`: صفر خطأ سعر في مجموعة الاختبار الذهبية.

### أولوية التنفيذ و`GO / NO-GO`
- **`GO` الآن:** (1) `T27-00` كإصلاح صغير. (2) المجموعة الذهبية وأداة التقييم (بديل مبسط لـ`T27-03`). (3) `T27-12` كمدقق حتمي. (4) `T27-04/05/06` داخل `simulator.py` على مساحة واحدة وبوضع ظل.
- **بعد انتهاء الطابور وحسم `ARB-Q3`:** `T27-09/10` و`T27-07`.
- **`NO-GO` بالشكل الحالي:** `T27-01/02` (مصنع المساحات وقالب الكاشير)، و`T27-08` بـ`Graphiti/LightRAG`، و`NeMo-Guardrails`، لحد ما يتثبت إن البدائل الأخف مش كافية.
- **رد على سؤال الخطة رقم 2:** ابدأ بآلة الحالات داخل `simulator.py` على مساحة واحدة. المصنع بعدين، ولما يبقى فيه مرشحين فعليين للمقارنة.

## 4. دليل الاختبارات (مخرجات حرفية)

```
$ python -X utf8 -m unittest -v
Ran 71 tests in 5.706s
OK

$ python -X utf8 -m pytest -q          (من الجذر)
71 passed in 6.21s

$ python -X utf8 cli.py evals
{"ok": true, "glossary_negatives_total": 15, "glossary_negatives_failed": [],
 "prompt_injection_total": 10, "prompt_injection_failed": [],
 "bot_intents_total": 29, "bot_intents_failed": [], "bitemporal_and_lint_ok": true}

$ python -X utf8 cli.py verify --public-repo
{"ok": true, "error_count": 0, "errors": []}

$ python -X utf8 cli.py tools-audit
{"ok": true, "errors": [], "warnings": [],
 "counts": {"partial": 6, "target": 28, "adopted": 15, "benchmark": 5, "deferred": 5, "total": 59},
 "stale": []}

$ (voice_transcriber) python -X utf8 -m pytest tests
801 passed in 81.21s
```

- **اختبار التوازي** (`test_parallel_doko_and_shelby_lanes_and_net_meter_persistence`): 8 مرات متتالية، كلها `OK`. زمنه 0.1 ثانية تقريباً، فغالباً بيستخدم مزودين وهميين `[غير مؤكد]`، يعني ما اتجربش تحت ضغط فعلي.
- **عدد الأدوات:** `59`، مش `48` اللي في الطلب `[الرقم اتغيّر عن اللي وصفته]`.

## 5. خارطة التنفيذ المرتبة

- **1) `simulator.py:462-470, 79`:** خلّي الكمية والمنصة والدفع تتاخد من أحدث رسالة بدل أول رقم في النص المجمّع، وخزّن حالة الجلسة. التحقق: متتالية «2M ثم خليها 1M» ترجع `1M`، ومحادثة قديمة ما تتحسبش على عميل راجع.
- **2) `simulator.py:251-285`:** وسّع الحارس: أرقام من غير وحدة، والرد المختلط، وحالة «منشور وبدون `pricing_quote`»، والخصومات والنسب. التحقق: الـ11 حالة اللي جربتها كلها تتصنّف صح، واختبار `Hypothesis` على الكسور.
- **3) `profile_dual_store.py`:** أحجب الرقم القومي بمسافات وشرطات، واجبر `privacy_salt` يتولّد أول مرة ويتحط في `config/local_paths.json` (المحلي). التحقق: `_strip_hard_secrets("2990 1011 234567")` يرجع `[REDACTED_NATIONAL_ID]`، وبصمتين لنفس الرقم بملحين مختلفين مختلفتين.
- **4) `simulator.py`:** ردّ واضح لما وسيلة الدفع مش معروفة أو مرفوضة (`باي بال`، `يو اس دي تي`) بدل الافتراض الصامت.
- **5) `persona_guard.py`:** تطبيع الحروف المتفرقة و`A.I` و«موديل لغوي». التحقق: `cli.py evals`.
- **6) `backfill_organizer.py:967`:** `backoff` أُسّي مع `jitter` بدل الـ30 ثانية الثابتة.
- **7) اسأل المالك:** هل عميل شراء الكوينز يتسعّر بـ`merchant_sell_per_1m`؟
- **8) بعدها فقط:** ابدأ `DEC-027` بترتيب الـ`GO` فوق.

لو تحب، أجهز لك إصلاحات 1 و2 و3 جاهزة للتطبيق مع اختباراتها.












استلمت الطلب، وفحصت ما أمكن من الكود والوثائق على الكومِت `6657230` (مع تنفيذ `DEC-026` عند `9ae0221`). **لا توجد بيئة `Shell`**، فكل ما يلي مبني على قراءة مباشرة للملفات من GitHub، مع التصريح الصريح بأي نقطة لم أستطع تأكيدها تشغيليًا. الالتزامات المطلوبة (عدم تنفيذ أي سطر من `DEC-027`، وعدم لمس البوت الحي أو الصور أو لوجن التاجر) مُحترمة بالكامل.

---

### 1. نطاق القراءة والبيئة

- **البيئة:** لا يوجد `Shell` ولا `git clone`، والمراجعة تمت بقراءة روابط GitHub. **لم أشغّل أي أمر من الأوامر الخمسة**، ولا أستطيع تأكيد أي رقم من أرقام الاختبارات.
- **ملفات فُتحت فعلياً عند `6657230`:**
  - `DEC-027_PROPOSED_PLAN.md` (السطور 0–139 من 175؛ لم أقرأ السطور 140–175).
  - `engines/backfill_organizer.py` (السطور 0–239 من 347).
  - `engines/profile_dual_store.py` (السطور 0–241 من 385).
  - `guards/public_repo_sanitizer.py` (السطور 0–34 من 161).
  - `DECISIONS_HISTORY.md` (السطور 275–305، وتأكيد وجود `DEC-026` في السطر 278).
- **لم أفتح:** `pricing_calculator.py`، `simulator.py`، `smart_sales_bot.py`، `gan_trainer.py`، `tests/test_enterprise_suite.py`، `zizo/qa_parts/part_14..part_20`، `TOOLS_AUDIT_AND_TARGETS.md`، `state/tools_catalog.json`. **`[غير مؤكد من القراءة المتاحة]`** لأي ادعاء يخص هذه الملفات.
- **بحث ويب حي:** لا يوجد. أي أداة جديدة أذكرها ستكون بوسم `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`.

---

### 2. مراجعة تنفيذ `DEC-026` (الكومِت `9ae0221`)

#### 2.1 إغلاق ثغرات `7bc97e1`

- **حذف 145+ سطر من `TOOLS_AUDIT_AND_TARGETS.md`:** `[✅ يبدو مغلقًا وثائقيًا]`  
  `DECISIONS_HISTORY.md` السطر 283 ينص صراحةً: “استرجاع الشرح المفقود في `TOOLS_AUDIT_AND_TARGETS.md` (145+ سطر)”. لم أفتح الملف بنفسي لأتحقق من العدد، لكن السجل يوثق الإصلاح.

- **تسريب `likes/dislikes/nicknames/smart/*.md/identity_index.json` والرقم القومي الهندي:** `[✅ منفذ بالكود]`  
  - `profile_dual_store.py` السطر 10: `_DIGIT_TRANS` يحول الأرقام الهندية إلى لاتينية قبل أي معالجة.
  - السطر 105–107: `joined_raw` يُطهر بـ `_strip_hard_secrets` **قبل** استخراج أرقام الهواتف، والتعليق صريح: “Scrub 14-digit National IDs & live tokens BEFORE phone/email regex matching so NID digits never leak as phones”.
  - السطر 41–43: `_sanitize_meta_value` يطبق `_strip_hard_secrets` على أي `str` داخل `source_meta` (بما فيه `likes`/`dislikes`/`nicknames`).
  - `public_repo_sanitizer.py` السطور 8–9: `SHIELD_PATTERNS` تستثني صراحةً `sk-...`/`sk-or-v1-...` من حماية الـ hex. هذا إصلاح مباشر لثغرة `sk-`.

- **`Race Condition` في `backfill_organizer.py` والاستعلامات وWatchdog الـ 30 دقيقة:** `[✅ يبدو مغلقًا منطقيًا]`  
  - `backfill_organizer.py` السطر 210: `ThreadPoolExecutor(max_workers=len(lane_list))` — عدد العمّال محدد بعدد المزوّدين (Doko/Shelby)، وليس عددًا عشوائيًا.
  - السطر 205–209: `db_lock` يحمي الكتابة (`_persist_organized_bundle`) والقراءة (`results_by_seq`).
  - السطر 233–234: `PRAGMA journal_mode=WAL; PRAGMA busy_timeout=15000;` عند `apply=True`، وهذا يقلل `SQLITE_BUSY`.
  - **Watchdog `>= 1800s`:** لم أجد كوده في السطور التي قرأتها. **`[غير مؤكد من القراءة المتاحة]`** — قد يكون في الجزء 240–347 الذي لم أقرأه.

- **إلغاء قص 400 رسالة + عدم تخطي المحادثات القصيرة:** `[⚠️ يحتاج تحقق]`  
  - `profile_dual_store.py` السطور التي قرأتها (0–241) لا تحتوي `LIMIT 400`. لكنني لم أقرأ السطور 242–385، ولا أستطيع تأكيد أن `LIMIT` أُزيل تمامًا. السجل (`DECISIONS_HISTORY.md` السطر 289) يقول “إلغاء حد 400 رسالة في `profile_dual_store.py` لصالح Pagination كامل حتى سقف 5 MB”. **`[غير مؤكد من القراءة المتاحة]`**.

- **الكسور المصرية، قفل ما بعد الـ LLM، `/hitl راجع تاني`، `fee_paypal`:** `[⏳ لم أتحقق]`  
  هذه في `pricing_calculator.py`، `simulator.py`، `smart_sales_bot.py`، `gan_trainer.py` — **لم أفتحها**. السجل (`DECISIONS_HISTORY.md` السطور 292–295) يوثق الإصلاح، لكن دون قراءة الكود لا أستطيع التأكيد.

- **`pytest.ini`:** `[⏳ لم أتحقق]` — لم أفتحه.

#### 2.2 مطابقة أوامر المالك

- **تأجيل الصور واللوجن الخارجي:** `[✅ ملتزم]`  
  `DEC-027_PROPOSED_PLAN.md` السطور 70–72 تنص: “`engines/order_ops.py` داخل البوت الحي الآن (يظل مؤجلًا لحين دخول السوق)”. ولا ذكر لرفع الصور في الخطة.
- **عدم إضافة `PyTorch`/`Whisper`/`Baileys`:** `[✅ ملتزم في الخطة]`  
  `DEC-027_PROPOSED_PLAN.md` السطر 36–37 يستخدم `FastEmbed ONNX` و`sqlite-vec`، وليس `PyTorch`. ولا ذكر لـ `Whisper` أو `Baileys`.

---

### 3. كشف أي كسر أو ارتداد متبقٍ (`P0 / P1 / P2`)

- **P0:** لا أرى أي `P0` واضح في الأجزاء التي قرأتها. الثغرات الحرجة (`sk-`، الرقم القومي، `Race Condition`) يبدو أنها عولجت منطقيًا.
- **P1 (محتمل):**
  - **`public_repo_sanitizer.py` السطر 17–23:** `_TAG_STRIP_RE` يحتوي على أجزاء مشوّهة (مثل `?(?:badge|...`). قد يعمل عمليًا، لكنه **يستحق اختبار `sanitize_public_text` على `<citation>` و`<RelatedSearchTerms>`** للتأكد من عدم تسريبها. **`[P1 محتمل - يحتاج تحقق]`**.
  - **Watchdog `>= 1800s`:** إذا لم يكن منفذًا، فقد يبقى `Race Condition` كامنًا تحت أحمال طويلة. **`[P1 محتمل - لم أتحقق]`**.
  - **`profile_dual_store.py` السطر 241:** `if feats.get("phones") or ...` — لم أقرأ باقي الدالة، لكن يبدو أنها تكتب `phones` في `smart` profile. إذا لم تُطهر `phones` من الرقم القومي المسرب، فقد تعود الثغرة. **`[P1 محتمل - يحتاج تحقق]`**.
- **P2 (ملاحظات):**
  - `backfill_organizer.py` السطر 203: `lane_list` قد تكون فارغة إذا لم يكن `providers` صالحًا، لكن الافتراضي `("doko", "shelby")` يمنع ذلك.
  - `DEC-027_PROPOSED_PLAN.md` السطر 38–40: يذكر `GraphRAG` و`mem0ai/mem0` — أدوات ثقيلة قد تتعارض مع قرار “بدون تعقيد البوت الحي الآن”. **`[P2 استراتيجي]`**.

---

### 4. تشخيص المسار الصح والغلط

- **الطريق الهش حاليًا:**
  - **الاعتماد على `summary_text` كـ fallback في `backfill_organizer.py`** (السطور 13–25). لو `msgstore.db` غير متاح، سيعتمد التنظيم على ملخص قديم. الطريق الأقوى: تسجيل `fallback_reason` في `state/backfill_fallback.jsonl` لكل شات، كما اقترحت سابقًا.
  - **`FTS5` فقط للاسترجاع:** `DEC-027` السطر 36–37 يعترف بذلك ويقترح `FastEmbed ONNX + sqlite-vec`، لكنه **مؤجل** (السطر 112: “مؤجلة التنفيذ لما بعد انتهاء طابور الـ 5,265 شات”). هذا يعني أن `RAG` سيظل ضعيفًا في الاسترجاع الدلالي حتى نهاية الطابور.
  - **`GAN` يعتمد على `hitl_review_queue.json`:** قد يتراكم بدون `priority`. `DEC-027` السطر 130–131 يقترح إرسال الترقيات لـ `HITL`، لكنه لا يذكر `priority` أو `due_date`.

- **الطريق الأقوى (حتى لو أبطأ):**
  - **`Hybrid RAG` (`FTS5 + sqlite-vec`) قبل إكمال الطابور:** يمكن تنفيذ `sqlite-vec` على **عينة** من الشاتات المكتملة (مثلاً 500 شات) لقياس الفائدة قبل تعميمها. هذا لا يعطل الطابور، لكنه يعطي بيانات حقيقية عن دقة الاسترجاع.
  - **`fallback_reason` في `backfill_organizer.py`:** صغير جدًا (سطر واحد) لكنه يحسن التشخيص كثيرًا.
  - **`pricing_quote` كهيكل JSON** بدل `pricing_hint` النصي (كما اقترحت سابقًا). هذا يقلل الهلوسة ويجعل `LLM` يفهم التسعير بشكل أفضل.

---

### 5. تريكات تسريع الشغل + تقييم الكتالوج (48 أداة) وإضافات

- **الكتالوج الحالي (48 أداة):** `DECISIONS_HISTORY.md` السطر 285 يقول “توسيع الكتالوج لـ 56 أداة” (وليس 48). **`[غير مؤكد - العدد المذكور في الطلب 48، والسجل يقول 56]`**. لم أفتح `state/tools_catalog.json` للتحقق.
- **Quick Wins مقترحة:**
  - **`fallback_reason` في `backfill_organizer.py`:** سطر واحد، يوثق سبب الـ fallback.
  - **`tqdm`** لعرض تقدم `backfill_organizer.py` و`gan_trainer.py` في التيرمنال.
  - **`Pydantic`** للتحقق من `ZIZO_MEMORY_360.json` و`settings.json` قبل التحميل.
  - **`orjson`** بدل `json` في `atomic_write_json` — أسرع 2–3×. `[يتطلب بحث ويب حي]`.
- **أدوات جديدة مقترحة (لا تخالف القيود):**
  - **`DuckDB`** لتحليلات سريعة على `pipeline.db` و`msgstore.db` بدون تحميل كامل. `[يتطلب بحث ويب حي]`.
  - **`Apprise`** لإشعارات متعددة القنوات عند `HITL` أو فشل المزودين. `[يتطلب بحث ويب حي]`.
  - **`Outlines`** لتوليد ردود مهيكلة من `LLM` (يمنع `{slot}` غير المستبدل). `[يتطلب بحث ويب حي]`.
- **ميزات عالية العائد (`High-ROI`) لإضافتها إلى `OPEN_BACKLOG_360.md`:**
  - **`owner_reply_audit` آلي:** سكريبت يقرأ الأرشيف ويستخرج `(سؤال، رد مالك، تقييم، رد بديل بلهجة السنيورة شهد)` ويغذي `GAN` بـ `preference pairs`.
  - **`fallback_reason` في `backfill_organizer.py`.**
  - **`pricing_quote` كهيكل JSON** بدل `pricing_hint` النصي.
  - **`provider_health_dashboard`** (Streamlit) لمراقبة `provider_persona_scores.json` و`net_meter`.

---

### 6. دليل الاختبارات الفعلية (`Verification Evidence`)

- **`python -X utf8 -m unittest -v`:** **لم أشغّلها.** لا `Shell`. `DECISIONS_HISTORY.md` لا يذكر رقمًا صريحًا في السطور التي قرأتها.
- **`python -X utf8 -m pytest -q`:** **لم أشغّلها.**
- **`python -X utf8 cli.py evals`:** **لم أشغّلها.**
- **`python -X utf8 cli.py verify --public-repo`:** **لم أشغّلها.**
- **`python -X utf8 cli.py tools-audit`:** **لم أشغّلها.**
- **`tests.test_backfill_full_messages.TestBackfillFullMessages.test_parallel_doko_and_shelby_lanes_and_net_meter_persistence`:** **لم أشغّلها.** `test_enterprise_suite.py` لم أفتحه.
- **Dry-Run:** **لم أنفذ أي `Dry-Run`** (`/set_pricing`, `/calc`, `/hitl`, `/vip_add`, `/vip_remove`, تكرار رقم قومي، رفض رد مخالف). **`[غير مختبر تشغيلياً لعدم توفر بيئة تنفيذ]`**.

---

### 7. مراجعة خطة `DEC-027` (`DEC-027_PROPOSED_PLAN.md`)

#### 7.1 التكامل مع المشروع (`Integration Audit`)

- **التاسكات `T27-01..T27-14`** تتكامل بسلاسة مع `pricing_calculator.py` (عبر `T27-10` الذي يشترط “دقة السعر 100% تطابق مع `pricing_calculator.py`”)، ومع `profile_dual_store.py` (عبر `T27-08` الذي يبني `GraphRAG` فوق `entities` و`entity_memories.json`)، ومع `gan_trainer.py` (عبر `T27-09` الذي يستلهم `DSPy` فوق المحرك القائم).
- **نقاط احتكاك محتملة:**
  - **`pipeline.db`:** `T27-01` ينشئ `model_brain.db` مستقلًا لكل موديل، وهذا قد يضاعف حجم التخزين. **`[P2]`** — يحتاج خطة تنظيف (`VACUUM`) دورية.
  - **`archive/`:** `T27-08` (`GraphRAG`) يبني فهرسًا جديدًا فوق `entities`، وهذا قد يتعارض مع `FTS5` الحالي إذا لم يُدمجا بشكل صحيح. **`[P1 محتمل]`**.
  - **`#سنيورة_شهد`:** `T27-12` (`negotiation_guardrail`) يذكر “رفض تلقائي ... يذكر كلمة «أنا مجرد وسيط / ذكاء اصطناعي / روبوت»”. هذا متسق مع `persona_guard`، لكنه يحتاج تكاملًا وثيقًا لتفادي الازدواجية.

#### 7.2 قدرة «من طقطق لسلام عليكم» و`RAG` المتطور

- **`SalesGPT + LangGraph + LightRAG/Graphiti + DSPy + NeMo-Guardrails/Instructor`:** الخطة تبدو **متوازنة** من حيث اختيار الأدوات، لكنها **ثقيلة** إذا نُفذت كلها دفعة واحدة. `LangGraph` و`DSPy` و`LightRAG` كلها أطر كبيرة، وقد تتعارض مع قرار “بدون تعقيد البوت الحي الآن”.
- **هل فيها تضخيم/تعقيد زائد؟** نعم، جزئيًا. `SalesGPT` و`LangGraph` يمكن استبدالهما بـ **`State Machine` بسيط** (كما في `T27-04`) بدون إطار كامل. `DSPy` يمكن استبداله بـ **`promptfoo`** (المذكور في الكتالوج) لتقييم البرومبتات. `LightRAG/Graphiti` يمكن استبدالهما بـ **`sqlite-vec` + جدول `entities`** بسيط (كما اقترحت سابقًا).
- **أدوات مجانية مفتوحة المصدر أدق:**  
  - `promptfoo` (موجود في الكتالوج) لتقييم البرومبتات بدل `DSPy`.  
  - `sqlite-vec` (موجود) للبحث المتجهي بدل `LightRAG`.  
  - `Instructor` (مذكور) لتوليد ردود مهيكلة.  
  - `Hypothesis` (موجود) لاختبارات الملكية (`property-based testing`) بدل `NeMo-Guardrails` في بعض الحالات.

#### 7.3 الحاجات الناقصة أو الفايتة (`Gaps & Missing Tasks`)

- **`owner_reply_audit` آلي:** غير موجود في `T27-01..T27-14`. يجب إضافته قبل `T27-09` (لأنه يغذي `GAN` بـ `preference pairs`).
- **`fallback_reason` في `backfill_organizer.py`:** غير موجود. صغير لكنه مهم للتشخيص.
- **`pricing_quote` كهيكل JSON:** `T27-10` يقيس دقة السعر، لكنه لا يذكر تحويل `pricing_hint` النصي إلى JSON مهيكل. هذا تحسين ضروري لتقليل الهلوسة.
- **`priority` و`due_date` في `hitl_review_queue.json`:** `T27-10` يرسل الترقيات لـ `HITL`، لكنه لا يذكر أولوية أو موعدًا. قد تتراكم العناصر.
- **اختبارات مطلوبة قبل قبول كل تاسك:**
  - `T27-01`: اختبار عزل (`workspace_isolation_guard` يرفض أي كتابة خارج `workspaces/models/<id>/`).
  - `T27-04`: اختبار `Sales State Machine` يمنع التسعير قبل معرفة المنصة/الكمية.
  - `T27-07`: اختبار `sqlite-vec` يعيد نتائج دلالية أفضل من `FTS5` على عينة 100 استعلام.
  - `T27-09`: اختبار `Self-Play` ينتج `preference pairs` صالحة لـ `GAN`.
  - `T27-12`: اختبار `negotiation_guardrail` يرفض أي رد يذكر “ذكاء اصطناعي” أو “روبوت”.

#### 7.4 أولوية التنفيذ والـ `GO / NO-GO`

- **الترتيب الأمثل بعد اعتماد المالك:**
  1. **`T27-03` (`model_arena_comparator`)** — أداة مقارنة النماذج، لأنها لا تعتمد على أي شيء آخر ويمكن أن تعمل بالتوازي مع الطابور.
  2. **`T27-04` (`sales_state_machine`)** — جوهر “من طقطق لسلام عليكم”، وأقل تكلفة من الأطر الكبيرة.
  3. **`T27-12` (`negotiation_guardrail`)** — حارس أمان، يجب أن يكون مبكرًا.
  4. **`T27-05` (`objection_playbook`)** — يغذي `T27-04`.
  5. **`T27-09` (`self_play_arena`)** — يحتاج `T27-04` و`T27-05` جاهزين.
  6. **`T27-10` (`DSPy-Style Optimizer`)** — يحتاج `T27-09`.
  7. **`T27-07` (`hybrid_rag`)** — مؤجل بعد الطابور، لكن يمكن البدء على عينة.
  8. **`T27-08` (`GraphRAG`)** — مؤجل بعد `T27-07`.
  9. **`T27-01` و`T27-02`** — مصنع النماذج، يمكن أن يكونا بالتوازي مع `T27-03`.
  10. **`T27-13` و`T27-14`** — حسب ما تبقى (لم أقرأهما).
- **`GO / NO-GO`:** **`GO` مشروط**، بشرط:
  - إضافة `owner_reply_audit` و`fallback_reason` و`pricing_quote` إلى الخطة.
  - استبدال `DSPy` و`LightRAG` و`LangGraph` (إن أمكن) بأدوات أخف (`promptfoo`، `sqlite-vec`، `State Machine` بسيط).
  - تحديد `priority` و`due_date` لـ `HITL`.
  - عدم تنفيذ `T27-07` و`T27-08` إلا بعد قياس الفائدة على عينة.

---

**الخلاصة:** `DEC-026` يبدو أنه عالج الثغرات الحرجة منطقيًا، لكن هناك نقاط `P1` محتملة تحتاج تحققًا (`Watchdog`، `_TAG_STRIP_RE`، `profile_dual_store` pagination). خطة `DEC-027` طموحة لكنها ثقيلة، وتحتاج تبسيطًا وإضافة `owner_reply_audit` و`pricing_quote` قبل `GO`. **لا أستطيع منح `GO` نهائي بدون تشغيل الأوامر الخمسة على `6657230`.**












