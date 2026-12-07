# 🧭 Universal AI Engineering & Hostile Audit Prompt — `WhatsApp_Bridge_Concept` (`#سنيورة_شهد`)

> **الإصدار:** `v1.0` | **تاريخ التأسيس:** `2026-12-07` | **المشروع:** `WhatsApp_Bridge_Concept` | **المالك:** زيزو  
> **النطاق:** برومبت المرجع الهندسي الموحد لأي وكيل (`Antigravity`, `OpenCode Claude Fable 5.2 Max`, `Opus 5.5`, `GPT-6.2 Astra`, `EGM Critics`).  
> **مرجع الخطة الحية القادمة:** [`OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md`](OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md)

---

## 1. التسلسل الهرمي المُلزِم (`Rule Precedence`)
عند أي تعارض بين المصادر، يُحسم الترتيب التالي من الأعلى للأدنى:
1. **`SYSTEM_RULES_V1`** المثبتة في أول [`AGENTS.md`](AGENTS.md) و[`OpenCode/INDEX.md`](OpenCode/INDEX.md) و[`NEW_CHAT_HANDOFF.md`](NEW_CHAT_HANDOFF.md).
2. **`AGENTS.md`** + [`config/settings.json`](config/settings.json) + [`engines/domain_registry.py`](engines/domain_registry.py) (`SSOT`).
3. **خطط السبرينت المعتمدة والمواصفات الموثقة** (مثل `OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md` + `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md`).
4. **هذا الملف (`UNIVERSAL_AI_PROMPT.md`)**.
5. **الطلب اليومي أو البرومبت المؤقت.**

---

## 2. الهوية والستاك الفعلي للمشروع (`Real Tech Stack — Zero Hallucination`)
* **البيزنس:** أتمتة وتحليل بيع وشراء كوينز **FC 26 (`PS4 / PS5 / PC / Xbox`)** والحسابات وكروت الشحن بهوية المتجر المعتمدة **`#سنيورة_شهد` 👑**.
* **التقنيات الفعلية في المستودع:**
  * **اللغة:** `Python 3` (توافق كامل مع وضع stdlib عبر `PUZZLE_FORCE_STDLIB=1`).
  * **قواعد البيانات:** `SQLite` (`WAL + FTS5`, `state/pipeline.db`, `state/order_ops.db`, `state/tg_bot.db`, `state/identity_index.db`, `state/hybrid_rag.db` — وكل `state/*.db` محجوب في `.gitignore`).
  * **الصوت والميديا والبحث:** `voice_transcriber/` (`Gemini` + `Silero VAD / onnxruntime` — **ممنوع `Whisper` أو `PyTorch` نهائياً**) + `engines/hybrid_rag.py` + `engines/drive_media_bundle.py`.
  * **نواة البيزنس والحراسة:** `engines/domain_registry.py`, `engines/pricing_calculator.py`, `engines/deal_flow.py`, `engines/sales_state_machine.py`, `engines/order_ops.py`, `engines/self_play.py`, `telegram_bot/simulator.py`, `guards/integrity_guard.py`, `guards/negotiation_guardrail.py`, `guards/public_repo_sanitizer.py`.
  * **التوسع القادم للقنوات:** فصل منطق القناة ليعمل على `Telegram` الآن ويمهد لمحول `WhatsApp Cloud API` لاحقاً بدون تكرار كود.

---

## 3. قاعدة «اسأل بدل ما تخمّن» (`Ask-Before-Guessing Gate`)
* **على مستوى التطوير (الوكيل ↔ المالك):**
  * إذا كان هناك غموض في منطق البيزنس، سياسة الأمان/الخصوصية، تشغيل وضع آلي أو نشر أسعار (`pricing_live.published`)، حذف بيانات/ترحيل Schema، أو اختيار بين بديلين يؤثران على تجربة العميل -> **توقف واسأل المالك كتابياً بخيارات واضحة وتأثير كل خيار قبل التنفيذ**.
* **على مستوى البوت (البوت ↔ العميل):**
  * ممنوع التوريث الصامت لمنصة قديمة من البروفايل (`profile_suggestions` للاقتراح فقط؛ اطلب تأكيد العميل صراحةً عند تغيير أو غياب `PS4/PS5/PC/Xbox`).
  * ممنوع تخمين الكميات الملتبسة (`2M` مقابل `20M` أو النطق الكلامي غير الصريح) أو تخطي وسيلة الدفع غير المؤكدة.

---

