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

# 🤖 مركز التعاون والرقابة: Antigravity ↔ OpenCode (`Claude Fable 5.2 Max`)

> **الهدف:** تقليل استهلاك كوتة Antigravity عن طريق تفويض الفحص والتعديلات المحكومة لـ **`🔥 Claude Fable 5.2 (Infinall)`** داخل **OpenCode Desktop**، مع تسجيل كل شيء لحظياً هنا ("رايح جاي") لحماية السياق عند انقطاع النت أو توقف الجلسة.

## 📌 ثوابت التشغيل الإلزامية (ممنوع كسرها — محدّثة بعد إغلاق `#17` و`#18` وتفعيل `5` خيارات Max)
- **الموديل الأساسي والافتراضي الأول للمشروع:** 🔥 `infinall/claude-fable-5-2#max` (`variant: "max"`) بقرار المالك: **«فابل أقوى من أوبس»**؛ يُستخدم افتراضياً للتنفيذ والمراجعة الدقيقة (`57,600` توكن من `128K`، والجسر يضغط أوتوماتيك بعد `108,000` حرف ويستمر في نفس الجلسة).
- **الخيارات الثانوية/المراجعة عند الحاجة:**
  - `infinall/claude-opus-5-5#max`: للمهام الكبيرة وقراءة الملفات الكتير (`lean_budget = 120,000` توكن / الجسر موسّع لـ `240,000` حرف = `~95K` توكن بلا تلخيص سيرفري).
  - `infinall/gpt-6.2-astra#max`: للمهام الكبيرة وقراءة الملفات الكتير (`lean_budget = 120,000` توكن / `240,000` حرف).
  - `infinall/council-deep#max` (`💎 Local Deep Council`): يشغّل **3 أعضاء Max بالتوازي محلياً** (`Opus 5.5` + **`GPT-6.2 Astra`** + `Fable 5.2`) مع بحث قراءة-فقط اختياري + خيار كونفج لمراجعة الأقران (`peer_review: off|on|auto`) ثم حكم رابع (`Claude Fable 5.2 Max`) أسفل الردود لنَسخها بضغطة واحدة، وعند التحول لأي موديل منفرد في نفس المحادثة يضغط المسودات القديمة لـ `2000` حرف مع إبقاء الحكم النهائي كاملاً.
  - `infinall/council#max` (`🏛️ Site Model Council — Claude Trio`): خيار **المجلس الرسمي على سيرفر المنصة (كلاود فقط):** (`claude-opus-5-5` + `claude-sonnet-5-5` + `claude-fable-5-2` + رئيس `claude-opus-5-5`) لتشغيل `Stage 1 + Peer Review & Rankings + Stage 3` باستقرار، مع ضغط تاريخه إلى الحكم النهائي فقط (`final-only` مثل المتصفح مع حماية التاجات وتجديد `401` وسط البث)، وبقاء `council-deep` (`Opus + GPT-6.2 Astra + Fable`) كما هو تماماً.
  - ❌ **ممنوع** التحويل إلى `default` أو استخدام موديلات خارج القائمة الماكس المعتمدة.
- **الاستمرار في نفس الجلسة (`--session <SESSION_ID>`) بدون `--archived`:**
  - بعد إغلاق مشاكل الجسر (`#1, #3, #5, #7 failover, #8, #9, #10, #12, #13` عبر `<ACTIVE_USER_GOAL_PINNED>` + `Epoch watermark` + حفظ 6 أدوات حديثة/`32K` حرف + إصلاح JSON)، المعتمد الآن هو **الاستمرار في نفس جلسة OpenCode عبر `--session <SESSION_ID>`** (أو نفس نافذة OpenCode)، وفتح جلسة جديدة فقط عند بداية سبرينت مستقل للتنظيم.
  - **جلسات Sprint 9 / Sprint 10 / Sprint 11 / Sprint 13 المتحققة:** Sprint 13 (`ses_db260e895ffeDWhKLuOPBLkTg9` عبر `Claude Fable 5.2 Max`: ترقية استيراد Drive 4 حسابات + `negotiation_guardrail` + `sales_state_machine` shadow + `hybrid_rag` Arabizi + `self_play` + `Gate 7` + `299 pytest`) | Sprint 11 (`ses_db3358d1bffemsOkxzYIk5Mxen` عبر `Opus 5.5 Max` + `ses_db31b1b8dffetn41Pk24H7ldor` عبر `Claude Fable 5.2 Max`: `System Rules v1` + `domain_registry.py` + فرض الحراس فيزيائياً + `tests/test_sprint11_architecture_and_rules.py`) | Sprint 10 (`10A..10E`: `test_sprint10_*.py`, `ses_db3db167effeho8warM1DsYKCR`, `ses_db3cae694ffeD2bgDVEseRQVKn`, `ses_db3a21dabffeZrTNZZ9cSpL3yh`, `ses_db38d368bffenwGVUB7Pl9bgWq`, `ses_db3718bb9ffer0BR2M3ccFuGsb`, `ses_db35468ebffeoJOt9QVmtD0mOx`) | Sprint 9: `ses_db50aac1dffe8Ix8a23wijhAVx`.
  - جميع مشاكل الجسر (`#1, #3, #5, #7 failover, #8, #9, #10, #12, #13, #15, #16, #17, #18, #20`) تم إغلاقها الآن بالكود والاختبارات (`66/66 Python + 17/17 Node`).
  - **المسار (`cwd`):** `D:\WhatsApp_Bridge_Concept`
  - **مزود Bridge:** `http://127.0.0.1:8024/v1` (`D:\SMS\.Open-Code-InfinAll.ai` — قراءة وسجلات فقط!)
