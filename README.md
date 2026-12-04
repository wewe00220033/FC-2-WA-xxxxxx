# 📌 WhatsApp Bridge Concept — السجل الحي للمشروع

> مشروع تنظيم واستعادة وترابط محادثات وفويسات وصور واتساب لبيزنس بيع وشراء كوينز FC 26، بنظام ذاكرة حية وتصنيفات وID مستقل لكل عميل وتاجر وجروب.

<!-- آخر رقم مشكلة مستخدم: 23 -->

## 📊 الحالة العامة
- **المرحلة الحالية:** المرحلة 4/5 — السحب وفك التشفير وطابور النصوص (`17,477 / 17,477`) مكتملة `100%` مع `FTS5` (`5,250+` سجل)، وإنجاز `36` شات ميديا كاملين (`887` فويس + `1,646` صورة + `67` ملف أرشيف عام نظيف من التسريبات) + إتمام حزمة **`DEC-014`** وحزمة تقفيل ثغرات المراجعة الخامسة **`DEC-015`** (قفل ثغرة `sk-` hex وتطهير الدولارات العربية و`ج` و`£/€` و`[citation]` ووسوم الواجهة عبر الأرشيف و`FTS5`، فصل ترحيب `/start` وفحص الصور بلسان «سنيورة شهد» دون أي تسرب لـ «زيزو» أو `Zizo`/AI/المذكر في `smart_sales_bot.py` و`persona_guard.py`، منع `stderr` deadlock وانزياح `stdout` وقتل شجرة العمليات في `vad_gate.py` مع إثبات إعادة استخدام نفس الـ PID لموجتين حقيقيتين، تشديد قفل `pipeline_orchestrator.py` ومطابقة `chat_row_id` ومنع مسح `ai_organized_json`، إصلاح `dedup` والالتقاط الحي في `menu_catalog.py` مع نجاح `53/53` اختبار وحدة + `28/28` نوايا `evals` + `0` أخطاء `verify --public-repo`).
- **تنبيه السياسة المؤكدة للـ GitHub العام:** جميع الأرقام والإيميلات والباسوردات والأكواد وروابط الفيسبوك القديمة المذكورة تاريخياً في الأرشيف **مغلقة ومتوقفة تماماً وليست حساسة**، وممنوع رفع أي مفاتيح أو أسعار نقدية حية.
- **المصدر الوحيد للإعدادات:** `config/settings.json`

