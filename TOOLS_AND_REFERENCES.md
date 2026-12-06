# كتالوج الأدوات والمشاريع المرجعية (`TOOLS_AND_REFERENCES`)

> **القاعدة:** يتم تحديث هذا الدليل من نتائج البحث الفعلية في `GitHub` و`Reddit` و`Hacker News` والوثائق الرسمية — مجاني، مفتوح المصدر، ومدفوع (للمقارنة وبناء البديل).
> إجمالي الأدوات والمشاريع المسجلة: **71** | آخر تحديث: `2026-12-06T09:00:27+02:00`

---

## 📂 وكلاء شخصيون بمساحة عمل (مرجع Nod وبدائله)

- **`n8n-nod` — n8n Nod** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs / Blog / HN`)
  - الرابط: https://github.com/n8n-io/nod
  - الفائدة في مشروعنا: المرجع المعماري الأساسي: عزل البيانات غير الموثوقة (untrusted.ts) + ذاكرة الـ 5 خانات بالاقتباس وتدرج الثقة (memory.ts) + المهارات المتعلمة ذاتية التعطيل + قفل الدور + طابور موافقات المالك HITL (pg-boss) + فصل جلسة المنسق عن مهام العامل.
  - هل نقدر نسحبه / نقلده؟: تم تطبيق 6 أنماط كاملة في Python وتُستكمل معمارية HITL وبروفايل الذاكرة الدائمة من الروابط الرسمية الأربع.
  - تحذير/قيد: يقتصر استخراج الذاكرة في Nod على رسائل المالك فقط بسقف 256 KiB قبل أرشفة الأقدم ولا يتعلم من ردوده.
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
  - الفائدة في مشروعنا: تحليل جنائي لـ msgstore.db + wa.db (مواكب لإصدار v2.00) عبر استعلامات قراءة فقط Read-Only مع استبعاد whamerge.py نهائياً.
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
  - الفائدة في مشروعنا: بوابة Silero VAD فائقة السرعة عبر دايمون Python 3.12 دائم (cold ~306ms / warm ~33.2ms لملف .opus) مع فحص SHA-256 لنموذج ONNX ومنع تحميل PyTorch.
  - هل نقدر نسحبه / نقلده؟: مطبقة فعلاً في voice_transcriber/vad_gate.py + bridge_worker.py بوضع fail-open آمن وتشغّل من بايثون 3.15.
  - تحذير/قيد: نموذج v6.3 يتطلب مراجعة فروق الحساسية (#472/#486)؛ البوابة الحالية v5/v6 محمية ببصمة SHA-256 وإذا فشل فك التشفير تمرر fail-open.
- **`whatsapp-msgstore-viewer` — WhatsApp Msgstore Viewer (absadiki)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/absadiki/whatsapp-msgstore-viewer
  - الفائدة في مشروعنا: عارض محلي أوفلاين لقواعد msgstore.db وملفات crypt14/15 لمعاينة الشاتات والميديا بدون حظر.
  - هل نقدر نسحبه / نقلده؟: أداة فحص بصرية أوفلاين عند الحاجة لمراجعة أي محادثة خام بجانب تقارير archive/transcripts.
  - تحذير/قيد: للمعاينة فقط؛ التصنيف والذكاء الاصطناعي يتم عبر محركات مشروعنا.
- **`onnxruntime` — ONNX Runtime** (`مفتوح المصدر (MIT)` | المصدر: `Official Docs / PyPI`)
  - الرابط: https://onnxruntime.ai
  - الفائدة في مشروعنا: محرك الاستدلال لصوتيات Silero VAD على Python 3.12 (1.32.0) عبر دايمون stdio معزول لغياب wheel الرسمي لـ Python 3.15 (cp315).
  - هل نقدر نسحبه / نقلده؟: مثبتة (1.32.0) في بيئة Python 3.12 ويتم استدعاؤها معزولة بوضع fail-open من bridge_worker.py (Python 3.15).
  - تحذير/قيد: عدم توفر wheel لـ cp315 يحتم عزله في subprocess Python 3.12 دون نقل العامل الرئيسي عن Python 3.15.
- **`imageio-ffmpeg` — imageio-ffmpeg** (`مفتوح المصدر (BSD-2-Clause)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/imageio/imageio-ffmpeg
  - الفائدة في مشروعنا: يوفر ملف ffmpeg التنفيذي لفك ترميز فويسات .opus إلى 16kHz PCM في الذاكرة داخل subprocess Python 3.12 لـ vad_gate.py.
  - هل نقدر نسحبه / نقلده؟: مثبتة (0.6.0) في Python 3.12 بجانب onnxruntime 1.32.0 و numpy 2.5.4.
  - تحذير/قيد: يعمل حصرياً داخل المسار المعزول Python 3.12 لتجنب تعارض اعتماديات Python 3.15.
