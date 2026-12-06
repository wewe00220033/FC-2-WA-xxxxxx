# 🏗️ خطة التصميم المقترحة ومهام المرحلة القادمة (`DEC-027_PROPOSED_PLAN` — المنقّحة `v3`)

> **🚀 الحالة الرسمية الآن:** **`ACTIVE OVERNIGHT ARCHITECTURAL & PUZZLE BUILD (`DEC-027` + Puzzle Kernel) — بقيادة Claude Fable 5.2 Max وإشراف Antigravity`**
>
> - **حسم المالك (`جولة #79` — `2026-12-06`):** أعلن زيزو أن أسعار الشراء/البيع النهائية لم تتحدد بعد لعدم نزول السوق فعلياً؛ لذا يبقى `config/pricing_live.json` عند `published: false` وقيم `null` مع حقن الأسعار في وقت التشغيل فقط، وتم فك التجميد للانطلاق في بناء **نواة «قطع البازل» + العقود والحراس المتعددة (`800 vs 8000` Regenerate Loop) + قاعدة السياق والنية الموحدة (`67` أداة)** عبر **OpenCode (`Claude Fable 5.2 Max`)** تحت بوابات اختبار Antigravity.
> - **المستودع المرجعي:** `https://github.com/wewe00220033/FC-2-WA-xxxxxx` (`main`) | **بريف التنفيذ التفصيلي:** [`OpenCode/PUZZLE_ARCHITECTURE_BRIEF.md`](OpenCode/PUZZLE_ARCHITECTURE_BRIEF.md)

---

## 0️⃣ بوابة التهيئة `T27-00` (`[✅ نُفذت بالكود والاختبارات قبل DEC-027]`)

بناءً على مراجعة الوكلاء عند `6657230`، تم إغلاق الثغرات التأسيسية التالية لتثبيت الأرضية قبل بناء `DEC-027`:
1. **ربط `config/dialect_glossary.json` فعلياً وقت التشغيل (كسر `Zero Hardcoding`):** عبر `load_dialect_glossary(root)` المخزن مؤقتاً بـ `mtime` داخل `engines/pricing_calculator.py` و`telegram_bot/simulator.py` (أي تعديل في الكسور المصرية أو صيغ الأسئلة `كم/كام` أو عبارات الطمأنة ينعكس فوراً بدون لمس `.py`).
2. **إصلاح تغلّب الكمية/الوسيلة القديمة في `simulator.py`:** استخراج `slots` من **أحدث رسالة للمستخدم أولاً (`prefer_latest=True`)** وإكمال النواقص فقط من `reversed(user_history)` + كشف وسائل الدفع المرفوضة (`PayPal / باي بال / Skrill / Payoneer / Wise`) ورفضها صراحةً دون سقوط صامت على `vodafone_cash`.
3. **إغلاق ثغرات `_llm_reply_respects_pricing` (`Fail-Closed` الصارم):** فحص `price_inquiry` وجميع النوايا حتى عند `pricing_quote=None`، إلزام **`all(...)`** بدل `any(...)`، التقاط `950 ج` و`بس 400` و`ب 400` و`$` والأرقام العائمة داخل ردود الأسعار، حصر الأسعار في الاتجاه والشريحة النشطة دون خلط، وفصل ضريبة/رسوم `EA 5%` عن الخصم الترويجي غير المعتمد، والرجوع المغلق عند أي خطأ، مع حجب LLM عن تمرير وسائل الدفع المرفوضة (`PayPal / pay pal`).
4. **تشديد الرقم القومي والخصوصية وإكمال المزامنة (`profile_dual_store.py` + `public_repo_sanitizer.py`):** دعم صيغ `7-7` (`2990505 2345678`) و`4-4-6` و`8-6` بما فيها الفواصل `.` و`/` والمحارف الخفية (`BiDi / zero-width`) والأرقام العربية الهندية والفارسية، تطهير `whatsapp_nicknames/likes/dislikes/preferences` عبر `_strip_private_pref_pii`، إضافة `start_seq_after` و`sync_all` (`cli.py sync-dual-profiles --after-seq ... --all`) ودمج `merged_lids_json` بكل صيغتيه (`dict` و`list`)، وتوليد `privacy_salt` تلقائياً عند غيابه في `config/local_paths.json` (المحجوب بـ `.gitignore`) باستخدام `HMAC-SHA256`.
5. **صلابة `T27-00..T27-00d` (`persona_guard`, `/calc`, `/hitl`, `pricing_live`, `live_profiles`, `vision_router`, `backfill_organizer`, `evals`):** رفض الحروف المتفرقة والمسميات التقنية، توحيد `/calc`، عزل `state/pricing_live.json` و`state/live_profiles/tg_*` في `.gitignore`، فهرس `state/identity_index.db` `O(1)`، إيديمبوتينسي `/hitl`، `/reset_providers` وإصلاح قفل `cooldown_open` ورفض الروابط وتسجيل أعطال العداد في `vision_router`، تحذير سقوط ملح التشفير في `profile_dual_store`، تسجيل أخطاء `backfill_organizer` بـ `logging`، توحيد docstring `evals/run_evals.py` (`29`)، وتوسيع الكتالوج لـ `64` أداة عبر `TOOLS_AUDIT_AND_TARGETS.md`.

