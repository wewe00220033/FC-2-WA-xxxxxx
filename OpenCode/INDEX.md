# 🤖 مركز التعاون والرقابة: Antigravity ↔ OpenCode (`Claude Fable 5.2 Max`)

> **الهدف:** تقليل استهلاك كوتة Antigravity عن طريق تفويض الفحص والتعديلات المحكومة لـ **`🔥 Claude Fable 5.2 (Infinall)`** داخل **OpenCode Desktop**، مع تسجيل كل شيء لحظياً هنا ("رايح جاي") لحماية السياق عند انقطاع النت أو توقف الجلسة.

## 📌 ثوابت التشغيل الإلزامية (ممنوع كسرها)
- **الموديل والوضع الوحيد المسموح:** `infinall/claude-fable-5-2#max` (`variant: "max"`, `reasoningEffort: "xhigh"`).
  - ❌ **ممنوع تماماً** تغيير الموديل أو التحويل إلى `default` أو أي مزود/موديل آخر.
- **الظهور في OpenCode UI:** بدون `--archived` أبداً:
  - **الجلسة النشطة الحالية (النظيفة):** `ses_db64a859affeYmKb9LLvQoqJ0c` (`Antigravity x Fable 5.2 Max — Clean Audit & Sandbox`)
  - **الجلسة المرجعية السابقة:** `ses_db687e9a7ffes4BsjxZaLTgQcM` (`إمكانية رؤية الملفات` — تجاوزت حد 80k وبقيت مرجعية فقط لتفادي `compaction_rollover`)
  - **بروتوكول التدوير النظيف:** بمجرد ما يبدأ `infinall_turn_logs.jsonl` في `compaction_rollover` متكرر داخل جلسة قديمة، نفتح فوراً جلسة جديدة ظاهرة (بدون `--archived`) بنفس الموديل الوحيد `infinall/claude-fable-5-2#max` مع تسليم السياق عبر ملفات `OpenCode/`.
  - **المسار (`cwd`):** `D:\WhatsApp_Bridge_Concept`
  - **مزود Bridge:** `http://127.0.0.1:8024/v1` (المشروع المطور لـ Bridge في `D:\SMS\.Open-Code-InfinAll.ai` — قراءة وسجلات فقط!)
- **قاعدة عدم التعارض (`Zero-Edit on OpenCode Infra`):**
  - ❌ **ممنوع تماماً** تعديل أي ملف داخل `D:\SMS\.Open-Code-InfinAll.ai` أو `C:\Users\USER\.config\opencode` أو باتش واجهة OpenCode، لأن جلسة أخرى (`Infinall AI Verification and Project Files`) شغالة على تطويره ومراحله.
  - ✅ أي عطل أو اقتراح تحسين يظهر في OpenCode أو جسر Infinall يُسجَّل فقط في [`ISSUES_AND_IMPROVEMENTS.md`](ISSUES_AND_IMPROVEMENTS.md).
- **بروتوكول التجميد داخل هذا المشروع:**
  - `DEC-027` (`engines/sales_state_machine.py`, `engines/hybrid_rag.py`, `engines/self_play.py`, `workspaces/`) يظل **مجمّد التنفيذ (`0` سطر)** حتى حسم `BIZ-BUY-CLIENT` + `GO` من المالك.
  - أي اختبار تعديل لـ `Fable 5.2` يبدأ أولاً على ملفات معزولة/ساندبوكس أو تحسينات آمنة محكومة بالاختبارات (`unittest` + `pytest` + `evals` + `verify --public-repo`)، **وبدون لمس** ملفات الأسرار أو الذاكرة الممنوعة (`CHANGELOG_DECISIONS.md`).

## 📂 خريطة ملفات المجلد
- [`COLLAB_JOURNAL.md`](COLLAB_JOURNAL.md) — السجل الزمني المتسلسل ("رايح جاي"): ماذا أرسلنا، ماذا ردّ `Fable 5.2 Max`، أي أدوات نجحت أو فشلت، التعديلات والنتائج.
- [`ISSUES_AND_IMPROVEMENTS.md`](ISSUES_AND_IMPROVEMENTS.md) — مشاكل الجسر/الواجهة المكتشفة أثناء العمل الحقيقي + قائمة التطويرات المقترحة للوكيل المطوِّر لـ OpenCode/Infinall.
- [`RAW_OPENCODE_TRANSCRIPTS.md`](RAW_OPENCODE_TRANSCRIPTS.md) — التفريغ الحرفي الكامل لاستدعاءات الأدوات وردود `Fable 5.2 Max` وسجلات `infinall_turn_logs.jsonl` و`infinall_incidents.jsonl`.
- [`PUZZLE_ARCHITECTURE_BRIEF.md`](PUZZLE_ARCHITECTURE_BRIEF.md) — بريف البنية المعمارية المرنة («قطع البازل» + نواة السياق والنية + التسعير المتدرج + الحراس متعدد المراحل) المعتمد للتنفيذ مع `Fable 5.2 Max`.
- [`FABLE_EDIT_SANDBOX.md`](FABLE_EDIT_SANDBOX.md) — ساحة اختبار محكومة للتحقق من دقة `Fable 5.2 Max` في `edit/write` قبل إسناد أي تعديل برمجي حقيقي له.
- [`FABLE_5265_ORGANIZED_QUALITY_AUDIT.md`](FABLE_5265_ORGANIZED_QUALITY_AUDIT.md) — تقرير التدقيق العميق الذي أجراه `Claude Fable 5.2 Max` لجودة الـ `5,265` محادثة المنظمة من `Doko` و`Shelby` وفجوات الجولة `#80`.
- [`FABLE_SPRINT9_FULL_SYSTEM_AND_TEMPLATES_AUDIT.md`](FABLE_SPRINT9_FULL_SYSTEM_AND_TEMPLATES_AUDIT.md) — تقرير التدقيق الشامل الثاني عبر `Claude Fable 5.2 Max` لكامل الـ `5,286` محادثة والقوالب والملفات المعرفية وخطة إغلاق الفجوات (`Sprint 9A -> 9B-3`).
