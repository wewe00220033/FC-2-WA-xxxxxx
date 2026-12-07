# 🛠️ الملف الشامل للأدوات المستهدفة: ما أخذناه، ما تبقّى بداخلها، والمقارنة بالمدفوع (`TOOLS_AUDIT_AND_TARGETS`)

> **آخر مراجعة وتدقيق:** `2026-12-03` | **المصادر الحية:** فحص بيئة Python المحلية (`pip list`) + فحص ملفات `D:\WhatsApp_Bridge_Concept` + بحث حي على `GitHub / Reddit / Hacker News`.
> **الهدف من الملف:** مرجع واحد كامل يجاوب على كل أداة (مجانية مفتوحة المصدر أو مدفوعة): **دي أداة إيه؟ ملفاتها إيه؟ إحنا خدنا منها إيه فعلاً؟ ولسه فاضل جواها إيه ما خدناهوش وعايزين نفحصه أعمق؟ وإيه الأدوات المشابهة والمدفوعة؟**

---

## 📊 ملخص سريع بالحالة الفعلية لكل الأدوات (`71` أداة ومرجع حالياً — كانت `67` في `Sprint 1` و`64` في `T27-00d`)

- **✅ مطبّقة فعلياً بالكود أو مثبّتة على الجهاز (`15`):** `n8n-io/nod` (الأنماط الستة), `voice_transcriber/`, `ChatGPT_Doko`, `ChatGPT_Shelby`, `wa-crypt-tools` (`0.1.0`), `whatsapp-chat-exporter` (`0.13.1`), `Silero VAD (ONNX)`, `WHAPA (Read-Only SQL)`, `Graphiti (Bitemporal pattern)`, `LiteQueue` (SQLite), `LangMem` (ضغط الذاكرة), `DBOS Transact` (Gate 3), `Prefect` (Checkpointing), `Happycapy`, `git-lfs-sharding`.
- **🟡 استلهمنا منها جزءاً ولسه فيها ملفات/أفكار قيمة (`6`):** `Mem0`, `NeMo Guardrails (patterns)`, `Instructor (patterns)`, `Letta`, `Hatchet`, `Windmill`.
- **🎯 أدوات مستهدفة للمراحل القادمة (`40`):** تشمل أدوات العرض والتيرمينال (`LazyGit`, `GitUI`, `Textual`, `Datasette`, `whatsapp-msgstore-viewer`, `CryptX`) + أدوات الأتمتة والتقييم والبحث الدلالي (`Sim Studio`, `Activepieces`, `Cognee`, `Chatwoot`, `sqlite-vec`, `FastEmbed ONNX`, `RapidOCR`, `Hypothesis`, `Promptfoo`, `PyArabic`, `RapidFuzz`, `Tenacity`, `sqlite-utils`, `DuckDB`, `pytest-rerunfailures`, `DSPy`, ومرجع `LightRAG` المعماري المستبعد كتبعية) + ترشيحات `OSS Scout (f54e588c)` لـ `DEC-027` (`transitions`, `python-statemachine`, `model2vec`, `bm25s`, `semhash`) + أدوات النواة المرنة (`pluggy`, `jsonschema`, `pydantic-settings`) + حزمة جولة `#80` من **GitHub + Reddit + GitLab** (`semantic-router`, `adversarial-code-loop`, `sqlite-memory`, `gitlab-ai-gateway`) + `Unsloth`, `TEN VAD`, `Pydantic v2`, `LangGraph`, `python-telegram-bot`.
- **⏸️ مؤجلة بقرار المالك (`5`):** `Gemini Decision 1`, `Jev AI`, `Hugging Face TRL (Actor-Critic)`, `ImageHash`, `gspread`.
- **📐 مراجع ومنافسات مدفوعة للمقارنة (`5` — `benchmark`):** `SalesGPT`, `Elcomsoft / iCareFone / Dr.Fone / MobileTrans`, `TeleMessage / Smarsh / LeapXpert / Global Relay`, `Respond.io / WATI / AiSensy`, `Deepgram Nova-2 / AssemblyAI`.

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
- **🔎 إيه اللي لسه ما خدناهوش:** قواعد إضافية مثل `chatsettingsbackup.db.crypt15`؛ بينما `wa.db` **مفكوكة التشفير بالفعل ومربوطة قراءةً فقط (`mode=ro`)** في [`engines/profile_dual_store.py`](engines/profile_dual_store.py) و[`engines/whapa_readonly.py`](engines/whapa_readonly.py).

