# كتالوج الأدوات والمشاريع المرجعية (`TOOLS_AND_REFERENCES`)

> **القاعدة:** يتم تحديث هذا الدليل من نتائج البحث الفعلية في `GitHub` و`Reddit` و`Hacker News` والوثائق الرسمية — مجاني، مفتوح المصدر، ومدفوع (للمقارنة وبناء البديل).
> إجمالي الأدوات والمشاريع المسجلة: **30** | آخر تحديث: `2026-12-03T23:20:23+02:00`

---

## 📂 وكلاء شخصيون بمساحة عمل (مرجع Nod وبدائله)

- **`n8n-nod` — n8n Nod** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Hacker News`)
  - الرابط: https://github.com/n8n-io/nod
  - الفائدة في مشروعنا: المرجع المعماري الأساسي: عزل البيانات غير الموثوقة (untrusted.ts) + ذاكرة الـ 5 خانات بالاقتباس وتدرج الثقة (memory.ts) + المهارات المتعلمة ذاتية التعطيل (learned-skills.ts) + قفل الدور fence_token + تصفية قدرات المزودين والـ Circuit Breaker (models.ts) + حارس الحدود المعمارية (check-architecture).
  - هل نقدر نسحبه / نقلده؟: تم تطبيق 6 أنماط كاملة في engines/entity_memory.py وengines/vision_router.py وengines/chat_organizer.py وtelegram_bot/simulator.py وguards/integrity_guard.py بـ 0 Docker/WSL.
  - تحذير/قيد: التطبيق الكامل لـ Nod يستهلك 3-6GB RAM (Docker/WSL2) ولا يربط بموديل <64K سياق؛ لذلك أخذنا هندسته كاملة في Python بدون تنزيله.
- **`sim-studio` — Sim Studio** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/simstudioai/sim
  - الفائدة في مشروعنا: منصة بناء سير عمل وكلاء محلية تدعم Telegram وWhatsApp وموديلات محلية/مخصصة.
  - هل نقدر نسحبه / نقلده؟: يمكن استنساخها ومراقبة كيف تربط قنوات المراسلة بالوكلاء.
- **`activepieces` — Activepieces** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / HN`)
  - الرابط: https://github.com/activepieces/activepieces
  - الفائدة في مشروعنا: بديل مفتوح المصدر بالكامل لـ n8n بترخيص MIT لبناء أتمتة وربط webhooks.
  - هل نقدر نسحبه / نقلده؟: مناسب لو احتجنا واجهة بصرية مجانية بلا قيود ترخيص تجارية.
- **`windmill` — Windmill** (`مفتوح المصدر (AGPLv3)` | المصدر: `GitHub / Hacker News`)
  - الرابط: https://github.com/windmill-labs/windmill
  - الفائدة في مشروعنا: منصة تشغيل سكريبتات Python/TS مع إدارة حالة وموافقات بشرية ومراقبة.
  - هل نقدر نسحبه / نقلده؟: نستفيد من نمط إدارة المهام والموافقات عند تصعيد القرارات.
- **`happycapy` — Happycapy** (`مفتوح / بيئة عمل` | المصدر: `Web / AI Community`)
  - الرابط: https://happycapy.ai
  - الفائدة في مشروعنا: يعتمد على ملفات Markdown دائمة (SOUL.md / MEMORY.md) بدل الكتل الجامدة.
  - هل نقدر نسحبه / نقلده؟: يشبه مباشرة نظام الدوسيهات وAGENTS.md الذي بنيناه.

---

## 📂 استخراج وفك تشفير محادثات واتساب للآلاف

- **`whatsapp-chat-exporter` — WhatsApp-Chat-Exporter (KnugiHK)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/KnugiHK/WhatsApp-Chat-Exporter
  - الفائدة في مشروعنا: أقوى أداة Python مفتوحة المصدر تفك crypt12/14/15 مع wa.db وتصدر الآلاف لـ JSON وHTML.
  - هل نقدر نسحبه / نقلده؟: نقدر نسحب كودها أو نستخدمها مباشرة فوق النسخة المسحوبة أوفلاين، ونستخرج كل شات وفويس وصورة بالترتيب.
  - تحذير/قيد: تجنب أي أداة تعتمد على محاكاة WhatsApp Web غير الرسمية (Baileys / whatsapp-web.js) لأنها تعرض الرقم للحظر.