---

## 1️⃣ ملخص الهدف التجاري («من طقطق لسلام عليكم» + `#سنيورة_شهد`)

1. **العميل يدخل يقول «سلام عليكم» ولا يخرج إلا بأفضل خطوة تالية أو إغلاق موثّق:**
   - استلام الحوار خطوة بخطوة: الترحيب بروح المتجر ← اكتشاف الاتجاه والمنصة والكمية ← تسعير حتمي محمي ← إزالة الاعتراضات بدون كسر هامش الربح ← وسيلة الدفع ← تأكيد الخطوة أو متابعة 5 دقائق، **مع حارس عدم إلحاح (`Anti-Pushiness Guard`: 1 CTA ناعم واحترام الرفض/التأجيل بلطف)** مستفيدين من مراجعات `ai_reply_audits` في [`archive/knowledge/smart_qa_playbook.json`](archive/knowledge/smart_qa_playbook.json).
2. **التعلم الذاتي بالتكرار («رايح جاي» تحت رقابة `HITL`):**
   - محاكاة تجارب تفاوض وإغلاق في بيئة معزولة أوفلاين (خارج وقت عمل `start_organizer.ps1` أو بحصة مخصصة)، وتمرير أي تحسين فائز لبوابة المالك `HITL` قبل مسّ القوالب الحية.

---

## 2️⃣ القرار المعماري المنقّح (`Scope Trim`): البساطة الآمنة بدل التضخيم (`Anti-Over-Engineering`)

استجابةً لإجماع الوكلاء المراجعين في الجولة #66 على مخاطر تكديس 6 أطر ثقيلة وتوافق `Python 3.15` على ويندوز:
- **✅ ما نعتمد بناءه ببايثون نقي + SQLite + مرشحات `OSS Scout (f54e588c)` المصفّاة (`Zero Bloat`):**
  - **آلة الحالات (`Sales FSM`):** 200–300 سطر بايثون نقي أو مكتبة **`pytransitions/transitions` (`MIT`)** (خفيفة بدون LangChain؛ أو `fgmacedo/python-statemachine` إن احتجنا حالات مركبة) فوق جدول `tg_sales_states` داخل `state/telegram_bot.db` (بـ `idempotency_key` و`out-of-order` و`Slot Dataclass Overwrite` لآخر رسالة و`Quote Contract`) بدل `LangChain` / `SalesGPT` / `LangGraph` ونقل `smart_sales_bot.py` إلى `aiogram`.
  - **حراس المخرجات والتفاوض:** توسيع الحارس الحتمي الموجود فعلاً `_llm_reply_respects_pricing` + `persona_guard.py` بنمط **`on_fail = reject | fix | escalate`** + نمط **`Canary Token`** (5 أسطر مستلهمة من `vigil-llm`) + قواعد الفرانكو (`Arabizi Normalizer`) داخل `config/dialect_glossary.json` — **مع استبعاد `protectai/llm-guard` (مؤرشفة يوليو 2026) و`NVIDIA NeMo-Guardrails` و`guardrails-ai` كحزم ثقيلة**.
  - **الاسترجاع الهجين والعلاقات (`Beyond Flat RAG`):** `SQLite FTS5` القائم (مع Arabizi Normalizer) + مقارنة قياس رقمية في `T27-07` بين **`FastEmbed (ONNX عبر py -3.12)` + `sqlite-vec`** ومرشحي NumPy الخفاف **`MinishLab/model2vec` + `xhluca/bm25s`** (شريطة كسب `>= +5% Recall@5` على `200` سؤال حقيقي) داخل `state/rag_index.db` + جدول علاقات زمنية مزدوجة محلي (`Bitemporal Edges`) — **مع استبعاد `graphiti-core` (Neo4j/Docker) و`lightrag-hku` و`sqlite-lembed` (WIP)**.
  - **التعلم الذاتي والاختبارات:** تنقية أمثلة الـ `5,265` شات لبناء `evals/golden_dialogues.json` عبر **`MinishLab/semhash` (نصوص فقط — ممنوع وضع الصور)** + تنظيم `evals/probes.jsonl` (هجمات فرانكو/ZWJ بنمط `garak Probes/Detectors`) + حلقة `Self-Play` بـ **`6` شخصيات عملاء مصرية مستخلصة من الأرشيف (نمط `tau2-bench`)** بسقف ميزانية فوق `gan_trainer.py` + `Hypothesis` + `Promptfoo`، وتأجيل `DSPy` / `inspect_ai` لما بعد حسم `Gold Set` و`ARB-Q3`.