- **`ten-vad` — TEN VAD (TEN Framework)** (`مفتوح المصدر (Apache-2.0 مع شروط تجارية إضافية)` | المصدر: `GitHub`)
  - الرابط: https://github.com/TEN-framework/ten-vad
  - الفائدة في مشروعنا: كاشف نشاط صوتي فائق السرعة عبر ONNX قابل للمقارنة والقياس لاحقاً مع Silero VAD على الفويسات المصرية القصيرة.
  - هل نقدر نسحبه / نقلده؟: مرجع قياس وتوسع مستقبلية بجانب silero-vad دون استبداله حالياً.
  - تحذير/قيد: يحتاج اختبار عينة صوتية عربية مصرية قبل أي استبدال لـ Silero VAD، مع مراجعة الشروط التجارية الإضافية الخاصة بالمستودع مقارنةً برخصة MIT الصافية في Silero VAD.
- **`sherpa-onnx` — k2-fsa / sherpa-onnx** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub`)
  - الرابط: https://github.com/k2-fsa/sherpa-onnx
  - الفائدة في مشروعنا: حزمة معالجة صوتية أوفلاين متكاملة مبنية على onnxruntime (VAD / فصل متحدثين / تمييز لغة) بدون PyTorch — مع الاستمرار على Gemini للتفريغ.
  - هل نقدر نسحبه / نقلده؟: مستهدفة مستقبلية لفصل المتحدثين (Diarization) أو تنويع فحص الصوت أوفلاين (تُمنع وحدات Whisper بداخلها التزاماً بـ DEC-002).
  - تحذير/قيد: يُحظر تماماً تفعيل أي نموذج Whisper بداخلها طبقاً لقرار DEC-002.

---

## 📂 الذاكرة والسياق وتحليل الشاتات والـ CRM

- **`mem0` — Mem0** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Reddit`)
  - الرابط: https://github.com/mem0ai/mem0
  - الفائدة في مشروعنا: استخراج حقائق وتفضيلات العملاء تلقائياً من تاريخ المحادثات لبناء بروفايل لكل عميل.
  - هل نقدر نسحبه / نقلده؟: نأخذ منه فكرة استخلاص الحقائق وتحديث بروفايل كل ID.
  - تحذير/قيد: بعض ميزات الـ Graph المتقدمة أصبحت موجهة للنسخة السحابية؛ نمط ADD/UPDATE/DELETE المحلي على SQLite يغنينا بالكامل.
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

## 📂 خارطة التطوير المستقبلية والتدريب المحلي (Phase Next — بدون تنفيذ الآن)

- **`unsloth-grpo-dpo` — Unsloth (Local Qwen SFT / DPO / GRPO)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Unsloth Docs`)
  - الرابط: https://github.com/unslothai/unsloth
  - الفائدة في مشروعنا: تدريب وتقطير موديل محلي خفيف (مثل Qwen) بأسلوب سنيورة شهد المعتمد من الحارس فقط كبديل احتياطي إذا أصبحت المزودات المجانية مدفوعة مستقبلاً.
  - هل نقدر نسحبه / نقلده؟: مستهدف مستقبلاً في FUTURE_ROADMAP.md فقط (صفر تثبيت أو تشغيل حالياً).
  - تحذير/قيد: يتطلب بطاقة GPU وتجميع بيانات ردود 100% متوافقة أولاً بعد اكتمال التشغيل.
- **`trl-actor-critic` — Hugging Face TRL (DPOTrainer / GRPOTrainer)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Hugging Face`)
  - الرابط: https://github.com/huggingface/trl
  - الفائدة في مشروعنا: مرجع حلقة التحسين الذاتي Generator-Critic / Actor-Critic عبر DPO وGRPO بدوال مكافأة تقيس الالتزام بالهوية ومنع اختراع الأسعار.
  - هل نقدر نسحبه / نقلده؟: مؤجل لمرحلة ما بعد إطلاق البوت الفعلي والبيانات الحقيقية (انظر FUTURE_ROADMAP.md).
  - تحذير/قيد: ممنوع تفعيله قبل جاهزية بيانات التقييم والحراس في المرحلة الحالية.

---

## 📂 الأمان وحماية الهوية (Guardrails Benchmarks)