- **`wa-crypt-tools` — wa-crypt-tools (ElDavoo)** (`مفتوح المصدر (GPL-3.0)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/ElDavoo/wa-crypt-tools
  - الفائدة في مشروعنا: تفك تشفير msgstore.db.crypt15 بمفتاح 64-digit key لقاعدة SQLite صافية msgstore.db.
  - هل نقدر نسحبه / نقلده؟: نستعملها أوفلاين 100% بعد سحب النسخة الرسمية عبر ADB (0% خطر حظر).
- **`whapa` — WHAPA (WhatsApp Parser)** (`مفتوح المصدر (GPL-3.0)` | المصدر: `GitHub`)
  - الرابط: https://github.com/B16f00t/whapa
  - الفائدة في مشروعنا: مجموعة سكريبتات تحليل جنائي شاملة لـ msgstore.db واستخراج الإحصائيات والوسائط.
  - هل نقدر نسحبه / نقلده؟: نسحب منها أفكار استعلامات SQLite لربط رسائل المجموعات والأفراد والوسائط.
- **`cryptx-extractor` — CryptX / whatsapp-db-extractor** (`مفتوح المصدر` | المصدر: `GitHub`)
  - الرابط: https://github.com/topcatai/whatsapp-db-extractor
  - الفائدة في مشروعنا: تطبيق سطح مكتب أوفلاين يفك crypt15 بمفتاح 64 خانة ويصدر لملفات CSV وجداول.
  - هل نقدر نسحبه / نقلده؟: بديل واجهة رسومية جاهز لو احتجنا تصدير سريع لـ CSV.
- **`paid-extractors-benchmark` — iCareFone / Dr.Fone / MobileTrans / Elcomsoft** (`مدفوعة (مغلقة المصدر)` | المصدر: `تجاري / السوق`)
  - الرابط: https://www.elcomsoft.com
  - الفائدة في مشروعنا: أدوات مدفوعة تقدم واجهة عرض مريحة وتصدير HTML/PDF/CSV مع دمج الميديا.
  - هل نقدر نسحبه / نقلده؟: نقلد مميزات العرض والتصفية وربط الفويسات بالصور داخل واجهتنا فوق msgstore.db مجاناً بدون شراء أو كسر حماية.
- **`silero-vad` — Silero VAD** (`مفتوح المصدر (MIT)` | المصدر: `GitHub`)
  - الرابط: https://github.com/snakers4/silero-vad
  - الفائدة في مشروعنا: اكتشاف الصوت الحقيقي vs الصمت في الفويسات لتوفير الكوتة قبل إرسالها لـ Gemini.
  - هل نقدر نسحبه / نقلده؟: مرشح اختياري لتسريع معالجة 12,834 فويس .opus عند بدء التشغيل الفعلي.
  - تحذير/قيد: يتطلب torch/onnx محلي لو استُخدم بالوضع الثقيل.
- **`whatsapp-msgstore-viewer` — WhatsApp Msgstore Viewer (absadiki)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/absadiki/whatsapp-msgstore-viewer
  - الفائدة في مشروعنا: عارض محلي أوفلاين لقواعد msgstore.db وملفات crypt14/15 لمعاينة الشاتات والميديا بدون حظر.
  - هل نقدر نسحبه / نقلده؟: أداة فحص بصرية أوفلاين عند الحاجة لمراجعة أي محادثة خام بجانب تقارير archive/transcripts.
  - تحذير/قيد: للمعاينة فقط؛ التصنيف والذكاء الاصطناعي يتم عبر محركات مشروعنا.
- **`onnxruntime` — ONNX Runtime** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/microsoft/onnxruntime
  - الفائدة في مشروعنا: يشغّل نموذج silero_vad.onnx عبر Python 3.12 subprocess (py -3.12) لأن حزمة onnxruntime لا تملك عجلة wheel متاحة على Python 3.15.
  - هل نقدر نسحبه / نقلده؟: مثبتة (1.32.0) في بيئة Python 3.12 ويتم استدعاؤها معزولة بوضع fail-open من bridge_worker.py (Python 3.15).
  - تحذير/قيد: عدم توفر wheel لـ cp315 يحتم عزله في subprocess Python 3.12 دون نقل العامل الرئيسي عن Python 3.15.
- **`imageio-ffmpeg` — imageio-ffmpeg** (`مفتوح المصدر (BSD-2-Clause)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/imageio/imageio-ffmpeg
  - الفائدة في مشروعنا: يوفر ملف ffmpeg التنفيذي لفك ترميز فويسات .opus إلى 16kHz PCM في الذاكرة داخل subprocess Python 3.12 لـ vad_gate.py.
  - هل نقدر نسحبه / نقلده؟: مثبتة (0.6.0) في Python 3.12 بجانب onnxruntime 1.32.0 و numpy 2.5.4.
  - تحذير/قيد: يعمل حصرياً داخل المسار المعزول Python 3.12 لتجنب تعارض اعتماديات Python 3.15.

---

## 📂 الذاكرة والسياق وتحليل الشاتات والـ CRM

- **`mem0` — Mem0** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/mem0ai/mem0
  - الفائدة في مشروعنا: استخراج حقائق وتفضيلات العملاء تلقائياً من تاريخ المحادثات لبناء بروفايل لكل عميل.
  - هل نقدر نسحبه / نقلده؟: نأخذ منه فكرة استخلاص الحقائق وتحديث بروفايل كل ID.
- **`graphiti` — Graphiti (Zep)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/getzep/graphiti
  - الفائدة في مشروعنا: رسوم معرفية زمنية (Bi-temporal) تتبع تغير الأسعار وحالة العميل بمرور الوقت.
  - هل نقدر نسحبه / نقلده؟: مثالي لتتبع تغير أسعار الكوينز والاتفاقات لكل عميل وتاجر عبر الشهور.
- **`cognee` — Cognee** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub`)
  - الرابط: https://github.com/topoteretes/cognee
  - الفائدة في مشروعنا: بناء GraphRAG محلي يربط المحادثات والوثائق مع دعم MCP.
  - هل نقدر نسحبه / نقلده؟: مرجع ممتاز لربط آلاف الشاتات المفرغة بقاعدة معرفة قابلة للبحث.
- **`letta` — Letta (MemGPT سابقاً)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / HN`)
  - الرابط: https://github.com/letta-ai/letta
  - الفائدة في مشروعنا: يقسم الذاكرة إلى Core Memory وArchival Memory لاستيعاب آلاف الجلسات.
  - هل نقدر نسحبه / نقلده؟: نطبق نفس الفصل بين ملخص الكيان النشط وأرشيف محادثاته الكامل.
