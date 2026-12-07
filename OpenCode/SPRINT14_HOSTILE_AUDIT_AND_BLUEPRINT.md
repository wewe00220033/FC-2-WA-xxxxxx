# مخطط التدقيق العدائي الموحد وخطة التطوير (`Sprint 14 Blueprint — Ready for Fresh Chat Execution`)

> **المصادر المدمجة (4 تدقيقات بذاكرة صفر — Read-Only):**
> - جلسة **`Claude Fable 5.2 Max`** النظيفة #1 (`ses_db057f7fbffeY2o7SYlPF9KucI` — التصميم المعماري وخطة التنفيذ `Phases 0..10`)
> - جلسة **`Claude Fable 5.2 Max`** النظيفة #2 (`ses_db057e46fffeaITWBNyVgcAbHW` — التدقيق التنفيذي `P0/P1/P2` + تحويل الجودة لاختبارات)
> - وكلاء **`EGM Goldfish`** (`egm-design` + `egm-codebase-details`)
> - توجيهات المالك زيزو في [`zizo/UNIVERSAL_AI_PROMPT.md`](../zizo/UNIVERSAL_AI_PROMPT.md) (`L721..824`)
>
> **حالة الكود التشغيلي الآن:** **مجمّد 100% بدون أي تعديل على ملفات Python أو JSON التشغيلية** انتظاراً لفتح جلسة التنفيذ الجديدة (`Sprint 14`). تم تجهيز الحوكمة والبرومبت والخطة فقط.

---

## 1. نتيجة تصفية [`zizo/UNIVERSAL_AI_PROMPT.md`](../zizo/UNIVERSAL_AI_PROMPT.md) (`خدنا إيه وشيلنا إيه وليه`)

### أ) ما أخذناه وكيّفناه لمشروع `WhatsApp_Bridge_Concept` (`KEEP & ADAPT`)
* **من الجزء الأول (`L1..480` — القالب المرجعي):**
  * بطاقة التشغيل المركّزة الواحدة (`Purpose & Precedence` + `Tech Stack` الفعلي + `Architecture Map` + `State Machine & Deal Flow` + `Safety Contracts` + `Gotchas` + `Verification Commands` + `Safe Recovery`).
  * توليد ومقارنة 3 حلول معمارية داخلياً قبل أي تغيير كبير، والالتزام الحديدي بـ `SSOT`, `DRY`, `Zero Hardcoding`, ورفض الهندسة الزائدة (`No Overengineering`).
  * سير العمل الميداني الصارم (`READ -> EDIT -> VERIFY` + `Pre-Change Diff Plan` + `Rollback Strategy`).
* **من الجزء الثاني (`L493..698` — الهندسة الاحترافية وجودة الكود):**
  * تحويل الصفات العامة (~65 كلمة وصفية) إلى **عقود قابلة للاختبار والقياس (`Testable Engineering Contracts`)**:
    * `Robust / Fault-Tolerant` -> حقن أخطاء Crash Replay عند كل Boundary + فحص SQLite بدون مساس بالـ DB الحية.
    * `Idempotent` -> مفتاح تكرار `telegram:<update_id>` + سجل أحداث يمنع تكرار الرد أو الطلب أو التنبيه.
    * `Fail-Closed` -> حجب `published=false` ومنع `UNVERIFIED_PAYMENT_CONFIRM` والتوريث الصامت للمنصة أو الكمية الملتبسة.
    * `Future-Proof / Extensible` -> فصل محول القنوات (`Telegram -> WhatsApp Cloud API`) وموصل الخزنة المؤقتة المشفرة لـ EA بدون تعقيد مبكر.
    * `Zero Plaintext Secrets` -> عدم حفظ إيميل/باسورد/أكواد EA كنص صريح في `tg_conversations` أو البروفايلات أو الـ RAG أو اللوج أو Git العام.
    * `Observable / Honest Diagnostics` -> تقارير JSON مفصّلة في `evals` بدون ابتلاع استثناءات داخل `bool`.
    * `UX (#سنيورة_شهد)` -> عدم إعادة سؤال تمت الإجابة عليه + احترام الرفض بدون CTA إلحاحي + عرض تنبيهات الشكاوى لعدم تلميع الموقف.