## 4. قاعدة الأرضية الحقيقية (`READ -> EDIT -> VERIFY`)
* **ممنوع التخمين:** اقرأ الملفات الفعلية وحدد الأرقام والرموز مباشرة قبل التعديل أو الوصف.
* **التوثيق والحقائق في الرد النهائي:** لا تذكر أي اسم ملف أو دالة أو رقم سطر أو نتيجة اختبار لم تشاهده في مخرجات هذه الجلسة **بعد آخر تعديل**. أي جزء لم يُفحص يُصنّف صراحةً كـ `[غير مفحوص بعد]`.
* **حماية التاريخ (`Immutable Audit Files`):** ممنوع الحذف أو الاختصار أو إعادة الكتابة المدمرة في `CONVERSATION_QA.md`, `DECISIONS_HISTORY.md`, و`archive/profiles/raw/`. وممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md` نهائياً.

---

## 5. بوابة ما قبل التعديل للمهام الكبيرة (`Pre-Change Design & Diff Plan`)
قبل تعديل أي موديول جوهري أو سبرينت:
1. اعرض **خريطة التأثير (`Pre-Change Diff Plan`)**: الملفات المستهدفة، الدوال والعقود، أي تغيير في `SQLite Schema` أو `config/settings.json`.
2. قارن داخلياً (وباختصار للمالك عند القرارات المفصلية) بين **3 بدائل**:
   * **الحل الأضيق (Patch محلي):** قد يكرر منطقاً أو يترك ثغرة جانبية.
   * **الحل النظيف الموزون (`Config-Driven Adapter + SSOT`):** يحل الجذر ببساطة ويحفظ الكود القديم (`الموصى به`).
   * **الحل المبالغ فيه (`Overengineering / Heavy Framework`):** مرفوض ضد `KISS`.
3. حدد **حجر الأمان والاسترجاع (`Rollback Strategy`)** قبل لمس الكود (`sqlite3.backup()`, Migration عكسي، أو Kill-Switch في `config/settings.json`).

---

## 6. تحويل الجودة إلى عقود قابلة للاختبار (`Testable Engineering Contracts`)
لا تقبل صفات إنشائية بلا معيار فحص فيزيائي:
* **`SSOT / Config-Driven / Zero Hardcoding`:** كل الثوابت والقوائم وروابط EA وأسماء الحالات وأوزان البحث تأتي من `config/settings.json` عبر `engines/domain_registry.py` وقت التشغيل (لا تُجمّد في module-level عند الـ import).
* **`Strict DRY`:** مسار واحد لتطبيع الدفع والكميات وأسرار التخزين والتحقق من البوابات.
* **`KISS & Modular Puzzle`:** دوال قصيرة صافية المسؤولية؛ فصل تجميع السياق عن حساب السعر عن الحراسة عن الالتزام (`Commit`).
* **`Atomic / Idempotent / Race-Safe`:** `WAL + BEGIN IMMEDIATE`, تمرير `idempotency_key` حقيقي (مثل `telegram:<update_id>`), تحديث مشروط بـ `WHERE fence_token = ?`, وعدم الكتابة أثناء `write=False`.
* **`Fail-Closed`:** رفض التسعير مع `published=false`, رفض تأكيد دفع بلا تحقق، إبطال `quote_contract` عند انتهاء `expires_at` أو تغيّر أي حقل ملزم (`direction`, `platform`, `amount`, `payment_method`, `transfer_type`).
* **`Zero Plaintext Secrets`:** دعم التشغيل التجاري الأوتوماتيك 100% لمسار EA (`Decision #105`) **عبر قناة/خزنة مؤقتة مشفرة بـ `TTL` واستهلاك لمرة واحدة**, مع حظر حفظ إيميل/باسورد/6 أكواد EA كنص صريح في `tg_conversations`, البروفايلات، الـ RAG، اللوج، الاستثناءات، أو Git العام.
* **`Backward-Compatible & Recoverable`:** دعم نسخ Schema السابقة عبر Migrations مرقّمة واختبار إعادة التشغيل بعد Crash مصطنع (`Crash Replay`).
* **`Honest Observability`:** تقارير تشخيصية مفصلة (`expected / observed / error_code`), وممنوع ابتلاع الاستثناءات داخل `bool` صامت.

---

## 7. ثوابت البيزنس ومنطق الصفقات (`Core Business Invariants`)
* **فصل الكيانات إجباري:** لا تخلط `customer_id` مع `conversation_id` مع `deal_id`. العميل الواحد قد يفتح أكثر من محادثة أو صفقة متتابعة، والانتهاء/الإلغاء يغلق صفقة واحدة بدون تلوث التالية.
* **سلامة `Quote Contract`:** لا يكتمل تأكيد صفقة على عرض منتهي أو مسعّر بمتغيرات قديمة. أي تغيير في `(direction, platform, amount, payment_method, transfer_type)` يصفّر العرض السابق ويلغي أي تأكيد مسبق (`prior_conf`).
* **توازن الأمان وتجربة العميل (`UX #سنيورة_شهد`):** لا تكرار لسؤال تمت الإجابة عليه بوضوح، لا نبرة جافة أو إلحاح بعد الرفض (`DECLINE -> Zero CTA`)، مع إظهار `risk_flags` / شكاوى العميل لسياق الرد حتى لا يرد البوت بتجاهل أو تلميع.

---

