# كتالوج الأدوات والمشاريع المرجعية (`TOOLS_AND_REFERENCES`)

> **القاعدة:** يتم تحديث هذا الدليل من نتائج البحث الفعلية في `GitHub` و`Reddit` و`Hacker News` والوثائق الرسمية — مجاني، مفتوح المصدر، ومدفوع (للمقارنة وبناء البديل).
> إجمالي الأدوات والمشاريع المسجلة: **48** | آخر تحديث: `2026-12-05T09:19:09+02:00`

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
