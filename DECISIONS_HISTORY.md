# سجل القرارات والتعديلات التاريخي (`DECISIONS_HISTORY`)

> **القانون الصارم:** كل قرار جديد أو معدل بيتسجل كإصدار جديد؛ **الأقدم فوق والأجدد تحته**، ومفيش أي قرار قديم بيتمسح نهائياً — عشان تقدر ترجع لأي نسخة في أي لحظة.
> عدد القرارات: **26** | آخر تحديث: `2026-12-05T12:51:17+02:00`

---

## 🎯 القرارات الفعّالة حالياً (الخلاصة الحية للوكلاء)

- **`DEC-001` — بنية الذاكرة الحيّة والملفات في D:\WhatsApp_Bridge_Concept** (الحالة: `ACTIVE` | الإصدار الحالي: `v2`)
  - نظام دوسيهات JSON + Markdown بست خانات واضحة (مؤكد / مفتوح / يحتاج توضيح / مستبعد / الوضع الحالي / الأدلة).
  - ملف رايح جاي حي (CONVERSATION_QA.md) يحفظ كل كلام زيزو وكل رد للوكيل حرفياً بالكامل بدون أي اختصار (بدعم sync-transcript).
  - إضافة ملفات الحوكمة AGENTS.md وPROGRESS.md وRESUME.md وTOOLS_AND_REFERENCES.md وPROMPTS_PACK.md.
  - كل الإعدادات والتصنيفات ديناميكية في config/settings.json بدون ثوابت في الكود.
- **`DEC-002` — محركات التفريغ وقراءة الصور** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - استبعاد محرك Whisper (faster_whisper / openai-whisper) نهائياً.
  - ربط خط التفريغ بمنظومة التفريغ الصوتي الذكي (Gemini) ومزودين قراءة الصور في D:\SMS\.hRhR_gateway-service.
- **`DEC-003` — مراحل التنفيذ وسلامة الحساب** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - المرحلة 1: بناء مجلد الذاكرة والتصنيفات والحراس وتوثيق باقي الفويسات أولاً قبل لمس الموبايل.
  - تجنب التصدير اليدوي شات بشات وتجنب المكتبات غير الرسمية المعرضة للحظر.
- **`DEC-004` — تصنيف العملاء والتجار والجروبات بنظام ID مستقل** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - إعطاء كل رقم أو جروب معرف تسلسلي ثابت (WA-000001) لا يتغير عند إعادة التصنيف.
  - ملف مستقل لكل كيان داخل مجلد تصنيفه مع فهرس مركزي archive/registry.json.
- **`DEC-005` — نظام تاريخ القرارات التراكمي وضبط RTL بالمهارة** (الحالة: `ACTIVE` | الإصدار الحالي: `v2`)
  - الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback بدون حذف.
  - تعديل مهارة prompt-cowboy لضمان بدء الأسئلة والاختيارات بحرف عربي ومنع انقلاب اتجاه RTL.
  - إلزام المهارة بسياسة البحث الخارجي المستمر (GitHub / Reddit / Hacker News) وإشارة التحديث بالإيموجيز ونصيحة الريفريش.
- **`DEC-006` — بوابة الإجماع المزدوج (Gemini Decision 1 + Jev AI) وتحليل ما بعد السحب** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - استخدام Gemini Decision 1 + Jev AI (jev-ai.pro) بالتوازي لتقييم قرارات التصنيف والردود والأسعار.
  - الاعتماد التلقائي فقط عند تطابق القرار وتجاوز عتبات الثقة والاحتمالية وهامش التفوق، وإلا تصعيد لمحكم ذكاء اصطناعي ثالث.
  - تجهيز مخططات archive/knowledge لتعدين الأسئلة المتكررة وتدقيق ردود صاحب الأكونت (الصح والغلط) والأسعار وسياق الجلسات.
- **`DEC-007` — سحب واتساب بيزنس وملفات FC وتجهيز فك Crypt15 الأوفلاين** (الحالة: `ACTIVE` | الإصدار الحالي: `v2`)
  - قصر السحب بالكامل على واتساب بيزنس (com.whatsapp.w4b) فقط، واستبعاد WhatsApp العادي وWhatsApp2Plus نهائياً.
  - اعتماد أداة بحث Everything الفوري (Voidtools Everything / أمر ev عبر CLI) للبحث الشامل عن ملفات FC 24/25/26 على الجهاز.
  - حفظ كل النسخ المسحوبة والمفكوكة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة.
  - تم تنفيذ فك التشفير المحلي بنجاح بأمر decrypt_w4b.ps1 ومفتاح الـ 64 خانة في الذاكرة فقط: msgstore.db (1.87 GB / 2,012,069,888 بايت، 21,222 شات، 1,386,407 رسالة من 2023-03-15 حتى 2026-12-03) وتصدير 20,520 ملف HTML و20,501 ملف JSON إلى extracted/w4b/exported.
  - اعتماد ADB_LIBUSB=1 مع adb.exe الحديث (37.0.0) للتعرف على واجهة WinUsb لموبايل Honor (VID_339B) وتوجيه السكربت pull_w4b_media.ps1 لسحب باقي Voice Notes وImages بمجرد موافقة زيزو على رسالة السماح على شاشة الموبايل.
  - فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة.
- **`DEC-008` — اكتمال سحب ميديا واتساب بيزنس عبر ADB وتعدين المعرفة وفهرسة الكيانات** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - إتمام سحب كامل ميديا WhatsApp Business فقط (com.whatsapp.w4b) عبر USB ADB + ADB_LIBUSB=1: إجمالي 35,754 ملفاً بحجم 2,618.29 MB (بينها 20,114 صورة و12,834 فويس .opus و1,311 ستيكر والمستندات والفيديوهات).
  - بناء محرك تعدين المعرفة الأوفلاين (engines/knowledge_miner.py + cli.py mine-knowledge) وتشغيله على msgstore.db (21,222 محادثة و1,386,407 رسالة) وتعبئة archive/knowledge/ الأربعة إحصائياً بدون أسعار نقدية أو كشف أسرار.
  - حصر 8,329 محادثة كوينز/FC مباشرة وتسجيل أول 14 جروب تجاري (WA-000001..WA-000014) وأعلى 25 حساب كوينز (WA-000015..WA-000039) داخل archive/ بحماية الأسعار والخصوصية.
  - بناء الفهرس الزمني للميديا لأهم 100 محادثة كوينز (coin_media_manifest.json): 10,000 عنصر فويس وصورة منها 9,999 متوفرة فعلياً على القرص (99.99%) جاهزة للتفريغ التدريجي عبر منظومة Gemini.
  - إلزام أمني: حجب مفتاح الـ 64 خانة المرسل في الجولة 21 داخل سجل CONVERSATION_QA وعدم حفظه على القرص نهائياً مع تنبيه زيزو لتغييره كما خطط.
- **`DEC-009` — اعتماد معمارية الطابور المتسلسل المزدوج والحراس الثلاثة ودمج voice_transcriber وتجهيز الريبو العام** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - دمج حسابات @lid عبر jid_map (663 دمجاً) وبناء طابوري text_queue (17,477 شات) وmedia_queue (3,682 شات) بالأقدم أولاً داخل state/pipeline.db مع تشغيل دفعة Dry-Run آمنة (0 طلبات API حية).
  - اعتماد 3 حراس مستقلين (completeness_gate + integrity_guard/validate_public_repo_ready + checkpoint_arbiter_guard) ومحرك ضغط الذاكرة memory_compactor مع SQLite FTS5.
  - استنساخ وتطوير voice_transcriber/ محلياً بدون لمس النسخة الأصلية: تحديث glossary.json لـ 76 مصطلحاً إنجليزياً وتجارياً وإصلاح MIME لـ .opus وbridge_worker.py (ممنوع محرك الصوت القديم، Gemini فقط).
  - توثيق أن كل الأرقام والحسابات والإيميلات القديمة في الأرشيف مقفولة ومتوقفة تماماً واستبعاد extracted/ (~4.7 GB) عبر .gitignore بسبب مساحة GitHub تمهيداً لرفع النسخة العامة على FC-2-WA-xxxxxx.
- **`DEC-010` — تفعيل منظومة الـ Loop اللانهائي وموجه الصور المزدوج وبوت التليجرام الذكي الحي وعزل المفاتيح** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - عزل مفاتيح الصوت (keys-1.json -> voice_transcriber/keys.json لعدد 28 مفتاح) ومسارات مزودي الصور وتوكن البوت في config/local_paths.json الممنوع من Git، مع إضافة بصمة الأسرار الحية وكشف توكنات تليجرام لـ integrity_guard.py.
  - بناء موجه الصور المزدوج بـ Failover لحظي (engines/vision_router.py: ChatGPT_Doko <-> ChatGPT_Shelby) وإصلاح فك حزمة 4 قيم في voice_transcriber/bridge_worker.py وإضافة دور fc_business في voice_transcriber/roles.json.
  - ترتيب الأولوية في pipeline_orchestrator.py لإنهاء 17,477 شات نصي أولاً ثم 3,631 شات ميديا تجاري بالأقدم أولاً ثم الباقي، مع حفظ حالة كل فويس وصورة في media_items لاستئناف فوري عند الكوتة.
  - بناء عقل وبوت التليجرام الذكي الحي (engines/bot_brain_builder.py + telegram_bot/simulator.py + telegram_bot/smart_sales_bot.py على @Quotefromyour_bot) وتشغيل العامل اللانهائي engines/infinite_worker.py وجدولة دورة مراجعة وتطوير ورفع GitHub كل 30 دقيقة (engines/loop_reviewer.py).