* **من الجزء الثالث (`L721..824` — توجيهات زيزو المسجّلة):**
  * **قاعدة `اسأل بدل ما تخمّن` (`Ask-Before-Guessing`):** سؤال المالك كتابياً قبل أي قرار بيزنس/أمان غير محسوم؛ وفي البوت سؤال العميل في الكميات أو المنصات الملتبسة (`2M` vs `20M`, `PS4` vs `PS5`) بدون تخمين أو توريث صامت.
  * **حماية نقاط القوة + إزالة نقاط الضعف (`Anti-Regression`):** الحفاظ على `Rotation + 11:00 AM Cairo`, `Atomic Writes + WAL`, `profile_suggestions`, و`Zero-Quota External Execution`.
  * **ثلاثي التدقيق الإجباري:** `Fresh-Session Hostile Audit` (`Claude Fable 5.2 Max --no-session`) + `EGM Goldfish Critics` + `Hypothesis Property-Based Testing`.

### ب) ما استبعدناه نهائياً وسببه (`DROP & WHY`)
* **الستاك الخاص بمشروع آخر (`L1..480`):** كل تفاصيل مشروع `منصة زيزو وبلال v7.1` (`Node.js 18+`, `Express`, `MongoDB Atlas`, `Mongoose strict:false`, `Vanilla HTML/JS`, `Render.com`, `Tensorix API`, `JWT`, `Lesson/Sheikh/Category`) — استبقاؤها يصنع `Context Poisoning` وهلوسة JavaScript في مشروع Python/SQLite.
* **أوامر وتنسيقات خطرة أو مخالفة لقواعدنا:**
  * `git checkout HEAD -- .` و`git checkout f5e1c02 -- .` (`L451-454`): تنتمي لريبو آخر وقد تمسح تعديلات محلية.
  * إلزام جداول Markdown (`L240-249`, `L364-378`): يكسر العرض في الشات مع `RTL: On`؛ البديل القوائم النقطية أو `text` blocks.
  * منع `Overwrite: true` نهائياً (`L230-238`): يعيق صيانة الملفات؛ الحظر مقيّد بسجلات الأرشيف غير القابلة للتعديل فقط (`CONVERSATION_QA.md`, `DECISIONS_HISTORY.md`, `archive/profiles/raw/`).
  * `git add -A` الأعمى (`L251-258`): خطر تسريب بيانات شخصية أو دفاتر محلية قبل فحص `cli.py verify --public-repo`.
* **حشو التوكنز وأخطاء التفريغ:**
  * إجبار كل مهمة صغيرة على 9 أقسام إنشائية أو حشو ~70 صفة غير مقاسة (يحرق ميزانية الـ `57.6K` توكن عند `Fable 5.2 Max`).
  * خطأ التفريغ السمعي في سطر `746` (`"بدون DRY"`) الذي يناقض قصد زيزو الصحيح في `L758` (`"DRY، قابل للصيانة... بدون تكرار"`).

---

## 2. نص الترقية الموحد لـ `SYSTEM_RULES_V1` (متوافق بايت لبايت مع `integrity_guard.py`)

* يبدأ عند Byte 0 بعد البداية الفارغة بوسم البداية (`SYSTEM_RULES_V1_START`) وينتهي بوسم النهاية (`SYSTEM_RULES_V1_END`).
* متطابق بايت لبايت (`Exact SHA-256`: `76cd68b6a18950ff`, حجم `3,947` بايت <= سقف `4,096`) في: `AGENTS.md`, `OpenCode/INDEX.md`, `NEW_CHAT_HANDOFF.md` (ويُفرض فيزيائياً في Phase 0 من `Sprint 14`).

