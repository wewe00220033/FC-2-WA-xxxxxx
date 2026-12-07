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
- **آخر تحديث للمستودع:** `DEC-026 + T27-00..T27-00c` — تم تقفيل مراجعات EGM الباردة واكتمال منظم المحادثات `start_organizer.ps1` (`PID 13788`: **`5,265 / 5,265` محادثة منظمة `100%`**، مع بقاء `media_queue` عند `36 / 3,682`) وتجميد تنفيذ كود `DEC-027` لحين قرار المالك (`BIZ-BUY-CLIENT` + `GO`).
- **`dual_profiles` + `state/live_profiles/`:** حفظ ملفات الخام والملفات الذكية للأرشيف التاريخي في `archive/profiles/` (تنظيف بالصيغ المطوّرة)، وعزل عملاء تيليجرام الأحياء `tg_*` وحسابات الأسعار الحية داخل **`state/live_profiles/` و`state/pricing_live.json` المحجوبة في `.gitignore`** مع فهرس `O(1)` SQLite (`state/identity_index.db`).
- **ملاحظة القرارات المؤجلة:** قاضي الإجماع المزدوج `Gemini Decision 1 + Jev AI` (`engines/decision_arbiter.py`) مؤجل حالياً ومساره محجوب في `config/local_paths.json` بدون مسارات جهاز شخصية في `config/settings.json`.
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
6. **ممنوع تشغيل Cron/Schedule تلقائي داخل شات Antigravity** — تشغيل `engines/infinite_worker.py` و`telegram_bot/smart_sales_bot.py` يتم من PowerShell خارجي فقط (`0%` استهلاك لكوتة Antigravity).
7. **ممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md`**.
8. **ممنوع جداول الماركداون في الشات** (استخدم القوائم النقطية RTL-safe دائماً).
9. **سياسة الأمان والـ GitHub العام (مؤكدة):** كل الإيميلات والهواتف والباسوردات وروابط الفيسبوك التاريخية داخل `archive/` تعود لحسابات قديمة مغلقة ومتوقفة؛ بينما **ممنوع رفع أي مفاتيح API حية أو أرقام قومي أو ملفات عملاء تيليجرام الحية (`state/live_profiles/`) أو أسعار تشغيل حية (`state/pricing_live.json`) أو طوابير أسئلة ومراجعات (`pending_owner_questions.json` / `hitl_review_queue.json`)**، وتُفحص تلقائياً عبر `guards/integrity_guard.py` و`guards/public_repo_sanitizer.py` (`allow_public_business_prices: true` للقوالب العامة مع حجب أسعار النقل التاريخية والأسعار الحية).

---

## 🔗 4. المراجع الخارجية المعتمدة على الجهاز والويب
- **المرجع المعماري الرئيسي:** `n8n-io/nod` (محادثة `Evaluating n8n Nod Project Utility`) + بدائله المفتوحة (`Sim Studio`, `Activepieces`, `Windmill`, `Happycapy`).
- **الأصل المعزول:** `C:/Users/USER/Downloads/111/منظومة_التفريغ_الصوتي_الذكي_Gemini/` -> استُنسخت بأمان داخل [`voice_transcriber/`](voice_transcriber/) بدون لمس الأصل.
- [TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md) و [TOOLS_AUDIT_AND_TARGETS.md](TOOLS_AUDIT_AND_TARGETS.md) — كتالوج الأدوات والملف التفصيلي لما أُخذ وما تبقّى داخل كل أداة مستهدفة (مجانية ومدفوعة).
- [RUN_GUIDE.md](RUN_GUIDE.md) — دليل التشغيل اليدوي من التيرمينال (`scripts/start_worker.ps1`, `scripts/start_bot.ps1`, `scripts/run_smoke_test.ps1`, `LazyGit`).
- [AGENT_REVIEW_PLAN.md](AGENT_REVIEW_PLAN.md) و [PROMPTS_PACK.md](PROMPTS_PACK.md) — خطة وبرومبت مراجعة الوكلاء الخارجيين للنظام والتفريغ.
- **بطاقة الاستكمال للجلسات الجديدة:** [`NEW_CHAT_HANDOFF.md`](NEW_CHAT_HANDOFF.md) — اقرأها أولاً عند فتح أي محادثة جديدة.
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
- **الحراس الثلاثة المستقلون:** [`guards/completeness_gate.py`](guards/completeness_gate.py) (Gate 1) + [`guards/integrity_guard.py`](guards/integrity_guard.py) (Gate 2 + `validate_public_repo_ready`) + [`guards/checkpoint_arbiter_guard.py`](guards/checkpoint_arbiter_guard.py) (Gate 3) + حواجز [`guards/untrusted_fence.py`](guards/untrusted_fence.py), [`guards/public_repo_sanitizer.py`](guards/public_repo_sanitizer.py), و[`guards/prompts_pack_guard.py`](guards/prompts_pack_guard.py).
- **منظومة الصوت المدمجة (Gemini فقط):** [`voice_transcriber/bridge_worker.py`](voice_transcriber/bridge_worker.py) + [`voice_transcriber/vad_gate.py`](voice_transcriber/vad_gate.py) (`silero_vad.onnx` بدون PyTorch) + [`voice_transcriber/glossary.json`](voice_transcriber/glossary.json) (`141` قاعدة) + [`voice_transcriber/roles.json`](voice_transcriber/roles.json) (`fc_business` متتبّع في Git).
- **توجيه الرؤية وتنظيم المحادثات المزدوج:** [`engines/vision_router.py`](engines/vision_router.py) + [`engines/chat_organizer.py`](engines/chat_organizer.py) + [`engines/backfill_organizer.py`](engines/backfill_organizer.py) + قارئ WHAPA الأوفلاين [`engines/whapa_readonly.py`](engines/whapa_readonly.py) + الذاكرة ثنائية الزمن [`engines/bitemporal_memory.py`](engines/bitemporal_memory.py) + مصفوفة التقييم [`evals/run_evals.py`](evals/run_evals.py) + بوت تليجرام [`telegram_bot/smart_sales_bot.py`](telegram_bot/smart_sales_bot.py) (`@Quotefromyour_bot`).
- **`engines/entity_memory.py` + `archive/knowledge/LEARNED_SKILLS.md`:** تطبيق حزمة أنماط `n8n-io/nod` الستة كاملة.
- **أوامر CLI المعتمدة:** `build-queues`, `search-memory --query "..."`, `build-rag`, `search-rag`, `self-play`, `sales-fsm`, `bot-brain`, `bot-sim`, `ask-brain`, `set-pricing`, `calc-payout`, `vip-members`, `smoke-live`, `consolidate-memory`, `skills-list`, `skill-report`, `prompts-pack`, `tools-audit --sync`, `whapa-groups`, `memory-lint`, `run-organizer`, `net-usage`, `sync-dual-profiles --sync-all`, `pack-shards`, `evals`, `reset-providers`, `audit-org`, `sync-temporal`, `rebuild-index`, `export-missing-transcripts`, `export-voice-drive`, `import-voice-drive`, `sync`, `verify --public-repo`.
- **وضع الحماية والتزامن:** منظم المحادثات `PID 13788` أكمل `5,265 / 5,265` (`all_organized_done`)، واستُكمل تصدير `23` تفريغاً ناقصاً (`5,285` إجمالي `.md` + `seq=1` فقط `media/pending`) مع `27,397` حقيقة زمنية و`10,575` هوية مفهرسة محلياً في `state/*.db` وترقية `100` بروفايل ذكي إلى `schema 1.1` (تنظيف ضوضاء الإعلانات، إعادة بناء `known_summary_ar`، وتحديث `updated_at`)؛ مع اعتماد `System Rules v1` ومصدر الحقيقة الواحد [`engines/domain_registry.py`](engines/domain_registry.py) وفرضهم فيزيائياً في `guards/integrity_guard.py`, `engines/deal_flow.py` (`Stage 1 -> 5` بوضع الظل مع حفظ التقدم لـ Stage 4 عند الطلب المفتوح), `engines/order_ops.py` (قيد الطلب النشط الفردي + `close_order`/`cancel_order`), `chat_organizer` v2 (مسح `100%` + Map-Reduce), مسار `--voices-only` واستئناف `11:00 AM` (`scripts/register_11am_voice_task.ps1`), وحزمة Drive/Colab القابلة للتوسع للصور + وضع `msgstore_fallback` بدون `manifest.jsonl` لمخرجات الـ 4 حسابات (`engines/drive_media_bundle.py` + `scripts/colab_transcribe_drive.py`), وموديولات **Sprint 13** المعزولة بوضع الظل الآمن ([`guards/negotiation_guardrail.py`](guards/negotiation_guardrail.py), [`engines/sales_state_machine.py`](engines/sales_state_machine.py) `enabled=false/shadow_mode=true`, [`engines/hybrid_rag.py`](engines/hybrid_rag.py), [`engines/self_play.py`](engines/self_play.py), [`config/commerce_cashier_master.json`](config/commerce_cashier_master.json), [`templates/domains/fc26_coins_saynora.json`](templates/domains/fc26_coins_saynora.json)). والملفات الحساسة ومسارات التشغيل الحية معزولة في `.gitignore` (`extracted/`, `config/local_paths.json`, `voice_transcriber/keys.json`, `state/live_profiles/`, `state/pricing_live.json`, `state/pending_owner_questions.json`, `state/hitl_review_queue.json`, `state/*.db`, `workspaces/`).
- **مرجع الاختبارات المحدّث:** مجموعات `unittest` (`185 tests` OK) و`pytest` (**`299 passed`** و`298 passed, 1 skipped` تحت `PUZZLE_FORCE_STDLIB=1`, شاملةً `Sprint 9..13` بدون تخطٍ افتراضياً) (`tools-audit`: **`71`** أداة بـ **`15 adopted` + `11 partial`**، `glossary.json`: **`141`** قاعدة + `arabizi_aliases`، `evals`: **7 بوابات كاملة** تشمل `29` نية + `15` سلبيات + `10` حقن + قفزات الأسعار وعزل الأدوار + الهجين و`GAN` + Gate 7 لـ `Self-Play` `12/12` و`probes` `12/12`) + سجل تعاون `OpenCode` وتقارير `Fable 5.2 Max` و`Opus 5.5 Max` في [`OpenCode/INDEX.md`](OpenCode/INDEX.md). راجع [RUN_GUIDE.md](RUN_GUIDE.md) و[OPEN_BACKLOG_360.md](OPEN_BACKLOG_360.md) و[DEC-027_PROPOSED_PLAN.md](DEC-027_PROPOSED_PLAN.md).

---

## 🛠️ تحديثات الحوكمة والتدقيق (`DEC-013` + `DEC-014`)

- **تدقيق الأدوات الديناميكي الإلزامي:** شغّل `python -X utf8 cli.py tools-audit --sync` (ومعه `--mark-reviewed` بعد أي فحص/تحديث جديد) للتأكد من استيفاء `state/tools_catalog.json` (`35` أداة ومرجع بحزمة `DEC-014`) للشواهد ومزامنة الملخص الآلي داخل `TOOLS_AUDIT_AND_TARGETS.md`.
- **جسر Silero VAD الدائم (`Python 3.15` <-> `Python 3.12`):** العامل الرئيسي يعمل على `Python 3.15`، وتُمرر فحوصات `silero_vad.onnx` في `voice_transcriber/vad_gate.py` عبر دايمون `stdio` معزول (`py -3.12`) مع فحص بصمة `SHA-256` و`fail-open` كامل (متوسط ~`33.2ms` للفويس الدافئ).
- **سياسة تنقية الأرشيف التاريخي (`guards.public_redaction_rules` + `engines/chat_organizer.py`):** تحافظ `archive/transcripts/*.md` على إيميلات وهواتف وباسوردات وروابط فيسبوك الحسابات المقفولة القديمة غير مقنّعة، وتنحصر التنقية الموحدة في وسوم `<citation>` والأرقام القومية والتوكنات والأسعار النقدية فقط (`ر.س` / `$20` / `بسعر 50` / `ب 2000` / `أو 950`) مع حماية سياقات الأرقام غير السعرية (`1000 عميل`, `1500 موظف`).
- **الهوية الحقيقية للمتجر وحارس الـ `100%` (`guards/persona_guard.py`) وقائمة المطعم (`engines/menu_catalog.py`):** المتحدث التجاري المعتمد لعملاء واتساب وتليجرام هو **«سنيورة شهد / السنيورة (`#سنيورة_شهد`)»** (المستخلص من `530,494` رسالة `from_me=1`) وليس «زيزو»؛ وأي مزود يخالف الهوية أو يستخدم `Zizo` أو صيغة مذكر ذاتية أو ذكاء اصطناعي متكرر يُستبعد تلقائياً. وتُجمع الأسئلة الجديدة خارج الكتالوج (`business_menu_schema.json`) في `state/pending_owner_questions.json` بدون اختراع أسعار، بينما تبقى مكونات التطوير المتقدمة (`Actor-Critic / Unsloth / Gemini Decision 1 / Jev AI`) موثقة كمراحل مستقبلية بدون تنفيذ حي في [`FUTURE_ROADMAP.md`](FUTURE_ROADMAP.md).
- **تقفيل الجولة الخامسة (`DEC-015` — Zero P0/P1 Gaps):** قفل تجاوز `SHIELD_PATTERNS` لمفاتيح `sk-...`/`sk-or-v1-...` وتطهير الدولارات العربية و`ج` و`£`/`€` والـ `[citation]` وUI tags عبر `67` ملفاً (`0` تسريبات)، منع تسرب «زيزو» في `/start` و`/help` لغير المالك وتمرير تحليل الصور على الحارس، تفريغ `stderr=DEVNULL` + قتل شجرة العمليات ومنع `stdout` desync في `vad_gate.py`، تشديد قفل `queue_chats` + `media_items` + الحفاظ على `ai_organized_json` + مطابقة `chat_row_id` في الكاش، وتوسيع `persona_guard.py` و`menu_catalog.py` مع وصول الاختبارات إلى `53/53` و`28/28` في `evals`.
- **التقفيل النهائي للجولة السادسة (`DEC-016`):** إصلاح `NameError: settings` داخل `run_telegram_bot` بـ `smart_sales_bot.py` باختبار تنفيذي فعلي بالـ mock، تطهير `summary_text` عند الفهرسة في `FTS5` وحصر احتفاظ `ai_organized_json` بتطابق `chat_row_id`، عزل `slots` في `simulator.py` على رسائل العميل فقط (`r[0] == 'user'`) وحماية `امان ومضمون` (`29/29` نوايا في `evals`)، إغلاق وسوم GenUI (`<button>/<icon>/<title>`, `[citation]...[/citation]`) ونطاق `لـ` والكسور العشرية وحماية `OVR`، وإغلاق فواصل وعلامات الترقيم في `persona_guard.py` مع `RLock` في `menu_catalog.py`.
- **تقفيل الجولة السابعة وبورتابيليتي الاختبارات (`DEC-017`):** إضافة `requirements.txt` وجعل `requests` اختيارياً أثناء استيراد `smart_sales_bot.py` لتنجح كل الاختبارات (`55/55`) حتى في الاستنساخ النظيف بلا حزم خارجية؛ وإغلاق كافة فجوات المطهّر الباقية في الأرشيف (`chat_00059`, `chat_00021`, فئات الحسابات `FULL/Primary/Secondary/Standard/Ultimate`, `💵/🦈`, نقطة آخر الجملة، وتوحيد `<Cite>/<Link>/<RelatedSearchTerms>/<grid>/[[src:3]]` في `_TAG_STRIP_RE`) مع استعادة `Ederson 88 OVR` وتصفير الأرشيف (`0/67`).
- **تقفيل الجولة الثامنة للأزواج العكسية والمسافات (`DEC-018`):** قفل تسرب الحد الأدنى في أزواج `100 و[REDACTED_PRICE]` (`chat_00004:790`) و`بين 1100 و[REDACTED_PRICE]` (`chat_00041:1953`) و`4700-/3700-/350-` وأرقام المسافات `5 900، 5 800` (`chat_00065:250`) وأسعار الرانكات `1 800 / 2 650` و`Price: 500` بتطبيق `_REV_CONJOINED_PRICE_RE` المتماثل على نفس السطر `[ \t]*` وحماية `MC 94` وأسعار Futbin لتصل اختبارات الوحدة إلى `56/56` بـ `0` تسريبات عبر `67` ملفاً.
- **حزمة المتطلبات المفتوحة وتحديث الأدوات (`DEC-019`):** توثيق كافة طلبات المالك الجديدة في خانة مفتوحة بدون إغلاق داخل [`OPEN_BACKLOG_360.md`](OPEN_BACKLOG_360.md) ودوسيهات `01/03/04/06` مع إسناد استخراج خصومات الآلة الحاسبة وألقاب `PC/PS/Xbox` للمزودين (`Doko`/`Shelby`) حفاظاً على كوتة الـ IDE، ومزامنة `CONVERSATION_QA.md` (`48` دوراً)، وترقية الأدوات إلى `39` أداة بروابط `nod.n8n.io` الأربعة الرسمية + `pydantic-v2` و`langgraph-hitl` و`python-telegram-bot` و`git-lfs-sharding`.
