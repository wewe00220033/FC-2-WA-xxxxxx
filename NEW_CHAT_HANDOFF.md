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

# 🤝 بطاقة التسليم الكاملة لاستكمال الشغل في شات جديد (`NEW_CHAT_HANDOFF`)

> **تاريخ التحديث:** `2026-12-07` (`Sprint 14 Readiness Pack — Final Clean Closeout`) — ترقية `SYSTEM_RULES_V1` إلى `11` قاعدة (`Clean Closeout` + `Ask-Before-Guessing` + `Zero-Memory Hostile Audit`)، تحديث قاموس التفريغ `voice_transcriber/glossary.json` (`141` قاعدة تشمل تصحيح `وانك / رنك -> Rank` في المنظم)، واعتماد [`UNIVERSAL_AI_PROMPT.md`](UNIVERSAL_AI_PROMPT.md) + [`OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md`](OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md) | **المشروع:** `D:\WhatsApp_Bridge_Concept` | **الريبو العام:** `https://github.com/wewe00220033/FC-2-WA-xxxxxx` (`main`)
> **المالك:** زيزو | **اللغة الملزمة في الشات:** عامية مصرية مختصرة ومباشرة + قوائم نقطية (ممنوع جداول Markdown العادية في الشات عشان `RTL: On`).

> [!IMPORTANT]
> **لبداية جلسة `Sprint 14` الجديدة فوراً:** اقرأ [`OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md`](OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md) ثم [`UNIVERSAL_AI_PROMPT.md`](UNIVERSAL_AI_PROMPT.md)، واسأل المالك أولاً (`Ask-Before-Guessing`) قبل تعديل أي كود Python!

---

## 1️⃣ وصلنا لإيه دلوقتي؟ (الوضع الحي لحظة التوقف)

- **الوضع الحالي:** منظم المحادثات المتوازي `start_organizer.ps1` (`PID 13788`) **اكتمل بنسبة `100%` (`5,265 / 5,265`, `state: "all_organized_done"`, `db_remaining: 0`)**، واكتمل بناء وتكامل وحدات **`Sprint 13`** بالتعاون مع **`Claude Fable 5.2 Max`** في الجلسة `ses_db260e895ffeDWhKLuOPBLkTg9` بوضع آمن معزول (`sales_fsm.enabled=false` / `shadow_mode=true` افتراضياً و`pricing_live.json` ما زال `published: false` لحين مراجعة المالك في الصباح وحسم `BIZ-BUY-CLIENT` + الأسعار الحية).
- **حالة الطوابير والأرشيف على القرص:**
  - `text_queue`: **مكتمل `100%`** (`16,837` مضغوط + `640` فارغ = **`17,477 / 17,477`**) مع **`5,286`** سجل مفهرس في `SQLite FTS5` داخل `state/pipeline.db`.
  - `backfill_organizer`: **مكتمل `5,265 / 5,265`** باستهلاك `753.118 MB` + backfill كامل لـ **`23`** تفريغاً ناقصاً ليصبح الأرشيف **`5,285`** ملف تفريغ `.md` في `archive/transcripts/` (والمتبقي الوحيد `seq=1` ما زال `media/pending` بلا `ai_organized_json`) + شارد `archive/shards/chats_part_0001.jsonl.gz` (`5.49 MB` لـ `5,286` شات) + ترقية **`100`** بروفايل متتبع إلى `schema 1.1` وفهرسة **`10,575`** هوية مع **`27,397`** حقيقة زمنية محلياً في `state/*.db`.
  - `media_queue`: مكتمل **`36 / 3,682`** شات (متبقي **`3,646`** شات، بإجمالي **`887` فويس** مفرغ + **`1,646` صورة** محللة).
  - **عزل الأسرار والبيانات الحية:** بروفايلات عملاء تيليجرام الحية `tg_*` معزولة في `state/live_profiles/` والأسعار التشغيلية في `state/pricing_live.json` وكلاهما + `pending_owner_questions.json` + `hitl_review_queue.json` + `workspaces/` محجوبون في `.gitignore`.
  - **تقفيل Sprint 10..11 (`Opus 5.5 Max + Fable 5.2 Max`):** تثبيت `System Rules v1` في أول الملفات وربطها فيزيائياً داخل `guards/integrity_guard.py`, بناء مصدر الحقيقة الواحد `engines/domain_registry.py` ودمج ثوابت `config/settings.json` (`Binance USDT`, المراحل, حدود الكميات, حالات `order_ops`, `worker`, `drive_media`), منع تراجع `deal_flow` إلى Stage 3 بعد تأكيد سابق/طلب مفتوح، إزالة حقن `payment_method` من البروفايل في `simulator.py` (اقتراح فقط), قيد الطلب النشط الفردي + `close_order`/`cancel_order` في `order_ops.py`, تنظيف `chat_20` وإعادة بناء `known_summary_ar` وتحديث `updated_at`, وتطوير حزمة Drive/Colab للصور والصوت بكتابة ذرية وإعادة محاولة الأخطاء.
  - **جرد الأدوات والاختبارات (`Sprint 13` متحقق):** **`71` أداة** (`15 adopted` + `11 partial`, `cli.py tools-audit --sync` = `0` أخطاء) | **`141` قاعدة** في `glossary.json` + `arabizi_aliases` | **`299 pytest passed`** (`298/1` مع `PUZZLE_FORCE_STDLIB=1`) + **`185 unittest OK`** + **`evals` (`7/7` بوابات)** + **`verify --public-repo` (`0` أخطاء)**.
  - **جديد Sprint 13 جاهز للاستخدام والتجربة الفورية:** استيراد مخرجات Drive للـ 4 حسابات مباشرة بدون `manifest.jsonl` (`cli.py import-voice-drive --input-dir ...` لـ `.json` و`.md` و`account_lane`) + `cli.py build-rag` + `cli.py search-rag --query "3ayz PS5 bkam"` + `cli.py sales-fsm` + `cli.py self-play --probe-rag` (مع حراسة كاملة في `guards/negotiation_guardrail.py` و`guards/integrity_guard.py`).