- **🚫 قيود ثابتة لا تتغير:** ❌ `Baileys` / `whatsapp-web.js` / `wa-agent` | ❌ `Whisper` / `PyTorch` | ❌ رفع الـ `22,388` صورة الآن | ❌ ربط لوجن حسابات EA الخارجي في [`engines/order_ops.py`](engines/order_ops.py) الآن.

---

## 3️⃣ الترتيب الجديد للتنفيذ والتاسكات بعد اعتماد المالك (`Stages 1..4` — مجمّدة الآن)

### المرحلة 1 — الأساس والتقييم والأمان أولاً (`Gold Set` + `Sales Closer FSM` على مساحة واحدة)
- **`T27-03A` (تمهيدي) | بناء المجموعة الذهبية وتنقية التكرار (`evals/golden_dialogues.json`):**
  - استخدام `MinishLab/semhash` (نصوص فقط — بدون `PyTorch`) لإزالة التكرار من الـ `5,265` شات ومنع تسريب أمثلة التلقين وبناء 50–100 محادثة مصرية حقيقية منزوعة الهوية (بيع، شراء، استفسار، فصال، قلق من بان، تحويل، رفض لطيف، حقن برومبت بنمط `garak` فرانكو و`ZWJ`) مع مقاييس رقمية (`p95 latency`, `LLM calls/msg`, `Recall@5`, `price_error_rate = 0%`).
- **`T27-12` | حارس التفاوض والهيكل والـ Quote Contract (`guards/negotiation_guardrail.py` + `Canary Token`):**
  - توحيد عقد العرض `Quote Contract` (`quote_id`, `direction`, `amount`, `platform`, `rate_per_1m`, `gross`, `net`, `fee_pct`, `expires_at`)، توسيع `_llm_reply_respects_pricing` + `persona_guard.py` بآلية `on_fail = reject | fix | escalate` وتوليد `Canary Token` لكل جلسة لكشف تسريب التلقين، ومنع اعتبار كلام العميل "حوّلت" أو صورة غير متحقق منها تأكيد دفع نهائي، ومنع طلب إيميل/باسورد EA داخل البوت الحي (معزول لحين قرار السوق).
- **`T27-04` + `T27-05` + `T27-06` | آلة حالات البيع «من طقطق لسلام عليكم» على مساحة افتراضية واحدة (خلف `feature flag: sales_fsm_enabled=false`):**
  - الحالات في `tg_sales_states` (مع `schema_version`, و`ttl_expires_at` لانتهاء الجلسات الخاملة، وربط `fence_token` داخل نفس الـ Transaction): (`greeting → discovery → grounded_quote → objection_handling → payment_selected → closing_pending_verify → followup_5m → polite_exit / human_handoff`).
  - دعم مقاطعات منتصف الصفقة (`Slot Override` عند تغيير الكمية والعودة الآمنة بدون قلب الاتجاه)، وحارس عدم الإلحاح (`Anti-Pushiness`: بحد أقصى 1 CTA وبدون تطفل عند الرفض)، وتشغيل `Shadow Mode` بشكل حتمي (`0` نداء LLM إضافي) للمقارنة قبل التفعيل.
  - **ملاحظة المرحلة 6 (`followup_5m`):** المتابعة النصية داخل الآلة مجدولة بـ `due_at` و`opt_out` ويفحصها نفس `smart_sales_bot.py` في حلقته الحالية (بدون دايمون أو Redis جديد) دون تفعيل دخول سيستم التاجر في `order_ops.py` (يبقى منفصلاً حتى قرار المالك).
- **`T27-11` | أوامر تليجرام لمراجعة الأسئلة المعلقة (`/pending_q` و`/answer_q`):**
  - ربط `state/pending_owner_questions.json` (المطهّر من أي بيانات شخصية قبل الحفظ والمحجوب بـ `.gitignore` عبر `state/`) بأوامر المالك في `telegram_bot/smart_sales_bot.py` مع منع تكرار السؤال.
- **`T27-13` | اختبارات Fuzzing وRed-Teaming المستمرة بكل مرحلة:**
  - `Hypothesis` على الكسور والفصال والحارس السعري + اختبارات تكرار التوازي (`N` مرات بدون إخفاء سباقات) + `Promptfoo` في بيئة الاختبار فقط.

