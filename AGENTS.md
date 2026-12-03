# 🧭 الدليل المرجعي الشامل للمشروع (`AGENTS.md`)

> **الملف المرجعي الأعلى لمشروع `WhatsApp_Bridge_Concept`:** يوضح ماذا يفعل المشروع، وماذا يمنع فعله، وكل مكوناته وقواعد التعاون لأي وكيل ذكاء اصطناعي (`Antigravity` / `OpenCode` / `Claude Code` / أي وكيل خارجي).

---

## 🎯 1. ما هو هذا المشروع؟ (الهدف والصورة الكبيرة)
بناء منظومة متكاملة وآمنة بنسبة 100% لاستعادة وأرشفة وفهم وترابط **آلاف** محادثات واتساب (نصوص + فويسات `.opus` + صور) الخاصة ببيزنس **بيع وشراء كوينز لعبة FC 26 (`PS / PC / Xbox`)**، وتحويلها إلى:
1. **ذاكرة حية مترابطة وسياق مستمر (`Memory & Context`)** لكل عميل وتاجر ومورد وجروب بمعرف فريد ثابت (`WA-000001`).
2. **معمل تحليل وتعدين معرفة (`Playbook & Audit Mining`)** يستخلص الأسئلة المتكررة، وتطور الأسعار، ويراجع ردود صاحب الأكونت/الموظفين (**إيه الصح وإيه الغلط**) لتجهيز ردود دقيقة بدون أخطاء.
3. **نظام قرارات مزدوج الإجماع (`Dual-Judge Decision Gate`)** يجمع بين **`Gemini Decision 1`** (`gemini-decision-1`) ومزود **`Jev AI`** (`jev-ai.pro`)، ولا يمرر إلا عند التطابق أو يحوّل تلقائياً إلى محكم ثالث (`Arbiter LLM`).

---

## ⚙️ 2. ماذا تفعل المكونات الموجودة حالياً؟ (بيعمل إيه)
- **`config/settings.json`:** مصدر الحقيقة الواحد (`Zero Hardcoding`) — يحوي المسارات، صيغة الـ `ID`، تصنيفات العملاء/التجار/الجروبات، عتبات محرك القرارات المزدوج، وقواعد الحراس.
- **`CONVERSATION_QA.md` + `engines/qa_logger.py`:** سجل **"رايح جاي"** الحي اللحظي — يحفظ كل رسالة وفويس من زيزو وكل رد من الوكيل **حرفياً بالكامل بدون أي اختصار** (ويدعم السحب المباشر من `transcript_full.jsonl`).
- **`DECISIONS_HISTORY.md` + `engines/decision_ledger.py`:** سجل القرارات التاريخي — يرتب التاريخ **الأقدم فوق والأجدد تحته (`v1 -> v2 -> v3`)**، يأخذ Snapshot باك أب عند كل تغيير، ويدعم التراجع (`rollback`) لأي نسخة قديمة بدون حذف التاريخ أبداً.
- **`archive/` + `engines/entity_manager.py`:** تصنيف كل حساب أو جروب في ملف مستقل (`.json` + `.md`) بـ `ID` تسلسلي ثابت (`WA-000001`) لا يتغير حتى لو تغير تصنيف العميل لتاجر (ينتقل الملف تلقائياً بين المجلدات ويتحدث `archive/registry.json`).
- **`dossiers/` + `engines/dossier_sync.py`:** دوسيهات موضوعية مقسمة لـ 6 خانات (`confirmed`, `open_decisions`, `needs_clarification`, `rejected`, `current_state`, `evidence`) مع توليد تلقائي لـ `INDEX.md`, `HANDOFF.md`, `PROGRESS.md`, `RESUME.md`.
- **`engines/decision_arbiter.py`:** محرك الإجماع بين `gemini-decision-1` و`jev-ai.pro` + تصعيد الاختلافات أو التقارب الحرج (`99.5%` vs `99.4%` أو كسر `min_top2_margin`) للمحكم الثالث.
- **`TOOLS_AND_REFERENCES.md` + `engines/tools_catalog.py`:** كتالوج الأدوات والمشاريع المرجعية (مجانية ومفتوحة المصدر ومدفوعة) من `GitHub` و`Reddit` و`Hacker News`، وعلى رأسها **`n8n-io/nod`** وبدائله.
- **`guards/integrity_guard.py`:** حارس التحقق الحتمي (`cli.py verify`) — يمنع تكرار الـ `ID`، يفحص تسلسل القرارات، يمنع تفعيل `Whisper`، ويكشف تسريب الأسرار.
- **`archive/knowledge/`:** مخططات جاهزة لاستخلاص الأسئلة المتكررة (`faq_patterns.json`)، مراجعة ردود المالك (`owner_reply_audit.json`)، الأسعار (`pricing_history.json`)، وسياق الجلسات (`session_context_schema.json`).