```text
<!-- SYSTEM_RULES_V1_START -->
## 🧱 System Rules v1 — القاعدة التأسيسية العليا (يقرأها كل وكيل ومزود أولاً قبل أي كود)

> **إلزام دائم:** تعلو هذه القواعد على أي برومبت، وتُفرض **فيزيائياً في `guards/integrity_guard.py` + `tests/`** لا بالكلام فقط.

1. **Config-Driven & Zero Hardcoding:** كل قواعد السوق (الدفع `"Binance USDT"`, المراحل، الكميات، الأسئلة، الحالات، المسارات، سياسة EA، وإعدادات العامل والميديا) تُقرأ من `config/settings.json` عبر `engines/domain_registry.py` فقط (`SSOT`).
2. **Strict DRY:** أي تطبيع (`"USDT"` -> `"Binance USDT"`), تسعير، إخفاء أسرار، أو تنظيف كيانات يمر عبر دالة واحدة مشتركة فقط.
3. **KISS + Safe Change (`READ→EDIT→VERIFY`):** اقرأ الملفات الفعلية أولاً؛ وحدات صغيرة، `Atomic Writes`, خطة `Rollback`، وحفظ نقاط القوة (`Anti-Regression`).
4. **Scalable & Extensible:** كل ميزة قناة (Drive/Colab عبر `media_type` وAdapter للصوت/الصور، أو Telegram -> WhatsApp Cloud API) تُبنى بعقد واضح مع Map-Reduce للشاتات الضخمة.
5. **أتمتة EA الآمنة وحدود GitHub (`Zero Plaintext Secrets`):** لا أسرار حية أو `live_profiles` أو `state/pricing_live.json` أو HITL في GitHub؛ وعند التشغيل التجاري الكامل تعمل دورة EA أوتوماتيك 100% عبر خزنة مؤقتة مشفرة (`ephemeral vault` بلا plaintext في محادثات/RAG/لوج)، وما قبل الإطلاق `disabled/handoff` حتى قرار المالك.
6. **Physical Guards + Hypothesis + Evidence:** كل قاعدة أو عيب تاريخي يُقفل بحارس + Regression + `Hypothesis`؛ لا ادعاء نجاح بدون تشغيل الاختبارات بعد آخر تعديل (`cli.py verify --public-repo`).
7. **Pre-Mortem Before Commit:** اختبر مسبقاً: انقطاع الكهرباء/النت (`Atomic + WAL`), تكرار الرسائل (`update_id -> idempotency_key` + `fence_token`), كوتا Gemini (`Rotation + 11:00 AM Cairo`), فصل `(customer_id, conversation_id, deal_id)`, وربط `quote_contract`.
8. **اسأل بدل ما تخمّن (`Ask-Before-Guessing`):** أي غموض بيزنس/أمان -> اسأل المالك كتابياً؛ وفي `#سنيورة_شهد` ممنوع توريث منصة قديمة أو تخمين كمية ملتبسة (`2M` vs `20M`)، وتبقى `profile_suggestions` للاقتراح فقط (`Fail-Closed`).
9. **Hostile Zero-Memory Audit:** ممنوع إغلاق سبرينت كبير من نفس جلسة البناء؛ تُفتح جلسة نظيفة منفصلة (`Claude Fable 5.2 Max --no-session`) + `EGM Goldfish` لمهاجمة الكود بالدليل `(file:line + code)`.
10. **Quota & Cache:** التفريغ والميديا والبوت يعملون من PowerShell/Colab (`0%` كوتة IDE)؛ أعد `--session` للبناء وانفصل للتدقيق، وتخطَّ `status=done` فقط ببصمة `SHA-256`.
11. **إغلاق نظيف بلا ذيول (`Zero Loose Ends / Clean Closeout`):** لا تترك وراءك أي مهام خلفية/أقفال/اتصالات مفتوحة، تعديلات معلقة، أو سجل «رايح جاي»/`NEW_CHAT_HANDOFF` غير متزامن؛ أتمّ التحقق بعد آخر تحرير وارفَع الحالة النظيفة لـ GitHub.

**مرجع الحسم:** القواعد تغلب السرعة دائماً؛ أي استثناء يُوثق بانتهاء صلاحية في `DECISIONS_HISTORY.md`، ويُمنع استخدام جداول Markdown في الشات (`RTL: On`) أو لمس `.agents/memory/CHANGELOG_DECISIONS.md`.
<!-- SYSTEM_RULES_V1_END -->
```

---

## 3. كل الثغرات المؤكدة بالدليل الحرفي (`Verified Hostile Audit Matrix`)

### أ) ثغرات `P0` حرجة (`Blockers — لازم تقفل أولاً`)
1. **`P0-1` كميات كلامية مضروبة غلط (`engines/pricing_calculator.py:245-256`):**
   * قاعدة Fallback `\bمليون\b` تلتقط `"عشرين مليون"` أو `"خمسة مليون"` وتخرجها `1.0M` (`"1M"`)، ومفيش بوابة تأكيد للالتباس الصوتي (`2M` مقابل `20M`).
2. **`P0-2` التفاف Stage 4 على الحراس + تعارض سياسة EA مع `#105` + ثوابت Import-Time (`telegram_bot/simulator.py:1099-1114` + `engines/sales_state_machine.py:319-320` + `engines/order_ops.py:21-23`):**
   * عند `stage == 4`، `simulator.py:1099-1114` يبني رد طلب بيانات EA يدوياً مع URL مكتوب صلب (`:1110`) ويتخطى `_run_stacked_reply_gates` (`:1117` يدخل للرد الذكي فقط لو `not reply_text`).
   * في المقابل، `sales_state_machine.py:319-320` تفرض `allow_ea_in_live_chat=False` hardcoded وتُدخل العميل في `STATE_HUMAN_HANDOFF` — ده بيتعارض مع قرار المالك `#105` بأن يكون مسار EA في التشغيل التجاري الكامل أوتوماتيك 100% عبر خزنة مؤقتة مشفرة!
   * وكمان `engines/order_ops.py:21-23` بتجمّد `EA_BACKUP_CODES_URL` و`SAVED_TRANSFER_REPLIES` وقت الـ import بـ `get_order_ops_spec(None)`.