## 🏆 سجل الإنجازات
- تأسيس البنية المعيارية الديناميكية (`config/settings.json`, `engines/`, `guards/`, `dossiers/`, `archive/`, `state/`, `tests/`).
- بناء محرك **"رايح جاي"** الحي اللحظي (`engines/qa_logger.py`) لتسجيل كل رسالة وفويس وإجابة في `CONVERSATION_QA.md`.
- بناء محرك سجل القرارات التاريخي (`engines/decision_ledger.py`) بترتيب الأقدم فوق مع Snapshots آلية وRollback لأي نسخة.
- بناء محرك تصنيف العملاء والتجار والموردين والجروبات (`engines/entity_manager.py`) بـ `ID` تسلسلي ثابت وملف مستقل لكل كيان.
- بناء حارس السلامة (`guards/integrity_guard.py`) ومجموعة اختبارات الوحدة (`tests/test_bridge_core.py`).
- ترقية محرك **"رايح جاي"** (`engines/qa_logger.py`) للتفريغ الحرفي الكامل 100% من سجل المحادثة بدون تلخيص (`rebuild_qa_from_turns`, `parse_antigravity_transcript_turns`).
- بناء محرك القاضي المزدوج والتحكيم (`engines/decision_arbiter.py`) لدمج `Gemini Decision 1` + `Jev AI` وتصعيد الخلافات أو النسب المتقاربة لحكم ثالث.
- بناء كتالوج الأدوات والمراجع الخارجية (`engines/tools_catalog.py` + `TOOLS_AND_REFERENCES.md`) ومواءمته مع معايير GitHub وReddit وHacker News.
- إنشاء ملفات الحوكمة والاستئناف وحزمة البرومبتات (`AGENTS.md`, `PROGRESS.md`, `RESUME.md`, `PROMPTS_PACK.md`) وهيكلة ملفات استخراج المعرفة بعد السحب.
- سحب قواعد بيانات ونسخ `WhatsApp Business` (`com.whatsapp.w4b`) والميديا الأساسية + أصول `FC 26/25` من الموبايل والكمبيوتر عبر بحث Everything (`ev`) وMTP إلى `extracted/`، وتثبيت `wa-crypt-tools` و`WhatsApp-Chat-Exporter` مع بناء محرك فك تشفير `Crypt15` الأوفلاين في الذاكرة (`engines/w4b_decrypt.py`, `decrypt_w4b.ps1`, `pull_w4b_media.ps1`) وحماية حارس الأسرار عبر `guards.skip_scan_dirs`.
- نجاح فك تشفير `msgstore.db.crypt15` و`wa.db.crypt15` و`smb_backup.db.crypt15` و`chatsettingsbackup.db.crypt15` محلياً بدون كشف مفتاح الـ 64 خانة وتصدير `20,520` ملف HTML و`20,501` ملف JSON، وتشخيص تعريف Honor WinUsb وحله عبر `ADB_LIBUSB=1` داخل `pull_w4b_media.ps1`.
- إتمام سحب كامل ميديا `WhatsApp Business` عبر USB ADB (`35,754` ملفاً بحجم `2,618.29 MB` منها `20,114` صورة و`12,834` فويس `.opus` و`1,311` ستيكر والمجلدات الأساسية)، وبناء محرك تعدين المعرفة الأوفلاين (`engines/knowledge_miner.py` + `cli.py mine-knowledge`) واستخراج أنماط الـ FAQ وطرق الدفع/المنصات ومراجعة ردود المالك وتسجيل `39` كيان (`14` جروب تجاري + `25` حساب كوينز) بـ ID متسلسل وربط `9,999` فويس وصورة على القرص بالفهرس الزمني.
- بناء معمارية الطابور المتسلسل المزدوج بالأقدم أولاً (`engines/pipeline_orchestrator.py`: دمج `663` شات `@lid` عبر `jid_map` وتقسيم `21,159` محادثة موحدة إلى `17,477` في `text_queue` و`3,682` في `media_queue`) مع `3` حراس مستقلين (`guards/completeness_gate.py`, `guards/integrity_guard.py` + `validate_public_repo_ready`, `guards/checkpoint_arbiter_guard.py`) ومحرك ضغط الذاكرة + `SQLite FTS5` (`engines/memory_compactor.py`) واختبار دفعة `Dry-Run` كاملة (`15` شات نصي + `5` شاتات ميديا، `0` مكالمات API حية) وتوثيق إغلاق كافة الحسابات القديمة وإعداد `.gitignore` + `GITHUB_AGENTS_START.md`.
- استنساخ وتطوير منظومة الصوت الذكية داخل `voice_transcriber/` (بدون لمس النسخة الأصلية): إضافة `27` مصطلحاً إنجليزياً وتجارياً ليصل `glossary.json` إلى `76` قاعدة، وإصلاح `mime_map` لصيغة `.opus -> audio/ogg` في `transcriber.py`، وبناء جسر `voice_transcriber/bridge_worker.py` + تسجيل `6` أدوات OSS و`DEC-009`.
- تشغيل منظومة الـ Loop اللانهائي الكاملة: ربط `keys-1.json` (`28` مفتاح Gemini) محلياً داخل `voice_transcriber/keys.json` وعزل كافة التوكنات والمسارات الخاصة داخل `config/local_paths.json` مع بصمة فحص الأسرار الحية في `guards/integrity_guard.py`، وبناء موجه الصور المزدوج بـ Failover (`engines/vision_router.py`: `ChatGPT_Doko <-> ChatGPT_Shelby`)، وترقية `pipeline_orchestrator.py` بأولوية البيزنس (`3,631` شات ميديا تجاري قبل العام) والتوقف الجزئي داخل الشات (`media_items`)، وبناء `engines/bot_brain_builder.py` و`engines/infinite_worker.py` و`engines/loop_reviewer.py` وبوت التليجرام الذكي الحي `telegram_bot/smart_sales_bot.py` (`@Quotefromyour_bot`).
- اتمام طابور النصوص `17,477 / 17,477` بنسبة `100%` (`5,250` سجل FTS5) وإنهاء `20` شات ميديا كاملة (`397` فويس + `483` صورة) وفك تعليق الشات `seq 38` (`untranscribable_empty` للأصوات الصامتة القصيرة جداً)، وتوسيع `voice_transcriber/glossary.json` إلى `125` قاعدة وعقل البوت إلى `10` سيناريوهات، ثم إيقاف الـ Cron والخلفيات بالكامل بناءً على طلب زيزو لمنع سحب كوتة Antigravity وترقية `engines/dossier_sync.py` وتجهيز `NEW_CHAT_HANDOFF.md`.
- تسليم تنظيم وهيكلة المحادثات بالكامل لـ `ChatGPT_Doko <-> ChatGPT_Shelby` (`engines/chat_organizer.py` + عمود `ai_organized_json` في `FTS5` + تصدير التنظيم الذكي في `archive/transcripts/*.md`)، وإصلاح استدعاء `Doko.ask` الافتراضي، وتفعيل دور `fc_business` الفعلي في `voice_transcriber/settings.json` و`bridge_worker.py`.
- استيراد وتطبيق حزمة أنماط `n8n-io/nod` الستة كاملة في Python (`engines/entity_memory.py`: ذاكرة الـ 5 خانات بالاقتباس وتدرج الثقة + المهارات المتعلمة ذاتية التعطيل `SK-001..SK-005` + حاجز `<untrusted_chat_data>` / `<untrusted_customer_message>` + قفل الدور `fence_token` في `simulator.py` + فحص قدرات وصحة المزودين في `vision_router.py` + حارس الحدود المعمارية في `integrity_guard.py`)، وإطلاق دليل التشغيل اليدوي `RUN_GUIDE.md` وسكربتات `scripts/*.ps1` و`AGENT_REVIEW_PLAN.md` و`PROMPTS_PACK.md` (`v2.0`) وملف الجرد الشامل `TOOLS_AUDIT_AND_TARGETS.md` (`28` أداة مجانية ومدفوعة).
- تنفيذ إصلاحات التدقيق المزدوج وحزمة المرحلة الثانية (`DEC-012`): إصلاح تعارض مفتاح البوابة الثالثة `checkpoint_arbiter_guard.py`، تشديد `decision_arbiter.py` و`probe_configured_judges`، قفل صلاحيات الأوامر الإدارية في `smart_sales_bot.py`، عزل رسائل الترحيب التلقائية `from_me=1` في `pipeline_orchestrator.py`، تنقية وسوم `<citation>` والروابط في `vision_router.py` و`chat_organizer.py`، إصلاح تضارب نية البيع والشراء في `simulator.py` و`bot_brain_builder.py`، فك حجب `voice_transcriber/roles.json` و`settings.json` في `.gitignore` مع حارس `_check_voice_business_role`، ترقية `glossary.json` لـ `135` قاعدة مع دعم `then: apply` في `glossary.py`، تقوية `untrusted_fence.py`، إضافة `vad_gate.py` (`silero_vad.onnx` بدون `PyTorch`)، قارئ `whapa_readonly.py` الآمن، الذاكرة ثنائية الزمن `bitemporal_memory.py` + `memory-lint`، تطهير `archive/transcripts/*.md` و`archive/knowledge/` عبر `public_repo_sanitizer.py`، وترقية `PROMPTS_PACK.md` (`v2.1`) مع `prompts_pack.py` و`prompts_pack_guard.py` ومصفوفة `evals/run_evals.py`.
- تنفيذ حزمة الأولويات الخمسة (`DEC-013`): ربط Silero VAD عبر subprocess `py -3.12` (`onnxruntime 1.32.0` + `imageio-ffmpeg` بوضع `fail-open` مع بقاء العامل على `Python 3.15` وتجربة حية على الفويسات)، استعادة 20 ملف `archive/transcripts/*.md` بسياسة الأرشيف المقفول وتنقية الأسعار والرقم القومي والتوكنات و`<citation>` فقط (مع ترقية `colloquial_cash_price` لفواصل الآلاف `200,000` والأرقام الهندية وسياق الوحدات)، ترقية `backfill_organizer.py` لقراءة `msgstore.db` (`mode=ro`) وكاش `media_items` وتنظيم `20/20` شات بنجاح كامل بـ `Doko` وتحديث `bot-brain`، ترقية مطابقة النوايا المصرية في `simulator.py` لـ `20/20` في `evals/run_evals.py`، وبناء منظومة تدقيق الأدوات الديناميكية (`engines/tools_audit.py`, `guards/tools_audit_guard.py`, `cli.py tools-audit --sync` مع ترقية `state/tools_catalog.json` إلى `v2.0` بإجمالي `30` أداة وإبقاء `gemini-decision-1` و`jev-ai-pro` بحالة `deferred`).
- تنفيذ حزمة الجيل الاحترافي ومخرجات مراجعة الجولة الرابعة (`DEC-014`): تسريع `vad_gate.py` بدايمون `py -3.12` دائم (`~33.2ms` دافئ) وفحص `SHA-256`، حماية `build-queues` بـ `--force` واستثمار كاش `ai_organized_json` وإضافة `tests/__init__.py`، توحيد `_redact_sensitive` وإغلاق تسريبات `ر.س / $20 / بسعر 50 / أو 950 / ب 2000` مع حماية `1000 عميل / 1500 موظف` وتطهير كل ملفات `archive/transcripts/*.md` (`58` ملفاً بلا تسريب)، كشف هوية المتجر الحقيقية من `530,494` رسالة `from_me=1` («سنيورة شهد / السنيورة / `#سنيورة_شهد`») وبناء `guards/persona_guard.py` بنسبة تطابق `100%` مع فصل فويسات المالك عن العملاء واستبعاد المزود المخالف آلياً، بناء كتالوج الخدمات المنظم «قائمة المطعم» في `engines/menu_catalog.py` والتقاط الأسئلة الجديدة في `pending_owner_questions.json` بدون أسعار مختلقة، رفع دقة المحاكي إلى `26/26` حالة في `evals` مع `46/46` اختبار وحدة، إصلاح `upsert_tool_entry` بمخطط `v2.0` وتوسيع الكتالوج لـ `35` أداة، وتوثيق خارطة التطوير المؤجلة (`Actor-Critic / Unsloth / Dual-Judge`) في `FUTURE_ROADMAP.md`.
- تنفيذ حزمة تقفيل المراجعة الخامسة بالكامل (`DEC-015`): سد ثغرة تجاوز `SHIELD_PATTERNS` لمفاتيح `sk-...` و`sk-or-v1-...` وإضافة الدولار العربي و`ج` و`£/€` وأسعار النطاقات ووسوم `citation` الهجينة/UI مع حماية `120 فريم / 500 ميجا / 1000 متابعين / 300 طلب / 2800 فيفا بوينت` وتطهير `67` ملف أرشيف ومعرفة (`0` تسريبات) + تطهير مقتطفات `FTS5`؛ قفل ترحيب `/start` و`/help` وفلترة الصور بالهوية في `smart_sales_bot.py`؛ تشديد `persona_guard.py` لـ `Zizo` وعبارات البوت/AI وصيغ المذكر بفاصل والضمائر مع `RLock` ومنع أي رد احتياطي مخالف؛ إزالة `Pipe Hang` (`stderr=DEVNULL`) وانزياح `stdout` وقتل شجرة العمليات والتحقق الشامل للـ `SHA-256` في `vad_gate.py` مع إثبات إعادة استخدام نفس الـ PID لموجتين حقيقيتين؛ حماية `media_items` داخل معاملة `BEGIN EXCLUSIVE` ومطابقة `chat_row_id` في `pipeline_orchestrator.py` ومنع مسح `ai_organized_json` في `memory_compactor.py`؛ إصلاح `dedup` والالتقاط الحي في `menu_catalog.py` ومنع خطف النوايا بـ `مضمون/ضمان` (`28/28` نوايا و`53/53` اختبار وحدة + إدارج `trl-actor-critic` في `deferred_tools` وإصلاح رابط `onnxruntime`).