- **`nemo-guardrails` — NVIDIA NeMo Guardrails** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub`)
  - الرابط: https://github.com/NVIDIA/NeMo-Guardrails
  - الفائدة في مشروعنا: مرجع تصميم حواجز الإخراج البرمجية (Input/Output Rails) — استلهمنا فكرتها محلياً في guards/persona_guard.py وguards/untrusted_fence.py بدون اعتماديات ثقيلة.
  - هل نقدر نسحبه / نقلده؟: طُبّق المكافئ الخفيف ببايثون الصافي؛ ويُتابع لتطوير مسارات حوارية متقدمة مستقبلاً.
  - تحذير/قيد: التشغيل الكامل يسحب حزم NLP إضافية ثقيلة على بيئة 3.15.

---

## 📂 إدارة التسعير الحية والحراس الهندسية (Validation)

- **`pydantic-v2` — Pydantic v2 Validation Engine** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/pydantic/pydantic
  - الفائدة في مشروعنا: التحقق الحتمي من صحة شرائح التسعير المتدرجة (50K/500K/1M..50M) ورتب الشرائح وحدود المكسب الأدنى وخصومات الآلة الحاسبة ومنع أرقام الخطأ ('ستوب رقم غلط!').
  - هل نقدر نسحبه / نقلده؟: مستهدف مزدوج: إما حزمة Pydantic v2 أو محرك تحقق ببايثون الصافي بنفس قواعدها الحتمية بدون ثوابت.
  - تحذير/قيد: إلزامي عدم كشف أي جدول أسعار مالية خاصة في الريبو بدون موافقة سياسة الخصوصية.

---

## 📂 محرك القرارات المزدوج وكتالوج الأدوات المرجعية

- **`langgraph-hitl` — LangGraph (HITL Interrupts & Cyclic Self-Play)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/langchain-ai/langgraph
  - الفائدة في مشروعنا: مرجع تصميمي لحلقات التدريب الذاتي الدورية (Generator-Critic Self-Play) وبوابات التوقف البشري Human-in-the-Loop (صح/غلط/راجع تاني) ومسارات التحكيم بـ 4 طبقات.
  - هل نقدر نسحبه / نقلده؟: مرجع معماري يُنفذ نمطه مباشرة في محرك التحكيم والـ Self-Play ببايثون مع حفظ الحالة في SQLite.
  - تحذير/قيد: تجنب تعقيد Graph الكامل إذا كفى محرك الحالة البسيط فوق SQLite.

---

## 📂 بوت المبيعات الذكي والمتابعة التلقائية (Telegram)

- **`python-telegram-bot` — python-telegram-bot (Inline Approval & JobQueue)** (`مفتوح المصدر (LGPL-3.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/python-telegram-bot/python-telegram-bot
  - الفائدة في مشروعنا: مرجع تطوير لوحة الأزرار التفاعلية للمالك (✅ صح / ❌ غلط / 🔄 راجع تاني) ومؤقتات المتابعة التلقائية كل 5 دقائق (JobQueue) وإدارة تنبيهات التسعير في التيليجرام.
  - هل نقدر نسحبه / نقلده؟: إما الترقية إليه أو محاكاة inline keyboards + JobQueue مباشرة في smart_sales_bot.py بدون كسر التوافق الحالي.
  - تحذير/قيد: عدم تحميل البوت أي بيانات اعتماد حية خارج config/local_paths.json.

---

## 📂 أرشفة ومزامنة المحادثات الضخمة على GitHub

- **`git-lfs-sharding` — GitHub Dataset Sharding (.jsonl.gz) & Git LFS** (`مفتوح المصدر / قياسي في GitHub` | المصدر: `Official Docs / Git LFS`)
  - الرابط: https://git-lfs.com/
  - الفائدة في مشروعنا: تجهيز الـ 17,477 محادثة بأقل مساحة وتقسيمها شرائح <25MB بصيغ مضغوطة لتفادي تحذير GitHub عند 50MB والمنع الإجباري عند 100MB.
  - هل نقدر نسحبه / نقلده؟: تفضيل الشرائح المقسمة JSONL/Markdown المضغوطة (<25MB للشريحة) قبل التفكير في Git LFS لتفادي استهلاك حصة 1GB شهرياً في LFS.
  - تحذير/قيد: تحديد سياسة الخصوصية Public vs Private أولاً قبل أي تصدير خام شامل.

---

## 📂 ربط الهويات وكشف التلاعب العابر للأرقام

- **`splink-entity-resolution` — Splink (Probabilistic Entity Resolution)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / UK Ministry of Justice`)
  - الرابط: https://github.com/moj-analytical-services/splink
  - الفائدة في مشروعنا: تم تطبيقه كمنطق ربط الأرقام المتبدلة والإيميلات والأصدقاء في engines/profile_dual_store.py لبناء ملف 2 القابل للمقارنة بدون لمس ملف 1 الخام.
  - هل نقدر نسحبه / نقلده؟: اعتماد منطق ربط السجلات والمطابقة الحتمية على ملفات JSON/SQLite لبناء جراف كشف التلاعب والمقاطعة.
  - تحذير/قيد: يعتمد المطابقة الحتمية أولاً على أرقام الهاتف والإيميل والـ ID.

---

## 📂 ضغط وأرشفة المحادثات الضخمة بأقل مساحة على GitHub

- **`zstd-jsonl-sharding` — Zstandard (.jsonl.zst) Compact Archiving** (`مفتوح المصدر (BSD)` | المصدر: `GitHub / Meta Zstd & python-zstandard`)
  - الرابط: https://github.com/indygreg/python-zstandard
  - الفائدة في مشروعنا: تم تطبيقه في engines/archive_packer.py لضغط وتقسيم المحادثات شرائح <20MB عبر .jsonl.zst أو .jsonl.gz وخطة الصور السحابية.
  - هل نقدر نسحبه / نقلده؟: توليد شرائح JSONL مضغوطة متدفقة بأقل مساحة متوافقة مع GitHub.
  - تحذير/قيد: يحتاج إعادة تشغيل pack-shards بعد اكتمال دفعة الـ 5,222 شات الجارية.

---

## 📂 OCR خفيف للإيصالات وأكواد الحسابات بلا PyTorch

- **`rapidocr` — RapidOCR (ONNX Runtime)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/RapidAI/RapidOCR
  - الفائدة في مشروعنا: مرشح محلي لقراءة إيصالات التحويل وشاشة الأكواد الستة via onnxruntime (بدون PyTorch أو Whisper).
  - هل نقدر نسحبه / نقلده؟: تطبيق استخراج نصوص الإيصالات وقياس سطوع صناديق الأكواد لاحقاً.
  - تحذير/قيد: يتطلب اختباراً على خط العربي المصري والإيصالات المصورة بالكاميرا.

---

## 📂 بحث دلالي هجين داخل SQLite بجانب FTS5

- **`sqlite-vec` — sqlite-vec Vector Search** (`مفتوح المصدر (MIT/Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/asg017/sqlite-vec
  - الفائدة في مشروعنا: مرشح لإضافة Hybrid Search (FTS5 + Vector Embeddings) داخل SQLite بلا سيرفر Docker خارجي.
  - هل نقدر نسحبه / نقلده؟: تحسين استرجاع العامية المصرية المتقاربة في المعنى عند كبر السجل.
  - تحذير/قيد: يحتاج مصفوفة استرجاع ذهبية لقياس الدقة قبل الاعتماد.

---

## 📂 لوحة ويب فورية للقراءة فقط فوق SQLite

- **`datasette` — Datasette Read-Only UI** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/simonw/datasette
  - الفائدة في مشروعنا: مرشح لمنح المالك واجهة ويب للقراءة فقط (--immutable) لتصفح pipeline.db وprofiles_fts.db بأمان.
  - هل نقدر نسحبه / نقلده؟: تشغيل تصفح والبحث في آلاف المحادثات وإحصائيات الشبكة بدون كتابة Frontend.
  - تحذير/قيد: يجب تشغيله محلياً بربط 127.0.0.1 فقط وبنمط Read-Only.

---

## 📂 تقييم ومقارنة برومبتات النماذج وحقنها آلياً

- **`promptfoo` — Promptfoo LLM Evals & Red-Teaming** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/promptfoo/promptfoo
  - الفائدة في مشروعنا: مرشح لاختبار تطابق الشخصية ومنع هلوسة الأسعار وحقن البرومبت قبل أي تحديث.
  - هل نقدر نسحبه / نقلده؟: تعزيز evals/run_evals.py بمصفوفة مقارنة مستمرة بين Layer 1 وLayer 2.
  - تحذير/قيد: يتطلب Node CLI محلي عند التفعيل أو تشغيل أوفلاين عند القياس.

---

## 📂 اختبارات خصائص وحالات حافة تلقائية لبايثون

- **`hypothesis` — Hypothesis Property-Based Testing** (`مفتوح المصدر (MPL-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/HypothesisWorks/hypothesis
  - الفائدة في مشروعنا: مرشح لتوليد آلاف القيم والكميات الغريبة لاختبار Stop-Guard والتسعير والمطهر تلقائياً.
  - هل نقدر نسحبه / نقلده؟: كشف حالات الحافة والكسور السعرية وأرقام الموبايل/القومي غير المتوقعة.
  - تحذير/قيد: إضافة dev dependency في بيئة التطوير فقط.

---

## 📂 فرز وإزالة تكرار الصور بالبصمة البصرية (مؤجل)

- **`imagehash-dedup` — ImageHash Perceptual Dedup** (`مفتوح المصدر (BSD-2-Clause)` | المصدر: `GitHub / Docs`)
  - الرابط: https://github.com/JohannesBuchner/imagehash
  - الفائدة في مشروعنا: مؤجل بقرار المالك مع تأجيل رفع الصور الـ 22,388 (خفيف على Pillow/NumPy بدون PyTorch لو تفعّل لاحقاً).
  - هل نقدر نسحبه / نقلده؟: حذف الصور المكررة قبل أي رفع أو معالجة سحابية لو قرر المالك تفعيل ملف الصور مستقبلاً.
  - تحذير/قيد: مؤجل تماماً لحين قرار المالك حول الصور في المستقبل.

---

## 📂 مزامنة جداول الأسعار عبر Google Sheets (مؤجل)

- **`gspread` — gspread Google Sheets API** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/burnash/gspread
  - الفائدة في مشروعنا: مؤجل لحين إضافة قناة استيراد الأسعار من Google Sheets وتمريرها على Stop-Guard.
  - هل نقدر نسحبه / نقلده؟: جلب جدول الأسعار اليدوي من Google Sheet وتمريره إجبارياً على validate_pricing_config.
  - تحذير/قيد: يتطلب Service Account وصلاحيات قراءة صريحة لاحقاً.

---

## 📂 إلزام مخرجات JSON محققة والتصحيح الذاتي للموديل (ARB-Q3 & القوالب)

- **`instructor-guardrails` — Instructor Structured Output & Retry** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/567-labs/instructor
  - الفائدة في مشروعنا: تطبيق حارس المخرجات الحتمي على Pydantic/JSON لمنع اختراع أسعار عند published=false وإلزام التصحيح الذاتي في ARB-Q3 ومصنع القوالب.
  - هل نقدر نسحبه / نقلده؟: النمط البرمجي محقون في حارس ما بعد الـ LLM والمراجعة الذاتية، بينما المكتبة الكاملة تستهدف مرحلة القوالب المعزولة DEC-027.
  - تحذير/قيد: إعادة التوليد التلقائي مع موديل ضعيف قد تزيد استهلاك المزود جولة إضافية؛ تُقيد بحد أقصى محاولة واحدة.

---

## 📂 توليد Embeddings محلي بدون PyTorch للبحث الهجين (RAG)

- **`fastembed-onnx` — Qdrant FastEmbed (ONNX Only)** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/qdrant/fastembed
  - الفائدة في مشروعنا: مكمل مستقبلي لأداة sqlite-vec لتوليد متجهات دلالية للمعامية المصرية فوق ONNX Runtime فقط بدون PyTorch.
  - هل نقدر نسحبه / نقلده؟: رفع دقة استرجاع FTS5 بفهم المترادفات المصرية مثل الفايف مقابل PS5.
  - تحذير/قيد: لا يُثبّت ولا يُشغّل الآن — مؤجل لما بعد اكتمال تنظيم 5,265 محادثة ويُشغّل فقط داخل بيئة py -3.12 المعزولة لغياب wheels لـ Python 3.15.

---

## 📂 تطبيع الحروف العربية والأرقام الهندية في البحث والفحص

- **`pyarabic` — PyArabic Text Normalizer** (`مفتوح المصدر (GPL-3.0)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/linuxscout/pyarabic
  - الفائدة في مشروعنا: توحيد التشكيل والهمزات والأرقام العربية الهندية وقت البحث وحماية الرقم القومي ومقارنة الأسعار بدون تعديل الملف الخام أبداً.
  - هل نقدر نسحبه / نقلده؟: ترقية اختيارية فورية عند فتح مرحلة قاموس العامية والـ Hybrid RAG بدون مساس بالنص الخام.
  - تحذير/قيد: ممنوع تطبيق التطبيع على ملفات File 1 Raw لعدم تغيير كلام العميل الأصلي؛ يقتصر على البحث والمطابقة.

---

## 📂 مطابقة تقريبية للألقاب والأخطاء الإملائية بالعامية

- **`rapidfuzz` — RapidFuzz Fuzzy String Matching** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/rapidfuzz/RapidFuzz
  - الفائدة في مشروعنا: توحيد مطابقة أسماء المحافظ والألقاب في كشف التلاعب والردود الذكية مع الأخطاء الإملائية الشائعة.
  - هل نقدر نسحبه / نقلده؟: إيجاد التشابه الصوتي/الكتابي السريع بشرط عتبة تشابه صارمة >= 85% لمنع الخلط بين أسماء متقاربة.
  - تحذير/قيد: عتبة منخفضة قد تخلط أسماء مثل أحمد وأمجد؛ مؤجلة حتى اختبار العتبة والتحقق من wheel على Python 3.15.

---

## 📂 تنظيم إعادة المحاولة والمهل الزمنية للاتصالات الشبكية

- **`tenacity` — Tenacity Retry & Backoff** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/jd/tenacity
  - الفائدة في مشروعنا: استبدال حلقات time.sleep اليدوية في اتصالات المزودين والبوت بسياسات backoff + jitter موحدة وسقف 2-3 محاولات.
  - هل نقدر نسحبه / نقلده؟: منع تجميد العمليات وتكرار الضغط على السيرفرات وتقليل إهدار باقة النت أثناء الانقطاع.
  - تحذير/قيد: كثرة المحاولات عند سقوط مزود تستهلك باقة؛ يجب تقييدها بحد أقصى من settings.json.

---

## 📂 تنظيف استعلامات FTS5 وتحويل الشاردات لجداول فحص سريعة

- **`sqlite-utils` — sqlite-utils CLI & Library** (`مفتوح المصدر (Apache-2.0)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/simonw/sqlite-utils
  - الفائدة في مشروعنا: الرفيق الرسمي لـ Datasette لتنظيف فهارس FTS5 واستكشاف شاردات JSONL بسرعة في التيرمنال.
  - هل نقدر نسحبه / نقلده؟: تسريع فحص المالك لقواعد البيانات المحلية دون لمس بيانات التشغيل الحية.
  - تحذير/قيد: أداة إدارة وفحص في التيرمنال فقط ولا تدخل في مسار رد البوت الحي.

---

## 📂 استعلام SQL تحليلي مباشر فوق شاردات archive/shards/*.jsonl.gz

- **`duckdb` — DuckDB Analytical Engine** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs`)
  - الرابط: https://github.com/duckdb/duckdb
  - الفائدة في مشروعنا: تشغيل تقارير إحصائية فورية فوق ملفات .jsonl.gz المضغوطة دون فك ضغط ودون قفل pipeline.db.
  - هل نقدر نسحبه / نقلده؟: إخراج إحصائيات البيزنس (المحافظ، ساعات الذروة، ألقاب التجار) في أجزاء من الثانية عند الطلب.
  - تحذير/قيد: أداة تقارير CLI للمالك فقط وممنوع تحميلها داخل عملية بوت تليجرام الحية لتجنب حجم مكتبة التوزيع بالبوت.

---

## 📂 كشف الاختبارات المتذبذبة وأعطال التوازي في التطوير

- **`pytest-rerunfailures` — pytest-rerunfailures Concurrency Stress** (`مفتوح المصدر (MPL-2.0)` | المصدر: `GitHub / PyPI`)
  - الرابط: https://github.com/pytest-dev/pytest-rerunfailures
  - الفائدة في مشروعنا: إضافة اختبار تطويرية لفحص اختبارات الخيوط المتوازية عشرات المرات آلياً لمنع عودة ثغرات Race Condition.
  - هل نقدر نسحبه / نقلده؟: حماية التوازي بين Doko وShelby بضغطة أمر في CI وبيئة الاختبار.
  - تحذير/قيد: مقيدة لبيئة الاختبار فقط — ممنوع استخدامها لإخفاء فشل حقيقي بدل إصلاح الجذر.

---

## 📂 بحث معرفي هجين بالعلاقات أقوى من الـ RAG السطحي العادي

- **`lightrag` — LightRAG Graph-Enhanced RAG** (`مفتوح المصدر (MIT)` | المصدر: `GitHub`)
  - الرابط: https://github.com/HKUDS/LightRAG
  - الفائدة في مشروعنا: مقترح لـ DEC-027 لبناء طبقة علاقات ثنائية المستوى (كيانات + روابط زمنية) فوق FTS5 وsqlite-vec.
  - هل نقدر نسحبه / نقلده؟: استلهام/استخدام استخراج الكيانات والعلاقات لربط الأسعار والألقاب والتجار والمقاطعة تلقائياً.
  - تحذير/قيد: مجمّد التنفيذ في DEC-027 — لا يُثبت ولا يُشغّل قبل إتمام طابور backfill_organizer ومراجعة الوكلاء لتكلفة التوكنات.

---

## 📂 آلة حالات إغلاق الصفقة من البداية للنهاية (من طقطق لسلام عليكم)

- **`salesgpt` — SalesGPT Stage-Aware Closing Pattern** (`مفتوح المصدر (MIT)` | المصدر: `GitHub`)
  - الرابط: https://github.com/filip-michalsky/SalesGPT
  - الفائدة في مشروعنا: مرجع معماري في خطة DEC-027 (T27-04..T27-06) لتقسيم المحادثة لمراحل الترحيب والتأهيل والتسعير والتفاوض وقفل الصفقة.
  - هل نقدر نسحبه / نقلده؟: بناء آلة حالات بايثون خفيفة مستلهمة منه ومن LangGraph مربوطة بـ Stop-Guard وروح #سنيورة_شهد.
  - تحذير/قيد: مرفوض ربط LangChain الثقيل أو إعطاء صلاحية خصم غير محمي — مجمّد لحين مراجعة خطة DEC-027.

---

## 📂 تدريب ذاتي وتحسين آلي للبرومبت من تجارب المحاكاة رايح جاي

- **`dspy` — DSPy Self-Optimizing Prompt & Signatures** (`مفتوح المصدر (MIT)` | المصدر: `GitHub`)
  - الرابط: https://github.com/stanfordnlp/dspy
  - الفائدة في مشروعنا: مقترح لـ DEC-027 (T27-10) لتحويل قوالب المبيعات والاعتراضات إلى موديولات تتحسن بالقياس فوق محرك Self-Play.
  - هل نقدر نسحبه / نقلده؟: تحسين مقترحات الردود بالقياس على إتمام الصفقة ودقة pricing_calculator قبل عرضها على بوابة المالك HITL.
  - تحذير/قيد: مجمّد لحين اعتماد آلية المراجعة الذاتية ARB-Q3 وبموافقة بشرية قبل ترقية أي قالب حي.

---

## 📂 أدوات DEC-027 المقترحة للمراجعة

- **`transitions` — pytransitions/transitions** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / OSS Scout (Gist f54e588c)`)
  - الرابط: https://github.com/pytransitions/transitions
  - الفائدة في مشروعنا: خيار مكتبة بايثون نقية خفيفة لبناء آلة حالات البيع (Sales FSM) بدون LangChain مع conditional transitions وcallbacks في T27-04.
  - هل نقدر نسحبه / نقلده؟: مستهدف مجمّد لحين فك تجميد DEC-027 (Pure Python بدون PyTorch — يحتاج إضافة قاعدة رجوع يدوية لتعديل العميل في آخر رسالة).
  - تحذير/قيد: لا تفرض أي تبعيات ثقيلة؛ يتنافس فقط مع Pure Python FSM أو python-statemachine.
- **`python-statemachine` — fgmacedo/python-statemachine** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / OSS Scout (Gist f54e588c)`)
  - الرابط: https://github.com/fgmacedo/python-statemachine
  - الفائدة في مشروعنا: بديل خفيف بالاعتماد على stdlib فقط عند الحاجة لحالات مركبة أو متوازية داخل Sales Closer FSM في DEC-027.
  - هل نقدر نسحبه / نقلده؟: مستهدف مجمّد؛ يُختار واحد فقط (إما transitions أو python-statemachine أو Pure Python FSM).
  - تحذير/قيد: إضافات [diagrams]/[yaml] اختيارية وتُستبعد من التشغيل الحي؛ يُستخدم الأساسي فقط.
- **`model2vec` — MinishLab/model2vec** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / OSS Scout (Gist f54e588c)`)
  - الرابط: https://github.com/MinishLab/model2vec
  - الفائدة في مشروعنا: تضمين دلالي ثابت (Static Token Embeddings) فائق السرعة على المعالج بـ NumPy فقط لتسريع Hybrid RAG في T27-07.
  - هل نقدر نسحبه / نقلده؟: مستهدف مشروط بقياس Recall@5 (>= +5% على 200 سؤال عامية وفرانكو) ضد FastEmbed ONNX؛ ممنوع تثبيت [train] لتجنب PyTorch.
  - تحذير/قيد: أدائه على العامية المصرية والفرانكو غير مضمون بدون قياس؛ إضافات [train] تجلب PyTorch ويجب استبعادها.
- **`bm25s` — xhluca/bm25s** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / OSS Scout (Gist f54e588c)`)
  - الرابط: https://github.com/xhluca/bm25s
  - الفائدة في مشروعنا: محرك BM25 خفيف على NumPy بدون Java بتحكم كامل في الـ Tokenizer لوضع Arabizi Normalizer قبله ومقارنته مع FTS5.
  - هل نقدر نسحبه / نقلده؟: مستهدف مشروط بالقياس فقط مقابل SQLite FTS5 القائم؛ يظل FTS5 هو الافتراضي ما لم يتفوق bm25s رقمياً في T27-07.
  - تحذير/قيد: يتطلب فهرساً منفصلاً عن SQLite WAL؛ لذلك لا يستبدل FTS5 إلا بفارق قياس حقيقي.
- **`semhash` — MinishLab/semhash** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / OSS Scout (Gist f54e588c)`)
  - الرابط: https://github.com/MinishLab/semhash
  - الفائدة في مشروعنا: تنقية وتقليل تكرار سيناريوهات المحادثات الـ 5,265 لبناء evals/golden_dialogues.json بدون تسريب أمثلة التلقين في T27-03A.
  - هل نقدر نسحبه / نقلده؟: مستهدف أوفلاين لبناء Golden Eval Set فقط (نصوص فقط — ممنوع أي وضع للصور لتفادي PyTorch).
  - تحذير/قيد: ممنوع تشغيل أي ميزة صور داخله لأنها تجلب PyTorch؛ يُستخدم في سكربت بناء الاختبارات فقط.

---

## 📂 أدوات النواة المرنة والعقود (Puzzle Core — DEC-027)

- **`pluggy` — pytest-dev/pluggy (Modular Puzzle Hook Engine)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / PyPI (Web Research 2026-12-06)`)
  - الرابط: https://github.com/pytest-dev/pluggy
  - الفائدة في مشروعنا: بناء نواة قطع البازل المرنة (`@hookspec` / `@hookimpl`) لفصل العقود والحراس وقواعد النوايا ومزودي الردود كوحدات قابلة للتركيب والاختبار والتبديل بدون تشابك.
  - هل نقدر نسحبه / نقلده؟: مكتبة Python نقية خفيفة جداً (تبعية أساسية لـ pytest نفسه، مثبّتة ومتوافقة مع Python 3.15) أو نمط HookRegistry موازي عليها.
  - تحذير/قيد: يُلزم كل قطعة بازل بعقد توقيع موحّد مع Pydantic/jsonschema حتى لا تكسر بقية السلسلة.
