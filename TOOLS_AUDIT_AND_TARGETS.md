# 🛠️ الملف الشامل للأدوات المستهدفة: ما أخذناه، ما تبقّى بداخلها، والمقارنة بالمدفوع (`TOOLS_AUDIT_AND_TARGETS`)

> **آخر مراجعة وتدقيق:** `2026-12-03` | **المصادر الحية:** فحص بيئة Python المحلية (`pip list`) + فحص ملفات `D:\WhatsApp_Bridge_Concept` + بحث حي على `GitHub / Reddit / Hacker News`.
> **الهدف من الملف:** مرجع واحد كامل يجاوب على كل أداة (مجانية مفتوحة المصدر أو مدفوعة): **دي أداة إيه؟ ملفاتها إيه؟ إحنا خدنا منها إيه فعلاً؟ ولسه فاضل جواها إيه ما خدناهوش وعايزين نفحصه أعمق؟ وإيه الأدوات المشابهة والمدفوعة؟**

---

## 📊 ملخص سريع بالحالة الفعلية لكل الأدوات (`28` أداة ومرجع)

- **✅ مطبّقة فعلياً بالكود أو مثبتة على الجهاز (`10`):** `n8n-io/nod` (الأنماط الهندسية الستة في Python), `voice_transcriber/`, `ChatGPT_Doko`, `ChatGPT_Shelby`, `wa-crypt-tools` (`0.1.0`), `whatsapp-chat-exporter` (`0.13.1`), `LiteQueue` (نمط SQLite), `LangMem` (نمط ضغط الذاكرة), `DBOS Transact` (نمط Gate 3), `Prefect` (نمط Checkpointing).
- **🟡 استلهمنا منها جزءاً ولسه فيها ملفات/أفكار قيمة ما خدناهاش (`8`):** `Mem0`, `Graphiti`, `Letta`, `Hatchet`, `Windmill`, `Chatwoot`, `Gemini Decision 1`, `Jev AI`.
- **🎯 أدوات مستهدفة جاهزة للتشغيل أو الفحص الأعمق (`6`):** `LazyGit`, `GitUI`, `Textual`, `Silero VAD`, `WHAPA`, `Cognee`, `absadiki/whatsapp-msgstore-viewer`, `Sim Studio`, `Activepieces`, `CryptX`.
- **💰 أدوات مدفوعة للمقارنة ومحاكاة مزاياها مجاناً (`4` حزم سوقية):** `Elcomsoft / iCareFone / Dr.Fone / MobileTrans`, `TeleMessage / Smarsh / LeapXpert / Global Relay`, `Mem0 Cloud / Zep Enterprise`, `Respond.io / WATI / AiSensy` + `Deepgram Nova-2 / AssemblyAI`.

---

## 1️⃣ الأدوات المعمارية والوكلاء (`n8n-io/nod` وبدائله)

### 1. `n8n-io/nod` — المرجع المعماري الأعلى للوكيل الشخصي
- **الرابط والترخيص:** `https://github.com/n8n-io/nod` | مفتوح المصدر (`Apache-2.0`) | المصدر: `GitHub / Hacker News` + محادثة `Evaluating n8n Nod Project Utility` | **الحالة:** `✅ تم استخلاص وتطبيق الـ 6 أنماط الأساسية في Python بدون Docker/WSL`
- **أهم الملفات الداخلية في المستودع الأصلي (تم التحقق منها):**
  - `src/server/memory.ts` (و`src/shared/memory.ts`): ذاكرة طويلة المدى بـ **5 خانات** (`about`, `preferences`, `people`, `routines`, `lessons`) + إلزام الاستشهاد بمصدر واقتباس (`<= 400` حرف) + تدرج الثقة (`tentative -> observed -> stated -> archived`) + صيانة دورية بدون LLM (`dedup/repair`).
  - `src/server/learned-skills.ts`: مهارات يكتبها الوكيل لنفسه بتدرج كشف (`index` فقط في البرومبت) + تعطيل تلقائي عند تكرار الفشل (`staleFailureThreshold = 2`) + تنقيح الأسرار.
  - `src/shared/untrusted.ts` و`src/runtime/untrusted.ts`: سياسة **"Untrusted by default"** — تغليف أي نص قادم من الخارج بوسوم بيانات محايدة لمنع حقن الأوامر.
  - `src/server/models.ts` و`model-defaults.ts`: تقسيم المهام الخفيفة vs الثقيلة (`memoryModels` vs `agentModels`) + قائمة بدائل حية مصفاة بالقدرات (`usableBackups`) + مراقبة صحة المزود.
  - `AGENTS.md` و`turn-cancellation.ts`: قفل الدور (`withTurnLock` / `fence_token`) لمنع تداخل الردود المتأخرة.
  - `scripts/check-architecture.mjs`: حارس استيرادات معماري يمنع الاعتماديات الممنوعة عبر المشروع كله.