- **الأدوات الفعّالة في ويندوز (`14 / 15`):**
  - العاملة `100%`: `read`, `write`, `edit`, `glob`, `grep`, `shell` (`PowerShell 5.1`: استعمل `;` بدل `&&` واكتب `"timeout": 180000` + `workdir`), `webfetch`, `websearch`, `subagent`, `skill`, `execute`, `useai-compound_useai_read`, `useai-compound_useai_apply`, `useai-compound_useai_undo`.
  - `patch` و`bash` غير معلنتين (البديل `edit` و`shell`)، و`question` تتوقف في وضع `--auto`.
- **قاعدة عدم التعارض (`Zero-Edit on OpenCode Infra`):**
  - ❌ **ممنوع تماماً** تعديل أي ملف داخل `D:\SMS\.Open-Code-InfinAll.ai` أو `C:\Users\USER\.config\opencode` أو باتش واجهة OpenCode، لأن جلسة أخرى (`Infinall AI Verification and Project Files`) شغالة على تطويره.
  - ✅ أي عطل أو اقتراح تحسين يظهر في OpenCode أو جسر Infinall يُسجَّل فقط في [`ISSUES_AND_IMPROVEMENTS.md`](ISSUES_AND_IMPROVEMENTS.md).
- **بروتوكول النطاق والاختبارات داخل هذا المشروع:**
  - تم تنفيذ نواة قطع البازل وموديولات Sprint 13 المعزولة (`Sprints 1..13`, `299 pytest`, `185 unittest`, `7/7 evals`, `71` أداة)، مع بقاء `sales_fsm.enabled=false` (وضع الظل فقط) وبقاء `pricing_live.json` (`published: false`) وبوابة المالك كما هي بدون نشر أسعار حية قبل مراجعة المالك.
  - **خارطة `Sprint 14` والبرومبت الهندسي الموحّد (جاهز للتنفيذ في الجلسة الجديدة):** راجع [`SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md`](SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md) و[`../UNIVERSAL_AI_PROMPT.md`](../UNIVERSAL_AI_PROMPT.md) (نتيجة الدمج العدائي بين `Claude Fable 5.2 Max` جلسة #1/#2 ووكلاء `EGM`).
  - أي تعديل يُختبر بـ (`pytest` + `unittest` + `evals` + `tools-audit` + `verify --public-repo`) **بدون لمس** ملفات الأسرار أو `CHANGELOG_DECISIONS.md`.

## 📂 خريطة ملفات المجلد
- [`COLLAB_JOURNAL.md`](COLLAB_JOURNAL.md) — السجل الزمني المتسلسل ("رايح جاي"): ماذا أرسلنا، ماذا ردّ `Fable 5.2 Max`، أي أدوات نجحت أو فشلت، التعديلات والنتائج.
- [`ISSUES_AND_IMPROVEMENTS.md`](ISSUES_AND_IMPROVEMENTS.md) — مشاكل الجسر/الواجهة المكتشفة أثناء العمل الحقيقي + قائمة التطويرات المقترحة للوكيل المطوِّر لـ OpenCode/Infinall.
- [`RAW_OPENCODE_TRANSCRIPTS.md`](RAW_OPENCODE_TRANSCRIPTS.md) — التفريغ الحرفي الكامل لاستدعاءات الأدوات وردود `Fable 5.2 Max` وسجلات `infinall_turn_logs.jsonl` و`infinall_incidents.jsonl`.
- [`PUZZLE_ARCHITECTURE_BRIEF.md`](PUZZLE_ARCHITECTURE_BRIEF.md) — بريف البنية المعمارية المرنة («قطع البازل» + نواة السياق والنية + التسعير المتدرج + الحراس متعدد المراحل) المعتمد للتنفيذ مع `Fable 5.2 Max`.
- [`FABLE_EDIT_SANDBOX.md`](FABLE_EDIT_SANDBOX.md) — ساحة اختبار محكومة للتحقق من دقة `Fable 5.2 Max` في `edit/write` قبل إسناد أي تعديل برمجي حقيقي له.
- [`FABLE_5265_ORGANIZED_QUALITY_AUDIT.md`](FABLE_5265_ORGANIZED_QUALITY_AUDIT.md) — تقرير التدقيق العميق الذي أجراه `Claude Fable 5.2 Max` لجودة الـ `5,265` محادثة المنظمة من `Doko` و`Shelby` وفجوات الجولة `#80`.
- [`FABLE_SPRINT9_FULL_SYSTEM_AND_TEMPLATES_AUDIT.md`](FABLE_SPRINT9_FULL_SYSTEM_AND_TEMPLATES_AUDIT.md) — تقرير التدقيق الشامل الثاني عبر `Claude Fable 5.2 Max` لكامل الـ `5,286` محادثة والقوالب والملفات المعرفية وخطة إغلاق الفجوات (`Sprint 9A -> 9B-3`).
- [`SPRINT10_CORE_AND_VOICE_PLAN.md`](SPRINT10_CORE_AND_VOICE_PLAN.md) — مخطط وجولات `Sprint 10A..10E` (`chat_organizer` v2 + `deal_flow` + `--voices-only` `11AM` + `Drive/Colab` Voice Bundle) المعتمد من `Claude Fable 5.2 Max` والمنفذ بالكامل.
- [`SPRINT11_SYSTEM_RULES_AND_AUDIT.md`](SPRINT11_SYSTEM_RULES_AND_AUDIT.md) — تقرير المراجعة المعمارية العميقة من `Opus 5.5 Max` وتأسيس `System Rules v1` وتوحيد `domain_registry.py` والربط الفيزيائي مع الحراس (`Sprint 11`).