### 3. `WhatsApp-Chat-Exporter` (`KnugiHK`) — تصدير الشاتات
- **الرابط والترخيص:** `https://github.com/KnugiHK/WhatsApp-Chat-Exporter` | `MIT` | **الحالة:** `✅ مثبّتة (`whatsapp-chat-exporter==0.13.1`) ومستخدمة بالكامل`
- **الملفات/الموديولات الأساسية:** `WhatsApp_Chat_Exporter/android_handler.py`, `extract_encrypted.py`, `utility.py`.
- **✅ إيه اللي خدناه منها فعلاً:** صدّرنا عبرها `20,520` ملف HTML و`20,501` ملف JSON داخل `extracted/w4b/exported/` عبر [decrypt_w4b.ps1](decrypt_w4b.ps1).
- **🔎 إيه اللي لسه ما خدناهوش:** ربط أسماء العرض (`display_name`) من `wa.db` داخل تقاريرنا عند دمج أرشيف الكيانات `archive/contacts/`.

### 4. `WHAPA (WhatsApp Parser)` — ✅ تم استلهام استعلامات القراءة فقط الآمنة (`Read-Only SQL`)
- **الرابط والترخيص:** `https://github.com/B16f00t/whapa` | `GPL-3.0` | **الحالة:** `✅ مطبّقة استعلامات Read-Only في engines/whapa_readonly.py (بدون whamerge.py)`
- **تحذير Issue #251 الموثّق:** أداة `whamerge.py` مكسورة على هيكل واتساب الحديث (`UNIQUE constraint failed`) — مستبعدة نهائياً.
- **✅ إيه اللي خدناه منه فعلاً:** ربط `jid_map` + أولوية `wa_contacts` + قراءة `group_participant_user` (`rank=0/1/2`) و`message_system` (`whacodes.py`) وأنشط التجار عبر `PRAGMA table_info` الآمن داخل [engines/whapa_readonly.py](engines/whapa_readonly.py) (`cli.py whapa-groups`).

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
  - أضفنا [bridge_worker.py](voice_transcriber/bridge_worker.py) + عزلنا `28` مفتاح في `keys.json` + أضفنا دور `fc_business` في [roles.json](voice_transcriber/roles.json) وفعّلناه في [settings.json](voice_transcriber/settings.json) + أضفنا سطر `.opus -> audio/ogg` في `transcriber.py` + طوّرنا `glossary.json` لـ `141` قاعدة (بما فيها تصحيح `وانك / رنك -> Rank` في المنظم).
- **🔎 إيه اللي لسه جوه `voice_transcriber/` ما استغليناهوش بالكامل في الجسر:**
  - ميزة **السبك الثلاثي (`Synthesizer` / `Shelby` polish layer)** في `voice_transcriber/prompts.py` (`compose_synthesis_prompt`): حالياً `bridge_worker.py` بياخد التفريغ الخام من Gemini ويعدّي عليه `glossary.apply(target="polished")` محلياً بدون جولة `polish` ثانية؛ ده ممتاز للسرعة (7 ثواني للفويس)، خصوصاً بعد ما خلّينا `Doko/Shelby` ينظموا الشات كله في `chat_organizer.py`.

### 8. `Silero VAD` — ✅ تم بناء البوابة المحلية الخفيفة (`ONNX` بدون `PyTorch`)
- **الرابط والترخيص:** `https://github.com/snakers4/silero-vad` | `MIT` | **الحالة:** `✅ تم سحب نموذج silero_vad.onnx + بناء voice_transcriber/vad_gate.py (صفر PyTorch)`
- **تنبيه الاعتماديات:** تثبيت `pip install silero-vad[onnx-cpu]` الرسمي يسحب `torch>=1.12.0` (`~700 MB`)؛ لذا عزلنا وزن `silero_vad.onnx` (`2.2 MB`) وشغّلناه بـ `onnxruntime` + `numpy` + `ffmpeg` في الذاكرة مع `fail-open` كامل إذا غابت مكتبات التشغيل.
- **✅ اللي مطبّق الآن:** بوابة [vad_gate.py](voice_transcriber/vad_gate.py) (`input[1,576]` + `state[2,1,128]` + `sr=16000`، عتبة `speech_ms < 450ms` أو `max_prob < 0.35`) مربوطة قبل استدعاء Gemini داخل [bridge_worker.py](voice_transcriber/bridge_worker.py).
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