- **`jsonschema` — python-jsonschema/jsonschema (Declarative Contract Validator)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / PyPI (Web Research 2026-12-06)`)
  - الرابط: https://github.com/python-jsonschema/jsonschema
  - الفائدة في مشروعنا: التحقق الحتمي من عقود JSON (`Quote Contract`، قوالب التجارة، مخرجات المزودين الضِعاف، ومسارات السكريبتات) قبل تمريرها للخطوة التالية أو للعميل.
  - هل نقدر نسحبه / نقلده؟: مستهدف خفيف مكمّل لـ Pydantic v2 للتحقق من مخططات JSON الديناميكية بدون تعديل الكود.
  - تحذير/قيد: التزم بأوضاع مسار واحد ورسائل رفض مهيكلة لإعادة التغذية (`Violation Feedback`) عند الفشل.
- **`pydantic-settings` — pydantic/pydantic-settings (Strict Config Contract Loader)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub / Official Docs (Web Research 2026-12-06)`)
  - الرابط: https://github.com/pydantic/pydantic-settings
  - الفائدة في مشروعنا: تحميل وتدقيق إعدادات التشغيل والبيئة (`pricing_live.json`, `.env`, ميزات التجميد `feature flags`) بعقد صارم يمنع القيم الناقصة أو المقلوبة عند الإقلاع.
  - هل نقدر نسحبه / نقلده؟: تطبيق نمط Typed Settings Validation في نواة الإعدادات مع احترام وضع stdlib-fallback عند التشغيل في بيئة محدودة.
  - تحذير/قيد: يجب أن يظل متوافقاً مع اختبارات الاستنساخ النظيف (clean-clone fallback عند غياب الحزمة).