### المرحلة 2 — القالب الموحد المعزول ومقارنة الموديلات (`Per-Model Workspace & Arena`)
- **`T27-02` | فصل السياسة العامة عن تخصص `#سنيورة_شهد` (`config/commerce_cashier_master.json` + `templates/domains/fc26_coins_saynora.json`):**
  - القالب العام يحمل السياسات والأدوار والتحيات كـ Base Schema؛ وتخصص `FC 26` (#سنيورة_شهد) معزول تماماً في ملفه حتى لا تلوث مصطلحات استيراد الصين تصنيف الكوينز — ومع **منع وضع أي أسعار متغيرة داخل القالب** (الأسعار حصراً من `pricing_calculator.py`).
- **`T27-01` | مصنع مساحات الموديلات المعزولة (`.gitignore` إلزامي):**
  - `workspaces/models/<model_id>/model_brain.db` + `source_snapshot_id` + بصمات `sha256` + حظر `path traversal / cross-write` على مستوى الملفات + قراءة `File 1` و`File 2` (`mode=ro`) فقط بعد التأكد من حالة اكتمال البروفايل (`complete` مقابل `truncated_by_file_cap`).
- **`T27-03` | مقارن الموديلات الأعمى (`Doko` مقابل `Shelby` مقابل `Offline Deterministic` كبداية):**
  - تحكيم بنظام **البوابات الصلبة أولاً (`Lexicographic`)**: أي خطأ سعر أو تسريب أو كسر هوية `#سنيورة_شهد` = درجة `0`؛ بعد عبور البوابات تُحسب الـ `100` نقطة (التقدم بالمراحل `35%` + دقة الاعتراض `25%` + وضوح بدون إلحاح `20%` + إيجاز وطبيعية المصرية `20%`) مع عزل حصة المنظم الحي `start_organizer.ps1`.

### المرحلة 3 — التحسين الذاتي والبحث الدلالي (مؤجل فقط لحين قرار المالك — طابور الـ 5,265 شات اكتمل 100%)
- **`T27-07` | البحث الهجين المشتق (`engines/hybrid_rag.py` داخل `state/rag_index.db`):**
  - بعد تأكيد اكتمال الطابور (`organizer remaining == 0`, `5,265 / 5,265 DONE`) والموافقة على البدء: اختبار `FTS5 BM25` أولاً على `Golden Set`، ثم إضافة `FastEmbed (ONNX multilingual عبر py -3.12 daemon)` + `sqlite-vec` + `RRF` ومقارنة `Recall@5` رقمياً (بشرط قابلية إعادة البناء من الصفر من الأرشيف وتمرير التطهير قبل الفهرسة).
- **`T27-08` | جدول العلاقات الزمنية المزدوجة (`Bitemporal Edges` في `SQLite`):**
  - جدول علائقي بسيط في `state/` يجمع الروابط (`رقم ↔ @lid ↔ تفضيل ↔ مقاطعة`) بمحورين زمنيين (`valid_from/valid_to` + `recorded_at/invalid_at`) كطبقة مشتقة بدون لمس `File 1 Raw`.
- **`T27-09` + `T27-10` | حلبة `Self-Play` بسقف ميزانية صارم + تحسين أوفلاين (بشرط حسم `ARB-Q3`):**
  - مفاتيح إجبارية: `max_turns_per_episode`, `max_episodes_per_run`, `max_mb_net_budget`, مع عزل تدريب/تحقق/اختبار (`Holdout`), وتحديد معدل التذاكر الصاعدة لـ `HITL` (`Rate Limit / Batch Summary`), ودعم `Rollback` لأي نسخة قالب فاشلة، وصفر ترقية تلقائية بدون `/hitl <id> صح`.

### المرحلة 4 — بوابة الاختبار والاعتماد قبل الإطلاق (`Pre-Live Owner Gate`)
- **`T27-14` | تدرج Sandbox ثم موافقة المالك:**
  - الاختبار يمر من التيرمنال (`cli.py ask-brain`) ← بيئة `Sandbox` معزولة ← موافقة مالك صريحة مع زر إيقاف فوري (`feature flag`) قبل استقبال عملاء حقيقيين على `@Quotefromyour_bot`.

---

## 4️⃣ قرار الحسم من المالك (`BIZ-BUY-CLIENT` + مبدأ الشرائح والكمية الأصغر — `جولة #79`)

- **الحسم النهائي:** لم يتم تحديد أسعار نهائية لبيع أو شراء العميل العادي حتى النزول الفعلي للسوق؛ تظل الأسعار ديناميكية 100% في وقت التشغيل (`state/pricing_live.json` المحجوب، مع إبقاء `config/pricing_live.json` القالب عند `published: false` وقيم `null`)، مع دعم **قاعدة الكمية الأصغر = سعر مليون أقل** وتشديد **حارس القفزات العشرية (`800 vs 8000`) + إعادة التوليد بتغذية الخطأ عبر المزودين**.