### 12. `Graphiti` (`Zep`, `Apache-2.0`) — ✅ مطبّق نمطها ثنائي الزمن + `memory-lint` محلياً
- **الرابط:** `https://github.com/getzep/graphiti` | **المدفوع:** `Zep Enterprise`
- **✅ اللي خدناه وطبقناه محلياً (`0` اشتراك، على SQLite):** جدول `temporal_facts` ثنائي الزمن (`valid_at`, `invalid_at`, `recorded_at`, `superseded_by`) + استعلام نقطة الزمن `get_fact_as_of` + أرشفة الحقائق القديمة غير المؤكدة بعد 60 يوماً (`run_memory_lint`) بدون حذف تاريخي داخل [engines/bitemporal_memory.py](engines/bitemporal_memory.py).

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

---

## 7️⃣ أدوات التدريب المستقبلي والحماية والصوتيات الإضافية (`DEC-014 — Future & Security`)

- **`Unsloth` (`unsloth-grpo-dpo`)** (`https://github.com/unslothai/unsloth`, `Apache-2.0`) — 🎯 **مستهدف مستقبلاً (`FUTURE_ROADMAP.md` — صفر تثبيت الآن):** تقطير نموذج محلي (`Qwen`) بأسلوب «سنيورة شهد» المعتمد من الحارس فقط إذا تغيّر تسعير المزودات السحابية مستقبلاً.
- **`Hugging Face TRL` (`trl-actor-critic`)** (`https://github.com/huggingface/trl`, `Apache-2.0`) — ⏸️ **مؤجل لما بعد الإطلاق (`deferred`):** مرجع حلقة `DPOTrainer / GRPOTrainer` (`Actor-Critic`) لترتيب جودة الردود دون كسر حارس الهوية أو اختراع الأسعار.
- **`NVIDIA NeMo Guardrails` (`nemo-guardrails`)** (`https://github.com/NVIDIA/NeMo-Guardrails`, `Apache-2.0`) — 🟡 **جزئي (`partial`):** طبّقنا فلسفة الـ `Output Rail` في بايثون خفيف عبر [`guards/persona_guard.py`](guards/persona_guard.py) مع استبعاد المزود المخالف آلياً.
- **`TEN VAD` (`ten-vad`)** (`https://github.com/TEN-framework/ten-vad`, `Apache-2.0`) و**`sherpa-onnx`** (`https://github.com/k2-fsa/sherpa-onnx`, `Apache-2.0`) — 🎯/📊 **قياس مستقبلي:** مراجع صوتية عبر ONNX للمقارنة بعد اكتمال الطابور (**ممنوع تماماً** أي استخدام لوحدات `Whisper` بداخل `sherpa-onnx` التزاماً بـ `DEC-002`).

---

## 8️⃣ أدوات DEC-025 (رؤية، بحث دلالي، تصفح وتقييم — بلا PyTorch وبلا Whisper)