---

## 📂 أدوات الحراس والتوجيه الهجين وفلاتر الأمان (DEC-027 / Turn #80)

- **`semantic-router` — aurelio-labs/semantic-router (Fast Off-Topic Guardrail & Hybrid Router)** (`مفتوح المصدر (MIT)` | المصدر: `GitHub + Reddit r/LocalLLaMA (Web Research 2026-12-06)`)
  - الرابط: https://github.com/aurelio-labs/semantic-router
  - الفائدة في مشروعنا: توجيه حتمي وسريع بالمسارات (`Routes`) لحجب الكلام خارج نطاق الشغل (`Off-Topic Guardrail`) بأسلوب مهذب وتفعيل التحويل الأوتوماتيكي بين المزود الأونلاين والأوفلاين قبل أي استدعاء LLM.
  - هل نقدر نسحبه / نقلده؟: تطبيق نمط Multi-Route Deterministic + Lexical/Semantic Guardrail داخل guards/persona_guard.py وpuzzle_pipeline.py مع قابلية توصيل FastEmbed لاحقاً في DEC-027.
  - تحذير/قيد: المكتبة الرسمية تعتمد على encoders اختيارية؛ نطبق النمط الحتمي السريع أولاً بدون تبعيات ثقيلة ثم نرقّيها بالـ encoder في بيئة 3.12 عند الطلب.

