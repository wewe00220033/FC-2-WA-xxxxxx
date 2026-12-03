# الفهرس الحي لمشروع WhatsApp Bridge Concept (`INDEX`)

> أي وكيل أو جلسة جديدة تبدأ بالقراءة من `AGENTS.md` ثم `RESUME.md` ثم `INDEX.md` و`DECISIONS_HISTORY.md`.

## 📊 نبض المشروع الآن
- **جولات رايح جاي الحرفية الكاملة:** `26` ([CONVERSATION_QA.md](CONVERSATION_QA.md))
- **القرارات المسجلة (الأقدم فوق ← الأحدث تحت):** `10` ([DECISIONS_HISTORY.md](DECISIONS_HISTORY.md))
- **كتالوج الأدوات والمشاريع المرجعية (`GitHub/Reddit/HN`):** `23` أداة ([TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md))
- **الحسابات والجروبات المصنفة بـ ID:** `39` ([archive/ARCHIVE_INDEX.md](archive/ARCHIVE_INDEX.md))
- **الدوسيهات الموضوعية الحية:** `6` في `dossiers/`
- **الدليل الشامل للمشروع:** [AGENTS.md](AGENTS.md) | **البرومبتات:** [PROMPTS_PACK.md](PROMPTS_PACK.md)
- **التقدم والاستئناف:** [PROGRESS.md](PROGRESS.md) | [RESUME.md](RESUME.md) | [HANDOFF.md](HANDOFF.md)
- **آخر مزامنة:** `2026-12-03T15:57:32+02:00`

## 📂 الدوسيهات الموضوعية (`dossiers/`)

- **[بيزنس كوينز FC 26 (العملاء والتجار والموردين)](dossiers/01-business-fc26-coins.md)** (`01-business-fc26-coins.json`) — مؤكد: `8` | مفتوح: `2` | يحتاج توضيح: `1` | مستبعد: `2`
- **[سحب آلاف محادثات واتساب والفويسات بأمان 100%](dossiers/02-whatsapp-safe-extraction.md)** (`02-whatsapp-safe-extraction.json`) — مؤكد: `10` | مفتوح: `2` | يحتاج توضيح: `1` | مستبعد: `2`
- **[خط تفريغ الفويسات وقراءة الصور (Gemini بدون Whisper)](dossiers/03-voice-and-vision-pipeline.md)** (`03-voice-and-vision-pipeline.json`) — مؤكد: `5` | مفتوح: `0` | يحتاج توضيح: `1` | مستبعد: `1`
- **[تصنيف العملاء والتجار والجروبات وربط الداتا بـ ID](dossiers/04-crm-and-data-linking.md)** (`04-crm-and-data-linking.json`) — مؤكد: `6` | مفتوح: `1` | يحتاج توضيح: `1` | مستبعد: `1`
- **[استعادة موردين تويتر والأجانب والبحث بالذكاء الاصطناعي](dossiers/05-suppliers-twitter-ai.md)** (`05-suppliers-twitter-ai.json`) — مؤكد: `1` | مفتوح: `1` | يحتاج توضيح: `1` | مستبعد: `0`
- **[محرك القرارات المزدوج وكتالوج الأدوات المرجعية](dossiers/06-dual-decision-and-tools.md)** (`06-dual-decision-and-tools.json`) — مؤكد: `3` | مفتوح: `2` | يحتاج توضيح: `1` | مستبعد: `1`

## ⚙️ المحركات والحراس والاختبارات
- **مصدر الحقيقة الواحد (`Zero Hardcoding`):** [config/settings.json](config/settings.json)
- **المحركات (`engines/`):** `store.py`, `qa_logger.py`, `decision_ledger.py`, `entity_manager.py`, `decision_arbiter.py`, `tools_catalog.py`, `dossier_sync.py`
- **الحراس (`guards/`):** `integrity_guard.py`
- **الواجهة الموحدة:** `python -X utf8 cli.py verify`