- **`chatwoot` — Chatwoot** (`مفتوح المصدر (AGPL-3.0)` | المصدر: `GitHub`)
  - الرابط: https://github.com/chatwoot/chatwoot
  - الفائدة في مشروعنا: منصة CRM مفتوحة المصدر لإدارة المحادثات والملاحظات وتقييم الردود.
  - هل نقدر نسحبه / نقلده؟: نستخدمه كمرجع لتصميم مراجعة الردود والعلامات عبر API الرسمي فقط (تجنب الجسور غير الرسمية المسببة للحظر).
  - تحذير/قيد: تجنب أي أداة تعتمد على محاكاة WhatsApp Web غير الرسمية (Baileys / whatsapp-web.js) لأنها تعرض الرقم للحظر.
- **`langmem` — LangMem** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / LangChain`)
  - الرابط: https://github.com/langchain-ai/langmem
  - الفائدة في مشروعنا: ضغط الذاكرة الدلالية وتحديث حقائق المحادثات الطويلة تلقائياً.
  - هل نقدر نسحبه / نقلده؟: مطبقة في engines/memory_compactor.py لحذف السلامات المتكررة والاحتفاظ بالخام والمضغوط.
  - تحذير/قيد: تحويل القواعد لـ Python محلي يمنع اعتماد مكتبات خارجية ثقيلة.
- **`paid-crm-memory-benchmarks` — Respond.io / WATI / TeleMessage / Zep / Deepgram** (`مدفوعة (مغلقة / اشتراكات شهرية)` | المصدر: `Reddit / Hacker News / السوق`)
  - الرابط: https://respond.io
  - الفائدة في مشروعنا: منافسون تجاريون لـ CRM واتساب الرسمي، الأرشفة القانونية، الذاكرة الزمنية (Zep/Mem0 Cloud)، وتفريغ الصوت بالـ VAD (Deepgram/AssemblyAI).
  - هل نقدر نسحبه / نقلده؟: نحاكي مزاياهم مجاناً ومحلياً عبر smart_sales_bot.py وFTS5 وchat_organizer.py وSilero VAD مستقبلاً بـ 0 اشتراك.
  - تحذير/قيد: اشتراكات عالية وتكلفة بالدقيقة؛ مشروعنا يغنينا عنها بالكامل.

---

## 📂 محركات اتخاذ القرار المزدوجة (Dual-Judge)

- **`gemini-decision-1` — Google Gemini Decision 1 (Decisions API)** (`مجاني / حصة AI Studio` | المصدر: `Google DeepMind Docs`)
  - الرابط: https://ai.google.dev
  - الفائدة في مشروعنا: موديل متخصص بدون Output Tokens يقيّم حتى 1000 سؤال (noul / choice / score) على نص وصور وصوت باحتمالات معايرة.
  - هل نقدر نسحبه / نقلده؟: القاضي الأول في engines/decision_arbiter.py.
- **`jev-ai-pro` — Jev AI (jev-ai.pro المحلي)** (`مجاني بحساباتك (16 حساب / 278 كريدت جاهزة)` | المصدر: `محلي على جهازك`)
  - الرابط: https://jev-ai.pro
  - الفائدة في مشروعنا: محرك قرارات مهيكل (noul / choice / score) بدعم صور (clef-flash) وصوت (clef-omni) وبحث ويب حي.
  - هل نقدر نسحبه / نقلده؟: القاضي الثاني في engines/decision_arbiter.py لمطابقة القرارات مع Gemini Decision 1.

---

## 📂 أتمتة الطوابير والذاكرة المدمجة

- **`litequeue` — LiteQueue** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/litements/litequeue
  - الفائدة في مشروعنا: طوابير مهام دائمة مدمجة فوق SQLite WAL بدون خادم إضافي.
  - هل نقدر نسحبه / نقلده؟: مطبقة روحياً وفنياً في table طابوري text_queue وmedia_queue بـ state/pipeline.db.
  - تحذير/قيد: مناسب لأحجام 20 ألف شات؛ يحتاج ترحيلاً لو زاد التوازي لمئات الخوادم.
- **`prefect` — Prefect** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Docs`)
  - الرابط: https://github.com/PrefectHQ/prefect
  - الفائدة في مشروعنا: مراقبة تدفقات بايثون وإدارة المحاولات وحفظ الحالات عند التوقف.
  - هل نقدر نسحبه / نقلده؟: استلهمنا منها منطق Checkpointing واستئناف الدفعات دون إعادة الحساب.
  - تحذير/قيد: تشغيل الخادم الكامل ثقيل مقارنة بـ SQLite محلي.