---

## 2️⃣ اللي خلص `100%` (ممنوع تعيده من الصفر)

1. **سحب وفك تشفير WhatsApp Business (`com.whatsapp.w4b`):**
   - تم سحب `msgstore.db.crypt15` + قواعد البيانات + **`35,754` ملف ميديا** (`2,618.29 MB`) وفك التشفير محلياً بالمفتاح الـ 64 جوه `extracted/w4b/` (محجوب في `.gitignore`).
   - تم تعدين البيانات الأولي (`archive/ARCHIVE_INDEX.md`, `39` كيان بـ ID ثابت `WA-000001..`).
2. **معالجة كل النصوص وبناء الذاكرة (`text_queue` + `FTS5`):**
   - دمج `663` شات `@lid` في أصحابهم الحقيقيين (`jid_map`).
   - ضغط كل النصوص (`17,477 / 17,477`) وفهرستها في `SQLite FTS5` بدون أي مكالمات API.
3. **بناء عقل وبوت المبيعات الذكي على تليجرام (`@Quotefromyour_bot`):**
   - `engines/bot_brain_builder.py` يبني `archive/knowledge/smart_qa_playbook.json` (`10` سيناريوهات: بيع/شراء كوينز، تحويل فوري/عادي، وسائل الدفع، تضمين/حسابات/بلس/Backup Codes، سنايب وجملة، أمان وبان وضريبة 5%، كروت الشحن، ماتشات/تحديات، تأمين الحسابات Gmail/Outlook).
   - `telegram_bot/simulator.py` + `telegram_bot/smart_sales_bot.py` جاهزان ومجربان، والتوكن محمي محلياً في `config/local_paths.json` فقط.
4. **منظومة الصوت والصور والأمان:**
   - **`engines/vision_router.py` + `engines/chat_organizer.py`:** `ChatGPT_Doko` و`ChatGPT_Shelby` دلوقتي بيشغّلوا الاتنين معاً: قراءة الصور + تنظيم وتحليل المحادثات بالكامل (`summary_ar`, `role_guess`, `faq_cues`, `reply_audit`, `FTS5`, و`archive/transcripts/*.md`).