- **RapidOCR (`rapidocr`)** (https://github.com/RapidAI/RapidOCR, Apache-2.0) — 🎯 **مستهدف مستقبلي (`target`):** قراءة الأكواد وجداول الأسعار على `ONNX Runtime` داخل بيئة `py -3.12` المعزولة عند فتح ملف الصور/أسعار OCR مستقبلاً.
- **sqlite-vec (`sqlite-vec`)** (https://github.com/asg017/sqlite-vec, Apache-2.0 / MIT) — 🎯 **مستهدف (`target`):** بحث متجهي خفيف داخل SQLite بجانب FTS5 للعامية المصرية (**يتفعل مع FastEmbed ONNX بعد اكتمال تنظيم الـ 5,265 شات**).
- **Datasette (`datasette`)** (https://github.com/simonw/datasette, Apache-2.0) — 🎯 **مستهدف (`target`):** تصفح Read-Only فوري لقواعد المعرفة والبروفايلات دون أي تعديل حي.
- **Promptfoo (`promptfoo`)** (https://github.com/promptfoo/promptfoo, MIT) & **Hypothesis (`hypothesis`)** (https://github.com/HypothesisWorks/hypothesis, MPL-2.0) — 🎯 **مستهدف (`target`):** مصفوفات اختبارات Red-Teaming للبرومبت وتوليد آلاف الكسور والأرقام عشوائياً لاختبار Stop-Guard.
- **ImageHash (`imagehash-dedup`)** & **gspread (`gspread`)** — ⏸️ **مؤجلتان بقرار المالك (`deferred`):** مع تأجيل رفع الـ 22,388 صورة وتأجيل ربط Google Sheets لما بعد دخول السوق.

---

## 9️⃣ أدوات DEC-026 المقترحة (خطة مستقبلية موثقة — بدون تثبيت أو تفعيل فوري الآن)

> **قاعدة المالك المعتمدة (DEC-026):** تُسجل الأدوات هنا ببيان **الوظيفة + الفائدة + الأضرار/التحفظات + موعد التفعيل ولماذا نؤجلها الآن** حتى لا تتوه في أي جلسة جديدة ولا تُثبّت بلا داعي الآن.

- **Instructor (`instructor-guardrails`)** (https://github.com/567-labs/instructor, MIT) — 🟡 **مطبّق نمطياً (`partial`):**
  - **الوظيفة والفائدة:** إلزام الـ LLM بمخرجات مهيكلة محققة عبر Pydantic/JSON مع تصحيح ذاتي عند الخطأ في السعر أو الهوية (يحل **ARB-Q3** ومصنع القوالب).
  - **التحفظ:** زيادة جولة تصحيح مع الموديلات الضعيفة؛ لذلك طُبّق في `DEC-026` الحارس الحتمي المدمج أولاً (`simulator.py` + `gan_trainer.py`) على أن تتفعل المكتبة الكاملة مع **قوالب كل Model المعزولة (`DEC-027`)**.
- **Qdrant FastEmbed (ONNX Only) (`fastembed-onnx`)** (https://github.com/qdrant/fastembed, Apache-2.0) — 🎯 **مستهدف مؤجل (`target`):**
  - **الوظيفة والفائدة:** توليد Embeddings دلالية محلية بدون PyTorch لتكميل `sqlite-vec` وفهم مرادفات العامية المصرية (الفايف مقابل PS5).
  - **الأضرار / التحفظات:** يحتاج تحميل موديل ورامات وتشغيله جوه `py -3.12` (لا يتوفر wheel مباشر على Python 3.15). **موعد التفعيل:** بعد انتهاء طابور `backfill_organizer` الكامل وبناء فهرس Hybrid RAG.
- **PyArabic (`pyarabic`)** (https://github.com/linuxscout/pyarabic, GPL-3.0) — 🎯 **مستهدف (`target`):**
  - **الوظيفة والفائدة:** توحيد التشكيل والهمزات والأرقام العربية الهندية وقت البحث وفحص الرقم القومي.
  - **التحفظات:** ممنوع تطبيقه على النص **الخام (File 1)** حتى لا يتغير أصل رسالة العميل؛ يُفعّل فقط في طبقة البحث/التطبيع لاحقاً (وقد دعمنا تطبيع الأرقام والكسور المصرية مباشرة محلياً في الكود اليوم!).
- **RapidFuzz (`rapidfuzz`)** (https://github.com/rapidfuzz/RapidFuzz, MIT) — 🎯 **مستهدف مؤجل (`target`):**
  - **الوظيفة والفائدة:** مطابقة تقريبية سريعة للأخطاء الإملائية في المحافظ وألقاب التجار.
  - **التحفظات:** عتبة تشابه منخفضة تخلط الأسماء المتقاربة؛ **موعد التفعيل:** عند ترقية `investigate_identity_claim` بعد اكتمال استخراج ألقاب `CRM-Q3` وضبط عتبة >= 85%.
- **Tenacity (`tenacity`)** (https://github.com/jd/tenacity, Apache-2.0) — 🎯 **مستهدف مؤجل (`target`):**
  - **الوظيفة والفائدة:** توحيد سياسات إعادة المحاولة (`backoff + jitter`) ومنع تكرار الطلبات السريع عند انقطاع المزودين.
  - **التحفظات:** كثرة المحاولات تهدر باقة النت لو السيرفر ساقط؛ **موعد التفعيل:** عند دمج محولات الشبكة بحد أقصى 2-3 محاولات.
- **sqlite-utils (`sqlite-utils`)** & **DuckDB (`duckdb`)** (Apache-2.0 / MIT) — 🎯 **مستهدفتان للتقارير والتحليل فقط (`target`):**
  - **الوظيفة والفائدة:** تنظيف استعلامات FTS5 وتحويل الشاردات `.jsonl.gz` لتقارير واستعلامات SQL تحليلية في جزء من الثانية.
  - **التحفظات:** أدوات CLI للمالك فقط — لا تُحمّل داخل عملية بوت التليجرام الحية. **موعد التفعيل:** بعد إغلاق كامل الشاردات والبدء في تقارير المالك.
- **pytest-rerunfailures (`pytest-rerunfailures`)** (https://github.com/pytest-dev/pytest-rerunfailures, MPL-2.0) — 🎯 **مستهدف (`target`):** تكرار اختبارات التوازي آلياً في بيئة التطوير للتأكد من عدم عودة أعطال الـ Race Condition.

---

## 🔟 أدوات DEC-027 المقترحة للمراجعة (إغلاق الصفقة «من طقطق لسلام عليكم» + GraphRAG + Self-Play — صفر تثبيت الآن)

> **تجميد تنفيذي (`الجولة #65`):** مسجلة في الخطة المقترحة [DEC-027_PROPOSED_PLAN.md](DEC-027_PROPOSED_PLAN.md) لمراجعة الوكلاء الخارجيين فقط — **بدون أي تثبيت أو كتابة كود تنفيذ لـ `027` الآن**.

- **LightRAG (`lightrag`)** (https://github.com/HKUDS/LightRAG, MIT) — 🎯 **مرجع معماري فقط (تم استبعاده كتبعية ثقيلة في `DEC-027 v2`):**
  - **الوظيفة والفائدة:** مرجع لفكرة الـ `GraphRAG` ثنائي المستوى (كيانات + علاقات) فوق الـ RAG السطحي.
  - **التحفظات والبديل المعتمد في `DEC-027 v2`:** يستهلك مكالمات LLM إضافية مضاعفة لكل مقطع مع عبء تثبيت، ولذا استُعيض عنه وعن `graphiti-core` (تطلب Neo4j/Docker) في خطة `DEC-027 v2` بجداول **`Bitemporal SQLite` المحلية + `FastEmbed ONNX / sqlite-vec`** المشتقة في `state/` بدون مكالمات LLM إضافية.
- **SalesGPT (`salesgpt`)** (https://github.com/filip-michalsky/SalesGPT, MIT) — 📐 **مرجع معماري (`benchmark`):**
  - **الوظيفة والفائدة:** نموذج واضح لإدارة مراحل البيع («من طقطق لسلام عليكم»: الترحيب ← التأهيل ← عرض السعر ← معالجة الاعتراض ← قفل الصفقة) مع أدوات الاستعلام، منعاً لترك العميل بدون خطوة تالية.
  - **التحفظات وموعد التفعيل:** لا يُركّب كـ LangChain ثقيل أعمى بل نستلهم/نبني نمطه ببايثون نقي مربوطاً بـ `pricing_calculator.py` وروح `#سنيورة_شهد` في المراحل `1..4` من [`DEC-027_PROPOSED_PLAN.md`](DEC-027_PROPOSED_PLAN.md) عند اعتماد المالك.
- **DSPy (`dspy`)** (https://github.com/stanfordnlp/dspy, MIT) — 🎯 **مستهدف مقترح (`target`):**
  - **الوظيفة والفائدة:** تحويل برومبتات البيع والرد إلى توقيعات وموديولات تتحسن تلقائياً عبر تجارب المحاكاة الذاتية رايح جاي (`Self-Play`) بالقياس على إتمام الصفقة ودقة السعر بدلاً من التعديل اليدوي الهش.
  - **التحفظات وموعد التفعيل:** يتطلب دالة تقييم صارمة ومحددة (`Deal Outcome + Stop-Guard + HITL ARB-Q3`) ومراجعة المالك لأي تعديل قبل تفعيله في القالب الحي.
- **مرشحات كشّاف المصادر المفتوحة (`OSS Scout Gist f54e588c` — مجمّدة التنفيذ حتى `BIZ-BUY-CLIENT` + `GO`):**
  - **`transitions` (`pytransitions/transitions`, MIT)** & **`python-statemachine` (`fgmacedo/python-statemachine`, MIT):** 🎯 مكتبتا بايثون نقية خفيفة لبناء `sales_state_machine` في `T27-04` (يُختار واحدة أو `Pure Python` فقط بدون `LangChain` ومع انتقالات رجوع لتعديل العميل).
  - **`model2vec` (`MinishLab/model2vec`, MIT)** & **`bm25s` (`xhluca/bm25s`, MIT):** 🎯 بديلا اختبار مقاس بـ `NumPy` فقط (بدون `[train]`/`PyTorch`) لطبقة `T27-07 Hybrid RAG`؛ شرط الاعتماد التفوق بنسبة `>= +5% Recall@5` على `FastEmbed ONNX` و`SQLite FTS5` على `200` سؤال مصري/فرانكو حقيقي.
  - **`semhash` (`MinishLab/semhash`, MIT):** 🎯 أداة أوفلاين لبناء وتنقية `evals/golden_dialogues.json` (`T27-03A`, نصوص فقط بدون وضع الصور لتجنب `PyTorch`).
  - **ملاحظات تنقية وتنظيف الكتالوج (`Catalog Hygiene`):**
    - **`protectai/llm-guard`:** مستبعدة رسمياً — المستودع أُرشِف (`Archived` في يوليو 2026) وتغنينا عنها حراسنا المحلية (`persona_guard.py`, `public_repo_sanitizer.py`, `untrusted_fence.py`) + نمط `Canary Token` المستلهم في 5 أسطر من `deadbits/vigil-llm` (`Apache-2.0`).
    - **`ImageHash` & `RapidOCR`:** موجودتان مسبقاً في القسم `8️⃣` (`imagehash-dedup` مؤجلة مع الـ `22,388` صورة، و`rapidocr` مستهدفة في `py -3.12`) وليستا مفقودتين.
    - **منع التكرار النظري:** مراجع الطوابير (`Prefect` / `DBOS` / `Hatchet`) ومراجع الذاكرة (`Mem0` / `LangMem` / `Letta` / `Graphiti`) تُحفظ في جدول واحد على `SQLite` بدون تداخل، مع الإبقاء على `smart_sales_bot.py` المستقر بدون نقل مكلف لـ `aiogram` الآن.
  - **أدوات النواة المرنة والعقود (`Modular Puzzle Kernel — بحث حي 2026-12-06`):**
    - **`pluggy` (`pytest-dev/pluggy`, MIT):** 🎯 مدير الخطافات القياسي لبناء قطع البازل (`@hookspec` / `@hookimpl`) بعزل كامل لكل وحدة (موجود بالفعل في بيئة بايثون ومختبر عبر `pytest`).
    - **`jsonschema` (`python-jsonschema/jsonschema`, MIT):** 🎯 التحقق الحتمي من عقود JSON وقوالب التجارة ومخرجات المزودين الضِعاف مع تغذية أسباب الرفض لإعادة التوليد.
    - **`pydantic-settings` (`pydantic/pydantic-settings`, MIT):** 🎯 عقد تحميل وتدقيق إعدادات البيئة والتسعير وحدود التشغيل مع الحفاظ على التوافق مع الاستنساخ النظيف (`stdlib fallback`).

<!-- TOOLS_AUDIT_AUTO_START -->
## 🤖 الملخص الآلي لتدقيق الأدوات (`tools-audit --sync`)

- **إجمالي الأدوات المسجلة:** `71` | **آخر تحديث للكتالوج:** `2026-12-06T09:00:27+02:00`
- **التوزيع حسب الحالة:** `adopted=15` | `partial=11` | `target=36` | `deferred=5` | `benchmark=4`
- **أدوات تحتاج مراجعة دورية (`stale`):** `0` (`لا يوجد`)
- **ملخص أدلة الأدوات الرئيسية (`key_tools`):**
  - `silero-vad` (`adopted` | `2` روابط موثقة): https://github.com/snakers4/silero-vad, https://github.com/snakers4/silero-vad/wiki
  - `whapa` (`adopted` | `2` روابط موثقة): https://github.com/B16f00t/whapa, https://github.com/B16f00t/whapa/issues/251
  - `graphiti` (`adopted` | `2` روابط موثقة): https://github.com/getzep/graphiti, https://help.getzep.com/graphiti
  - `n8n-nod` (`adopted` | `4` روابط موثقة): https://github.com/n8n-io/nod, https://nod.n8n.io, https://nod.n8n.io/docs/, https://blog.n8n.io/meet-nod/
  - `wa-crypt-tools` (`adopted` | `2` روابط موثقة): https://github.com/ElDavoo/wa-crypt-tools, https://pypi.org/project/wa-crypt-tools/
  - `lazygit` (`target` | `2` روابط موثقة): https://github.com/jesseduffield/lazygit, https://github.com/jesseduffield/lazygit/blob/master/docs/keybindings
<!-- TOOLS_AUDIT_AUTO_END -->