3. **`P0-3` حارس التفاوض `negotiation_guardrail.py` غير مربوط بالإنتاج وبدون `root` (`guards/negotiation_guardrail.py:86,92` vs `telegram_bot/simulator.py`):**
   * `evaluate_negotiation_gate` مش مستدعاة داخل `_run_stacked_reply_gates` في `simulator.py`.
   * دالتا `detect_ea_credential_solicitation` (`:86`) و`detect_excessive_pushiness` (`:92`) تستدعيان `get_negotiation_guardrail_spec()` بدون تمرير `root`, فتُهمِلان إعدادات المشروع المحقونة في الاختبارات أو الكونفج الحي.
4. **`P0-4` لاصق الاتجاه `direction` + نقص عقد `Quote Contract` (`engines/sales_state_machine.py:308` + `guards/negotiation_guardrail.py:50-62`):**
   * السطر `sales_state_machine.py:308` يقرأ `merged_slots.get("direction")` القديم أولاً فينقطع عن `_direction_from_intent(...)` لو العميل قلب من بيع لشراء أو العكس.
   * `build_quote_contract` (`negotiation_guardrail.py:50-62`) تبني `quote_id` عشوائي بـ nonce على `(direction, amount, platform)` فقط وتغفل `payment_method`, `transfer_type`, `rate_per_1m`, `gross`, `net`, `fee_pct` — و`_QUOTE_SENSITIVE_SLOTS` في `sales_state_machine.py` لا تشمل `direction`/`platform`/`transfer_type` ولا فحص انتهاء `expires_at`.
5. **`P0-5` فجوة الـ Idempotency والـ TOCTOU واختلاط الكيانات (`simulator.py:1390-1415` + `sales_state_machine.py:47,356`):**
   * `simulator.py:1395-1396` تحفظ رد البوت في `tg_conversations` **قبل** استدعاء `step_sales_fsm` (`:1406`) وبدون تمرير `idempotency_key` مبني على `update_id`.
   * `tg_sales_states` يستخدم `customer_id TEXT PRIMARY KEY` فقط بدون فصل `(customer_id, conversation_id, deal_id)` وبدون سجل أحداث منفصل يضمن عدم تنفيذ نفس الرسالة مرتين أو السماح بتعدد الصفقات النظيف.
6. **`P0-6` قصور إخفاء الأسرار قبل التشغيل الآلي (`telegram_bot/simulator.py:234-240`):**
   * `_redact_account_secrets_for_storage` تحجب فقط النص المسبوق بكلمة `password`/`باسورد:`، وتترك الإيميل أو الباسورد الحاف أو الـ 6 أكواد الاحتياطية ظاهرة في `tg_conversations` والبروفايل، وبدون خزنة مؤقتة مشفرة (`SecureCredentialAdapter`).