- **✅ إيه اللي خدناه منه فعلاً لحد دلوقتي (مطبّق بالكود):**
  - **ذاكرة الكيانات الـ 5 + الاقتباس + التدرج (`memory.ts`):** مطبّقة في [engines/entity_memory.py](engines/entity_memory.py) (`record_entity_fact`, `archive_entity_fact`, `consolidate_entity_memories`) ومخزنة في [archive/knowledge/entity_memories.json](archive/knowledge/entity_memories.json) مع تغذية تلقائية من [pipeline_orchestrator.py](engines/pipeline_orchestrator.py).
  - **المهارات المتعلمة ذاتية التعطيل (`learned-skills.ts`):** مطبّقة في [engines/entity_memory.py](engines/entity_memory.py) (`upsert_learned_skill`, `report_skill_outcome`, `list_active_skills_index`، و`stale_failure_threshold=2`) مع `5` مهارات فعلية مسجلة في [archive/knowledge/LEARNED_SKILLS.md](archive/knowledge/LEARNED_SKILLS.md) وتُمرر كفهرس مضغوط لبوت التليجرام.
  - **عزل البيانات الخارجية (`untrusted.ts`):** `<untrusted_chat_data>` في [engines/chat_organizer.py](engines/chat_organizer.py) و`<untrusted_customer_message>` في [telegram_bot/simulator.py](telegram_bot/simulator.py).
  - **قفل الدور (`fence_token`) وتصفية قدرات المزودين (`usableBackups`):** `tg_turn_locks` + `_USER_LOCKS` في [telegram_bot/simulator.py](telegram_bot/simulator.py)، وتصفية القدرات (`vision` / `text`) + `get_health_snapshot()` في [engines/vision_router.py](engines/vision_router.py).
  - **حارس الحدود المعمارية (`check-architecture`):** `_check_architecture_boundaries` في [guards/integrity_guard.py](guards/integrity_guard.py).
- **🔎 إيه اللي فضل برا ومش مناسب ننزله حالياً (مقصود لأمان الجهاز):**
  - تشغيل حاويات Docker + `WSL 2` + `Chromium` (`3–6 GB RAM` من أصل جهاز يحتاج خفة وسرعة)، وسيرفر Node.js/PostgreSQL كامل — استبدلناه ببايثون + `SQLite WAL/FTS5` بـ `0` حمل على الرام.
  - **ملاحظة توسعية اختيارية لاحقاً:** فكرة **«مخرجات الـ 3 رسائل في بوت التفريغ الشخصي»** (`خام` + `منظم` + `ترابط سياقي` بأزرار `✅ / ❌` في تليجرام) موجودة وموثقة كـ backlog لو حبيت تضيفها لاحقاً جوه `voice_transcriber/` المستقل.
- **أدوات مشابهة + بدائل:**
  - **`Sim Studio`** (`https://github.com/simstudioai/sim`, `Apache-2.0`, `GitHub/Reddit`): ربط سير عمل وكلاء محلي مع Telegram/WhatsApp — 🎯 **ما اتاخدش منه حاجة بعد**؛ مفيد لفحص تصميم موصلات Webhook المستقبلية.
  - **`Activepieces`** (`https://github.com/activepieces/activepieces`, `MIT`, `GitHub/HN`): أتمتة مفتوحة المصدر بديلة لـ n8n التجاري — 🎯 مرجعي لو احتجنا واجهة أتمتة بصرية.
  - **`Windmill`** (`https://github.com/windmill-labs/windmill`, `AGPLv3`, `GitHub/HN`): تشغيل سكريبتات Python مع **بوابة موافقات بشرية (Human Approval)** — 🟡 أخذنا فكرة `ESCALATE_ARBITER` في [decision_arbiter.py](engines/decision_arbiter.py)، **ولسه ما خدناش** واجهة الموافقة الفورية على الردود الحرجة.
  - **`Happycapy`** (`https://happycapy.ai`): نمط `SOUL.md / MEMORY.md` — ✅ مطبق بالكامل في ملفات `.md` الدائمة بالمشروع.