- **`engines/entity_memory.py` + `archive/knowledge/LEARNED_SKILLS.md` (أنماط `n8n-io/nod` الستة):** ذاكرة الكيانات الـ 5 مع إلزام الاقتباس وتدرج الثقة، المهارات المتعلمة ذاتية التعطيل (`SK-001..SK-005`)، قفل الدور `fence_token` في البوت، تصفية قدرات/صحة المزودين، عزل `<untrusted_chat_data>`، وحارس الحدود المعمارية في `integrity_guard.py`.
- **`RUN_GUIDE.md` + `scripts/*.ps1` + `AGENT_REVIEW_PLAN.md` + `TOOLS_AUDIT_AND_TARGETS.md`:** سكربتات تشغيل وتجربة من التيرمينال الخارجي (`.\scripts\run_smoke_test.ps1` / `.\scripts\start_worker.ps1` / `.\scripts\start_bot.ps1`) + خطة وبرومبت مراجعة الوكلاء الخارجيين + جرد الأدوات الشامل (`28` أداة) + دليل `LazyGit`.
- `engines/vision_router.py`: Failover تلقائي بين `ChatGPT_Doko` و`ChatGPT_Shelby` مع حجب الرقم القومي المصري تلقائياً (`[REDACTED_NATIONAL_ID]`) وتنقية وسوم واجهة Shelby.
   - إصلاح مشكلة توقف `seq 38` (`untranscribable_empty` للأصوات الصامتة القصيرة جداً داخل `voice_transcriber/bridge_worker.py` و`engines/pipeline_orchestrator.py`).
   - نجاح **`15 / 15`** اختبار وحدة في `tests/test_bridge_core.py` وبوابة الأمان `verify --public-repo` (`0` أخطاء) والرفع على GitHub `main`.

---

## 3️⃣ إيه اللي حصل بالتفصيل في مجلد التفريغ `voice_transcriber/`؟ (مقارنة بالأصل)