## 📁 الملفات الجديدة
- `config/settings.json`
- `engines/store.py`
- `engines/qa_logger.py`
- `engines/decision_ledger.py`
- `engines/entity_manager.py`
- `engines/dossier_sync.py`
- `guards/integrity_guard.py`
- `cli.py`
- `INDEX.md`
- `HANDOFF.md`
- `CONVERSATION_QA.md`
- `DECISIONS_HISTORY.md`
- `tests/test_bridge_core.py`
- `AGENTS.md`
- `PROGRESS.md`
- `RESUME.md`
- `PROMPTS_PACK.md`
- `TOOLS_AND_REFERENCES.md`
- `engines/decision_arbiter.py`
- `engines/tools_catalog.py`
- `dossiers/06-dual-decision-and-tools.md`
- `engines/w4b_decrypt.py`
- `decrypt_w4b.ps1`
- `pull_w4b_media.ps1`
- `extracted/EXTRACTED_INVENTORY.md`
- `engines/knowledge_miner.py`
- `archive/ARCHIVE_INDEX.md`
- `extracted/w4b/DEEP_ANALYSIS_REPORT.md`
- `extracted/w4b/coin_chats_priority.json`
- `extracted/w4b/coin_media_manifest.json`
- `.gitignore`
- `GITHUB_AGENTS_START.md`
- `engines/pipeline_orchestrator.py`
- `engines/memory_compactor.py`
- `guards/completeness_gate.py`
- `guards/checkpoint_arbiter_guard.py`
- `voice_transcriber/` (`bridge_worker.py`, `glossary.json`, `transcriber.py`, وبقية موديولات Gemini النظيفة بدون `keys.*`)
- `voice_transcriber/roles.json`
- `engines/vision_router.py`
- `engines/bot_brain_builder.py`
- `engines/infinite_worker.py`
- `engines/loop_reviewer.py`
- `telegram_bot/simulator.py`
- `telegram_bot/smart_sales_bot.py`
- `NEW_CHAT_HANDOFF.md`
- `engines/chat_organizer.py`
- `engines/entity_memory.py`
- `RUN_GUIDE.md`
- `AGENT_REVIEW_PLAN.md`
- `TOOLS_AUDIT_AND_TARGETS.md`
- `archive/knowledge/LEARNED_SKILLS.md`
- `scripts/start_worker.ps1`, `scripts/start_bot.ps1`, `scripts/check_status.ps1`, `scripts/run_smoke_test.ps1`
- `voice_transcriber/settings.json`, `voice_transcriber/vad_gate.py`, `voice_transcriber/models/silero_vad.onnx`
- `guards/untrusted_fence.py`, `guards/public_repo_sanitizer.py`, `guards/prompts_pack_guard.py`
- `engines/whapa_readonly.py`, `engines/bitemporal_memory.py`, `engines/prompts_pack.py`, `engines/backfill_organizer.py`
- `evals/run_evals.py`
- `engines/tools_audit.py`, `guards/tools_audit_guard.py`
- `tests/test_vad_bridge.py`, `tests/test_public_redaction_policy.py`, `tests/test_backfill_full_messages.py`, `tests/test_tools_audit.py`
- `guards/persona_guard.py`, `engines/menu_catalog.py`, `archive/knowledge/business_menu_schema.json`, `FUTURE_ROADMAP.md`
- `tests/__init__.py`, `tests/test_persona_guard.py`, `tests/test_menu_catalog.py`