### ب) ثغرات `P1 / P2` عالية الأهمية
1. **`P1-1` ثغرة عدّ الأكواد الاحتياطية (`engines/order_ops.py:367`):** الشرط `(login_opened is not True and fresh_count < 6)` يمرّر أقل من 6 أكواد لو `login_opened is True`.
2. **`P1-2` التوريث الصامت للمنصة ودمج `PS4/PS5` (`telegram_bot/simulator.py:155-160, 952-953`):** دمج `ps4`/`ps5` في تصنيف واحد، وحقن `cust_profile["platforms"][0]` الأبجدي (`PC` قبل `PS5`) بدون سؤال تأكيد.
3. **`P1-3` Regex التفاوض غير مقيّد بحدود الكلمات + انجراف `max_followups` (`guards/negotiation_guardrail.py:26-29`):** أنماط بدون word boundaries قد تطابق كلمات عادية مثل `"طبيعي"` أو `"تحول"` أو `"وصل"`، مع اختلاف `max_followups=3` في `order_ops` عن `2` في القالب.
4. **`P1-4` تشويه `Arabizi` وابتلاع أخطاء `SQLite` في `hybrid_rag.py` (`engines/hybrid_rag.py:89,282,304-305,318`):** تحويل `"fc26"` و`"24h"` عند وجود أحرف + أرقام بلا whitelist، إخفاء أخطاء SQLite بـ `except sqlite3.Error: hits_raw = []`، تسطيح درجات BM25 (`else 0.5`)، وفتح اتصال البحث بدون `?mode=ro`.
5. **`P1-5` ابتلاع أخطاء `evals` وصفرية `self_play` والالتزام الجزئي في `drive_media_bundle` (`evals/run_evals.py:331-332`, `engines/self_play.py:440`, `engines/drive_media_bundle.py:498-506`):** `run_evals.py` تحوّل الاستثناء لـ `False` بدون رسالة، `self_play.py:440` تعطي `ok=True` لو `episodes_total == 0`, و`drive_media_bundle.py:500` يعمل `commit()` حتى مع وجود أخطاء في عناصر الـ import.
6. **`P1-6` تغذية الـ FSM وقت القراءة + فصل مراحل `generate_smart_reply` + غياب `Hypothesis`:** إزالة الحذف أثناء `get_sales_state(write=False)`، تفكيك `generate_smart_reply` إلى 7 مراحل ذرية واضحة، وإضافة `Hypothesis` بدون كسر `PUZZLE_FORCE_STDLIB=1`.

---

## 4. خطة التنفيذ المرحلية لـ `Sprint 14` (`Phases 0..10` — مع التراجع الذري والتحقق)

* **Phase 0 (الحوكمة والـ Baseline — مهيأة الآن بالوثائق، وتُقفل فيزيائياً في أول خطوة كود):**
  * قفل تطابق `SYSTEM_RULES_V1` بالـ `SHA-256` وسقف `<= 4,096 bytes` عبر all 3 entry docs + فحص تطابق أعداد القاموس/الأدوات في `guards/integrity_guard.py`.
  * اعتماد [`UNIVERSAL_AI_PROMPT.md`](../UNIVERSAL_AI_PROMPT.md) المخصص لـ `WhatsApp_Bridge_Concept` + أخذ snapshot نظيف لقواعد SQLite قبل أي migration.
* **Phase 1 (`SSOT` وإلغاء التعارضات الساكنة):**
  * توحيد أوضاع EA في `config/settings.json` و`domain_registry.py` (`disabled | shadow_validate | canary_autonomous | secure_autonomous`) وربط `ea_backup_codes_url`, `saved_replies`, `max_followups` كلها بالـ `root` في وقت التشغيل (حذف ثوابت import-time في `order_ops.py:21-23` والـ URL الحرفي في `simulator.py:1110`).
* **Phase 2 (`Quote Contract v2` + الكميات الكلامية + الاتجاه):**
  * إصلاح `pricing_calculator.py` لكل الأرقام العربية المركبة (`عشرين مليون -> 20M`) + إضافة بوابة تأكيد للالتباس (`2M` vs `20M`) + توسيع العقد لحقول `(direction, platform, amount, payment_method, transfer_type, expires_at)` + إصلاح أولوية `direction` في `sales_state_machine.py:308` وإبطال `prior_conf` عند تغيير أي binding slot.
* **Phase 3 (فصل الكيانات + Idempotency End-to-End + Migrations/Rollback):**
  * فصل `(customer_id, conversation_id, deal_id)` + جدول `fsm_events(idempotency_key UNIQUE)` + تمرير `telegram:<update_id>` من البداية للنهاية + فحص `WHERE fence_token = ?` + تصحيح `write=False` ليصبح read-only حقيقياً.
  * كتابة migrations مرقّمة مع `sqlite3.backup()`, اختبار forward من السكيما الحالية، واختبار rollback للسكيما الحالية عند كل Boundary.
* **Phase 4 (ربط الحراس + إيقاف التوريث الصامت + إظهار الشكاوى):**
  * استدعاء `evaluate_negotiation_gate` فعلياً داخل `_run_stacked_reply_gates` مع تمرير `root` الصحيح.
  * تصحيح Regex `negotiation_guardrail.py` بحدود الكلمات وتفكيك `PS4`/`PS5` واستبدال توريث المنصة الصامت بسؤال تأكيد وإظهار `risk_flags/drift` في سياق الرد.