- **`dbos-transact` — DBOS Transact** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Docs`)
  - الرابط: https://github.com/dbos-inc/dbos-transact-py
  - الفائدة في مشروعنا: خطوات متينة (Durable Execution) تستأنف من نفس الخطوة بعد الانقطاع.
  - هل نقدر نسحبه / نقلده؟: مرجع بوابة Gate 3 (checkpoint_arbiter_guard) لاستئناف التوقف عند نفاد الكوتة.
  - تحذير/قيد: يعتمد أساساً على Postgres في النسخة الموزعة.
- **`hatchet` — Hatchet** (`مفتوح المصدر (MIT)` | المصدر: `GitHub`)
  - الرابط: https://github.com/hatchet-dev/hatchet
  - الفائدة في مشروعنا: محرك توزيع طوابير متوازي يدعم حدود السرعة Rate-Limit Per Worker.
  - هل نقدر نسحبه / نقلده؟: مرجع هندسي لتنسيق Rate-Limit وتوزيع مفاتيح Gemini لاحقاً.
  - تحذير/قيد: يتطلب تشغيل خادم لو استُخدم مباشرة بدل التنفيذ المحلي.

---

## 📂 واجهة Git في التيرمينال ومراقبة التعديلات (Terminal TUIs)

- **`lazygit` — LazyGit (JesseDuffield)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Reddit / Hacker News`)
  - الرابط: https://github.com/jesseduffield/lazygit
  - الفائدة في مشروعنا: واجهة TUI تفاعلية في التيرمينال لاستعراض فروق تفريغات archive/transcripts وglossary.json وعمل stage/squash وحل merge conflicts بسرعة بدون IDE تقيل.
  - هل نقدر نسحبه / نقلده؟: يثبت بأمر winget install JesseDuffield.lazygit ويشتغل بكتابة lazygit في مجلد المشروع؛ يكمل معمارية التشغيل الخارجي 0% كوتة IDE.
  - تحذير/قيد: لا يعالج محادثات واتساب؛ أداة Git بصرية فقط في التيرمينال.
- **`gitui` — GitUI (extrawurst)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Reddit / Hacker News`)
  - الرابط: https://github.com/extrawurst/gitui
  - الفائدة في مشروعنا: بديل LazyGit بلغة Rust بأداء لحظي واستهلاك رام منخفض جداً في الريبوهات الكبيرة اللي فيها آلاف ملفات التفريغ.
  - هل نقدر نسحبه / نقلده؟: خيار بديل خفيف بالكامل في التيرمينال (winget / release binary) لو كبر عدد ملفات archive/transcripts لآلاف.
  - تحذير/قيد: اعتماد أكبر على اختصارات الكيبورد بدون بعض تكاملات GitHub الجاهزة في LazyGit.
- **`textual-tui` — Textual (Textualize)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Hacker News`)
  - الرابط: https://github.com/Textualize/textual
  - الفائدة في مشروعنا: مكتبة Python TUI لبناء لوحة مراقبة حية لـ infinite_worker.py وpipeline.db (عداد الفويسات والصور والشاتات) داخل التيرمينال.
  - هل نقدر نسحبه / نقلده؟: نقدر نركب فوقها شاشة متابعة حية في التيرمينال لو زيزو حابب لوحة تفاعلية بدل لوجات النص العادية.
  - تحذير/قيد: مكتبة اختيارية؛ السكربتات الحالية بتشتغل بـ Python القياسي بدون dependencies إضافية.

---