- **المجلد الأصلي (`C:\Users\USER\Downloads\111\منظومة_التفريغ_الصوتي_الذكي_Gemini\`) سليم 100% ولم يُلمس نهائياً.** عملنا نسخة مستقلة جوه `D:\WhatsApp_Bridge_Concept\voice_transcriber\`.
- **ملفات متطابقة حرفياً مع الأصل (`213` ملفاً):** `config.py`, `prompts.py`, `key_manager.py`, `glossary.py`, `.github/`, `Antigravity/`, إلخ — كلهم زي ما هما بالظبط.
- **ملفان اتضافوا جداد جوه `voice_transcriber/`:**
  1. `bridge_worker.py`: جسر الربط بين `transcriber.py` وطوابير المشروع (`allow_api_calls`, فحص الملف والمفاتيح، وتحويل الفويس الصامت القصير `< 3.5 KB` / `رد بدون نص < 6.5 KB` لـ `untranscribable_empty`).
  2. `roles.json`: إضافة دور **`fc_business`** مخصص لتفريغ فويسات البيزنس (كوينز `PS/Xbox/PC` وحسابات وأكواد).
- **`3` ملفات اتعدّلوا فقط جوه `voice_transcriber/`:**
  1. `transcriber.py`: **تعديل سطر واحد فقط** (إضافة `".opus": "audio/ogg"` في `mime_map` عند سطر ~`845` عشان Gemini يقرأ فويسات واتساب `.opus` مباشرة).
  2. `glossary.json`: اتطوّر من **`49` قاعدة** في الأصل إلى **`125` قاعدة** (مصطلحات ألعاب/بنوك/تأمين حسابات من كلام زيزو والشاتات مع `context_rules` لمنع تشويه العربي، وآخرها إصلاح `g_117` إلى `Two-Step Verification` بدل `2-Step Verification` عشان ما تلزقش فيها `ال`).
  3. `keys.json`: نسخة محلية من الـ **`28` مفتاح Gemini** من `C:\Users\USER\Downloads\keys-1.json` — **محجوبة في `.gitignore`** وممنوع رفعها.
- **ما تم استبعاده/حجبه في `.gitignore` (ولماذا):**
  - استُبعد مجلد `.git/` القديم بتاع الأصل لمنع تعارض الريبو مع `WhatsApp_Bridge_Concept`.
  - حُجبت ملفات التشغيل والأسرار والمساحة الكبيرة (`keys.json`, `keys.txt`, `data/`, `state/`, `logs/`, `incidents/`, `transcripts/`, `memory/`, `drafts/`, `backups/`, `deploy_*.zip`, `زيزو/`, `رابط*`) عشان أمان GitHub.

---

## 4️⃣ اللي لسه فاضل (ما خلصش بعد)

1. **استكمال طابور الميديا (`3,646` شات متبقية من أصل `3,682`):** تفريغ الفويسات بـ Gemini وتحليل الصور بـ `Doko/Shelby` من أول الشات `seq 41` لنهاية الطابور (مع حفظ تلقائي لكل عنصر).
2. **تجربة زيزو التفاعلية لبوت `@Quotefromyour_bot`:** إرسال رسائل نصية/فويس/صورة كبروفة عميل على تليجرام ومراجعة الردود مع زيزو لتحديث `smart_qa_playbook.json` و`zizo_persona_style.json`.
3. **تعدين الموردين وأنماط الأسعار والمرحلة النهائية (`الموردين / الأجانب / ربط CRM`):** بعد انتهاء جزء كبير من شاتات الميديا.

---

## 5️⃣ تحذير الكوتة الذهبي + أوامر التشغيل بدون سحب كوتة Antigravity (`0%`)

- **⛔ ممنوع لأي شات جديد تشغيل `Cron` / `schedule` تلقائي جوه Antigravity** (تكرار استدعاء سياق المحادثة كل 15–30 دقيقة بيستنزف كوتة IDE بسرعة جداً).
- **✅ البديل الصحيح (صفر استهلاك لكوتة Antigravity):** شغّل العامل والبوت في نوافذ PowerShell مستقلة على ويندوز، وهم هيسحبوا بس من مفاتيح `Gemini keys.json` ومزودي الصور:

```powershell
# 1) فحص الأمان والاختبارات والفحص الحي الشامل (فويس + صور + تنظيم محادثات + بوت)
python -X utf8 -m unittest discover -s D:\WhatsApp_Bridge_Concept\tests -v
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py smoke-live
# أو مباشرة عبر السكربت:
.\scripts\run_smoke_test.ps1

# 2) تشغيل عامل تفريغ الفويسات والصور وتنظيم المحادثات في تيرمينالك (0% كوتة Antigravity)
.\scripts\start_worker.ps1
# وضع الصوت فقط المختصر (انتظار أوتوماتيك للساعة 11:00 صباحاً عند نفاد الكوتا):
.\scripts\start_voices_11am.ps1

# 2ب) تصدير/استيراد فويسات للتفريغ عبر Google Drive + Colab (راجع RUN_GUIDE.md للخطوات الكاملة):
.\scripts\drive_voice_sync.ps1 -Action export -DryRun
.\scripts\drive_voice_sync.ps1 -Action export
.\scripts\drive_voice_sync.ps1 -Action import

# 3) تشغيل بوت تليجرام @Quotefromyour_bot في نافذة PowerShell مستقلة
.\scripts\start_bot.ps1

# 4) فحص الحالة وملف السكربتات: راجع D:\WhatsApp_Bridge_Concept\RUN_GUIDE.md
.\scripts\check_status.ps1
```

---

## 6️⃣ ممنوعات ثابتة على أي وكيل جديد

- ❌ ممنوع `Whisper` (`faster_whisper` / `openai-whisper`) — التفريغ بـ `voice_transcriber/` (`Gemini`) فقط.
- ❌ ممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md`.
- ❌ ممنوع كشف أي توكن/مفتاح أو بيانات عملاء تيليجرام (`state/live_profiles/`) أو أسعار تشغيل حية (`state/pricing_live.json`) في GitHub العام (بينما أسعار الكتالوج العامة مسموحة مع حجب أسعار النقل التاريخية عبر `public_repo_sanitizer.py`).
- ❌ ممنوع جداول Markdown (`| col | col |`) في الشات — استخدم قوائم نقطية فقط وكلام مصري مختصر.
- ❌ ممنوع تغيير أو حذف سطور قديمة من `README.md` أو `DECISIONS_HISTORY.md` (الإضافة دائماً في الآخر حسب القواعد).

---

## 📋 برومبت جاهز للنسخ في أول رسالة للشات الجديد (`Sprint 14 Kickoff`)

```text
ابدأ معي Sprint 14 في المشروع D:\WhatsApp_Bridge_Concept بالالتزام التام بـ SYSTEM_RULES_V1 (11 قاعدة — أول كل ملف مرجعي، ولا تترك أي ذيل مفتوح) + UNIVERSAL_AI_PROMPT.md + مخطط OpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md.
أول خطوة قبل لمس أي سطر كود:
1. اقرأ NEW_CHAT_HANDOFF.md وOpenCode/SPRINT14_HOSTILE_AUDIT_AND_BLUEPRINT.md وUNIVERSAL_AI_PROMPT.md وRESUME.md.
2. اعرض لي قائمة بالقرارات المفتوحة أو الملتبسة إن وجدت (Ask-Before-Guessing) — وخصوصاً حدود خزنة EA المؤقتة المشفرة وقت التشغيل التجاري وتفكيك PS4/PS5 وترحيل قاعدة tg_sales_states.
3. بعد موافقتي: نبدأ Phase 0 & Phase 1 ثم نسلم كل دفعة لوكيل Claude Fable 5.2 Max (وبعد نهاية السبرينت نفتح جلسة جديدة نظيفة --no-session + EGM Goldfish لمراجعة عدائية بذاكرة صفر، وننهي بإغلاق نظيف وبلا ذيول ورفع كل التعديلات على GitHub بعد البوابات الـ 6).
```

---

## 7️⃣ مستجدات `DEC-013` + `DEC-014` التشغيلية والحوكمة

- **تدقيق الأدوات الدوري (`cli.py tools-audit --sync`):** أداة تدقيق ديناميكية تتحقق من `state/tools_catalog.json` (`35` أداة ومرجع)، الشواهد (`>=2` للأدوات المحورية)، بقاء `gemini-decision-1` و`jev-ai-pro` بحالة `deferred`، ومزامنة `TOOLS_AUDIT_AND_TARGETS.md` آلياً (`cli.py sync` يشغّلها تلقائياً بجانب `menu-sync` و`prompts-pack --sync`).
- **تشغيل Silero VAD عبر دايمون `Python 3.12` دائم:** العامل الأساسي يبقى على `Python 3.15` بينما يحفظ `vad_gate.py` دايمون `py -3.12` (`--daemon-stdio` + فحص `SHA-256` للنموذج و`fail-open` كامل)، ما يخفض فحص الـ `.opus` الدافئ إلى `~33.2ms`.
- **حماية الطابور وإعادة استخدام الكاش في `pipeline_orchestrator.py`:** `build-queues` ترفض مسح تقدم `queue_chats` إلا بوجود `--force`، وتعيد `run_queue_batch` استخدام `ai_organized_json` المخزن عند `chat_organize_fn is None`.
- **سياسة تنقية الأرشيف المقفول الموحدة (`guards/public_repo_sanitizer.py` + `engines/chat_organizer.py`):** تُترك الإيميلات والأرقام والباسوردات وروابط الفيسبوك التاريخية المقفولة واضحة في `archive/transcripts/*.md` بينما تُزال وسوم `<citation>` والأرقام القومية والتوكنات والأسعار النقدية فقط (شاملةً `ر.س`, `$20`, `بسعر 50`, `ب 2000`, `أو 950`, `200,000`, والأرقام الهندية) بدون مسّ أرقام غير سعرية مثل `1000 عميل` و`1500 موظف`.
- **الهوية الحقيقية للمتجر وحارس الـ `100%` (`guards/persona_guard.py`) وقائمة المطعم (`engines/menu_catalog.py`):** صوت المتجر للعملاء هو **«سنيورة شهد / السنيورة (`#سنيورة_شهد`)»** (وليس «زيزو»)؛ والحارس يستبعد المزود المخالف تلقائياً بعد مخالفتين متتاليتين. كما تم إصلاح كل الـ `28/28` نوايا مصرية في `simulator.py` + `evals` مع حفظ الأسئلة الجديدة خارج القائمة في `state/pending_owner_questions.json` وتأجيل `Actor-Critic / Unsloth / Dual-Judge` في [`FUTURE_ROADMAP.md`](FUTURE_ROADMAP.md).
- **تقفيل الجولة الخامسة (`DEC-015` — P0/P1/P2 Hardening):** قفل تجاوز `sk-` hex في `public_repo_sanitizer.py` وتطهير `67` ملف أرشيف بالكامل من الدولار العربي و`ج` و`£/€` و`[citation]`، فصل ترحيب `/start` و`/help` وفلترة الصور في `smart_sales_bot.py` عن اسم المالك، منع `stderr` deadlock وانزياح `stdout` وقتل شجرة العملية في `vad_gate.py`، تشديد قفل `queue_chats` و`media_items` والحفاظ على `ai_organized_json` في `pipeline_orchestrator.py` و`memory_compactor.py`، وتغطية كل ذلك بـ `53/53` اختبار وحدة و`0` أخطاء في `verify --public-repo`.
- **التقفيل النهائي (`DEC-016` — Ready for Production):** إصلاح `NameError: settings` داخل `run_telegram_bot` باختبار mock حقيقي، تطهير `chat_memories_fts` وقت الكتابة وعزل `ai_organized_json` بتطابق `chat_row_id`، قصر `slots` في `simulator.py` على رسائل العميل فقط، إغلاق `76` وسم GenUI و`لـ 2300` والكسور العشرية وحماية `OVR`، وتحصين الترقيم والفواصل في `persona_guard.py` لتصل `evals` إلى `29/29` واختبارات الوحدة إلى `53/53`.
- **حزمة المراجعة السابعة وبورتابيليتي الاستنساخ النظيف (`DEC-017`):** إضافة `requirements.txt` وتمرير `requests` الاختياري في `smart_sales_bot.py` حتى تنجح كل الـ `55/55` اختبار وحدة في أي بيئة، وإغلاق تسريبات `chat_00059` و`chat_00021` وعروض فئات الحسابات و`💵/🦈` ونقطة نهاية الجملة ووسوم `<Cite>/<grid>/[[src:3]]` مع استعادة `88 OVR` في `chat_00067` وتصفير الأرشيف (`0` مخالفات من أصل `67` ملفاً).
- **تقفيل الأزواج العكسية وأسعار المسافات (`DEC-018`) وإغلاق المراجعات الخارجية رسمياً:** قفل أزواج `(100 و[REDACTED_PRICE])` (`chat_00004:790`) و`بين 1100 و[REDACTED_PRICE]` (`chat_00041:1953`) ونطاقات `4700-/3700-/350-` وأرقام المسافات `5 900، 5 800` (`chat_00065:250`) وأسعار الرانكات مع عزل نفس السطر `[ \t]*` لحماية `MC 94` وFutbin (`56/56` اختباراً حتى بدون `requests`، `29/29` نوايا، `0/67` تسريبات)، وتم الإغلاق الرسمي للمراجعات الخارجية على الكومِت المعتمد `1b9ac95` بإجماع الوكلاء المنفذين بصفر `P0`/`P1`.
- **حزمة المتطلبات المفتوحة وتحديث الأدوات (`DEC-019`):** حفظ كافة متطلبات المالك للمرحلة القادمة في حالة `OPEN` صريحة بدون كود قسري في [`OPEN_BACKLOG_360.md`](OPEN_BACKLOG_360.md) و4 دوسيهات (`01/03/04/06`: الآلة الحاسبة والخصومات عبر المزودين، التسعير المتدرج + VIP + Stop Guard، بروفايلات العملاء 360°، فصل الحوكمة، المتابعة 5 د، الأكواد Bold الـ 6، مراقبة اختفاء الكوينز، GAN Self-Play، 4-Layer + Paid Judge، HITL `صح/غلط/راجع تاني`، إتاحة 17k بأقل مساحة وعداد النت)، وتحديث الأدوات إلى `39` أداة بروابط `n8n-io/nod` الأربعة، مع تحديث `CONVERSATION_QA.md` (`48` دوراً).