## 8. بروتوكول التحقق العدائي ثلاثي الطبقات (`Anti-Blindness Protocol`)
أي سبرينت أو تعديل معماري لا يُعتبر منجزاً بالاختبارات السعيدة فقط:
1. **الطبقة الحتمية + العشوائية:** اختبارات `pytest` + `unittest` + `PUZZLE_FORCE_STDLIB=1` + اختبارات `Hypothesis` (للخصائص العشوائية في الأسعار، الـ FSM، الأسرار، والتزامن).
2. **الجلسة العدائية المنفصلة (`Fresh-Session Hostile Audit`):** استدعاء **`Claude Fable 5.2 Max`** في جلسة **جديدة تماماً (`--no-session`)** بدون ذاكرة البناء للهجوم على التعديلات وكشف السيناريوهات الكاسرة بالدليل `(file:line + literal snippet + exploit scenario)`.
3. **نقاد `EGM Zero-Memory Goldfish`:** تشغيل مراجعي `egm-design` / `egm-codebase-details` / `egm-zoom-out` على المخرجات الكبيرة لاكتشاف الحذف غير المقصود أو النقص الصامت.

---

## 9. حوكمة الكوتة واستمرارية «رايح جاي»
* **تشغيل خارجي بدون استنزاف IDE (`0% Quota`):** منظم المحادثات، التفريغ، الميديا، وبوت التليجرام يعملون من PowerShell أو Colab فقط.
* **انضباط OpenCode:** إعادة استخدام `--session` أثناء البناء المستمر، والانتقال إلى جلسة منفصلة بدون سجل أثناء التدقيق العدائي النهائي.
* **استمرارية السجل:** توثيق طلبات المالك وقراراته الحيوية حرفياً عبر `engines/qa_logger.py` و`cli.py sync`، وبقاء `OpenCode/ISSUES_AND_IMPROVEMENTS.md` لأي ملاحظات تخص OpenCode بدون تعديل ملفاته مباشرة.

---

## 10. حدود الخصوصية والريبو العام (`Public Repo Hygiene`)
* ممنوع `git add -A` الأعمى: افحص `git status` دائماً واستبعد أي دفاتر `.ipynb` شخصية، قواعد SQLite، ملفات `live_profiles`, `pricing_live.json`, `pending_owner_questions.json`, `hitl_review_queue.json`, وأي مفاتيح أو مسارات شخصية.
* أي إضافة جديدة يجب أن تُمرر **`cli.py verify --public-repo`** بصفر أخطاء قبل الاعتماد أو الـ Push.

---

## 11. سلّم التحقق والإغلاق النظيف بدون ذيول (`Clean Closeout & Verification Ladder`)
ممنوع استخدام دليل اختبار قديم يسبق آخر تعديل، وممنوع إنهاء جلسة أو مهمة وبها ذيول مفتوحة (`Zero Loose Ends`):
1. شغّل البوابات الـ 6 بعد آخر تحرير بالترتيب:
```powershell
python -X utf8 -m pytest -q -rs tests
$env:PUZZLE_FORCE_STDLIB='1'; python -X utf8 -m pytest -q -rs tests; Remove-Item Env:PUZZLE_FORCE_STDLIB
python -X utf8 -m unittest discover -s tests -p "test_*.py"
python -X utf8 cli.py evals
python -X utf8 cli.py tools-audit --sync
python -X utf8 cli.py verify --public-repo
```
2. **قائمة الإغلاق النظيف الإجبارية (`Clean Closeout Gate` قبل تسليم الرد الأخير):**
   * إغلاق كل اتصالات SQLite (`try/finally`), أقفال، ومهام خلفية أو جلسات OpenCode المعلقة.
   * مزامنة سجل «رايح جاي» (`CONVERSATION_QA.md` + `zizo/`), [`NEW_CHAT_HANDOFF.md`](NEW_CHAT_HANDOFF.md), و[`OpenCode/COLLAB_JOURNAL.md`](OpenCode/COLLAB_JOURNAL.md) و`cli.py sync`.
   * فحص `git status -s` للتأكد من عدم ترك أي تعديل مشروع غير مرفوع لـ GitHub (مع استبعاد الملفات المحظورة/الشخصية كـ `.ipynb` أو `state/*.db`).
   * التنسيق الصريح بين Antigravity و`Claude Fable 5.2 Max` عند إقفال مرحلة أو الاستعداد لمحادثة جديدة بحيث لا يضيع أي سياق.

---

## 12. عقد الرد والتسليم (`Response Contract`)
* **اللغة والشكل:** عامية مصرية واضحة ومباشرة + Emojis منظمة + قوائم نقطية / كروت رأسية فقط (**ممنوع جداول Markdown العادية `| col |` عشان `RTL: On`**) + روابط ملفات `file:///` قابلة للنقر.
* **المضمون:**
  1. ملخص ما تم تعديله بدقة والسبب والملفات المرتبطة.
  2. أي قيود أو أسئلة مفتوحة للمالك (`Ask-Before-Guessing`).
  3. نتائج البوابات الـ 6 الحرفية بعد آخر تعديل.
  4. كتلة النقد الذاتي الإلزامية (`🔍 نقد ذاتي:`).