- **`DEC-011` — تفعيل منظم المحادثات المزدوج Doko/Shelby + حزمة أنماط n8n-io/nod الكاملة + ملف جرد الأدوات** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - تفعيل ChatGPT_Doko <-> ChatGPT_Shelby في تنظيم وهيكلة المحادثات كاملة (engines/chat_organizer.py + FTS5 + archive/transcripts) وإصلاح استدعاء Doko.ask الافتراضي
  - تفعيل دور fc_business في voice_transcriber/settings.json وbridge_worker.py مع أولوية gemini-3.5-transcribe ومنع تعارض sys.path
  - تطبيق أنماط n8n-io/nod الستة كاملة في Python: ذاكرة 5 خانات بالاقتباس وتدرج الثقة (entity_memory.py)، المهارات المتعلمة ذاتية التعطيل عند فشلين (learned_skills)، حاجز untrusted، قفل الدور fence_token، مراقبة قدرات/صحة المزودين، وحارس الحدود المعمارية (integrity_guard.py)
  - إطلاق دليل التشغيل اليدوي RUN_GUIDE.md وسكربتات scripts/*.ps1 (0% كوتة IDE) + خطة مراجعة الوكلاء AGENT_REVIEW_PLAN.md + PROMPTS_PACK v2.0 + ملف جرد الأدوات TOOLS_AUDIT_AND_TARGETS.md
- **`DEC-012` — إغلاق ثغرات المراجعة المزدوجة + تطهير الريبو العام + حزمة المرحلة الثانية (VAD بدون PyTorch / WHAPA Read-Only / الذاكرة ثنائية الزمن / Evals)** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - تثبيت القاعدة المؤكدة للـ GitHub العام: جميع الأرقام والإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية في الأرشيف مغلقة ومتوقفة تماماً مع منع أي أسرار أو أسعار نقدية حية وتطهير المخرجات عبر public_repo_sanitizer.py
  - إصلاح تعارض مفتاح البوابة الثالثة (checkpoint_arbiter_guard status) وتشديد decision_arbiter.py وقفل صلاحيات بوت تليجرام owner_id > 0 ومنع هدر صور الترحيب التلقائي وتنقية citation من VisionRouter
  - فك حجب voice_transcriber/roles.json وsettings.json من .gitignore وحراستهما في integrity_guard + ترقية القاموس لـ 135 قاعدة مع دعم then=apply + إضافة بوابة Silero ONNX بدون PyTorch (vad_gate.py)
  - إضافة قارئ WHAPA الآمن (whapa_readonly.py بدون whamerge) والذاكرة ثنائية الزمن (bitemporal_memory.py + 60d memory-lint) وحاجز untrusted_fence.py وحارس PROMPTS_PACK v2.1 مع مصفوفة evals (35+ حالة)
- **`DEC-013` — جسر Silero VAD على Python 3.12 مع استعادة الأرشيف التاريخي وتنظيم الشاتات الكاملة وحوكمة جرد الأدوات** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - عزل فحص silero_vad.onnx في subprocess بايثون 3.12 (onnxruntime 1.32.0 + imageio-ffmpeg) مع بقاء العامل والمشروع على Python 3.15 بوضع fail-open وتغطية tests/test_vad_bridge.py
  - استعادة 20 ملف archive/transcripts/*.md من 495266b بسياسة closed_legacy_allowed_rules (إبقاء الإيميلات والأرقام والباسوردات وروابط الفيسبوك المقفولة مع تنقية citations والرقم القومي والتوكنات والأسعار فقط) وترقية colloquial_cash_price (200,000 + الأرقام العربية الهندية وسياق الوحدات غير السعرية)
  - ترقية engines/backfill_organizer.py لقراءة رسائل msgstore.db الكاملة بوضع mode=ro + كاش media_items وتشغيل دفعة منظمة 20/20 بـ Doko وتحديث bot-brain بتطهير كامل للخارج
  - دمج محسّنات مطابقة النوايا المصرية في telegram_bot/simulator.py وتوسيع التقييم في evals/run_evals.py إلى 20/20
  - إطلاق منظومة تدقيق الأدوات الديناميكية engines/tools_audit.py + guards/tools_audit_guard.py وترقية state/tools_catalog.json إلى schema 2.0 (30 أداة بشواهد موثقة وإبقاء gemini-decision-1 وjev-ai-pro بحالة deferred) وربط cli.py tools-audit --sync
- **`DEC-014` — حزمة الجيل الاحترافي DEC-014: دايمون Silero VAD، تطهير التسعير الموحد، هوية سنيورة شهد 100%، قائمة المطعم، وخارطة المستقبل** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - ترقية voice_transcriber/vad_gate.py بدايمون py -3.12 دائم (~33.2ms دافئ) وفحص SHA-256 لنموذج ONNX، مع حماية queue_chats من المسح بدون --force وإضافة tests/__init__.py
  - توحيد guards/public_repo_sanitizer.py مع _redact_sensitive في chat_organizer.py لحجب ر.س و وبسعر و2000 دون مس 1000 عميل/1500 موظف وتطهير 58 ملف أرشيف
  - تثبيت هوية المتجر الحقيقية للعملاء (سنيورة شهد / السنيورة / #سنيورة_شهد) من 530,494 رسالة from_me=1 عبر config/settings.json وبناء guards/persona_guard.py بنسبة 100% واستبعاد المزود المخالف آليا
  - بناء كتالوج الخدمات المنظم (قائمة المطعم) في engines/menu_catalog.py والتقاط الأسئلة الجديدة في pending_owner_questions.json بدون اختراع أسعار مع إصلاح 26/26 نوايا المحاكي في evals
  - إصلاح upsert_tool_entry بمخطط 2.0 الكامل وتحديث tools_catalog.json إلى 35 أداة ومرجع، مع فصل التطوير المتقدم (Actor-Critic / Unsloth / Dual-Judge) داخل FUTURE_ROADMAP.md دون تشغيل حي الآن
- **`DEC-015` — تقفيل ثغرات المراجعة الخامسة DEC-015: حماية مفاتيح sk- وتطهير الدولار و'ج' والدايمون وترحيب البوت** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - منع SHIELD_PATTERNS من حماية مقاطع hex داخل مفاتيح sk-/sk-or-v1- وإضافة الدولار العربي و'ج' و£/€ والنطاقات السعرية ووسوم citation/UI مع حماية المواصفات التقنية وتطهير 67 ملف أرشيف وFTS5
  - فصل ترحيب /start و/help للمالك زيزو فقط مقابل ترحيب #سنيورة_شهد للعملاء، وفحص ردود تحليل الصور بـ persona_guard.py
  - توسيع persona_guard.py (Zizo، عبارات AI/بوت، صيغ المذكر بفواصل والضمائر، وRLock) ومنع حفظ أي fallback مخالف
  - تحصين vad_gate.py بـ stderr=DEVNULL وقتل شجرة العمليات وإغلاق الدايمون عند أخطاء البروتوكول وفحص SHA-256 لأي اسم نموذج مع إثبات reuse حقيقي على py -3.12
  - حماية media_items داخل BEGIN EXCLUSIVE في build_sequential_queues ومنع مسح ai_organized_json ومطابقة chat_row_id في الكاش، وإصلاح dedup والالتقاط الحي ومنع خطف النوايا في menu_catalog.py وsimulator.py (53/53 اختبار + 28/28 evals)
- **`DEC-016` — التقفيل النهائي DEC-016: إصلاح NameError في البوت، تطهير FTS5، عزل slots، ووسوم GenUI** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - إضافة settings = load_settings(root_path) داخل run_telegram_bot في smart_sales_bot.py لإغلاق P0 NameError على /start والصور مع اختبار تنفيذي كامل بالـ mock
  - تطهير summary_text في upsert_chat_memory قبل الحفظ في FTS5 وحصر بقاء ai_organized_json بشرط تطابق chat_row_id
  - قصر استخراج slots في simulator.py على رسائل العميل فقط (r[0] == 'user') وعزل كلمات الاطمئنان عن خطف الطلبات الصريحة (29/29 نوايا في evals)
  - توسيع _TAG_STRIP_RE و_LEAK_TAG_RE لوسوم button/icon/title و[citation]...[/citation]، دعم لـ في النطاقات والكسور العشرية وOVR، وإغلاق ثغرات الترقيم والفواصل وقفل RLock في menu_catalog.py مع تطهير الأرشيف
- **`DEC-017` — Round-7 Sanitizer Completeness & Clean-Clone Requests Portability** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Make requests import optional in smart_sales_bot.py with clear requirements.txt message and add requirements.txt at repo root so clean clones pass all 54/54 unittests even without requests installed
  - Close all remaining price regex false negatives in guards/public_repo_sanitizer.py: colon/equals Markdown wrappers (chat_00059 السعر : *2,550*), gap-words range phrases (chat_00021 والأسعار المعلنة في الاسم بتتغير من 1500 لـ 1200., لحد, من X لـ [REDACTED_PRICE]), account-sharing tier prices (FULL/Primary/Secondary/Standard/Ultimate + ps4/ps5 shielded tokens + Arabic tiers + _YEAR_PRICE_BEFORE_RE for 2000/2050), emoji cash prefixes (💵/🦈), and trailing slash-to-redacted pairs
  - Fix _NO_MORE_NUM boundary so end-of-sentence periods after ranges match cleanly while multi-comma million Futbin Coin totals and backup codes/OVR stay untouched; unify VisionRouter._clean_provider_text onto single-source _TAG_STRIP_RE adding Cite/Link/RelatedSearchTerms/suggestions/grid/caption/[[src:...]] and restore Ederson 88 OVR from da59d90 history in chat_00067
  - Add regression tests for /help customer branch, no-requests import/reload, chat_00059/chat_00021/tier/Cite redaction, and Futbin preservation (54/54 unittest, 29/29 evals, 0 public errors, 35 clean tools)
- **`DEC-018` — Close Reverse Price Pairs, Space-Separated Thousands, and Rank Prices Safely** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Add symmetric same-line _REV_CONJOINED_PRICE_RE and (من|بين) price-pair rules to close leaked lower bounds such as (100 و[REDACTED_PRICE]) in chat_00004:790, بين 1100 و[REDACTED_PRICE] in chat_00041:1953, and 4700-/3700-/350- ranges without touching single-digit Rank labels
  - Add _SPACE_THOUSANDS (5 900، 5 800 after بـ in chat_00065:250), Rank price cues (اسعار 1 800 و 2 650 in chat_00045:109 and رانك ١ ٥٠٠), quote-wrapped بـ" 500\,
  - and
  - standalone
  - Price:
  - while
  - excluding
  - Futbin
  - Start/Starting/Buy
  - Now/Total
  - Price
  - coin
  - auction
  - labels Restrict
  - conjoined
  - separator
  - whitespace
  - to
  - horizontal
  - [
  - \t]*
  - so
  - multi-line
  - bullet
  - lists
  - never
  - bridge
  - across
  - newlines
  - into
  - card
  - ratings
  - like
  - MC
  - 94;
  - scrub
  - all
  - 17
  - affected
  - archive
  - transcripts
  - to
  - 0/67
  - violations
  - and
  - add
  - test_dec018_symmetric_pairs_space_thousands_and_multiline_safety
  - (56/56
  - unittest) --reason Round-8
  - verification
  - on
  - a4d249e
  - confirmed
  - 55/55
  - without
  - requests
  - and
  - zero
  - chat_00059/chat_00021/Cite
  - leaks,
  - while
  - catching
  - reverse-pair
  - leaks
  - in
  - chat_00004:790
  - and
  - chat_00041:1953
  - plus
  - space-separated
  - thousands
  - in
  - chat_00045:109
  - and
  - chat_00065:250 --dossier 02-pipeline-and-qa.md
- **`DEC-019` — Persist Complete Open Backlog (OPEN_BACKLOG_360 + Dossiers), Sync Rayeh Gay (48 Turns), and Upgrade Tools Catalog (39)** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Log missing verbatim Rayeh Gay turns 46-48 into CONVERSATION_QA.md and state/qa_history.json before any further engineering work
  - Record all 16 user business & AI architecture requirements explicitly as OPEN decisions/needs_clarification inside dossiers 01, 03, 04, 06 and OPEN_BACKLOG_360.md without premature closure or IDE quota-burning archive searches (assigning discount % and PC/PS/Xbox tag extraction to Doko/Shelby)
  - Upgrade n8n-nod tool entry with all 4 official URLs (nod.n8n.io, github.com/n8n-io/nod, nod.n8n.io/docs/, blog.n8n.io/meet-nod/) and register pydantic-v2, langgraph-hitl, python-telegram-bot, and git-lfs-sharding bringing verified catalog to 39 tools
- **`DEC-020` — Real HTTP Network Meter & Parallel Doko/Shelby Backfill Organizer** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Build engines/net_meter.py tracking real HTTP TX/RX bytes per provider
  - Build engines/backfill_organizer.py running Doko and Shelby in parallel via external PowerShell without consuming IDE quota
  - Add scripts/start_organizer.ps1, live /status metrics, and check_status.ps1
- **`DEC-021` — Phase 5 Enterprise Suite: Dual Profiles, Manual Tiered Pricing Guard, 4-Layer GAN/HITL, Order Ops & Compact Shards** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Implement File-1 Immutable Raw + File-2 Mutable Smart Profiles and anti-fraud linkage graph (engines/profile_dual_store.py)
  - Implement manual tiered pricing engine, Stop Guard ('ستوب رقم غلط!'), VIP toggle, and transfer fee calculator (engines/pricing_calculator.py)
  - Implement 4-layer verification with 1-round self-review, GAN self-play, and Owner HITL queue (engines/gan_trainer.py)
  - Implement 5-minute auto-followup timer, progressive intake + 6 dark bold backup codes check, and coin drift audit (engines/order_ops.py)
  - Implement compact <20MB GitHub shard packer and cloud vision offload plan (engines/archive_packer.py)
  - Update simulator, smart_sales_bot, persona_guard, settings (allow public business pricing + مساعد ذكي), catalog (41 tools), and tests/test_enterprise_suite.py (63/63 passing)
- **`DEC-022` — Deep 360 Final Audit: Repair Turn 51 QA Log, Wire Persistent Customer AI Memory, Harden Stop Guard/GAN/OrderOps & Owner Telegram Controls** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Repair Turn 51 verbatim user text in qa_history.json and CONVERSATION_QA.md with regression guard
  - Wire persistent File-1/File-2 customer AI profile memory into simulator.py with cross-FTS5 lookup fix in investigate_identity_claim
  - Harden pricing Stop Guard (flat_mode, VIP > large, fee caps, unit note) and add Telegram /set_pricing, /hitl decide, and formatted /calc
  - Harden gan_trainer greeting critic, needs_paid_model trace flag, and rerun_hitl_recheck
  - Cap check_due_followups at 3 attempts, tighten 6-code verification, add get_order_audit_history and order-start/due/audit CLI commands
  - Pass 69/69 unit tests, 29/29 evals intents, 0 verify --public-repo errors, and update OPEN_BACKLOG_360 + README
- **`DEC-023` — Create zizo/ Readable Agent Portal, Split CONVERSATION_QA Shards (<220KB), Verbatim 360 Memory & Profile Likes/VIP Controls** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - Create zizo/CONVERSATION_QA.md resolving 404 link and link zizo/qa_parts/*.md split shards (<220KB) for zero-truncation external agent audits
  - Create zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md and zizo/ZIZO_MEMORY_360.json capturing 100% of Zizo's spoken clauses (implemented + open future items)
  - Add 10 captured micro-details to OPEN_BACKLOG_360.md and Dossiers 01 & 04 (supplier daily pitch, Google Sheet/OCR price input, screenshot 6-code intake, all 6 coin-loss causes, likes/dislikes)
  - Add likes/dislikes fields to Smart Profile store + simulator and add update_vip_members (/vip_add, /vip_remove, vip-members CLI)
- **`DEC-024` — ربط CONVERSATION__________QA.md وتحديث بوابة الوكلاء والبرومبت بالدليل ومنع الارتداد** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - ربط ملف المالك المركّز zizo/CONVERSATION__________QA.md (~114 KB / 628 سطراً) في صدارة بوابة zizo/CONVERSATION_QA.md ووثيقة المتطلبات وZIZO_MEMORY_360.json
  - إضافة الجزء 12/12 (zizo/qa_parts/part_12_turns_55_55.md) وتوثيق الجولة #55 حرفياً في CONVERSATION_QA.md
  - حفظ قالب evidence-audit-anti-regression-prompt وقاعدة الفحص بالدليل ومنع الارتداد في /prompt-cowboy
  - التحقق الكامل بالدليل على الكومِت والرفع على main قبل إرسال المراجعة للوكلاء
- **`DEC-025` — تقفيل ثغرات مراجعة ca53f98 (P0/P1/P2) وتثبيت تأجيل الصور واللوجن الخارجي لما بعد دخول السوق** (الحالة: `ACTIVE` | الإصدار الحالي: `v1`)
  - قفل تسريب الرقم القومي كـ هاتف وإضافة بصمة SHA-256 وفحص source_meta وarchive/profiles وshards في profile_dual_store.py وpublic_repo_sanitizer.py
  - فصل اتجاه buy_coins مقابل sell_coins وحقن التسعير في برومبت الـ LLM الحي داخل simulator.py، وفصل active_live_bot_rules لعدم طمس إيصالات العملاء بالبوت الحي
  - تشديد Stop-Guard (نقص الصفر/شرائح فارغة/flat vip/وسيلة دفع مجهولة/ربع مليون ومليون ونص) وإصلاح /calc وfee_* وربط /hitl راجع تاني مع إضافة اختبارات DEC-025 في test_enterprise_suite.py
  - إصلاح تطبيع المسافات بـ persona_guard وكونسول/الأرقام والـ FTS5 بـ gan_trainer وDRY-RUN بـ backfill_organizer وiter_lines بـ net_meter وحذف الدالة الميتة بـ archive_packer واستثناء !.env.example
  - إبقاء الصور واللوجن الخارجي لسيستم التاجر مؤجلين بدون تعقيد البوت الآن بقرار المالك في الجولة #57، وإضافة 7 أدوات OSS لكتالوج الأدوات
- **`DEC-026` — تقفيل مراجعات 7bc97e1 وقرارات المالك بدون قص وتثبيت خطة القوالب المعزولة DEC-027** (الحالة: `ACTIVE` | الإصدار الحالي: `v2`)
  - مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#66 شاملاً ذيلي Gist a969c60a و9ab31582).
  - استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md وتقييد أداتَي AUTO_START/END بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 59 أداة (بإضافة lightrag/salesgpt/dspy كأهداف/مراجع فقط دون تثبيت).
  - إصلاح backfill_organizer.py بـ Round-Robin + Condition + work-stealing + قفل failed_by تحت state_cond + exponential backoff + jitter + json_extract + مراقب التوقف الطويل لتيليجرام (> 30m) + عدم تخطي أي محادثة ولو قصيرة.
  - إلغاء حد 400 رسالة في profile_dual_store.py لصالح ترقيم الرسائل والمحادثات (start_seq_after/sync_all/merged_lids_json) بسقف 5 MB وتطهير likes/dislikes/preferences من PII ودعم صيغ الرقم القومي 7-7/4-4-6/8-6 والأرقام العربية الهندية وتوليد privacy_salt محلياً.
  - ربط config/dialect_glossary.json فعلياً وقت التشغيل عبر load_dialect_glossary (mtime cache)، وترجيح أحدث رسالة في extract_order_slots (prefer_latest=True) ورفض PayPal صراحةً، وإغلاق ثغرات _llm_reply_respects_pricing الأربعة بمنطق Fail-Closed وall(...) و950 ج وخصم %، وتشديد persona_guard.py وتمرير ملاحظة /hitl راجع تاني.
  - تثبيت وتنقيح خطة DEC-027 المنقّحة v2 في DEC-027_PROPOSED_PLAN.md (مجمّدة التنفيذ لأمر المالك — Gold Set + Lean Python Sales FSM + Guardrail + Per-Model Workspace + Derived Hybrid RAG/Bitemporal SQLite بدون NeMo/Graphiti/LightRAG/LangChain bloat).

---

## 📜 التسلسل التاريخي الكامل لكل قرار (الأقدم فوق ← الأحدث تحت)

### `DEC-001` — بنية الذاكرة الحيّة والملفات في D:\WhatsApp_Bridge_Concept

- **الإصدار `v1`** [📦 نسخة تاريخية (باك أب)] — `2026-12-03T01:49:13+02:00` (`created`)
  - السبب/التوضيح: طلب زيزو الصريح لبناء ذاكرة حية وتصنيفات كاملة
  - ➕ تمت إضافة: نظام دوسيهات JSON + Markdown بست خانات واضحة (مؤكد / مفتوح / يحتاج توضيح / مستبعد / الوضع الحالي / الأدلة)., ملف رايح جاي لحظي مستقل (CONVERSATION_QA.md) يسجل كل سؤال/فويس وإجابة., كل الإعدادات والتصنيفات ديناميكية في config/settings.json بدون ثوابت في الكود.
  - البنود المعتمدة في `v1`:
    - نظام دوسيهات JSON + Markdown بست خانات واضحة (مؤكد / مفتوح / يحتاج توضيح / مستبعد / الوضع الحالي / الأدلة).
    - ملف رايح جاي لحظي مستقل (CONVERSATION_QA.md) يسجل كل سؤال/فويس وإجابة.
    - كل الإعدادات والتصنيفات ديناميكية في config/settings.json بدون ثوابت في الكود.
- **الإصدار `v2`** [✅ فعّال حالياً] — `2026-12-03T02:21:08+02:00` (`revised`)
  - السبب/التوضيح: طلب زيزو الصريح بمنع اختصار كلامه أو كلام الوكيل وإضافة ملفات AGENTS وPROGRESS وRESUME والكتالوج والبرومبتات.
  - ➕ تمت إضافة: ملف رايح جاي حي (CONVERSATION_QA.md) يحفظ كل كلام زيزو وكل رد للوكيل حرفياً بالكامل بدون أي اختصار (بدعم sync-transcript)., إضافة ملفات الحوكمة AGENTS.md وPROGRESS.md وRESUME.md وTOOLS_AND_REFERENCES.md وPROMPTS_PACK.md.
  - ➖ تم استبعاد: ملف رايح جاي لحظي مستقل (CONVERSATION_QA.md) يسجل كل سؤال/فويس وإجابة.
  - البنود المعتمدة في `v2`:
    - نظام دوسيهات JSON + Markdown بست خانات واضحة (مؤكد / مفتوح / يحتاج توضيح / مستبعد / الوضع الحالي / الأدلة).
    - ملف رايح جاي حي (CONVERSATION_QA.md) يحفظ كل كلام زيزو وكل رد للوكيل حرفياً بالكامل بدون أي اختصار (بدعم sync-transcript).
    - إضافة ملفات الحوكمة AGENTS.md وPROGRESS.md وRESUME.md وTOOLS_AND_REFERENCES.md وPROMPTS_PACK.md.
    - كل الإعدادات والتصنيفات ديناميكية في config/settings.json بدون ثوابت في الكود.

---

### `DEC-002` — محركات التفريغ وقراءة الصور

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T01:49:13+02:00` (`created`)
  - السبب/التوضيح: اختيار زيزو الصريح في الفويس الثاني والإجابة A3
  - ➕ تمت إضافة: استبعاد محرك Whisper (faster_whisper / openai-whisper) نهائياً., ربط خط التفريغ بمنظومة التفريغ الصوتي الذكي (Gemini) ومزودين قراءة الصور في D:\SMS\.hRhR_gateway-service.
  - البنود المعتمدة في `v1`:
    - استبعاد محرك Whisper (faster_whisper / openai-whisper) نهائياً.
    - ربط خط التفريغ بمنظومة التفريغ الصوتي الذكي (Gemini) ومزودين قراءة الصور في D:\SMS\.hRhR_gateway-service.

---

### `DEC-003` — مراحل التنفيذ وسلامة الحساب

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T01:49:13+02:00` (`created`)
  - السبب/التوضيح: اختيار زيزو A4 وطلب أأمن طريقة بالبحث الموثق
  - ➕ تمت إضافة: المرحلة 1: بناء مجلد الذاكرة والتصنيفات والحراس وتوثيق باقي الفويسات أولاً قبل لمس الموبايل., تجنب التصدير اليدوي شات بشات وتجنب المكتبات غير الرسمية المعرضة للحظر.
  - البنود المعتمدة في `v1`:
    - المرحلة 1: بناء مجلد الذاكرة والتصنيفات والحراس وتوثيق باقي الفويسات أولاً قبل لمس الموبايل.
    - تجنب التصدير اليدوي شات بشات وتجنب المكتبات غير الرسمية المعرضة للحظر.

---

### `DEC-004` — تصنيف العملاء والتجار والجروبات بنظام ID مستقل

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T01:49:13+02:00` (`created`)
  - السبب/التوضيح: توجيه زيزو في الفويس الثالث بتصنيف العملاء/المستهدفين/التجار/الجروبات
  - ➕ تمت إضافة: إعطاء كل رقم أو جروب معرف تسلسلي ثابت (WA-000001) لا يتغير عند إعادة التصنيف., ملف مستقل لكل كيان داخل مجلد تصنيفه مع فهرس مركزي archive/registry.json.
  - البنود المعتمدة في `v1`:
    - إعطاء كل رقم أو جروب معرف تسلسلي ثابت (WA-000001) لا يتغير عند إعادة التصنيف.
    - ملف مستقل لكل كيان داخل مجلد تصنيفه مع فهرس مركزي archive/registry.json.

---

### `DEC-005` — نظام تاريخ القرارات التراكمي وضبط RTL بالمهارة

- **الإصدار `v1`** [📦 نسخة تاريخية (باك أب)] — `2026-12-03T01:49:13+02:00` (`created`)
  - السبب/التوضيح: توجيه زيزو في الفويس الثالث لضمان الباك أب التاريخي وحل مشكلة شقلبة RTL
  - ➕ تمت إضافة: الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback., تعديل مهارة prompt-cowboy لضمان بدء الأسئلة والاختيارات بحرف عربي ومنع انقلاب اتجاه RTL.
  - البنود المعتمدة في `v1`:
    - الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback.
    - تعديل مهارة prompt-cowboy لضمان بدء الأسئلة والاختيارات بحرف عربي ومنع انقلاب اتجاه RTL.
- **الإصدار `v2`** [✅ فعّال حالياً] — `2026-12-03T02:21:08+02:00` (`revised`)
  - السبب/التوضيح: توجيه زيزو لإضافة البحث الدائم عن الأدوات وإشارة التحديث في أول وآخر الرسالة بالمهارة.
  - ➕ تمت إضافة: الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback بدون حذف., إلزام المهارة بسياسة البحث الخارجي المستمر (GitHub / Reddit / Hacker News) وإشارة التحديث بالإيموجيز ونصيحة الريفريش.
  - ➖ تم استبعاد: الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback.
  - البنود المعتمدة في `v2`:
    - الاحتفاظ بتاريخ القرارات بترتيب الأقدم فوق والأحدث تحته مع Snapshots وRollback بدون حذف.
    - تعديل مهارة prompt-cowboy لضمان بدء الأسئلة والاختيارات بحرف عربي ومنع انقلاب اتجاه RTL.
    - إلزام المهارة بسياسة البحث الخارجي المستمر (GitHub / Reddit / Hacker News) وإشارة التحديث بالإيموجيز ونصيحة الريفريش.

---

### `DEC-006` — بوابة الإجماع المزدوج (Gemini Decision 1 + Jev AI) وتحليل ما بعد السحب

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T02:21:08+02:00` (`created`)
  - السبب/التوضيح: طلب زيزو في الفويس الرابع لربط Gemini Decision 1 ومزود جيف مع التحليل المستمر لما بعد سحب الشاتات.
  - ➕ تمت إضافة: استخدام Gemini Decision 1 + Jev AI (jev-ai.pro) بالتوازي لتقييم قرارات التصنيف والردود والأسعار., الاعتماد التلقائي فقط عند تطابق القرار وتجاوز عتبات الثقة والاحتمالية وهامش التفوق، وإلا تصعيد لمحكم ذكاء اصطناعي ثالث., تجهيز مخططات archive/knowledge لتعدين الأسئلة المتكررة وتدقيق ردود صاحب الأكونت (الصح والغلط) والأسعار وسياق الجلسات.
  - البنود المعتمدة في `v1`:
    - استخدام Gemini Decision 1 + Jev AI (jev-ai.pro) بالتوازي لتقييم قرارات التصنيف والردود والأسعار.
    - الاعتماد التلقائي فقط عند تطابق القرار وتجاوز عتبات الثقة والاحتمالية وهامش التفوق، وإلا تصعيد لمحكم ذكاء اصطناعي ثالث.
    - تجهيز مخططات archive/knowledge لتعدين الأسئلة المتكررة وتدقيق ردود صاحب الأكونت (الصح والغلط) والأسعار وسياق الجلسات.

---

### `DEC-007` — سحب واتساب بيزنس وملفات FC وتجهيز فك Crypt15 الأوفلاين

- **الإصدار `v1`** [📦 نسخة تاريخية (باك أب)] — `2026-12-03T04:53:07+02:00` (`created`)
  - السبب/التوضيح: تنفيذ أمر زيزو الصريح في الجولة 18 بعد حفظ مفتاح الـ 64 خانة وتوصيل الموبايل عبر USB MTP.
  - ➕ تمت إضافة: قصر السحب بالكامل على واتساب بيزنس (com.whatsapp.w4b) فقط، واستبعاد WhatsApp العادي وWhatsApp2Plus نهائياً., اعتماد أداة بحث Everything الفوري (Voidtools Everything / أمر ev عبر CLI) للبحث الشامل عن ملفات FC 24/25/26 على الجهاز., حفظ كل النسخ المسحوبة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة بسبب توكنات أرشيف قديم غير مستخدم., تثبيت wa-crypt-tools وWhatsApp-Chat-Exporter أوفلاين وتجهيز سكربت decrypt_w4b.ps1 لفك تشفير Crypt15 محلياً في الذاكرة بقراءة مفتاح الـ 64 خانة من جهاز زيزو فقط بدون كتابته في أي ملف أو شات., فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة الموجودة عرضياً على الموبايل/الجهاز (freefollower و@snipe12_bot).
  - البنود المعتمدة في `v1`:
    - قصر السحب بالكامل على واتساب بيزنس (com.whatsapp.w4b) فقط، واستبعاد WhatsApp العادي وWhatsApp2Plus نهائياً.
    - اعتماد أداة بحث Everything الفوري (Voidtools Everything / أمر ev عبر CLI) للبحث الشامل عن ملفات FC 24/25/26 على الجهاز.
    - حفظ كل النسخ المسحوبة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة بسبب توكنات أرشيف قديم غير مستخدم.
    - تثبيت wa-crypt-tools وWhatsApp-Chat-Exporter أوفلاين وتجهيز سكربت decrypt_w4b.ps1 لفك تشفير Crypt15 محلياً في الذاكرة بقراءة مفتاح الـ 64 خانة من جهاز زيزو فقط بدون كتابته في أي ملف أو شات.
    - فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة الموجودة عرضياً على الموبايل/الجهاز (freefollower و@snipe12_bot).
- **الإصدار `v2`** [✅ فعّال حالياً] — `2026-12-03T05:22:08+02:00` (`revised`)
  - السبب/التوضيح: الجولة 20: نجاح فك تشفير Crypt15 بالكامل محلياً + تشخيص سبب اختفاء ADB على Honor وحله بـ ADB_LIBUSB=1.
  - ➕ تمت إضافة: حفظ كل النسخ المسحوبة والمفكوكة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة., تم تنفيذ فك التشفير المحلي بنجاح بأمر decrypt_w4b.ps1 ومفتاح الـ 64 خانة في الذاكرة فقط: msgstore.db (1.87 GB / 2,012,069,888 بايت، 21,222 شات، 1,386,407 رسالة من 2023-03-15 حتى 2026-12-03) وتصدير 20,520 ملف HTML و20,501 ملف JSON إلى extracted/w4b/exported., اعتماد ADB_LIBUSB=1 مع adb.exe الحديث (37.0.0) للتعرف على واجهة WinUsb لموبايل Honor (VID_339B) وتوجيه السكربت pull_w4b_media.ps1 لسحب باقي Voice Notes وImages بمجرد موافقة زيزو على رسالة السماح على شاشة الموبايل., فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة.
  - ➖ تم استبعاد: حفظ كل النسخ المسحوبة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة بسبب توكنات أرشيف قديم غير مستخدم., تثبيت wa-crypt-tools وWhatsApp-Chat-Exporter أوفلاين وتجهيز سكربت decrypt_w4b.ps1 لفك تشفير Crypt15 محلياً في الذاكرة بقراءة مفتاح الـ 64 خانة من جهاز زيزو فقط بدون كتابته في أي ملف أو شات., فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة الموجودة عرضياً على الموبايل/الجهاز (freefollower و@snipe12_bot).
  - البنود المعتمدة في `v2`:
    - قصر السحب بالكامل على واتساب بيزنس (com.whatsapp.w4b) فقط، واستبعاد WhatsApp العادي وWhatsApp2Plus نهائياً.
    - اعتماد أداة بحث Everything الفوري (Voidtools Everything / أمر ev عبر CLI) للبحث الشامل عن ملفات FC 24/25/26 على الجهاز.
    - حفظ كل النسخ المسحوبة والمفكوكة محلياً داخل D:\WhatsApp_Bridge_Concept\extracted مع استثناء هذا المجلد في guards.skip_scan_dirs لمنع كسر حارس السلامة.
    - تم تنفيذ فك التشفير المحلي بنجاح بأمر decrypt_w4b.ps1 ومفتاح الـ 64 خانة في الذاكرة فقط: msgstore.db (1.87 GB / 2,012,069,888 بايت، 21,222 شات، 1,386,407 رسالة من 2023-03-15 حتى 2026-12-03) وتصدير 20,520 ملف HTML و20,501 ملف JSON إلى extracted/w4b/exported.
    - اعتماد ADB_LIBUSB=1 مع adb.exe الحديث (37.0.0) للتعرف على واجهة WinUsb لموبايل Honor (VID_339B) وتوجيه السكربت pull_w4b_media.ps1 لسحب باقي Voice Notes وImages بمجرد موافقة زيزو على رسالة السماح على شاشة الموبايل.
    - فصل أصول FC 26 / FC 25 الحقيقية (FC26_sale_coins_Bot وfc26_bot.db وfc26_admin.db وFC26_IMPERIAL_EDITION.csv) عن البوتات غير المرتبطة.

---

### `DEC-008` — اكتمال سحب ميديا واتساب بيزنس عبر ADB وتعدين المعرفة وفهرسة الكيانات

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T05:32:31+02:00` (`created`)
  - السبب/التوضيح: تنفيذ تفويض زيزو الكامل في الجولة 21 بعد السماح بـ ADB على الموبايل.
  - ➕ تمت إضافة: إتمام سحب كامل ميديا WhatsApp Business فقط (com.whatsapp.w4b) عبر USB ADB + ADB_LIBUSB=1: إجمالي 35,754 ملفاً بحجم 2,618.29 MB (بينها 20,114 صورة و12,834 فويس .opus و1,311 ستيكر والمستندات والفيديوهات)., بناء محرك تعدين المعرفة الأوفلاين (engines/knowledge_miner.py + cli.py mine-knowledge) وتشغيله على msgstore.db (21,222 محادثة و1,386,407 رسالة) وتعبئة archive/knowledge/ الأربعة إحصائياً بدون أسعار نقدية أو كشف أسرار., حصر 8,329 محادثة كوينز/FC مباشرة وتسجيل أول 14 جروب تجاري (WA-000001..WA-000014) وأعلى 25 حساب كوينز (WA-000015..WA-000039) داخل archive/ بحماية الأسعار والخصوصية., بناء الفهرس الزمني للميديا لأهم 100 محادثة كوينز (coin_media_manifest.json): 10,000 عنصر فويس وصورة منها 9,999 متوفرة فعلياً على القرص (99.99%) جاهزة للتفريغ التدريجي عبر منظومة Gemini., إلزام أمني: حجب مفتاح الـ 64 خانة المرسل في الجولة 21 داخل سجل CONVERSATION_QA وعدم حفظه على القرص نهائياً مع تنبيه زيزو لتغييره كما خطط.
  - البنود المعتمدة في `v1`:
    - إتمام سحب كامل ميديا WhatsApp Business فقط (com.whatsapp.w4b) عبر USB ADB + ADB_LIBUSB=1: إجمالي 35,754 ملفاً بحجم 2,618.29 MB (بينها 20,114 صورة و12,834 فويس .opus و1,311 ستيكر والمستندات والفيديوهات).
    - بناء محرك تعدين المعرفة الأوفلاين (engines/knowledge_miner.py + cli.py mine-knowledge) وتشغيله على msgstore.db (21,222 محادثة و1,386,407 رسالة) وتعبئة archive/knowledge/ الأربعة إحصائياً بدون أسعار نقدية أو كشف أسرار.
    - حصر 8,329 محادثة كوينز/FC مباشرة وتسجيل أول 14 جروب تجاري (WA-000001..WA-000014) وأعلى 25 حساب كوينز (WA-000015..WA-000039) داخل archive/ بحماية الأسعار والخصوصية.
    - بناء الفهرس الزمني للميديا لأهم 100 محادثة كوينز (coin_media_manifest.json): 10,000 عنصر فويس وصورة منها 9,999 متوفرة فعلياً على القرص (99.99%) جاهزة للتفريغ التدريجي عبر منظومة Gemini.
    - إلزام أمني: حجب مفتاح الـ 64 خانة المرسل في الجولة 21 داخل سجل CONVERSATION_QA وعدم حفظه على القرص نهائياً مع تنبيه زيزو لتغييره كما خطط.

---

### `DEC-009` — اعتماد معمارية الطابور المتسلسل المزدوج والحراس الثلاثة ودمج voice_transcriber وتجهيز الريبو العام

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T08:00:24+02:00` (`created`)
  - السبب/التوضيح: تنفيذ موافقة زيزو (نفّذ) في الجولة 24 بعد تأكيد إغلاق كل الحسابات والأرقام القديمة.
  - ➕ تمت إضافة: دمج حسابات @lid عبر jid_map (663 دمجاً) وبناء طابوري text_queue (17,477 شات) وmedia_queue (3,682 شات) بالأقدم أولاً داخل state/pipeline.db مع تشغيل دفعة Dry-Run آمنة (0 طلبات API حية)., اعتماد 3 حراس مستقلين (completeness_gate + integrity_guard/validate_public_repo_ready + checkpoint_arbiter_guard) ومحرك ضغط الذاكرة memory_compactor مع SQLite FTS5., استنساخ وتطوير voice_transcriber/ محلياً بدون لمس النسخة الأصلية: تحديث glossary.json لـ 76 مصطلحاً إنجليزياً وتجارياً وإصلاح MIME لـ .opus وbridge_worker.py (ممنوع محرك الصوت القديم، Gemini فقط)., توثيق أن كل الأرقام والحسابات والإيميلات القديمة في الأرشيف مقفولة ومتوقفة تماماً واستبعاد extracted/ (~4.7 GB) عبر .gitignore بسبب مساحة GitHub تمهيداً لرفع النسخة العامة على FC-2-WA-xxxxxx.
  - البنود المعتمدة في `v1`:
    - دمج حسابات @lid عبر jid_map (663 دمجاً) وبناء طابوري text_queue (17,477 شات) وmedia_queue (3,682 شات) بالأقدم أولاً داخل state/pipeline.db مع تشغيل دفعة Dry-Run آمنة (0 طلبات API حية).
    - اعتماد 3 حراس مستقلين (completeness_gate + integrity_guard/validate_public_repo_ready + checkpoint_arbiter_guard) ومحرك ضغط الذاكرة memory_compactor مع SQLite FTS5.
    - استنساخ وتطوير voice_transcriber/ محلياً بدون لمس النسخة الأصلية: تحديث glossary.json لـ 76 مصطلحاً إنجليزياً وتجارياً وإصلاح MIME لـ .opus وbridge_worker.py (ممنوع محرك الصوت القديم، Gemini فقط).
    - توثيق أن كل الأرقام والحسابات والإيميلات القديمة في الأرشيف مقفولة ومتوقفة تماماً واستبعاد extracted/ (~4.7 GB) عبر .gitignore بسبب مساحة GitHub تمهيداً لرفع النسخة العامة على FC-2-WA-xxxxxx.

---

### `DEC-010` — تفعيل منظومة الـ Loop اللانهائي وموجه الصور المزدوج وبوت التليجرام الذكي الحي وعزل المفاتيح

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T08:46:37+02:00` (`created`)
  - السبب/التوضيح: اعتماد زيزو النهائي للخطة في الجولة 26 (نفّذ + توكل على الله) وإرسال مسارات مفاتيح Gemini ومزودَي الصور وتوكن البوت التجريبي معزولين محلياً.
  - ➕ تمت إضافة: عزل مفاتيح الصوت (keys-1.json -> voice_transcriber/keys.json لعدد 28 مفتاح) ومسارات مزودي الصور وتوكن البوت في config/local_paths.json الممنوع من Git، مع إضافة بصمة الأسرار الحية وكشف توكنات تليجرام لـ integrity_guard.py., بناء موجه الصور المزدوج بـ Failover لحظي (engines/vision_router.py: ChatGPT_Doko <-> ChatGPT_Shelby) وإصلاح فك حزمة 4 قيم في voice_transcriber/bridge_worker.py وإضافة دور fc_business في voice_transcriber/roles.json., ترتيب الأولوية في pipeline_orchestrator.py لإنهاء 17,477 شات نصي أولاً ثم 3,631 شات ميديا تجاري بالأقدم أولاً ثم الباقي، مع حفظ حالة كل فويس وصورة في media_items لاستئناف فوري عند الكوتة., بناء عقل وبوت التليجرام الذكي الحي (engines/bot_brain_builder.py + telegram_bot/simulator.py + telegram_bot/smart_sales_bot.py على @Quotefromyour_bot) وتشغيل العامل اللانهائي engines/infinite_worker.py وجدولة دورة مراجعة وتطوير ورفع GitHub كل 30 دقيقة (engines/loop_reviewer.py).
  - البنود المعتمدة في `v1`:
    - عزل مفاتيح الصوت (keys-1.json -> voice_transcriber/keys.json لعدد 28 مفتاح) ومسارات مزودي الصور وتوكن البوت في config/local_paths.json الممنوع من Git، مع إضافة بصمة الأسرار الحية وكشف توكنات تليجرام لـ integrity_guard.py.
    - بناء موجه الصور المزدوج بـ Failover لحظي (engines/vision_router.py: ChatGPT_Doko <-> ChatGPT_Shelby) وإصلاح فك حزمة 4 قيم في voice_transcriber/bridge_worker.py وإضافة دور fc_business في voice_transcriber/roles.json.
    - ترتيب الأولوية في pipeline_orchestrator.py لإنهاء 17,477 شات نصي أولاً ثم 3,631 شات ميديا تجاري بالأقدم أولاً ثم الباقي، مع حفظ حالة كل فويس وصورة في media_items لاستئناف فوري عند الكوتة.
    - بناء عقل وبوت التليجرام الذكي الحي (engines/bot_brain_builder.py + telegram_bot/simulator.py + telegram_bot/smart_sales_bot.py على @Quotefromyour_bot) وتشغيل العامل اللانهائي engines/infinite_worker.py وجدولة دورة مراجعة وتطوير ورفع GitHub كل 30 دقيقة (engines/loop_reviewer.py).

---

### `DEC-011` — تفعيل منظم المحادثات المزدوج Doko/Shelby + حزمة أنماط n8n-io/nod الكاملة + ملف جرد الأدوات

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T18:32:24+02:00` (`created`)
  - السبب/التوضيح: توجيه زيزو باستغلال Doko/Shelby للمحادثات واستيراد كل ما ينفع من n8n-io/nod وتحديث البرومبتات والأدوات بالكامل
  - ➕ تمت إضافة: تفعيل ChatGPT_Doko <-> ChatGPT_Shelby في تنظيم وهيكلة المحادثات كاملة (engines/chat_organizer.py + FTS5 + archive/transcripts) وإصلاح استدعاء Doko.ask الافتراضي, تفعيل دور fc_business في voice_transcriber/settings.json وbridge_worker.py مع أولوية gemini-3.5-transcribe ومنع تعارض sys.path, تطبيق أنماط n8n-io/nod الستة كاملة في Python: ذاكرة 5 خانات بالاقتباس وتدرج الثقة (entity_memory.py)، المهارات المتعلمة ذاتية التعطيل عند فشلين (learned_skills)، حاجز untrusted، قفل الدور fence_token، مراقبة قدرات/صحة المزودين، وحارس الحدود المعمارية (integrity_guard.py), إطلاق دليل التشغيل اليدوي RUN_GUIDE.md وسكربتات scripts/*.ps1 (0% كوتة IDE) + خطة مراجعة الوكلاء AGENT_REVIEW_PLAN.md + PROMPTS_PACK v2.0 + ملف جرد الأدوات TOOLS_AUDIT_AND_TARGETS.md
  - البنود المعتمدة في `v1`:
    - تفعيل ChatGPT_Doko <-> ChatGPT_Shelby في تنظيم وهيكلة المحادثات كاملة (engines/chat_organizer.py + FTS5 + archive/transcripts) وإصلاح استدعاء Doko.ask الافتراضي
    - تفعيل دور fc_business في voice_transcriber/settings.json وbridge_worker.py مع أولوية gemini-3.5-transcribe ومنع تعارض sys.path
    - تطبيق أنماط n8n-io/nod الستة كاملة في Python: ذاكرة 5 خانات بالاقتباس وتدرج الثقة (entity_memory.py)، المهارات المتعلمة ذاتية التعطيل عند فشلين (learned_skills)، حاجز untrusted، قفل الدور fence_token، مراقبة قدرات/صحة المزودين، وحارس الحدود المعمارية (integrity_guard.py)
    - إطلاق دليل التشغيل اليدوي RUN_GUIDE.md وسكربتات scripts/*.ps1 (0% كوتة IDE) + خطة مراجعة الوكلاء AGENT_REVIEW_PLAN.md + PROMPTS_PACK v2.0 + ملف جرد الأدوات TOOLS_AUDIT_AND_TARGETS.md

---

### `DEC-012` — إغلاق ثغرات المراجعة المزدوجة + تطهير الريبو العام + حزمة المرحلة الثانية (VAD بدون PyTorch / WHAPA Read-Only / الذاكرة ثنائية الزمن / Evals)

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T21:51:51+02:00` (`created`)
  - السبب/التوضيح: اعتماد زيزو لتنفيذ مخرجات الوكلاء الخارجيين وتأكيد سياسة أن الأرقام والإيميلات والباسوردات والأكواد وروابط فيسبوك التاريخية مغلقة ومتوقفة تماماً
  - ➕ تمت إضافة: تثبيت القاعدة المؤكدة للـ GitHub العام: جميع الأرقام والإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية في الأرشيف مغلقة ومتوقفة تماماً مع منع أي أسرار أو أسعار نقدية حية وتطهير المخرجات عبر public_repo_sanitizer.py, إصلاح تعارض مفتاح البوابة الثالثة (checkpoint_arbiter_guard status) وتشديد decision_arbiter.py وقفل صلاحيات بوت تليجرام owner_id > 0 ومنع هدر صور الترحيب التلقائي وتنقية citation من VisionRouter, فك حجب voice_transcriber/roles.json وsettings.json من .gitignore وحراستهما في integrity_guard + ترقية القاموس لـ 135 قاعدة مع دعم then=apply + إضافة بوابة Silero ONNX بدون PyTorch (vad_gate.py), إضافة قارئ WHAPA الآمن (whapa_readonly.py بدون whamerge) والذاكرة ثنائية الزمن (bitemporal_memory.py + 60d memory-lint) وحاجز untrusted_fence.py وحارس PROMPTS_PACK v2.1 مع مصفوفة evals (35+ حالة)
  - البنود المعتمدة في `v1`:
    - تثبيت القاعدة المؤكدة للـ GitHub العام: جميع الأرقام والإيميلات والباسوردات والأكواد وروابط الفيسبوك التاريخية في الأرشيف مغلقة ومتوقفة تماماً مع منع أي أسرار أو أسعار نقدية حية وتطهير المخرجات عبر public_repo_sanitizer.py
    - إصلاح تعارض مفتاح البوابة الثالثة (checkpoint_arbiter_guard status) وتشديد decision_arbiter.py وقفل صلاحيات بوت تليجرام owner_id > 0 ومنع هدر صور الترحيب التلقائي وتنقية citation من VisionRouter
    - فك حجب voice_transcriber/roles.json وsettings.json من .gitignore وحراستهما في integrity_guard + ترقية القاموس لـ 135 قاعدة مع دعم then=apply + إضافة بوابة Silero ONNX بدون PyTorch (vad_gate.py)
    - إضافة قارئ WHAPA الآمن (whapa_readonly.py بدون whamerge) والذاكرة ثنائية الزمن (bitemporal_memory.py + 60d memory-lint) وحاجز untrusted_fence.py وحارس PROMPTS_PACK v2.1 مع مصفوفة evals (35+ حالة)

---

### `DEC-013` — جسر Silero VAD على Python 3.12 مع استعادة الأرشيف التاريخي وتنظيم الشاتات الكاملة وحوكمة جرد الأدوات

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-03T23:22:53+02:00` (`created`)
  - السبب/التوضيح: تلافي غياب wheel لـ onnxruntime على Python 3.15 وتنفيذ سياسة زيزو للأرشيف التاريخي وإكمال التنظيم الكامل للمحادثات وفرض شواهد الأدوات
  - ➕ تمت إضافة: عزل فحص silero_vad.onnx في subprocess بايثون 3.12 (onnxruntime 1.32.0 + imageio-ffmpeg) مع بقاء العامل والمشروع على Python 3.15 بوضع fail-open وتغطية tests/test_vad_bridge.py, استعادة 20 ملف archive/transcripts/*.md من 495266b بسياسة closed_legacy_allowed_rules (إبقاء الإيميلات والأرقام والباسوردات وروابط الفيسبوك المقفولة مع تنقية citations والرقم القومي والتوكنات والأسعار فقط) وترقية colloquial_cash_price (200,000 + الأرقام العربية الهندية وسياق الوحدات غير السعرية), ترقية engines/backfill_organizer.py لقراءة رسائل msgstore.db الكاملة بوضع mode=ro + كاش media_items وتشغيل دفعة منظمة 20/20 بـ Doko وتحديث bot-brain بتطهير كامل للخارج, دمج محسّنات مطابقة النوايا المصرية في telegram_bot/simulator.py وتوسيع التقييم في evals/run_evals.py إلى 20/20, إطلاق منظومة تدقيق الأدوات الديناميكية engines/tools_audit.py + guards/tools_audit_guard.py وترقية state/tools_catalog.json إلى schema 2.0 (30 أداة بشواهد موثقة وإبقاء gemini-decision-1 وjev-ai-pro بحالة deferred) وربط cli.py tools-audit --sync
  - البنود المعتمدة في `v1`:
    - عزل فحص silero_vad.onnx في subprocess بايثون 3.12 (onnxruntime 1.32.0 + imageio-ffmpeg) مع بقاء العامل والمشروع على Python 3.15 بوضع fail-open وتغطية tests/test_vad_bridge.py
    - استعادة 20 ملف archive/transcripts/*.md من 495266b بسياسة closed_legacy_allowed_rules (إبقاء الإيميلات والأرقام والباسوردات وروابط الفيسبوك المقفولة مع تنقية citations والرقم القومي والتوكنات والأسعار فقط) وترقية colloquial_cash_price (200,000 + الأرقام العربية الهندية وسياق الوحدات غير السعرية)
    - ترقية engines/backfill_organizer.py لقراءة رسائل msgstore.db الكاملة بوضع mode=ro + كاش media_items وتشغيل دفعة منظمة 20/20 بـ Doko وتحديث bot-brain بتطهير كامل للخارج
    - دمج محسّنات مطابقة النوايا المصرية في telegram_bot/simulator.py وتوسيع التقييم في evals/run_evals.py إلى 20/20
    - إطلاق منظومة تدقيق الأدوات الديناميكية engines/tools_audit.py + guards/tools_audit_guard.py وترقية state/tools_catalog.json إلى schema 2.0 (30 أداة بشواهد موثقة وإبقاء gemini-decision-1 وjev-ai-pro بحالة deferred) وربط cli.py tools-audit --sync

---

### `DEC-014` — حزمة الجيل الاحترافي DEC-014: دايمون Silero VAD، تطهير التسعير الموحد، هوية سنيورة شهد 100%، قائمة المطعم، وخارطة المستقبل

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-04T16:54:05+02:00` (`created`)
  - السبب/التوضيح: تطبيق الإصلاحات المثبتة من مراجعة الجولة الرابعة والحفاظ على مرونة الكود والحوكمة وفصل الهوية الحقيقية للمتجر مع ترك التحكيم المزدوج والتدريب المحلي مؤجلا لما بعد الإطلاق
  - ➕ تمت إضافة: ترقية voice_transcriber/vad_gate.py بدايمون py -3.12 دائم (~33.2ms دافئ) وفحص SHA-256 لنموذج ONNX، مع حماية queue_chats من المسح بدون --force وإضافة tests/__init__.py, توحيد guards/public_repo_sanitizer.py مع _redact_sensitive في chat_organizer.py لحجب ر.س و وبسعر و2000 دون مس 1000 عميل/1500 موظف وتطهير 58 ملف أرشيف, تثبيت هوية المتجر الحقيقية للعملاء (سنيورة شهد / السنيورة / #سنيورة_شهد) من 530,494 رسالة from_me=1 عبر config/settings.json وبناء guards/persona_guard.py بنسبة 100% واستبعاد المزود المخالف آليا, بناء كتالوج الخدمات المنظم (قائمة المطعم) في engines/menu_catalog.py والتقاط الأسئلة الجديدة في pending_owner_questions.json بدون اختراع أسعار مع إصلاح 26/26 نوايا المحاكي في evals, إصلاح upsert_tool_entry بمخطط 2.0 الكامل وتحديث tools_catalog.json إلى 35 أداة ومرجع، مع فصل التطوير المتقدم (Actor-Critic / Unsloth / Dual-Judge) داخل FUTURE_ROADMAP.md دون تشغيل حي الآن
  - البنود المعتمدة في `v1`:
    - ترقية voice_transcriber/vad_gate.py بدايمون py -3.12 دائم (~33.2ms دافئ) وفحص SHA-256 لنموذج ONNX، مع حماية queue_chats من المسح بدون --force وإضافة tests/__init__.py
    - توحيد guards/public_repo_sanitizer.py مع _redact_sensitive في chat_organizer.py لحجب ر.س و وبسعر و2000 دون مس 1000 عميل/1500 موظف وتطهير 58 ملف أرشيف
    - تثبيت هوية المتجر الحقيقية للعملاء (سنيورة شهد / السنيورة / #سنيورة_شهد) من 530,494 رسالة from_me=1 عبر config/settings.json وبناء guards/persona_guard.py بنسبة 100% واستبعاد المزود المخالف آليا
    - بناء كتالوج الخدمات المنظم (قائمة المطعم) في engines/menu_catalog.py والتقاط الأسئلة الجديدة في pending_owner_questions.json بدون اختراع أسعار مع إصلاح 26/26 نوايا المحاكي في evals
    - إصلاح upsert_tool_entry بمخطط 2.0 الكامل وتحديث tools_catalog.json إلى 35 أداة ومرجع، مع فصل التطوير المتقدم (Actor-Critic / Unsloth / Dual-Judge) داخل FUTURE_ROADMAP.md دون تشغيل حي الآن

---

### `DEC-015` — تقفيل ثغرات المراجعة الخامسة DEC-015: حماية مفاتيح sk- وتطهير الدولار و'ج' والدايمون وترحيب البوت

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-04T18:44:20+02:00` (`created`)
  - السبب/التوضيح: معالجة كافة الثغرات المثبتة P0/P1/P2 من تقارير المراجعة الخامسة لوكلاء GitHub بدون لمس التحكيم المؤجل أو CHANGELOG_DECISIONS.md
  - ➕ تمت إضافة: منع SHIELD_PATTERNS من حماية مقاطع hex داخل مفاتيح sk-/sk-or-v1- وإضافة الدولار العربي و'ج' و£/€ والنطاقات السعرية ووسوم citation/UI مع حماية المواصفات التقنية وتطهير 67 ملف أرشيف وFTS5, فصل ترحيب /start و/help للمالك زيزو فقط مقابل ترحيب #سنيورة_شهد للعملاء، وفحص ردود تحليل الصور بـ persona_guard.py, توسيع persona_guard.py (Zizo، عبارات AI/بوت، صيغ المذكر بفواصل والضمائر، وRLock) ومنع حفظ أي fallback مخالف, تحصين vad_gate.py بـ stderr=DEVNULL وقتل شجرة العمليات وإغلاق الدايمون عند أخطاء البروتوكول وفحص SHA-256 لأي اسم نموذج مع إثبات reuse حقيقي على py -3.12, حماية media_items داخل BEGIN EXCLUSIVE في build_sequential_queues ومنع مسح ai_organized_json ومطابقة chat_row_id في الكاش، وإصلاح dedup والالتقاط الحي ومنع خطف النوايا في menu_catalog.py وsimulator.py (53/53 اختبار + 28/28 evals)
  - البنود المعتمدة في `v1`:
    - منع SHIELD_PATTERNS من حماية مقاطع hex داخل مفاتيح sk-/sk-or-v1- وإضافة الدولار العربي و'ج' و£/€ والنطاقات السعرية ووسوم citation/UI مع حماية المواصفات التقنية وتطهير 67 ملف أرشيف وFTS5
    - فصل ترحيب /start و/help للمالك زيزو فقط مقابل ترحيب #سنيورة_شهد للعملاء، وفحص ردود تحليل الصور بـ persona_guard.py
    - توسيع persona_guard.py (Zizo، عبارات AI/بوت، صيغ المذكر بفواصل والضمائر، وRLock) ومنع حفظ أي fallback مخالف
    - تحصين vad_gate.py بـ stderr=DEVNULL وقتل شجرة العمليات وإغلاق الدايمون عند أخطاء البروتوكول وفحص SHA-256 لأي اسم نموذج مع إثبات reuse حقيقي على py -3.12
    - حماية media_items داخل BEGIN EXCLUSIVE في build_sequential_queues ومنع مسح ai_organized_json ومطابقة chat_row_id في الكاش، وإصلاح dedup والالتقاط الحي ومنع خطف النوايا في menu_catalog.py وsimulator.py (53/53 اختبار + 28/28 evals)

---

### `DEC-016` — التقفيل النهائي DEC-016: إصلاح NameError في البوت، تطهير FTS5، عزل slots، ووسوم GenUI

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-04T21:30:34+02:00` (`created`)
  - السبب/التوضيح: تقفيل آخر ثغرات P0/P1/P2 المثبتة في تقارير مراجعة DEC-015 والاستعداد لإغلاق مرحلة المراجعات الخارجية على أساس صلب 100%
  - ➕ تمت إضافة: إضافة settings = load_settings(root_path) داخل run_telegram_bot في smart_sales_bot.py لإغلاق P0 NameError على /start والصور مع اختبار تنفيذي كامل بالـ mock, تطهير summary_text في upsert_chat_memory قبل الحفظ في FTS5 وحصر بقاء ai_organized_json بشرط تطابق chat_row_id, قصر استخراج slots في simulator.py على رسائل العميل فقط (r[0] == 'user') وعزل كلمات الاطمئنان عن خطف الطلبات الصريحة (29/29 نوايا في evals), توسيع _TAG_STRIP_RE و_LEAK_TAG_RE لوسوم button/icon/title و[citation]...[/citation]، دعم لـ في النطاقات والكسور العشرية وOVR، وإغلاق ثغرات الترقيم والفواصل وقفل RLock في menu_catalog.py مع تطهير الأرشيف
  - البنود المعتمدة في `v1`:
    - إضافة settings = load_settings(root_path) داخل run_telegram_bot في smart_sales_bot.py لإغلاق P0 NameError على /start والصور مع اختبار تنفيذي كامل بالـ mock
    - تطهير summary_text في upsert_chat_memory قبل الحفظ في FTS5 وحصر بقاء ai_organized_json بشرط تطابق chat_row_id
    - قصر استخراج slots في simulator.py على رسائل العميل فقط (r[0] == 'user') وعزل كلمات الاطمئنان عن خطف الطلبات الصريحة (29/29 نوايا في evals)
    - توسيع _TAG_STRIP_RE و_LEAK_TAG_RE لوسوم button/icon/title و[citation]...[/citation]، دعم لـ في النطاقات والكسور العشرية وOVR، وإغلاق ثغرات الترقيم والفواصل وقفل RLock في menu_catalog.py مع تطهير الأرشيف

---

### `DEC-017` — Round-7 Sanitizer Completeness & Clean-Clone Requests Portability

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-04T22:37:11+02:00` (`created`)
  - السبب/التوضيح: External Round-7 confirmation audit on 40c8691 uncovered real price leaks in chat_00059 and chat_00021 plus ModuleNotFoundError: requests on minimal clean-clone test environments and missing requirements.txt
  - ➕ تمت إضافة: Make requests import optional in smart_sales_bot.py with clear requirements.txt message and add requirements.txt at repo root so clean clones pass all 54/54 unittests even without requests installed, Close all remaining price regex false negatives in guards/public_repo_sanitizer.py: colon/equals Markdown wrappers (chat_00059 السعر : *2,550*), gap-words range phrases (chat_00021 والأسعار المعلنة في الاسم بتتغير من 1500 لـ 1200., لحد, من X لـ [REDACTED_PRICE]), account-sharing tier prices (FULL/Primary/Secondary/Standard/Ultimate + ps4/ps5 shielded tokens + Arabic tiers + _YEAR_PRICE_BEFORE_RE for 2000/2050), emoji cash prefixes (💵/🦈), and trailing slash-to-redacted pairs, Fix _NO_MORE_NUM boundary so end-of-sentence periods after ranges match cleanly while multi-comma million Futbin Coin totals and backup codes/OVR stay untouched; unify VisionRouter._clean_provider_text onto single-source _TAG_STRIP_RE adding Cite/Link/RelatedSearchTerms/suggestions/grid/caption/[[src:...]] and restore Ederson 88 OVR from da59d90 history in chat_00067, Add regression tests for /help customer branch, no-requests import/reload, chat_00059/chat_00021/tier/Cite redaction, and Futbin preservation (54/54 unittest, 29/29 evals, 0 public errors, 35 clean tools)
  - البنود المعتمدة في `v1`:
    - Make requests import optional in smart_sales_bot.py with clear requirements.txt message and add requirements.txt at repo root so clean clones pass all 54/54 unittests even without requests installed
    - Close all remaining price regex false negatives in guards/public_repo_sanitizer.py: colon/equals Markdown wrappers (chat_00059 السعر : *2,550*), gap-words range phrases (chat_00021 والأسعار المعلنة في الاسم بتتغير من 1500 لـ 1200., لحد, من X لـ [REDACTED_PRICE]), account-sharing tier prices (FULL/Primary/Secondary/Standard/Ultimate + ps4/ps5 shielded tokens + Arabic tiers + _YEAR_PRICE_BEFORE_RE for 2000/2050), emoji cash prefixes (💵/🦈), and trailing slash-to-redacted pairs
    - Fix _NO_MORE_NUM boundary so end-of-sentence periods after ranges match cleanly while multi-comma million Futbin Coin totals and backup codes/OVR stay untouched; unify VisionRouter._clean_provider_text onto single-source _TAG_STRIP_RE adding Cite/Link/RelatedSearchTerms/suggestions/grid/caption/[[src:...]] and restore Ederson 88 OVR from da59d90 history in chat_00067
    - Add regression tests for /help customer branch, no-requests import/reload, chat_00059/chat_00021/tier/Cite redaction, and Futbin preservation (54/54 unittest, 29/29 evals, 0 public errors, 35 clean tools)

---

### `DEC-018` — Close Reverse Price Pairs, Space-Separated Thousands, and Rank Prices Safely

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-04T22:57:06+02:00` (`created`)
  - ➕ تمت إضافة: Add symmetric same-line _REV_CONJOINED_PRICE_RE and (من|بين) price-pair rules to close leaked lower bounds such as (100 و[REDACTED_PRICE]) in chat_00004:790, بين 1100 و[REDACTED_PRICE] in chat_00041:1953, and 4700-/3700-/350- ranges without touching single-digit Rank labels, Add _SPACE_THOUSANDS (5 900، 5 800 after بـ in chat_00065:250), Rank price cues (اسعار 1 800 و 2 650 in chat_00045:109 and رانك ١ ٥٠٠), quote-wrapped بـ" 500\,, and, standalone, Price:, while, excluding, Futbin, Start/Starting/Buy, Now/Total, Price, coin, auction, labels Restrict, conjoined, separator, whitespace, to, horizontal, [, \t]*, so, multi-line, bullet, lists, never, bridge, across, newlines, into, card, ratings, like, MC, 94;, scrub, all, 17, affected, archive, transcripts, to, 0/67, violations, and, add, test_dec018_symmetric_pairs_space_thousands_and_multiline_safety, (56/56, unittest) --reason Round-8, verification, on, a4d249e, confirmed, 55/55, without, requests, and, zero, chat_00059/chat_00021/Cite, leaks,, while, catching, reverse-pair, leaks, in, chat_00004:790, and, chat_00041:1953, plus, space-separated, thousands, in, chat_00045:109, and, chat_00065:250 --dossier 02-pipeline-and-qa.md
  - البنود المعتمدة في `v1`:
    - Add symmetric same-line _REV_CONJOINED_PRICE_RE and (من|بين) price-pair rules to close leaked lower bounds such as (100 و[REDACTED_PRICE]) in chat_00004:790, بين 1100 و[REDACTED_PRICE] in chat_00041:1953, and 4700-/3700-/350- ranges without touching single-digit Rank labels
    - Add _SPACE_THOUSANDS (5 900، 5 800 after بـ in chat_00065:250), Rank price cues (اسعار 1 800 و 2 650 in chat_00045:109 and رانك ١ ٥٠٠), quote-wrapped بـ" 500\,
    - and
    - standalone
    - Price:
    - while
    - excluding
    - Futbin
    - Start/Starting/Buy
    - Now/Total
    - Price
    - coin
    - auction
    - labels Restrict
    - conjoined
    - separator
    - whitespace
    - to
    - horizontal
    - [
    - \t]*
    - so
    - multi-line
    - bullet
    - lists
    - never
    - bridge
    - across
    - newlines
    - into
    - card
    - ratings
    - like
    - MC
    - 94;
    - scrub
    - all
    - 17
    - affected
    - archive
    - transcripts
    - to
    - 0/67
    - violations
    - and
    - add
    - test_dec018_symmetric_pairs_space_thousands_and_multiline_safety
    - (56/56
    - unittest) --reason Round-8
    - verification
    - on
    - a4d249e
    - confirmed
    - 55/55
    - without
    - requests
    - and
    - zero
    - chat_00059/chat_00021/Cite
    - leaks,
    - while
    - catching
    - reverse-pair
    - leaks
    - in
    - chat_00004:790
    - and
    - chat_00041:1953
    - plus
    - space-separated
    - thousands
    - in
    - chat_00045:109
    - and
    - chat_00065:250 --dossier 02-pipeline-and-qa.md

---

### `DEC-019` — Persist Complete Open Backlog (OPEN_BACKLOG_360 + Dossiers), Sync Rayeh Gay (48 Turns), and Upgrade Tools Catalog (39)

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T01:32:55+02:00` (`created`)
  - السبب/التوضيح: User explicitly instructed saving all newly discussed systems (Calculator fees, Tiered/VIP Stop-Guard pricing, GAN Self-Play, Customer 360 profiles, 5m follow-ups, Backup codes Bold check, Coin drift audit, 4-layer escalation, HITL approval buttons, 17k sharding & network meter) into open project files and updating Rayeh Gay + Tools before further discussion
  - ➕ تمت إضافة: Log missing verbatim Rayeh Gay turns 46-48 into CONVERSATION_QA.md and state/qa_history.json before any further engineering work, Record all 16 user business & AI architecture requirements explicitly as OPEN decisions/needs_clarification inside dossiers 01, 03, 04, 06 and OPEN_BACKLOG_360.md without premature closure or IDE quota-burning archive searches (assigning discount % and PC/PS/Xbox tag extraction to Doko/Shelby), Upgrade n8n-nod tool entry with all 4 official URLs (nod.n8n.io, github.com/n8n-io/nod, nod.n8n.io/docs/, blog.n8n.io/meet-nod/) and register pydantic-v2, langgraph-hitl, python-telegram-bot, and git-lfs-sharding bringing verified catalog to 39 tools
  - البنود المعتمدة في `v1`:
    - Log missing verbatim Rayeh Gay turns 46-48 into CONVERSATION_QA.md and state/qa_history.json before any further engineering work
    - Record all 16 user business & AI architecture requirements explicitly as OPEN decisions/needs_clarification inside dossiers 01, 03, 04, 06 and OPEN_BACKLOG_360.md without premature closure or IDE quota-burning archive searches (assigning discount % and PC/PS/Xbox tag extraction to Doko/Shelby)
    - Upgrade n8n-nod tool entry with all 4 official URLs (nod.n8n.io, github.com/n8n-io/nod, nod.n8n.io/docs/, blog.n8n.io/meet-nod/) and register pydantic-v2, langgraph-hitl, python-telegram-bot, and git-lfs-sharding bringing verified catalog to 39 tools

---

### `DEC-020` — Real HTTP Network Meter & Parallel Doko/Shelby Backfill Organizer

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T02:33:21+02:00` (`created`)
  - السبب/التوضيح: Enable zero-quota continuous organization of 5,229 completed text chats with accurate bandwidth telemetry
  - ➕ تمت إضافة: Build engines/net_meter.py tracking real HTTP TX/RX bytes per provider, Build engines/backfill_organizer.py running Doko and Shelby in parallel via external PowerShell without consuming IDE quota, Add scripts/start_organizer.ps1, live /status metrics, and check_status.ps1
  - البنود المعتمدة في `v1`:
    - Build engines/net_meter.py tracking real HTTP TX/RX bytes per provider
    - Build engines/backfill_organizer.py running Doko and Shelby in parallel via external PowerShell without consuming IDE quota
    - Add scripts/start_organizer.ps1, live /status metrics, and check_status.ps1

---

### `DEC-021` — Phase 5 Enterprise Suite: Dual Profiles, Manual Tiered Pricing Guard, 4-Layer GAN/HITL, Order Ops & Compact Shards

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T02:33:21+02:00` (`created`)
  - السبب/التوضيح: Full user approval ('نفذ نفذ نفذ') to execute Phase 5 systems while Doko/Shelby backfill runs in external PowerShell
  - ➕ تمت إضافة: Implement File-1 Immutable Raw + File-2 Mutable Smart Profiles and anti-fraud linkage graph (engines/profile_dual_store.py), Implement manual tiered pricing engine, Stop Guard ('ستوب رقم غلط!'), VIP toggle, and transfer fee calculator (engines/pricing_calculator.py), Implement 4-layer verification with 1-round self-review, GAN self-play, and Owner HITL queue (engines/gan_trainer.py), Implement 5-minute auto-followup timer, progressive intake + 6 dark bold backup codes check, and coin drift audit (engines/order_ops.py), Implement compact <20MB GitHub shard packer and cloud vision offload plan (engines/archive_packer.py), Update simulator, smart_sales_bot, persona_guard, settings (allow public business pricing + مساعد ذكي), catalog (41 tools), and tests/test_enterprise_suite.py (63/63 passing)
  - البنود المعتمدة في `v1`:
    - Implement File-1 Immutable Raw + File-2 Mutable Smart Profiles and anti-fraud linkage graph (engines/profile_dual_store.py)
    - Implement manual tiered pricing engine, Stop Guard ('ستوب رقم غلط!'), VIP toggle, and transfer fee calculator (engines/pricing_calculator.py)
    - Implement 4-layer verification with 1-round self-review, GAN self-play, and Owner HITL queue (engines/gan_trainer.py)
    - Implement 5-minute auto-followup timer, progressive intake + 6 dark bold backup codes check, and coin drift audit (engines/order_ops.py)
    - Implement compact <20MB GitHub shard packer and cloud vision offload plan (engines/archive_packer.py)
    - Update simulator, smart_sales_bot, persona_guard, settings (allow public business pricing + مساعد ذكي), catalog (41 tools), and tests/test_enterprise_suite.py (63/63 passing)

---

### `DEC-022` — Deep 360 Final Audit: Repair Turn 51 QA Log, Wire Persistent Customer AI Memory, Harden Stop Guard/GAN/OrderOps & Owner Telegram Controls

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T02:46:39+02:00` (`created`)
  - السبب/التوضيح: Owner requested comprehensive pre-sleep 360 final audit and gap closure without halting external Doko/Shelby organizer
  - ➕ تمت إضافة: Repair Turn 51 verbatim user text in qa_history.json and CONVERSATION_QA.md with regression guard, Wire persistent File-1/File-2 customer AI profile memory into simulator.py with cross-FTS5 lookup fix in investigate_identity_claim, Harden pricing Stop Guard (flat_mode, VIP > large, fee caps, unit note) and add Telegram /set_pricing, /hitl decide, and formatted /calc, Harden gan_trainer greeting critic, needs_paid_model trace flag, and rerun_hitl_recheck, Cap check_due_followups at 3 attempts, tighten 6-code verification, add get_order_audit_history and order-start/due/audit CLI commands, Pass 69/69 unit tests, 29/29 evals intents, 0 verify --public-repo errors, and update OPEN_BACKLOG_360 + README
  - البنود المعتمدة في `v1`:
    - Repair Turn 51 verbatim user text in qa_history.json and CONVERSATION_QA.md with regression guard
    - Wire persistent File-1/File-2 customer AI profile memory into simulator.py with cross-FTS5 lookup fix in investigate_identity_claim
    - Harden pricing Stop Guard (flat_mode, VIP > large, fee caps, unit note) and add Telegram /set_pricing, /hitl decide, and formatted /calc
    - Harden gan_trainer greeting critic, needs_paid_model trace flag, and rerun_hitl_recheck
    - Cap check_due_followups at 3 attempts, tighten 6-code verification, add get_order_audit_history and order-start/due/audit CLI commands
    - Pass 69/69 unit tests, 29/29 evals intents, 0 verify --public-repo errors, and update OPEN_BACKLOG_360 + README

---

### `DEC-023` — Create zizo/ Readable Agent Portal, Split CONVERSATION_QA Shards (<220KB), Verbatim 360 Memory & Profile Likes/VIP Controls

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T06:28:06+02:00` (`created`)
  - السبب/التوضيح: User provided https://github.com/.../blob/main/zizo/CONVERSATION_QA.md to share with external review agents and requested 100% letter-complete extraction into files and Memory
  - ➕ تمت إضافة: Create zizo/CONVERSATION_QA.md resolving 404 link and link zizo/qa_parts/*.md split shards (<220KB) for zero-truncation external agent audits, Create zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md and zizo/ZIZO_MEMORY_360.json capturing 100% of Zizo's spoken clauses (implemented + open future items), Add 10 captured micro-details to OPEN_BACKLOG_360.md and Dossiers 01 & 04 (supplier daily pitch, Google Sheet/OCR price input, screenshot 6-code intake, all 6 coin-loss causes, likes/dislikes), Add likes/dislikes fields to Smart Profile store + simulator and add update_vip_members (/vip_add, /vip_remove, vip-members CLI)
  - البنود المعتمدة في `v1`:
    - Create zizo/CONVERSATION_QA.md resolving 404 link and link zizo/qa_parts/*.md split shards (<220KB) for zero-truncation external agent audits
    - Create zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md and zizo/ZIZO_MEMORY_360.json capturing 100% of Zizo's spoken clauses (implemented + open future items)
    - Add 10 captured micro-details to OPEN_BACKLOG_360.md and Dossiers 01 & 04 (supplier daily pitch, Google Sheet/OCR price input, screenshot 6-code intake, all 6 coin-loss causes, likes/dislikes)
    - Add likes/dislikes fields to Smart Profile store + simulator and add update_vip_members (/vip_add, /vip_remove, vip-members CLI)

---

### `DEC-024` — ربط CONVERSATION__________QA.md وتحديث بوابة الوكلاء والبرومبت بالدليل ومنع الارتداد

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T06:53:17+02:00` (`created`)
  - السبب/التوضيح: تلبية طلب المالك لحفظ قالب البرومبت وتحديث البوابة ورفع كافة المستجدات إلى GitHub قبل إرسال الوكلاء
  - ➕ تمت إضافة: ربط ملف المالك المركّز zizo/CONVERSATION__________QA.md (~114 KB / 628 سطراً) في صدارة بوابة zizo/CONVERSATION_QA.md ووثيقة المتطلبات وZIZO_MEMORY_360.json, إضافة الجزء 12/12 (zizo/qa_parts/part_12_turns_55_55.md) وتوثيق الجولة #55 حرفياً في CONVERSATION_QA.md, حفظ قالب evidence-audit-anti-regression-prompt وقاعدة الفحص بالدليل ومنع الارتداد في /prompt-cowboy, التحقق الكامل بالدليل على الكومِت والرفع على main قبل إرسال المراجعة للوكلاء
  - البنود المعتمدة في `v1`:
    - ربط ملف المالك المركّز zizo/CONVERSATION__________QA.md (~114 KB / 628 سطراً) في صدارة بوابة zizo/CONVERSATION_QA.md ووثيقة المتطلبات وZIZO_MEMORY_360.json
    - إضافة الجزء 12/12 (zizo/qa_parts/part_12_turns_55_55.md) وتوثيق الجولة #55 حرفياً في CONVERSATION_QA.md
    - حفظ قالب evidence-audit-anti-regression-prompt وقاعدة الفحص بالدليل ومنع الارتداد في /prompt-cowboy
    - التحقق الكامل بالدليل على الكومِت والرفع على main قبل إرسال المراجعة للوكلاء

---

### `DEC-025` — تقفيل ثغرات مراجعة ca53f98 (P0/P1/P2) وتثبيت تأجيل الصور واللوجن الخارجي لما بعد دخول السوق

- **الإصدار `v1`** [✅ فعّال حالياً] — `2026-12-05T09:19:10+02:00` (`created`)
  - السبب/التوضيح: تطبيق التعديلات الجوهرية المؤكدة بالدليل من المراجعات مع الالتزام الصارم بحدود المالك للصور وبساطة البوت
  - ➕ تمت إضافة: قفل تسريب الرقم القومي كـ هاتف وإضافة بصمة SHA-256 وفحص source_meta وarchive/profiles وshards في profile_dual_store.py وpublic_repo_sanitizer.py, فصل اتجاه buy_coins مقابل sell_coins وحقن التسعير في برومبت الـ LLM الحي داخل simulator.py، وفصل active_live_bot_rules لعدم طمس إيصالات العملاء بالبوت الحي, تشديد Stop-Guard (نقص الصفر/شرائح فارغة/flat vip/وسيلة دفع مجهولة/ربع مليون ومليون ونص) وإصلاح /calc وfee_* وربط /hitl راجع تاني مع إضافة اختبارات DEC-025 في test_enterprise_suite.py, إصلاح تطبيع المسافات بـ persona_guard وكونسول/الأرقام والـ FTS5 بـ gan_trainer وDRY-RUN بـ backfill_organizer وiter_lines بـ net_meter وحذف الدالة الميتة بـ archive_packer واستثناء !.env.example, إبقاء الصور واللوجن الخارجي لسيستم التاجر مؤجلين بدون تعقيد البوت الآن بقرار المالك في الجولة #57، وإضافة 7 أدوات OSS لكتالوج الأدوات
  - البنود المعتمدة في `v1`:
    - قفل تسريب الرقم القومي كـ هاتف وإضافة بصمة SHA-256 وفحص source_meta وarchive/profiles وshards في profile_dual_store.py وpublic_repo_sanitizer.py
    - فصل اتجاه buy_coins مقابل sell_coins وحقن التسعير في برومبت الـ LLM الحي داخل simulator.py، وفصل active_live_bot_rules لعدم طمس إيصالات العملاء بالبوت الحي
    - تشديد Stop-Guard (نقص الصفر/شرائح فارغة/flat vip/وسيلة دفع مجهولة/ربع مليون ومليون ونص) وإصلاح /calc وfee_* وربط /hitl راجع تاني مع إضافة اختبارات DEC-025 في test_enterprise_suite.py
    - إصلاح تطبيع المسافات بـ persona_guard وكونسول/الأرقام والـ FTS5 بـ gan_trainer وDRY-RUN بـ backfill_organizer وiter_lines بـ net_meter وحذف الدالة الميتة بـ archive_packer واستثناء !.env.example
    - إبقاء الصور واللوجن الخارجي لسيستم التاجر مؤجلين بدون تعقيد البوت الآن بقرار المالك في الجولة #57، وإضافة 7 أدوات OSS لكتالوج الأدوات

---

### `DEC-026` — تقفيل مراجعات 7bc97e1 وقرارات المالك بدون قص وتثبيت خطة القوالب المعزولة DEC-027

- **الإصدار `v1`** [📦 نسخة تاريخية (باك أب)] — `2026-12-05T11:14:17+02:00` (`created`)
  - السبب/التوضيح: الالتزام الدقيق بجميع ملاحظات ومكتشفات مراجعة 7bc97e1 وأمر المالك بالتنفيذ والالتزام بعدم تخطي أي محادثة أو قص 400 رسالة وشرح جدوى وأضرار وتوقيت الأدوات.
  - ➕ تمت إضافة: مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#64 بما فيها ذيل Gist الكامل)، مع مرونة atomic_write_text على ويندوز ضد أقفال PermissionError., استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md (145+ سطر) وتقييد أداتَي AUTO_START/END في engines/tools_audit.py بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 56 أداة بتحديد موعد وظروف وأضرار ومميزات كل أداة مستقبلية دون تثبيت فوري., حل عطل Race Condition في backfill_organizer.py بالتوزيع التبادلي الحتمي Round-Robin + Condition، واستخدام json_extract وisinstance(meta, dict)، ومراقب التوقف الطويل لتيليجرام (> 30m) مع الإبقاء التام على جميع المحادثات ولو قصيرة («السلام عليكم»)., إلغاء حد 400 رسالة في profile_dual_store.py لصالح Pagination كامل حتى سقف 5 MB، وتطهير likes/dislikes/preferences/nicknames وsmart/*.md وidentity_index.json مع دعم الأرقام العربية الهندية., إضافة config/dialect_glossary.json (كم/كام، 1M، 1.5M، 3.25M، الكسور، وطمأنة السحب الودودة)، وتفعيل حارس ما بعد الـ LLM الحتمي، وتسعير الاتجاهين لـ price_inquiry، وتوجيه Telda/Etisalat/Orange لـ other_wallets، ورفض fee_paypal، وإصلاح /hitl راجع تاني + مرآة وعليكم السلام، وpytest.ini لتجنب تصادم الجذر., تثبيت خطة DEC-027 للمرحلة القادمة: مصنع القوالب المعزولة لكل Model (مجلد مقفول وقاعدة model_brain.db مستقلة وقالب كاشير/تجارة/موردين/استيراد شامل بدون تداخل بين الموديلات).
  - البنود المعتمدة في `v1`:
    - مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#64 بما فيها ذيل Gist الكامل)، مع مرونة atomic_write_text على ويندوز ضد أقفال PermissionError.
    - استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md (145+ سطر) وتقييد أداتَي AUTO_START/END في engines/tools_audit.py بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 56 أداة بتحديد موعد وظروف وأضرار ومميزات كل أداة مستقبلية دون تثبيت فوري.
    - حل عطل Race Condition في backfill_organizer.py بالتوزيع التبادلي الحتمي Round-Robin + Condition، واستخدام json_extract وisinstance(meta, dict)، ومراقب التوقف الطويل لتيليجرام (> 30m) مع الإبقاء التام على جميع المحادثات ولو قصيرة («السلام عليكم»).
    - إلغاء حد 400 رسالة في profile_dual_store.py لصالح Pagination كامل حتى سقف 5 MB، وتطهير likes/dislikes/preferences/nicknames وsmart/*.md وidentity_index.json مع دعم الأرقام العربية الهندية.
    - إضافة config/dialect_glossary.json (كم/كام، 1M، 1.5M، 3.25M، الكسور، وطمأنة السحب الودودة)، وتفعيل حارس ما بعد الـ LLM الحتمي، وتسعير الاتجاهين لـ price_inquiry، وتوجيه Telda/Etisalat/Orange لـ other_wallets، ورفض fee_paypal، وإصلاح /hitl راجع تاني + مرآة وعليكم السلام، وpytest.ini لتجنب تصادم الجذر.
    - تثبيت خطة DEC-027 للمرحلة القادمة: مصنع القوالب المعزولة لكل Model (مجلد مقفول وقاعدة model_brain.db مستقلة وقالب كاشير/تجارة/موردين/استيراد شامل بدون تداخل بين الموديلات).
- **الإصدار `v2`** [✅ فعّال حالياً] — `2026-12-05T12:51:17+02:00` (`revised`)
  - السبب/التوضيح: تنفيذ البوابة التمهيدية T27-00 وإغلاق كافة ثغرات مراجعة 6657230 وتنقيح خطة DEC-027 v2 مع بقاء كود 027 مجمّداً للموافقة
  - ➕ تمت إضافة: مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#66 شاملاً ذيلي Gist a969c60a و9ab31582)., استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md وتقييد أداتَي AUTO_START/END بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 59 أداة (بإضافة lightrag/salesgpt/dspy كأهداف/مراجع فقط دون تثبيت)., إصلاح backfill_organizer.py بـ Round-Robin + Condition + work-stealing + قفل failed_by تحت state_cond + exponential backoff + jitter + json_extract + مراقب التوقف الطويل لتيليجرام (> 30m) + عدم تخطي أي محادثة ولو قصيرة., إلغاء حد 400 رسالة في profile_dual_store.py لصالح ترقيم الرسائل والمحادثات (start_seq_after/sync_all/merged_lids_json) بسقف 5 MB وتطهير likes/dislikes/preferences من PII ودعم صيغ الرقم القومي 7-7/4-4-6/8-6 والأرقام العربية الهندية وتوليد privacy_salt محلياً., ربط config/dialect_glossary.json فعلياً وقت التشغيل عبر load_dialect_glossary (mtime cache)، وترجيح أحدث رسالة في extract_order_slots (prefer_latest=True) ورفض PayPal صراحةً، وإغلاق ثغرات _llm_reply_respects_pricing الأربعة بمنطق Fail-Closed وall(...) و950 ج وخصم %، وتشديد persona_guard.py وتمرير ملاحظة /hitl راجع تاني., تثبيت وتنقيح خطة DEC-027 المنقّحة v2 في DEC-027_PROPOSED_PLAN.md (مجمّدة التنفيذ لأمر المالك — Gold Set + Lean Python Sales FSM + Guardrail + Per-Model Workspace + Derived Hybrid RAG/Bitemporal SQLite بدون NeMo/Graphiti/LightRAG/LangChain bloat).
  - ➖ تم استبعاد: مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#64 بما فيها ذيل Gist الكامل)، مع مرونة atomic_write_text على ويندوز ضد أقفال PermissionError., استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md (145+ سطر) وتقييد أداتَي AUTO_START/END في engines/tools_audit.py بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 56 أداة بتحديد موعد وظروف وأضرار ومميزات كل أداة مستقبلية دون تثبيت فوري., حل عطل Race Condition في backfill_organizer.py بالتوزيع التبادلي الحتمي Round-Robin + Condition، واستخدام json_extract وisinstance(meta, dict)، ومراقب التوقف الطويل لتيليجرام (> 30m) مع الإبقاء التام على جميع المحادثات ولو قصيرة («السلام عليكم»)., إلغاء حد 400 رسالة في profile_dual_store.py لصالح Pagination كامل حتى سقف 5 MB، وتطهير likes/dislikes/preferences/nicknames وsmart/*.md وidentity_index.json مع دعم الأرقام العربية الهندية., إضافة config/dialect_glossary.json (كم/كام، 1M، 1.5M، 3.25M، الكسور، وطمأنة السحب الودودة)، وتفعيل حارس ما بعد الـ LLM الحتمي، وتسعير الاتجاهين لـ price_inquiry، وتوجيه Telda/Etisalat/Orange لـ other_wallets، ورفض fee_paypal، وإصلاح /hitl راجع تاني + مرآة وعليكم السلام، وpytest.ini لتجنب تصادم الجذر., تثبيت خطة DEC-027 للمرحلة القادمة: مصنع القوالب المعزولة لكل Model (مجلد مقفول وقاعدة model_brain.db مستقلة وقالب كاشير/تجارة/موردين/استيراد شامل بدون تداخل بين الموديلات).
  - البنود المعتمدة في `v2`:
    - مزامنة سجل رايح جاي كاملاً (CONVERSATION_QA.md وzizo/qa_parts/ حتى الجولات #57-#66 شاملاً ذيلي Gist a969c60a و9ab31582).
    - استرجاع الشرح المفقود في TOOLS_AUDIT_AND_TARGETS.md وتقييد أداتَي AUTO_START/END بسطر مستقل وحارس تقليص، وتوسيع الكتالوج لـ 59 أداة (بإضافة lightrag/salesgpt/dspy كأهداف/مراجع فقط دون تثبيت).
    - إصلاح backfill_organizer.py بـ Round-Robin + Condition + work-stealing + قفل failed_by تحت state_cond + exponential backoff + jitter + json_extract + مراقب التوقف الطويل لتيليجرام (> 30m) + عدم تخطي أي محادثة ولو قصيرة.
    - إلغاء حد 400 رسالة في profile_dual_store.py لصالح ترقيم الرسائل والمحادثات (start_seq_after/sync_all/merged_lids_json) بسقف 5 MB وتطهير likes/dislikes/preferences من PII ودعم صيغ الرقم القومي 7-7/4-4-6/8-6 والأرقام العربية الهندية وتوليد privacy_salt محلياً.
    - ربط config/dialect_glossary.json فعلياً وقت التشغيل عبر load_dialect_glossary (mtime cache)، وترجيح أحدث رسالة في extract_order_slots (prefer_latest=True) ورفض PayPal صراحةً، وإغلاق ثغرات _llm_reply_respects_pricing الأربعة بمنطق Fail-Closed وall(...) و950 ج وخصم %، وتشديد persona_guard.py وتمرير ملاحظة /hitl راجع تاني.
    - تثبيت وتنقيح خطة DEC-027 المنقّحة v2 في DEC-027_PROPOSED_PLAN.md (مجمّدة التنفيذ لأمر المالك — Gold Set + Lean Python Sales FSM + Guardrail + Per-Model Workspace + Derived Hybrid RAG/Bitemporal SQLite بدون NeMo/Graphiti/LightRAG/LangChain bloat).

---