---

## 📂 أدوات التدريب الذاتي والنواة المرنة (Turn #80 GAN Loop)

- **`adversarial-code-loop` — chpomob/adversarial-code-loop & Self-Play Critic Pattern** (`مفتوح المصدر` | المصدر: `GitHub (Web Research 2026-12-06)`)
  - الرابط: https://github.com/chpomob/adversarial-code-loop
  - الفائدة في مشروعنا: نموذج حلقة تكرارية حقيقية بين المولّد (`Generator`) والفاحص (`Critic/Discriminator`) بتغذية راجعة رايح جاي حتى اجتياز بوابات التحقق والجودة 100/100.
  - هل نقدر نسحبه / نقلده؟: استعارة نمط حلقة المراجعة المتبادلة المتقيدة بعدد دورات ثابت لتطوير engines/gan_trainer.py بالتكامل مع puzzle_kernel.
  - تحذير/قيد: يجب تحديد حد أقصى للدورات (`max_rounds`) وبوابة توقف عند غياب تحسن الدرجة لمنع الحلقات اللانهائية.

---

## 📂 أدوات ذاكرة العميل وبروفايل CRM المحلي (Turn #80)

- **`sqlite-memory` — sqliteai/sqlite-memory (Episodic + Typed Profile SQLite Memory)** (`مفتوح المصدر` | المصدر: `GitHub + Reddit r/LocalLLaMA (Web Research 2026-12-06)`)
  - الرابط: https://github.com/sqliteai/sqlite-memory
  - الفائدة في مشروعنا: تخزين ملفات شخصية متكاملة ومنظمة فوق SQLite + FTS5 تفصل بين الأحداث الخام (`Episodes`) والحقائق المصنفة (`Typed Profile`: المنصات، الحسابات، الأصحاب، الموردين، ونبرة العميل).
  - هل نقدر نسحبه / نقلده؟: تطبيق نمط Typed CRM Profile + FTS5 Offline Sync داخل engines/profile_dual_store.py وengines/context_intent_brain.py باستخدام sqlite3 القياسي.
  - تحذير/قيد: إضافات C/Rust الأصلية لـ sqliteai قد تتطلب تجميلاً خاصاً على Windows؛ لذا نعتمد النمط المعماري فوق sqlite3+FTS5 المدمج في Python.

---

## 📂 أدوات الحراس والتوجيه الهجين وفلاتر الأمان (GitLab OSS)

- **`gitlab-ai-gateway` — GitLab AI Gateway (Prompt Boundaries & Provider Fallback Pattern)** (`مفتوح المصدر (MIT / EE-OSS)` | المصدر: `GitLab (Web Research 2026-12-06)`)
  - الرابط: https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist
  - الفائدة في مشروعنا: مرجع عملي حي على GitLab لبناء بوابة Python تفصل السياق الموثوق عن نص المستخدم بعلامات معزولة وتطبق التبديل التلقائي بين المزودين وحقن السياسات الأمنية.
  - هل نقدر نسحبه / نقلده؟: استخلاص أنماط العزل والتحويل التلقائي بين المزودين وتطبيقها مع نظام الرد الأوفلاين الحتمي في simulator.py وpuzzle_pipeline.py.
  - تحذير/قيد: المستودع الكامل موجه لبنية GitLab السحابية، لذا نستفيد فقط من أنماط بوابة العزل والتحويل بدون سحب تبعياتها الثقيلة.

---
