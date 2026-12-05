# الفهرس الحي لمشروع WhatsApp Bridge Concept (`INDEX`)

> أي وكيل أو جلسة جديدة تبدأ بالقراءة من `NEW_CHAT_HANDOFF.md` ثم `AGENTS.md` و`RESUME.md` و`DECISIONS_HISTORY.md`.

## 📊 نبض المشروع الآن
- **جولات رايح جاي الحرفية الكاملة:** `64` ([CONVERSATION_QA.md](CONVERSATION_QA.md))
- **القرارات المسجلة (الأقدم فوق ← الأحدث تحت):** `26` ([DECISIONS_HISTORY.md](DECISIONS_HISTORY.md))
- **كتالوج الأدوات والمشاريع المرجعية (`GitHub/Reddit/HN`):** `56` أداة ([TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md) | [جرد الأدوات المستهدفة](TOOLS_AUDIT_AND_TARGETS.md))
- **الحسابات والجروبات المصنفة بـ ID:** `39` ([archive/ARCHIVE_INDEX.md](archive/ARCHIVE_INDEX.md))
- **الدوسيهات الموضوعية الحية:** `6` في `dossiers/`
- **تقدم الطوابير الحي:** نصوص `17477/17477` | ميديا `36/3682` | فويسات `887` | صور `1646` | ذاكرة FTS5 `5286`
- **قاموس الصوت وعقل البوت:** `135` قاعدة في `voice_transcriber/glossary.json` | `10` سيناريوهات في `smart_qa_playbook.json` | `2873` ملف تفريغ Markdown
- **بطاقة الشات الجديد الشاملة:** [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md)
- **الدليل الشامل للمشروع:** [AGENTS.md](AGENTS.md) | **دليل التشغيل والسكربتات:** [RUN_GUIDE.md](RUN_GUIDE.md)
- **خطة مراجعة الوكلاء:** [AGENT_REVIEW_PLAN.md](AGENT_REVIEW_PLAN.md) | **البرومبتات:** [PROMPTS_PACK.md](PROMPTS_PACK.md)
- **التقدم والاستئناف:** [PROGRESS.md](PROGRESS.md) | [RESUME.md](RESUME.md) | [HANDOFF.md](HANDOFF.md)
- **آخر مزامنة:** `2026-12-05T11:14:17+02:00`

## 📂 الدوسيهات الموضوعية (`dossiers/`)

- **[بيزنس كوينز FC 26 (العملاء والتجار والموردين)](dossiers/01-business-fc26-coins.md)** (`01-business-fc26-coins.json`) — مؤكد: `8` | مفتوح: `9` | يحتاج توضيح: `3` | مستبعد: `2`
- **[سحب آلاف محادثات واتساب والفويسات بأمان 100%](dossiers/02-whatsapp-safe-extraction.md)** (`02-whatsapp-safe-extraction.json`) — مؤكد: `10` | مفتوح: `2` | يحتاج توضيح: `1` | مستبعد: `2`
- **[خط تفريغ الفويسات وقراءة الصور (Gemini بدون Whisper)](dossiers/03-voice-and-vision-pipeline.md)** (`03-voice-and-vision-pipeline.json`) — مؤكد: `6` | مفتوح: `2` | يحتاج توضيح: `2` | مستبعد: `1`
- **[تصنيف العملاء والتجار والجروبات وربط الداتا بـ ID](dossiers/04-crm-and-data-linking.md)** (`04-crm-and-data-linking.json`) — مؤكد: `6` | مفتوح: `7` | يحتاج توضيح: `4` | مستبعد: `2`
- **[استعادة موردين تويتر والأجانب والبحث بالذكاء الاصطناعي](dossiers/05-suppliers-twitter-ai.md)** (`05-suppliers-twitter-ai.json`) — مؤكد: `1` | مفتوح: `1` | يحتاج توضيح: `1` | مستبعد: `0`
- **[محرك القرارات المزدوج وكتالوج الأدوات المرجعية](dossiers/06-dual-decision-and-tools.md)** (`06-dual-decision-and-tools.json`) — مؤكد: `3` | مفتوح: `6` | يحتاج توضيح: `3` | مستبعد: `1`

## ⚙️ المحركات والحراس والاختبارات
- **مصدر الحقيقة الواحد (`Zero Hardcoding`):** [config/settings.json](config/settings.json)
- **المحركات (`engines/`):** `store.py`, `qa_logger.py`, `decision_ledger.py`, `entity_manager.py`, `entity_memory.py`, `dossier_sync.py`, `pipeline_orchestrator.py`, `memory_compactor.py`, `vision_router.py`, `chat_organizer.py`, `bot_brain_builder.py`, `infinite_worker.py`, `loop_reviewer.py`, `w4b_decrypt.py`, `knowledge_miner.py`
- **الحراس (`guards/`):** `integrity_guard.py`, `completeness_gate.py`, `checkpoint_arbiter_guard.py`
- **الواجهة الموحدة:** `python -X utf8 cli.py verify --public-repo`