## 🐛 سجل المشاكل
| #رقم | [TAG] | وصف المشكلة | الأعراض | السبب | الحل | الحالة |
| --- | --- | --- | --- | --- | --- | --- |
| #1 | [UI] | انعكاس وشقلبة النص العربي مع الإنجليزي داخل نافذة الاختيارات التفاعلية | الخيارات التي تبدأ بـ `(Recommended)` أو مسارات إنجليزية تنقلب جملها بالعكس | اعتماد `dir="auto"` على أول حرف قوي بالإنجليزي يحوّل اتجاه الفقرة إلى LTR | البدء بحرف عربي دائماً (`(موصى به)`) وعزل المسارات الإنجليزية في قوائم الشات وتحديث مهارة `prompt-cowboy` | محلولة |
| #2 | [Config] | عدم ظهور موبايل Honor عبر `adb.exe` رغم تفعيل USB Debugging | ظهور قائمة الأجهزة فاضية في `adb devices` بينما ويندوز يقرأ `ADB Interface` | ربط واجهة `VID_339B&PID_107D&MI_02` بتعريف `WinUsb` بدون `DeviceInterfaceGUIDs` وعدم تفعيل libusb مع نسخ ADB القديمة | استخدام `adb.exe` الحديث (`37.0.0`) مع `ADB_LIBUSB=1` والسماح بالبصمة على شاشة الموبايل | محلولة |
| #3 | [Config] | فشل استيراد `Config` داخل `voice_transcriber/glossary.py` بـ `ImportError: cannot import name 'Config' from 'config' (unknown location)` | نجاح التشغيل المنفصل وفشله عند الاستدعاء من جذر المشروع أو بعد اختبار Sandbox | احتواء جذر المشروع على مجلد `config/` (`config/settings.json`) يفسّره Python كـ Namespace Package باسم `config` ويُخفي `voice_transcriber/config.py` في `sys.modules` | إضافة دالة `_ensure_vt_env` بـ `importlib.util.spec_from_file_location` لفرض تحميل `voice_transcriber/config.py` والتحقق من تطابق `__file__` | محلولة |
| #4 | [Config] | توقف طابور الميديا عند الشات `seq 38` واستنزاف كوتة Antigravity بسبب Cron متكرر وتجمد `HANDOFF/PROGRESS` على نصوص المرحلة الأولى | تكرار محاولة فويس صامت `2,572` بايت بلا نهاية + استهلاك سريع للكوتة كل 15 دقيقة + ظهور نصوص مرحلة أولى قديمة بعد `cli.py sync` | نقص فرع `untranscribable_empty` للأصوات القصيرة جداً في `bridge_worker.py` + تشغيل Cron مزدوج على سياق شات ضخم + نصوص ثابتة في `engines/dossier_sync.py` | تحويل الصوت الصامت القصير في `bridge_worker.py` لـ `untranscribable_empty` + إيقاف كل Cron داخل الشات واعتماد PowerShell الخارجي + جعل `dossier_sync.py` يقرأ الحالة الحية من `pipeline.db` | محلولة |
| #5 | [API] | فشل استدعاء `ChatGPT_Doko` النصي (`ask_text_with_failover`) وتحويل كل الطلبات إلى `Shelby` رغم نجاحه في الصور | ظهور `DokoError HTTP 400 ERR_BAD_REQUEST` عند استدعاء `doko.ask` نصياً | تمرير `web_search=False, reasoning=False` صراحةً في `engines/vision_router.py` بينما موديل `Doko` يرفض هذا الضبط | استدعاء `mod.ask(prompt_text)` بالإعدادات الافتراضية لـ `Doko` مثل `analyze_vision` وتوثيقه كمهارة `SK-002` | محلولة |
| #6 | [Config] | عدم تفعيل دور `fc_business` فعلياً أثناء تفريغ الفويسات رغم وجوده في `voice_transcriber/roles.json` | استمرار التفريغ بدور `general` العام عند الفحص | بقاء `"role": "general"` داخل `voice_transcriber/settings.json` وعدم فرض الدور في `bridge_worker.py` | تفعيل `"role": "fc_business"` في `voice_transcriber/settings.json` وضبطه تلقائياً داخل `bridge_worker.py` مع توسيع مصطلحات البيزنس تحت سقف `600` حرف | محلولة |
| #7 | [Debug] | تصادم استيراد `telegram_bot` بين حزمة المشروع (`telegram_bot/simulator.py`) وملف `voice_transcriber/telegram_bot.py` | خطأ `ModuleNotFoundError: No module named 'telegram_bot.simulator'; 'telegram_bot' is not a package` بعد استيراد `voice_transcriber` | وضع مسار `voice_transcriber` في `sys.path[0]` قبل جذر المشروع داخل `_ensure_vt_env` والاختبارات | ضمان إبقاء جذر المشروع قبل `voice_transcriber` في `sys.path` مع تحميل `voice_transcriber/config.py` صراحةً عبر `spec_from_file_location` | محلولة |
| #8 | [Config] | اختفاء `voice_transcriber/roles.json` و`settings.json` في أي Clone جديد من GitHub | تعطل اختبار الاستنساخ النظيف وعمل الصوت بدور `general` بدل `fc_business` | حجب الملفين داخل `voice_transcriber/.gitignore` (الأسطر 25-26) | استثناء `!roles.json` و`!settings.json` في `.gitignore` وإضافة حارس `_check_voice_business_role` في `integrity_guard.py` | محلولة |
| #9 | [API] | تعطّل التصعيد التلقائي في Gate 3 (`checkpoint_arbiter_guard.py`) عند اختلاف القاضيين | رجوع `needs_third_arbiter=False` دائماً حتى عند الاختلاف | مقارنة `res.get("decision") == "ESCALATE"` بينما `evaluate_consensus` ترجع `"status": "AUTO_APPROVED" / "ESCALATE_ARBITER"` | تصحيح القراءة إلى `res.get("status") != "AUTO_APPROVED"` وتشديد `require_distribution` وفحص جاهزية `judge_a` | محلولة |
| #10 | [Security] | قبول أوامر إدارة بوت التليجرام (`/status`, `/brain`, `/loop`) عندما يكون `owner_id == 0` | مرور الأوامر لأي مستخدم عند فراغ `allowed_chat_id` | كتابة الشرط `(not owner_id or chat_id == owner_id)` في `smart_sales_bot.py` | تقييد الأوامر الحساسة بـ `owner_id > 0 and chat_id == owner_id` صراحةً | محلولة |
| #11 | [Performance] | تصنيف شاتات دعائية كـ `coins_fc` واستهلاك Vision بدون داعي + وسوم `<citation>` في المخرجات | دخول شات ترحيب أحادي (`chat_00003`) كأولوية بيزنس وظهور `<citation>` في `14` ملفاً | فحص كلمات البيزنس على رسائل `from_me=1` أيضاً وعدم إزالة `<citation>` في `_clean_provider_text` | اشتراط `from_me=0` أو عنوان الشات لـ `biz_cids` وتنقية `<citation>` ومنع الويب سيرش في `vision_router.py` | محلولة |
| #12 | [Backend] | عكس نية الشراء إلى `sell_coins` عند سؤال عميل `"عايز اشتري مليون كوينز بكام"` | ترجيح `sell_coins` رغم وجود كلمة `"اشتري"` | تساوي النقاط وظهور `sell_coins` أولاً في `BASE_SCENARIOS` مع شمول `"بكام/المليون"` | بناء `_match_playbook_scenario` بأوزان الأفعال الصريحة والتفريق بين الشراء والبيع والاستفسار والحسابات | محلولة |
| #13 | [Prompt] | تجاهل `glossary.py` لقواعد السياق المكتوبة بصيغة `"then": "apply"` + تشوه مركبات القاموس | إمكانية استبدال كلمات عربية قريبة بدون تحقق من شرط السياق | اقتصار `_skip_by_context` على `then == "skip"` وتأخر أنماط مثل `Trusted Device` و`Web App` | دعم `then == "apply"` في `glossary.py` وترقية `glossary.json` إلى `135` قاعدة مع اختبار `15` جملة سلبية | محلولة |
| #14 | [Security] | غياب فحص آلي لصلاحية `PROMPTS_PACK.md` وعزل وسوم `<untrusted>` بحالات الحروف والمسافات | إمكانية انحراف عتبات البرومبتات أو كسر الوسم بـ `</UNTRUSTED_CHAT_DATA>` | الاعتماد على `.replace()` حرفي وعدم وجود `prompts_pack_guard.py` | بناء `untrusted_fence.py` و`prompts_pack_guard.py` و`public_repo_sanitizer.py` وربطها في `verify --public-repo` | محلولة |
| #15 | [Config] | غياب عجلة تثبيت رسمية لمكتبة `onnxruntime` على `Python 3.15` | فشل `pip install onnxruntime` على المترجم الافتراضي `C:\Python315\python.exe` بسبب قيد `Requires-Python <3.13` | عدم صدور wheel رسمية لـ `cp315` على ويندوز مع رغبة الإبقاء على عامل المشروع على `Python 3.15` | عزل فحص `silero_vad.onnx` داخل subprocess قصير العمر على `py -3.12` (`onnxruntime 1.32.0` + `imageio-ffmpeg`) عبر `vad_gate.py` مع آلية `fail-open` كاملة وتكوين `voice_vad_gate` | محلولة |
| #16 | [Security] | إفراط تنقية الأرشيف العام في حجب إيميلات وأرقام وروابط الحسابات التاريخية المقفولة + بتر `200,000` عند الفاصلة | قناع غير مطلوب لبيانات حسابات مقفولة في `archive/transcripts/*.md` وظهور تسريب جزئي `,000` بعد تنقية أول 3 أرقام | تطبيق كل قواعد `REDACT_RULES` بدون تصفية لسياسة الأرشيف المقفول وحصر regex السعر العامي في 3-5 أرقام بلا فواصل آلاف أو أرقام هندية أو سياق قبل/بعد | استعادة 20 ملفاً من `495266b` بقاعدة `public_redaction_rules` و`closed_legacy_allowed_rules` وترقية `colloquial_cash_price` لفواصل الآلاف `[0-9٠-٩]` وسياق الوحدات غير السعرية | محلولة |
| #17 | [Performance] | إعادة إطلاق `py -3.12` لكل فويس في Silero VAD + غياب `tests/__init__.py` واحتمال تصفير `queue_chats` | تأخر البداية الباردة (~306ms) لكل فويس وعودة `Ran 0 tests` مع `unittest -v` بدون `discover` | تشغيل `subprocess.run` مؤقت لكل فويس دون دايمون دائم وعدم وجود `tests/__init__.py` وغياب قفل `--force` في `build_sequential_queues` | إضافة دايمون `--daemon-stdio` (`~33.2ms` دافئ) وفحص `SHA-256` في `vad_gate.py`، إضافة `tests/__init__.py`، وحماية `build-queues` بـ `--force` | محلولة |
| #18 | [Security] | تسرب أسعار خليجية/دولارية (`76 ر.س`, `$20`, `بسعر 50`, `أو 950`, `ب 2000`) وإيجابية كاذبة على `1000 عميل` و`1500 موظف` | بقاء بعض أسعار التوريد غير محجوبة في `11` ملف تفريغ وتقنيع أعداد بشرية كأنها أسعار وتضارب `_redact_sensitive` | استثناء نطاق `1900-2099` بدون فحص السياق وغياب العملات الخليجية وتطبيق regex مستقل داخل `chat_organizer.py` | توحيد `_redact_sensitive` على `public_repo_sanitizer.py` ودعم `ر.س/ريال/AED/KWD/$` وفحص سياق `ب 2000` و`عميل/موظف` وتطهير كل الـ `58` ملفاً (`0` تسريبات) | محلولة |
| #19 | [Backend] | اعتماد هوية غير صحيحة (`زيزو`) في ردود العملاء وتعثر `6` نوايا مصرية ونقص حقول `upsert_tool_entry` | خلط اسم المشغل «زيزو» مع صاحبة المتجر وخلط فويسات العملاء بملف المالك وفشل عبارات مثل `اشحن 500k` و`هبيعلك` | كتابة الاسم ثابتاً في الكود بدل استخراجه من `msgstore.db` وقصور كلمات المستقبل في `simulator.py` وعدم إخراج حقول `v2.0` في `upsert_tool_entry` | تعدين هوية المتجر الحقيقية («سنيورة شهد / السنيورة») وبناء `persona_guard.py` (100%) و`menu_catalog.py` وإصلاح `26/26` نوايا ومخطط `tools_catalog.py` v2.0 | محلولة |
| #20 | [Security] | تجاوز `SHIELD_PATTERNS` لمفاتيح `sk-` + تسرب دولارات عربية و`ج` و`£/€` ووسوم `citation`/UI في الأرشيف العام | بقاء `sk-...` دون قناع لوقوع الهيكس في `_shield()` وتسرب `21.91 دولار` و`1800ج` و`[citation]` في الأرشيف ومقتطفات `FTS5` | تطابق `\b` بعد `-` داخل `SHIELD_PATTERNS` + نقص `دولار`/`ج`/`£`/`€` والنطاقات السعرية ووسوم الـ bracket في `_TAG_STRIP_RE` | تقييد hex shield بـ `(?<![A-Za-z0-9_-])` وتغطية العملات/الرموز/النطاقات والوسوم وتطهير كل الـ `67` ملف أرشيف ومعرفة + `search_memory_fts` | محلولة |
| #21 | [Security] | تسرب «أهلاً يا زيزو!» للعملاء على `/start` و`/help` وتجاوز `persona_guard.py` لـ `Zizo` وصيغ المذكر والـ AI | استقبال أي `chat_id` بـ «زيزو» في `smart_sales_bot.py` ومرور عبارات مثل `أنا Zizo` و`أنا يا فندم وسيط` من الحارس بـ `1.0` | غياب فحص `owner_id` في `/start` و`/help` ومسار الصور + قصر `self_masculine_patterns` على 3 أنماط متلاصقة بلا كلمات فاصلة | تخصيص `/start` للمالك مقابل ترحيب `#سنيورة_شهد` للعملاء، فحص ردود الصور، توسيع أنماط `Zizo`/بوت/مذكر مع فواصل و`RLock` ومنع fallback مخالف | محلولة |
| #22 | [Performance] | تعليق `stderr=PIPE` وانزياح `stdout` في `vad_gate.py` + فجوات قفل `queue_chats` ومسح `ai_organized_json` | خطر Deadlock عند امتلاء `stderr` وتمرير رد قديم بعد `JSONDecodeError` + احتمالية ابتلاع خطأ SQLite ومسح الكاش | فتح `stderr=PIPE` دون تفريغ + `json.loads` خارج `try` + `except sqlite3.Error: pass` + مسح `ai_organized_json` في `memory_compactor.py` | تحويل `stderr=DEVNULL` وقتل شجرة العملية وإغلاق الدايمون عند أي خطأ، فحص `media_items` داخل `BEGIN EXCLUSIVE`، مطابقة `chat_row_id`، وحفظ الكاش | محلولة |
| #23 | [Backend] | فشل `dedup` الأسئلة المعلقة المشتملة على أسعار، وتجاهلها مع `use_llm=True`، وخطف نية `مضمون/ضمان` | تكرار سؤال `PQ-0001/0002` وغياب التقاط الأسئلة الحية وتحويل `عايز اشتري كوينز بس يكون مضمون` لـ `safety_assurance` | حساب `norm_q` قبل التطهير + وضع التسجيل داخل `if not reply_text` + غلبة نية الأمان عند وجود `مضمون/ضمان` + رابط `onnxruntime` GitHub 404 | تطبيع `norm_q` بعد التطهير + تسجيل الأسئلة قبل تفرع LLM + عزل الكلمة العابرة للأمان في `simulator.py` + تحديث رابط `onnxruntime` وترخيص `ten-vad` | محلولة |