* **Phase 5 (`SecureCredentialAdapter` + تفكيك `generate_smart_reply` لـ 7 خطوات):**
  * بناء محول الخزنة المؤقتة المشفرة (encrypted at rest + TTL قصير + one-time consume + zero-plaintext guard في `tg_conversations`/profiles/RAG/logs/exceptions + تحقّق صارم من اكتمال `6` أكواد مختلفة جديدة في `order_ops.py:367`) لدعم التشغيل التجاري الأوتوماتيك 100% (`#105`).
  * تفكيك `generate_smart_reply` إلى 7 دوال متتابعة صريحة (`load_turn_context -> resolve_latest_slots -> resolve_intent -> resolve_pricing_contract -> generate_candidate_reply -> run_reply_guards -> commit_turn_outcome`) بترتيب آمن ذرياً (`Atomic Transaction + Rollback`) وتمرير Stage 4 من نفس بوابة الحراس.
* **Phase 6 (`hybrid_rag` + `drive_media_bundle` + `self_play` + `glossary.py` Hardening):**
  * فتح البحث الهجين بـ `?mode=ro`, whitelist لرموز مثل `fc26`/`24h`/`1.5m`, إرجاع خطأ تشخيصي بدل ابتلاع `sqlite3.Error`, إصلاح تطبيع BM25، منع نجاح `self_play` لو `episodes_total == 0`, منع commit جزئي عند فشل عناصر `drive_media_bundle`, وجعل `_skip_by_context` في `voice_transcriber/glossary.py` تفحص snapshot النص الأصلي حتى لا تخفي الاستبدالات الأطول السياق عن القواعد الأقصر.
* **Phase 7 (`Hypothesis` Gate 8 + Evals الشفافة + قنوات المستقبل):**
  * إضافة `Hypothesis` (`dev dependency` مع `pytest.importorskip` أو fallback حتمي حتى يظل `PUZZLE_FORCE_STDLIB=1` أخضر!) لاختبار خصائص `Quote`, `FSM`, `Amounts`, `Secrets`, و`Concurrency`.
  * ترقية `evals/run_evals.py` لإرجاع `{name, passed, expected, observed, error_code}` بدلاً من boolean صامت، مع الحفاظ على محول `channels/whatsapp_cloud_adapter.py` جاهزاً مستقبلاً.
* **Phases 8..10 (`Verification Ladder` + `Canary` + `Zero-Memory Hostile Sign-Off`):**
  * تمرير جميع البوابات الـ 6 + `Hypothesis` + `Crash Replay` بالترتيب الإلزامي بعد آخر تحرير.
  * مقارنة `shadow_validate` للـ FSM الجديدة مع القديمة بدون side effects, ثم `canary_autonomous` بحسابات اختبار فقط، ثم فتح جلسة جديدة نظيفة (`Claude Fable 5.2 Max --no-session` + `EGM Goldfish`) لتوقيع الإغلاق بصفر `P0`.

---

## 5. برومبت الجاهز لبداية الشات الجديد في Antigravity (`Sprint 14 Kickoff`)

```text
ابدأ معي Sprint 14 في المشروع D:\WhatsApp_Bridge_Concept بالالتزام التام بـ SYSTEM_RULES_V1 (11 قاعدة — أول كل ملف مرجعي، ولا تترك أي ذيل مفتوح) + UNIVERSAL_AI_PROMPT.md + مخطط OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md.
أول خطوة قبل لمس أي سطر كود:
1. اقرأ NEW_CHAT_HANDOFF.md وOpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md وUNIVERSAL_AI_PROMPT.md وRESUME.md.
2. اعرض لي قائمة بالقرارات المفتوحة أو الملتبسة إن وجدت (Ask-Before-Guessing) — وخصوصاً حدود خزنة EA المؤقتة المشفرة وقت التشغيل التجاري وتفكيك PS4/PS5 وترحيل قاعدة tg_sales_states.
3. بعد موافقتي: نبدأ Phase 0 & Phase 1 ثم نسلم كل دفعة لوكيل Claude Fable 5.2 Max (وبعد نهاية السبرينت نفتح جلسة جديدة نظيفة --no-session + EGM Goldfish لمراجعة عدائية بذاكرة صفر، وننهي بإغلاق نظيف وبلا ذيول ورفع كل التعديلات على GitHub بعد البوابات الـ 6).
```