---

## ⛔ 3. ماذا يمنع المشروع فعله نهائياً؟ (ما بيعملش إيه)
1. **ممنوع استخدام `Whisper` (`faster_whisper` / `openai-whisper`)** — التفريغ عبر منظومة Gemini ومزودي زيزو فقط.
2. **ممنوع اختصار الرسائل في `CONVERSATION_QA.md`** — الكلام يُنقل حرفياً بالكامل.
3. **ممنوع الرد باقتراحات أدوات من الذاكرة فقط** — في كل مسألة أدوات لازم بحث حي على `GitHub / Reddit / Hacker News` وذكر المجاني والمفتوح والمدفوع وإمكانية استنساخه.
4. **ممنوع التصدير اليدوي شات بشات** أو استخدام مكتبات واتساب غير الرسمية (`Baileys` / `whatsapp-web.js`) أو التطبيقات المعرضة لحظر الرقم.
5. **ممنوع حذف أي قرار قديم** أو تغيير ترتيب التاريخ (الأقدم فوق دائماً).
6. **ممنوع لمس الموبايل أو تشغيل سكريبتات سحب قبل انتهاء فويسات زيزو وإعطاء أمر صريح**.
7. **ممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md`**.
8. **ممنوع جداول الماركداون في الشات** (استخدم القوائم النقطية RTL-safe دائماً).

---

## 🔗 4. المراجع الخارجية المعتمدة على الجهاز والويب
- **المرجع المعماري الرئيسي:** `n8n-io/nod` (محادثة `Evaluating n8n Nod Project Utility`) + بدائله المفتوحة (`Sim Studio`, `Activepieces`, `Windmill`, `Happycapy`).
- **منظومة التفريغ الصوتي الذكي (Gemini):** `C:/Users/USER/Downloads/111/منظومة_التفريغ_الصوتي_الذكي_Gemini/`
- **مزود القرارات Jev AI:** `D:/SMS/.hRhR_gateway-service/.AAA_GGG_iii_VIBE_CODING_مجلد_المزودين/jev-ai.pro/`
- **مشروع بوت الكوينز السابق:** `C:/Users/USER/Downloads/zizo/ea_fc_fifa_clone/ءؤ/45/ea-v3-fc-v3-fifa-v3-main/FC26_sale_coins_Bot/`
- **أداة ADB على الجهاز:** `D:/اندرويد/adb.exe`
- **حزمة البرومبتات القابلة للإرسال لأي وكيل:** [PROMPTS_PACK.md](PROMPTS_PACK.md)

---

## 🛠️ 5. أوامر التشغيل والفحص السريعة
```powershell
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py verify
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py sync
python -X utf8 -m unittest discover -s D:\WhatsApp_Bridge_Concept\tests -v
```


## 🔄 خط التشغيل المتسلسل (Dual Sequential Queues + 3 Gates)

- **دليل وكلاء GitHub العام:** [`GITHUB_AGENTS_START.md`](GITHUB_AGENTS_START.md)
- **طابورا المعالجة + الفهرس الدلالي:** [`engines/pipeline_orchestrator.py`](engines/pipeline_orchestrator.py) + [`engines/memory_compactor.py`](engines/memory_compactor.py)
- **الحراس الثلاثة المستقلون:** [`guards/completeness_gate.py`](guards/completeness_gate.py) (Gate 1) + [`guards/integrity_guard.py`](guards/integrity_guard.py) (Gate 2 + `validate_public_repo_ready`) + [`guards/checkpoint_arbiter_guard.py`](guards/checkpoint_arbiter_guard.py) (Gate 3)
- **منظومة الصوت المدمجة (Gemini فقط):** [`voice_transcriber/bridge_worker.py`](voice_transcriber/bridge_worker.py) + [`voice_transcriber/glossary.json`](voice_transcriber/glossary.json)
- **أوامر CLI الجديدة:** `build-queues`, `run-queue-batch --queue text_queue|media_queue --dry-run`, `search-memory --query "..."`, `verify --public-repo`
- **قاعدة أمان:** الوضع التجريبي `dry_run=True` مقفول افتراضياً (0 طلبات API حية) حتى صدور أمر صريح بالتفريغ، وجميع بيانات الأرشيف التاريخية مقفولة/غير نشطة و`extracted/` مستبعد بـ `.gitignore`.