---

## 2️⃣ أدوات استخراج وفك تشفير وتحليل واتساب (`msgstore.db` + الميديا)

### 2. `wa-crypt-tools` (`ElDavoo`) — فك تشفير Crypt15
- **الرابط والترخيص:** `https://github.com/ElDavoo/wa-crypt-tools` | `GPL-3.0` | **الحالة:** `✅ مثبّتة (`wa-crypt-tools==0.1.0`) ومستخدمة بالكامل`
- **الملفات/الموديولات الأساسية:** `wa_crypt_tools/decrypt15.py` / `wadecrypt` CLI لفك `msgstore.db.crypt15` بالمفتاح ذي الـ 64 خانة (`hex`) أوفلاين 100%.
- **✅ إيه اللي خدناه منها فعلاً:** استُخدمت في [decrypt_w4b.ps1](decrypt_w4b.ps1) و[engines/w4b_decrypt.py](engines/w4b_decrypt.py) لفك `msgstore.db` (`21,222` شات / `1,386,407` رسالة) بأمان في الذاكرة دون كتابة المفتاح على القرص.
- **🔎 إيه اللي لسه ما خدناهوش:** فك قواعد إضافية ثانوية إن وجدت مثل `wa.db` / `chatsettingsbackup.db.crypt15` (ملاحظة: `wa.db` غالباً مشفرة بنفس المفتاح لو احتجنا أسماء جهات الاتصال المحفوظة من الموبايل!).

### 3. `WhatsApp-Chat-Exporter` (`KnugiHK`) — تصدير الشاتات
- **الرابط والترخيص:** `https://github.com/KnugiHK/WhatsApp-Chat-Exporter` | `MIT` | **الحالة:** `✅ مثبّتة (`whatsapp-chat-exporter==0.13.1`) ومستخدمة بالكامل`
- **الملفات/الموديولات الأساسية:** `WhatsApp_Chat_Exporter/android_handler.py`, `extract_encrypted.py`, `utility.py`.
- **✅ إيه اللي خدناه منها فعلاً:** صدّرنا عبرها `20,520` ملف HTML و`20,501` ملف JSON داخل `extracted/w4b/exported/` عبر [decrypt_w4b.ps1](decrypt_w4b.ps1).
- **🔎 إيه اللي لسه ما خدناهوش:** ربط أسماء العرض (`display_name`) من `wa.db` داخل تقاريرنا عند دمج أرشيف الكيانات `archive/contacts/`.

### 4. `WHAPA (WhatsApp Parser)` — 🎯 أداة مستهدفة للفحص الأعمق
- **الرابط والترخيص:** `https://github.com/B16f00t/whapa` | `GPL-3.0` | **الحالة:** `🎯 غير مثبّتة — مستهدفة لاستخلاص استعلامات SQLite`
- **الملفات الأساسية داخل الأداة:** `libs/whapa.py` (استعلامات الرسائل والمجموعات)، `libs/whagodri.py` (مقارنة نسخ Google Drive)، `libs/whacipher.py`، `libs/whamerge.py` (دمج قاعدتي بيانات واتساب).
- **✅ إيه اللي خدناه:** فكرة استعلامات ربط `chat` + `jid` + `message_media` في [engines/pipeline_orchestrator.py](engines/pipeline_orchestrator.py).
- **🔎 إيه اللي لسه ما خدناهوش ويفيدنا:**
  - `whamerge.py`: أسلوب دمج النسخ لو اكتشفنا مستقبلاً نسخة قديمة أخرى غير الحالية.
  - استعلامات `whapa.py` لجداول `chat_view`، `group_participant_user`، وتحديد من خرج من الجروب ومتى (مفيد لـ "استعادة الجروبات" اللي زيزو سأل عنها في أول فويس!).