## 💡 دروس مستفادة
| #رقم | [TAG] | الدرس | السياق |
| --- | --- | --- | --- |
| #1 | [UI] | أي خيار تفاعلي في واجهة عربية بـ `RTL: On` لازم يبدأ بحرف عربي ولا يبدأ بكود أو وسم إنجليزي | نافذة `ask_question` ورسائل المهارات |
| #2 | [Config] | عزل ID الكيان (`WA-000001`) عن اسم مجلد التصنيف يمنع كسر الروابط عند نقل عميل إلى تاجر | نظام الأرشفة والتصنيف للآلاف |
| #3 | [Config] | أجهزة Honor على ويندوز بـ `VID_339B` (WinUsb بلا DeviceInterfaceGUIDs) تحتاج `adb.exe` الحديث + `ADB_LIBUSB=1` وتفعيل ADB في وضع الشحن | سحب ميديا أندرويد عالية السرعة |
| #4 | [Debug] | وجود مجلد بيانات مثل `config/` في جذر المشروع بدون `__init__.py` ينشئ Namespace Package يخطف `import config` من الحزم الفرعية؛ الحل الجذري عبر `importlib.util` وتطابق `__file__` | دمج `voice_transcriber/` مع `WhatsApp_Bridge_Concept` |
| #5 | [Performance] | عدم تشغيل Cron تلقائي طويل المدة داخل شات Antigravity على سياق ضخم؛ تشغيل العمال (`infinite_worker.py`, `smart_sales_bot.py`) من PowerShell الخارجي يحافظ على الكوتة صفر% | تشغيل اللوب والمراقبة المستمرة في الخلفية |
| #6 | [API] | اختبار كل مزود (`Doko` و`Shelby`) منفرداً عبر `preferred_provider` يكشف الأعطال الصامتة التي يخفيها الـ Failover التلقائي | إصلاح `Doko.ask` في `vision_router.py` |
| #7 | [Security] | عزل مدخلات الشاتات والعملاء داخل `<untrusted_chat_data>` وربط حقائق الذاكرة باقتباس ومصدر + قفل `fence_token` يمنع تلوث الذاكرة وتداخل الردود | تطبيق أنماط `n8n-io/nod` في `entity_memory.py` و`simulator.py` |
| #8 | [Debug] | عند دمج حزمة فرعية تحتوي ملفات بنفس أسماء حزم الجذر (`telegram_bot.py` vs `telegram_bot/`)، يجب بقاء جذر المشروع متقدماً في `sys.path` | عزل `voice_transcriber` داخل `bridge_worker.py` و`tests/` |
| #9 | [Config] | وجود `.gitignore` فرعي داخل مجلد مستنسخ قد يحجب ملفات ضبط حيوية عن GitHub العام رغم استثنائها بالجذر؛ لابد من `!roles.json` وحارس صريح + اختبارات clean-clone | تثبيت دور `fc_business` في `voice_transcriber/` |
| #10 | [Debug] | عند كتابة قواعد `context_rules` بصيغة جديدة مثل `then: apply`، يجب التأكد أن المحرك (`glossary.py`) يدعمها فعلياً ولا يتجاهلها بصمت مع اختبار جمل سلبية مصرية | ترقية `glossary.json` لـ `135` قاعدة |
| #11 | [Database] | فحص قاعدة `WhatsApp Business` الحقيقية بـ `PRAGMA table_info` يكشف الفروق الفعلية فوراً (مثل فراغ `wa.wa_contacts` وتوفر `group_participant_user.rank` و`jid_map`) ويجنب سحب `PyTorch` 700MB | بناء `whapa_readonly.py` و`vad_gate.py` |
| #12 | [Config] | افحص توافر عجلات (`wheels`) الاعتماديات الأصلية على إصدار Python المستهدف مبكراً، وعند تعذر `cp315` اعزل المكتبة خلف subprocess معزول على بيئة مدعومة مع `fail-open` كامل | تشغيل Silero VAD ONNX من عامل Python 3.15 عبر Python 3.12 |
| #13 | [Backend] | استخراج هوية المتجر الحقيقية من رسائل `from_me=1` في `msgstore.db` («سنيورة شهد / السنيورة») وفصل فويسات المالك عن شكاوى العملاء يضمن تطابق الهوية 100% ومنع التداخل بين هوية المطور وهوية التاجر | إصلاح هوية البوت وحارس `persona_guard.py` في `DEC-014` |
| #14 | [Security] | قواعد حماية النصوص (`_shield`) التي تعتمد `\b` فقط قد تحمي مقاطع من مفاتيح `sk-...` فتُبطل قناع التوكن؛ ويجب دائماً تغليف الدايمون بـ `stderr=DEVNULL` وإدخال فحص الأخطاء مع `self.close()` لمنع انزياح الأنبوب | تقفيل ثغرات P0/P1 المراجعة الخامسة في `DEC-015` |