### 5. `absadiki/whatsapp-msgstore-viewer` و`CryptX` (`whatsapp-db-extractor`) — 🎯 أدوات عرض أوفلاين
- **الروابط:** `https://github.com/absadiki/whatsapp-msgstore-viewer` | `https://github.com/topcatai/whatsapp-db-extractor` | **الحالة:** `🎯 مستهدفة للمعاينة والتصدير السريع`
- **الفائدة:** معاينة محلية سريعة لـ `msgstore.db` أو استخراج جداول CSV فورية للمقارنة البصرية أثناء المراجعة.

### 6. 💰 الأدوات التجارية المدفوعة للاستخراج والأرشفة (Market Benchmarks)
- **أدوات استخراج سطح المكتب المدفوعة:** `Elcomsoft Explorer for WhatsApp`, `Tenorshare iCareFone`, `Wondershare Dr.Fone`, `MobileTrans` (`مغلقة المصدر — مدفوعة`).
  - **بتتفوق في إيه:** واجهة رسومية تدمج النص مع الصوت والصورة في شاشة بحث وتصفية واحدة وتصدير PDF/HTML مرتب.
  - **إزاي قلدناها مجاناً:** [engines/pipeline_orchestrator.py](engines/pipeline_orchestrator.py) + `SQLite FTS5` + [archive/transcripts/*.md](archive/transcripts/) بتطلع شاتات منظمة بالذكاء الاصطناعي وبتكلفة `0` جنيه اشتراك!
- **أدوات الأرشفة المؤسسية المدفوعة (`WhatsApp Compliance`):** `TeleMessage`, `Smarsh`, `LeapXpert`, `Global Relay`.
  - **بتتفوق في إيه:** سحب وأرشفة متواصلة للشركات الكبيرة مربوطة مباشرة بـ Salesforce / HubSpot (تستهدف الشركات الكبرى بآلاف الدولارات، واستخدامنا للأرشفة المحلية عبر ADB + `msgstore.db` يغنينا عنها تماماً).

---

## 3️⃣ أدوات الصوت والرؤية وتنظيم المحادثات (الذكاء الاصطناعي)

### 7. منظومة التفريغ الصوتي الذكي (`voice_transcriber/`) — مستنسخة من الأصل المعزول
- **الأصل:** `C:\Users\USER\Downloads\111\منظومة_التفريغ_الصوتي_الذكي_Gemini\` (سليم `100%` لم يُلمس) | **النسخة عندنا:** [voice_transcriber/](voice_transcriber/) | **الحالة:** `✅ مطبّقة ومطوّرة`
- **✅ إيه اللي خدناه وعدلناه فيها:**
  - `213` ملفاً أساسياً متطابقاً (`config.py`, `prompts.py`, `key_manager.py`, `glossary.py`, `transcriber.py`, إلخ).
  - أضفنا [bridge_worker.py](voice_transcriber/bridge_worker.py) + عزلنا `28` مفتاح في `keys.json` + أضفنا دور `fc_business` في [roles.json](voice_transcriber/roles.json) وفعّلناه في [settings.json](voice_transcriber/settings.json) + أضفنا سطر `.opus -> audio/ogg` في `transcriber.py` + طوّرنا `glossary.json` لـ `125` قاعدة.
- **🔎 إيه اللي لسه جوه `voice_transcriber/` ما استغليناهوش بالكامل في الجسر:**
  - ميزة **السبك الثلاثي (`Synthesizer` / `Shelby` polish layer)** في `voice_transcriber/prompts.py` (`compose_synthesis_prompt`): حالياً `bridge_worker.py` بياخد التفريغ الخام من Gemini ويعدّي عليه `glossary.apply(target="polished")` محلياً بدون جولة `polish` ثانية؛ ده ممتاز للسرعة (7 ثواني للفويس)، خصوصاً بعد ما خلّينا `Doko/Shelby` ينظموا الشات كله في `chat_organizer.py`.

### 8. `Silero VAD` — 🎯 أداة مستهدفة لتوفير كوتة الـ 12,834 فويس
- **الرابط والترخيص:** `https://github.com/snakers4/silero-vad` | `MIT` | **الحالة:** `🎯 غير مثبّتة بعد — أولوية عالية عند زيادة الصمت`
- **الملفات الأساسية:** `src/silero_vad/model.py`, `utils_vad.py` (كشف الكلام الحقيقي vs الصمت والهواء في الصوت عبر ONNX/PyTorch قبل استهلاك API).
- **✅ اللي عاملينه بديله مؤقتاً:** فحص حجم الملف (`< 3.5 KB` / `< 6.5 KB` + `untranscribable_empty`) في [bridge_worker.py](voice_transcriber/bridge_worker.py) و[pipeline_orchestrator.py](engines/pipeline_orchestrator.py) — حل مشكلة `seq 38`.
- **🔎 اللي لسه ما خدناهوش ويفيدنا:** لو ظهرت فويسات طويلة حجمها كبير (`> 10 KB`) بس كلها هواء/موسيقى/ضوضاء بدون كلام، تركيب `silero-vad` (بصيغة `onnxruntime` الخفيفة) هيوفر طلبات Gemini من الـ `28` مفتاح قبل الإرسال!
- **💰 البدائل المدفوعة للمقارنة:** `Deepgram Nova-2`, `AssemblyAI`, `OpenAI Whisper API` (بتوفر VAD + Diarization مدمج بتكلفة بالدقيقة — وممنوع عندنا `Whisper` المحلي/الخارجي طبقاً للقرار `DEC-002`).

### 9. مزودو `ChatGPT_Doko` و`ChatGPT_Shelby` — ✅ مطبّقان في الصور وتنظيم المحادثات والـ Bot
- **المصدر:** محلي (`D:\SMS\.hRhR_gateway-service\___المزودين-الجديد-نوفمبر\`) عبر `config/local_paths.json`.
- **✅ إيه اللي خدناه منهما:** `analyze_vision()` للصور + `ask()` لتنظيم المحادثات في [chat_organizer.py](engines/chat_organizer.py) + الرد الذكي لبوت تليجرام في [simulator.py](telegram_bot/simulator.py) مع Failover وتبادل وحجب الرقم القومي في [vision_router.py](engines/vision_router.py).

---

## 4️⃣ أدوات الذاكرة، الرسم المعرفي، والـ CRM

### 10. `LangMem` (`MIT`) — ✅ مطبّق نمطها في ضغط الذاكرة
- **الرابط:** `https://github.com/langchain-ai/langmem` | **الحالة:** `✅ مطبّق النمط محلياً`
- **✅ اللي خدناه:** فصل الخام عن المضغوط، وحذف السلامات والضوضاء المتكررة في [engines/memory_compactor.py](engines/memory_compactor.py).
- **🔎 اللي لسه ما خدناهوش:** التلخيص الدلالي التراكمي للأحداث عبر شهور متعددة لنفس العميل (`Semantic Memory Consolidation`).

### 11. `Mem0` (`Apache-2.0`) — 🟡 مستهدف لاستخلاص حقائق الكيانات
- **الرابط:** `https://github.com/mem0ai/mem0` | **المدفوع:** `Mem0 Cloud`
- **الملفات الأساسية:** `mem0/memory/main.py` (`add` / `update` / `delete` للـ Fact Memory)، `mem0/configs/prompts.py`.
- **✅ اللي خدناه:** فكرة تحديث بروفايل لكل `WA-xxxxxx` وفهرسة `FTS5` في `pipeline.db`.
- **🔎 اللي لسه ما خدناهوش:** آلية `ADD / UPDATE / DELETE` التلقائية للحقائق: يعني لو عميل غيّر منصته من `PS4` لـ `PS5` أو وسيلته من `Vodafone Cash` لـ `InstaPay`، تتحدث الحقيقة في `archive/contacts/WA-xxxxxx.json` تلقائياً بدل التراكم المتضارب!

### 12. `Graphiti` (`Zep`, `Apache-2.0`) — 🟡 مستهدف لتتبع الأسعار والزمن
- **الرابط:** `https://github.com/getzep/graphiti` | **المدفوع:** `Zep Enterprise`
- **الملفات الأساسية:** `graphiti_core/edges.py` (علاقات بزمن بداية ونهاية `valid_at / invalid_at`), `graphiti_core/nodes.py`.
- **✅ اللي خدناه:** جدول/مخطط [archive/knowledge/pricing_history.json](archive/knowledge/pricing_history.json) وأولوية الأقدم فالأحدث.
- **🔎 اللي لسه ما خدناهوش:** الرسم المعرفي ثنائي الزمن (`Bi-temporal`): ربط تغيّر السعر والوسيط والسمعة لكل تاجر/مورد على خط زمني عشان تعرف سعر المورد ده زمان vs قبل ما يقفل!

### 13. `Cognee` (`Apache-2.0`) & `Letta` (`MemGPT`, `Apache-2.0`)
- **الروابط:** `https://github.com/topoteretes/cognee` | `https://github.com/letta-ai/letta`
- **✅ اللي خدناه (`Letta`):** الفصل بين الذاكرة السريعة الفعالة (`smart_qa_playbook.json` + `session_context`) والأرشيف التاريخي الكامل (`archive/transcripts/` + `FTS5`).
- **🔎 اللي لسه ما خدناهوش (`Cognee`):** ربط العلاقات بين الكيانات (`GraphRAG`) لاكتشاف شبكات التجار والموردين المشتركين عبر الجروبات!

### 14. `Chatwoot` (`AGPL-3.0`) + 💰 بدائل الـ CRM المدفوعة (`Respond.io`, `WATI`, `AiSensy`, `HubSpot`)
- **الرابط:** `https://github.com/chatwoot/chatwoot` | **الحالة:** `🎯 مرجع لتصميم مراجعة الردود والعلامات`
- **🔎 اللي لسه ما خدناهوش:** واجهة/مؤشر مراجعة وتصنيف للردود (Labels, Canned Responses, Private Notes) لتطوير [archive/knowledge/owner_reply_audit.json](archive/knowledge/owner_reply_audit.json) دون الحاجة لاشتراكات `WATI` أو `Respond.io`.

---

## 5️⃣ أدوات الطوابير، الاعتمادية، والتحكيم المزدوج

### 15. `LiteQueue` + `Prefect` + `DBOS Transact` + `Hatchet`
- **✅ ما طُبّق فعلاً:**
  - `LiteQueue` (`MIT`): مطبقة في جدولي `text_queue` و`media_queue` على `SQLite WAL` بـ [engines/pipeline_orchestrator.py](engines/pipeline_orchestrator.py).
  - `DBOS Transact` (`MIT`) & `Prefect` (`Apache-2.0`): مطبقة في حفظ حالة كل فويس وصورة (`media_items`) + `pipeline_checkpoints` في [guards/checkpoint_arbiter_guard.py](guards/checkpoint_arbiter_guard.py) للاستئناف الدقيق بدون إعادة.
- **🔎 ما لم نأخذه بعد (`Hatchet` — `https://github.com/hatchet-dev/hatchet`, `MIT`):**
  - جدول Rate-Limit ذكي per-provider / per-key للتوازي الآمن مستقبلاً لو شغّلنا أكثر من Worker على مفاتيح مستقلة بدون اصطدام `429`.

### 16. `Gemini Decision 1` + `Jev AI` (`jev-ai.pro`) — بوابة التحكيم المزدوج
- **✅ ما طُبّق فعلاً:** محرك الإجماع `evaluate_consensus` و`probe_configured_judges` في [engines/decision_arbiter.py](engines/decision_arbiter.py) وحدود `config/settings.json` (`>= 0.90` ثقة، `<= 0.05` فرق).
- **🔎 ما لم يبدأ تفعيله على الداتا الحية بعد:** ربط الاستدعاء الشبكي الفعلي لـ `gemini-decision-1` + `01_jev_client.py` لمراجعة الحالات الحرجة عند مرحلة تدقيق الأسعار وردود المالك (`DEC-006`).

---

## 6️⃣ أدوات التيرمينال والمراقبة والتحكم في Git (Terminal TUIs)

### 17. `LazyGit` + `GitUI` + `Textual`
- **`LazyGit`** (`https://github.com/jesseduffield/lazygit`, `MIT`) و**`GitUI`** (`https://github.com/extrawurst/gitui`, `MIT`): غير مثبّتين بعد على الجهاز (`winget install JesseDuffield.lazygit`) — أداة مراجعة فروق التفريغات والـ Git من التيرمينال بدون IDE تقيل (`0%` كوتة Antigravity).
- **`Textual`** (`https://github.com/Textualize/textual`, `MIT`): مكتبة Python TUI (غير مثبّتة بعد) — مستهدفة لبناء لوحة مراقبة تفاعلية في التيرمينال تقرأ `state/worker_status.json` و`pipeline.db` حياً إذا أردت بديلاً تفاعلياً لـ `check_status.ps1`.
