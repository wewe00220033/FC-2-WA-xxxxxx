# 🛠️ سجل المشاكل والتطويرات المقترحة لـ OpenCode & Infinall Bridge

> **تنبيه صارم:** هذا الملف للرصد والتوثيق فقط — ممنوع على وكيل `WhatsApp_Bridge_Concept` تعديل ملفات `D:\SMS\.Open-Code-InfinAll.ai` أو `C:\Users\USER\.config\opencode` حتى لا يتعارض مع الجلسة الجارية حالياً على تطويره (`Infinall AI Verification and Project Files`).
> **سجل اللوجات والردود الحرفية الكاملة لهذه الحوادث:** [`RAW_OPENCODE_TRANSCRIPTS.md`](RAW_OPENCODE_TRANSCRIPTS.md) — اقرأه أولاً لو كنت أنت الجلسة المطوِّرة لجسر `Infinall` لرؤية كل رقم واستدعاء أداة وتفصيلة خطأ حرفياً.

## ✅ تحديث التحقق من جلسة تطوير الجسر (`Infinall AI Verification and Project Files` × `Claude Fable 5.2 Max` — `2026-12-06`)
- **البنود المغلقة رسمياً (`13` بنداً):** `#1` (`/v1/progress`), `#3` (`404 cross-account`), `#5` (تثبيت `"pinned": true` + `<ACTIVE_USER_GOAL_PINNED>` + `Epoch watermark`), `#7 failover` (تدوير `empty_response`), `#8` (استخراج `tool_call` بدون `\n`), `#9` (`partial_chars==0` لا يُصنّف `content_blocked`), `#10` (حفظ 6 أدوات حديثة / `32,000` حرف), `#12` (توزيع متوازن وحماية أدوات الـ handoff), `#13` (إصلاح JSON التلقائي في `toolcall.py`), **`#15`** (تتبع أحدث رسالة بشرية عند الانتقال من Plan إلى Build), **`#16`** (تذكير ذيل الجولة الأولى بالأسماء الفعلية للأدوات + `declared_tools`), **`#17` (`prompting.py`: حماية `phase_anchor` لآخر رسالة بشرية أثناء الضغط + قص آمن على حدود الكلمات `clip_text_at_boundary` بسقف `2,400` حرف بدل القص العشوائي وسط الكلمة)**, **`#18` (`contracts.py` + `chat_engine.py` + `infinall_opencode_bridge.py`: فحص `_probe_conversation_tail` عند `done`/`run_end` الفارغ + تدوير تلقائي `PreDeltaEmptyResponse` على جميع الجولات + وقف حظر `DuplicateBlockShield` على حلقة الأدوات و`compaction_rollover` + إصلاح تقدير `raw_hist_chars` باستخدام `older_tool_max_chars=2400`)**.
- **توجيه الموديلات والجلسات المعتمد الآن (`5` خيارات Max حرة في OpenCode UI):**
  - البقاء في نفس الجلسة عبر `--session <SESSION_ID>` مع حرية التبديل بين الخيارات الخمسة (أو فتح جلسة جديدة عند الحاجة).
  - الخيارات الخمسة: `infinall/claude-fable-5-2#max`, `infinall/claude-opus-5-5#max`, `infinall/gpt-6.2-astra#max`, **`infinall/council-deep#max`** (`💎 Local Deep Council`: `Opus 5.5` + `GPT-6.2 Astra` + `Fable 5.2` + حكم رابع `Fable 5.2 Max` مع بحث قراءة-فقط وخيار `peer_review: off|on|auto`)، و**`infinall/council#max`** (`🏛️ Site Model Council`: مجلس الموقع الرسمي بتركيبته السيرفرية العاملة مع عرض منسق لـ Stage 1/2/3 — أما `gpt-6.2-astra` / `gpt-6-astra` / `gpt-6.2-sol` فترجع `Unavailable` من سيرفر الموقع نفسه عند اختبارها حياً لذا لا تعمل إلا في `council-deep` المحلي).
  - الأدوات العاملة (`14/15` على ويندوز): `read`, `write`, `edit`, `glob`, `grep`, `shell` (`PowerShell 5.1` بـ `;` و`timeout` بالميلي ثانية + `workdir`), `webfetch`, `websearch`, `subagent`, `skill`, `execute`, `useai-compound_useai_read/apply/undo` (`patch`/`bash` غير معلنتين، `question` تتوقف في `--auto`).

---

## 📋 المشاكل والظواهر المرصودة بالدليل

### 1. [✅ مغلق — Bridge Live Process Lag] نقطة `/v1/progress` غير فعالة في البروسيس الحي (`06:47`)
- **الدليل المرصود:**
  - الاختبارات في `infinall_bridge.log` عند `06:45:35` اختبرت `GET /v1/progress` على `testserver` وأرجعت `200 OK`.
  - الفحص الحي على البروسيس الشغال `http://127.0.0.1:8024/v1/progress` عند `06:48` أرجع **`HTTP 404 Not Found`** لأن PID `13136` شغّال منذ `06:40:11` ولم يُعاد تشغيله بعد تعديل الكود.
- **تطوير مقترح للوكيل المطوِّر:**
  - إضافة تذكير/تحقق اختياري في سكريبت الاختبار أو `/health` يقارن `code_mtime` بـ `process_start_time` (مثل حقل `"bridge_restart_needed": true/false`) حتى يعرف أي وكيل أو مراقب أن البورت `8024` يعمل بنسخة أقدم من الكود على القرص.

### 2. [Infinall Upstream — للمراقبة] تكرار `stream_incomplete` بعد ~5,100 حرف على `claude-fable-5-2`
- **الدليل المرصود:**
  - في `D:\SMS\.Open-Code-InfinAll.ai\infinall_incidents.jsonl` ظهر سقوط `stream_incomplete (no_done_marker)` مرتين على حسابين مختلفين (`06:19:08` بعد `5,081` حرف، و`06:21:05` بعد `5,160` حرف)، وأوقفت إضافة `infinall-guard` التكرار التلقائي برسالة التراجع `msg_infinall_fb_...`.
- **تطوير مقترح للوكيل المطوِّر:**
  - عند حدوث `stream_incomplete` مع وجود `partial_chars > 2000` (أي أن الرد كان طويلاً جداً وانقطع قرب النهاية):
    1. توفير إرشاد داخل رسالة الـ fallback يوصي بتقسيم الرد المطلوب ("رد مختصر <= 25 سطراً") بدلاً من إعادة نفس الطلب الضخم حرفياً (الذي قد يسقط عند ~5,000 حرف مجدداً).
    2. فحص إمكانية الحفاظ على النص الجزئي المكتوب قبل الانقطاع في واجهة OpenCode كمرجع، مع تسجيل `partial_chars` وطول `last_prompt` في `infinall_incidents.jsonl` لتحليل عتبة الانقطاع الحقيقية على `claude-fable-5-2`.

### 3. [✅ مغلق — Session Cross-Account 404] خطأ `404 Conversation not found` عند `06:38:44`
- **الدليل المرصود:**
  - ظهر في `/health` (`last_error`) وفي `infinall_incidents.jsonl` خطأ `POST /chat failed (404): Conversation not found.` مع `account: ""` لـ `claude-sonnet-5-5` قبل التعافي بـ `recovery_new_chat` في `06:40:14`.
- **تطوير مقترح:**
  - متابعة عدّاد `conv_reset_once` داخل `infinall_runtime/chat_engine.py:534` عند تدوير الحسابات بين `3` حسابات، وتأكيد أن التبديل لحساب ثانٍ لا يورّث `conversation_id` مملوكاً للحساب الأول.

### 4. [✅ محكوم تشغيلياً بـ #max] ثبات اختيار `variant: "max"` عبر إعادة المحاولة/التكملة
- **الدليل المرصود:**
  - في قاعدة بيانات OpenCode (`session_message`) للجلسة `ses_db687e9a7ffes4BsjxZaLTgQcM`: بدأت الجلسة بـ `variant="high"` (قبل تحديث الإعداد) ثم تحوّل لـ `"default"` عند إعادة المحاولة في `seq=240` رغم أن المالك أراده `Max`.
- **ملاحظة تشغيلية مهمة:**
  - لأن `infinall_bridge_config.json` يفرض `thinking: true` و`effort: "xhigh"` داخل الجسر، يظل السيرفر يرسل `xhigh`، **لكن** تمرير `--model infinall/claude-fable-5-2#max` صراحةً في كل نداء `opencode-cli.exe` يضمن بقاء شريط OpenCode Desktop مضبوطاً على **`Max`** ظاهرياً وفعلياً بدون انحراف لـ `default`.

### 5. [✅ مغلق — Task Amnesia Under `compaction_rollover`] نسيان المهمة الأصلية في الجلسات الطويلة أثناء تعدد خطوات الأدوات!
- **الدليل المرصود (`06:52:58 -> 06:55:22` في `ses_db687e9a7ffes4BsjxZaLTgQcM`):**
  - في الجولة 2 داخل نفس الجلسة القديمة (`compacted_turns` تصاعد من `32` إلى `38` مع `kept_turns=8` وتبديل تلقائي بين `s2***` ← `32***` ← `l2***` في كل خطوة):
    - قرأ `Fable` الملفات المطلوبة وشغّل `cli.py verify --public-repo` وصرّح: *"هضيف قسم الجولة 2 في آخر FABLE_EDIT_SANDBOX.md"*.
    - لكن في الخطوة 3–4 (بعد امتلاء `kept_turns=8` برسائل القراءة المساعدة)، خرج **طلب المستخدم الأصلي** خارج نافذة الـ `8` رسائل ودخل في الملخص المضغوط (`compacted_turns: 36 -> 38`).
    - النتيجة: استدعى `Fable` أداة `edit` **صفر مرة** وأعاد قراءة الملفات وردّ بسؤال عام (*"أيوه، شايف كل حاجة... إيه اللي تحب نعمله دلوقتي؟"*) وترك `FABLE_EDIT_SANDBOX.md` بلا تعديل!
- **التطوير المقترح للوكيل المطوِّر (`D:\SMS\.Open-Code-InfinAll.ai`):**
  1. في `prepare_infinall_turns_with_meta` (`infinall_runtime/compaction.py`): **تثبيت آخر رسالة مستخدم حقيقية (`active_user_goal`)** وعدم إدخالها في الضغط طوال دورة الأدوات الجارية، حتى لو وصل عدد خطوات الأدوات المتتالية داخل نفس الـ turn إلى 6+ خطوات.
  2. عدم تدوير الحساب عبر `compaction_rollover` داخل خطوات الـ tool-calls لنفس الرد إلا لو فاض الحد الفعلي أو سقط الحساب، لأن التدوير المتكرر في كل tool-step يضاعف إعادة القراءة ويزيد احتمال نسيان التعليمات.
- **قاعدة الجلسات المعتمدة بعد الإغلاق:**
  - نستمر افتراضياً في نفس جلسة OpenCode عبر `--session <SESSION_ID>` (أو نفس النافذة) للحفاظ على السياق. نفتح جلسة جديدة نظيفة فقط عند بداية Sprint مستقل، أو إذا تكرر `stream_incomplete` ولم يتعافَ المسار الحالي.

### 6. [ملاحظة JSON CLI] حدث يتيم `step-finish (reason: error)` عند نهاية المخرج رغم نجاح المهمة (`07:24 -> 07:28`)
- **الدليل المرصود (`ses_db6338ce5ffeTwtO7jc6CCrIrZ`, Sprint 1):**
  - في `infinall_turn_logs.jsonl` كل المكالمات العشر رجعت `status: ok` وأنهت الجلسة بنجاح (`reply_chars: 2256`, `PUZZLE_SPRINT1_AUDIT.md` محفوظ ومُتحقق منه).
  - مع ذلك طبع `opencode-cli.exe run --format json` في السطر الأخير (رقم `94`) حدث `step-finish` قديم الطابع (`07:24:11`, `reason: "error"`, `26,129` tokens) بعد انتهاء السطر `93` (`reason: "stop"` عند `07:28:56`).
- **ملاحظة:** المشغّل الآلي لازم يتحقق دائماً من `returncode == 0` وآخر `reason == "stop"` / حالة الملفات الفعلية على القرص قبل افتراض فشل الجلسة بسبب حدث `error` عابر قديم مذيّل في تدفق JSON.

### 7. [Shell Timeout Units (`timeout_ms`) ✅ + `empty_response` Failover ✅ مغلق] خطأ `0.9s` في وحدة `timeout` + `empty_response` في `07:40:23` (`Sprint 2`)
- **الدليل المرصود (`ses_db62ae3deffexxvSi9Q8KV66T8`, Sprint 2):**
  1. **فخ وحدة `timeout` في أداة `shell`:** استدعى النموذج `{"command": "...pytest...", "timeout": 900}` ظناً منه أنها ثوانٍ، فأخذها OpenCode بـ `900ms = 0.9 seconds` ورحّل الاختبار للخلفية مع رسالة انتظار! *(الحل في البرومبت: إلزام النموذج بكتابة `timeout: 180000` بالميلي ثانية دائماً)*.
  2. **`empty_response` عند `compaction_rollover` (`07:40:23`):** `chatcmpl-9cd4a92de95540c8` على حساب `[acc_32]` في الخطوة الأخيرة بعد `compaction_rollover` أرجع `No response came back from the model. Try again.` وسُجل في `infinall_incidents.jsonl`، مع أن الملفات الـ 4 كانت قد كُتبت سليمةً بالكامل على القرص!
- **تطوير مقترح لجسر `Infinall`:** عند رجوع `empty_response` أثناء `handoff_reason == "compaction_rollover"`, إعادة تجربة حساب آخر نظيف مرة واحدة تلقائياً قبل إرجاع `terminal_block` بشرط عدم بدء أي `emitted_delta` (لأنه `partial_chars == 0`).

### 8. [✅ مغلق في `toolcall.py` — Bridge Tool Parser Bug] إسقاط بلوك ```tool_call عندما يسبقه نص بدون سطر جديد! (`07:51:08`, Sprint 3)
- **الدليل المرصود (`ses_db61fdb71ffeHU6FZnRNsgPYLI`, `chatcmpl-c100942c025b4512`, `reply_chars=13905`):**
  - استدعى **Fable 5.2 Max** أداتي `write` معاً؛ الأولى كانت مكتوبة هكذا حرفياً في تدفق الموديل:
    `All context gathered. Writing the guard and tests, then running.```tool_call`
    `{"name": "write", "arguments": {"path": "...\\guards\\pricing_jump_guard.py", ...}}`
  - **النتيجة:** فشل محلل `tool_call` في جسر `Infinall` في استخراج الأداة الأولى لأن ````tool_call` التُصقت بنهاية الجملة بدون `\n` قبلها، فمرّر الـ `13,905` حرفاً كنص عادي للشات ولم يكتب `guards/pricing_jump_guard.py` على القرص، بينما نفّذ الأداة الثانية (`write tests/test_pricing_jump_guard.py`)! ثم انهار `pytest` بـ `ModuleNotFoundError: No module named 'guards.pricing_jump_guard'`!
- **تطوير مهم جداً للوكيل المطوِّر (`D:\SMS\.Open-Code-InfinAll.ai`):**
  - في محلل استخراج ````tool_call` (بداخل `infinall_runtime` / `tool_parser`): السماح بوجود نص قبل ````tool_call` على نفس السطر (أو البحث بـ regex لا يشترط `^\s*` في بداية السطر للفتح `(?<!\\)```tool_call`), حتى لا يضيع استدعاء أداة كتابة ملف كامل بسبب غياب سطر جديد قبل الثلاث علامات!
- **الإجراء الوقائي الفوري عندنا:** تنبيه Fable بأن يضع دائماً `write` / استدعاء الأداة مستقلًا بعد سطر فارغ، ومتابعة `run_fable_sprint.py` بمهلة `900s` (15 دقيقة) مع إبقاء مراقبة Antigravity كل `300s` (5 دقائق).

### 9. [✅ مغلق — Long Thinking Stream Cutoff] انقطاع عند `498.1s` بـ `partial_chars=0` مصنَّف خطأً كـ `content_blocked`! (`08:07:42`, Sprint 4)
- **الدليل المرصود (`ses_db611d5b6ffeE55lf1D963KKx0`, `chatcmpl-d57e56c2a5654bb4`):**
  - عند طلب كتابة موديولين كبيرين معاً (`engines/context_intent_brain.py` + `tests/test_context_intent_brain.py`) في ضربة واحدة، قضى `Fable 5.2 Max` نحو `498,117ms` (`8.3` دقيقة) بوضع `xhigh`، فانتهى البث بصفر حروف (`partial_chars=0`) وعاد من الجسر بـ:
    `classification: "content_blocked"`, `code: "stream_incomplete"`, `non_retryable: true`!
- **تطوير مقترح للوكيل المطوِّر (`D:\SMS\.Open-Code-InfinAll.ai`):**
  1. عدم تصنيف فشل البث ذي **`partial_chars == 0`** على أنه `content_blocked` إذا تجاوز زمن الاتصال سقف البث (`498s` مقابل `stream_sec: 300`) — فهذا انقطاع مهلة/تفكير طويل وليس فلتر محتوى، ويقبل التدوير لحساب آخر بسلامة تامة ما دام `partial_chars == 0` ولم يصل أي دلتا!
  2. مراعاة زيادة `stream_sec` أو إرسال نبض thinking أطول لموديل `claude-fable-5-2` عند `effort=xhigh/max`.
- **الإجراء الوقائي الفوري عندنا (`Rule B`):** تقسيم المهام الكبيرة لـ `Fable 5.2 Max` بحيث يكتب **ملفاً واحداً مركزاً فقط** (`<= 220` سطر) في كل دفعة (`Sprint 4A`: المحرك فقط ← `Sprint 4B`: الاختبارات والتشغيل).

### 10. [✅ مغلق (`keep_recent_full_tools: 6` / `32K`) — Compaction Infinite Re-Read Loop] طمس مخرجات `read` القديمة يسبّب حلقة إعادة قراءة لا نهائية! (`08:23 -> 08:25`, Sprint 5A)
- **الدليل المرصود (`ses_db5fdc9f2ffeSwGlpiMrkUsb1e`, `SEQ 306 -> 406`, `compacted_turns: 12 -> 26`):**
  - في مهمة تعديل `5` ملفات، قرأ `Fable` ملفات `context_intent_brain.py` و`cli.py` و`evals/run_evals.py` في الخطوات `306..362`.
  - لأن `infinall_bridge_config.json:95` يضبط `keep_recent_full_tools: 4` وسقف `80k` يفعّل `compaction_rollover`, اختفت مخرجات القراءة الأولى من السياق المضغوط، فأعاد `Fable` قراءة نفس الملفات الـ 3 بالظبط في `SEQ 390` ثم `SEQ 406` بدون كتابة أي سطر!
- **تطوير مقترح للوكيل المطوِّر (`D:\SMS\.Open-Code-InfinAll.ai`):**
  1. زيادة `keep_recent_full_tools` أو الاحتفاظ بملخص ذكي يحتوي على أسماء الدوال/التوقيعات/أرقام السطور المستخرجة عند ضغط مخرجات `read`، بدلاً من إسقاط محتوى الملف فجأة وإجبار النموذج على إعادة القراءة من الصفر.
- **الإجراء الوقائي الفوري عندنا (`Rule C`):** أي دفعة لـ `Fable 5.2 Max` يجب ألا تتعدى **`<= 2` ملف تعديل (و`<= 3` قراءات قصيرة)** في الجلسة الواحدة (`5A -> 5B -> 5C`) حتى يظل السياق بالكامل تحت سقف التدوير.

### 11. [محكوم بسقف 1200s] Long Session Wrapper Timeout & Strict `fail_closed` Side Effects مهلة الغلاف عند `900s/1200s` والتكلفة الزمنية لتصحيح الاختبارات (`Sprint 7B / 7D`)
- **الدليل المرصود (`ses_db5c54c28ffeMyBh0fnq6EplWc` عند `900s` و`ses_db5977062ffeMrwR3EifohU9nH` عند `1200s`):**
  - في المرتين لم يكن هناك تعليق ولا `compaction_rollover`؛ كان **Fable 5.2 Max** ينفذ تعديلين كبيرين + يصحح حالات اختبار ثم يضرب غلاف `subprocess.run(timeout=...)` بينما الجلسة الخلفية تكمل كتابة الرد الأخير بأمان.
  - كذلك في `unittest` ظهرت مخرجات تحذير `logging.warning("FTS memory search degraded...")` على `stderr`، وهو ما يترجمه بعض مغلفات PowerShell كـ `exit code 1` رغم كون `unittest` أعاد `Ran 146 tests - OK` و`RC=0` تحت Python المباشر.
- **الدروس الوقائية المعتمدة الآن:**
  - رفع سقف `run_fable_sprint.py` إلى `1200s` للدفعات التي تنشئ اختبارات جديدة + تشغيل الفحص النهائي في خطوة مستقلة أو جلسة مكملة (`7D-2 -> 7D-3 -> 7D-4` أنجزت الأخير في `167s` و`262s`).

### 12. [✅ مغلق — Compaction Tool-Drop Hazard] تضخّم ناتج `shell` يفعّل `compaction_rollover` مع فقدان صلاحية أدوات الملفات في دورة الـ Handoff (`Sprint 8A`)
- **الدليل المرصود (`ses_db576dbf7ffeYdIOk4J9Uoaqs8`, `08:52`, `61,878 tokens`, `STDOUT_LEN=694,226`):**
  - أثناء طباعة سكربت استكشافي (`probe_ctx.py` في `%TEMP%`)، تضخّم تدفق JSON لـ `694 KB` دفعة واحدة، وتصادَم اسم وحدة داخله مع حزم المشروع، ثم أظهر الجسر بعد `compaction_rollover` حالة لم يعد فيها في سياق الـ handoff أدوات تعديل (`read/write/shell`).
- **الإجراء الوقائي الصارم (`Prompt Rule D`):**
  - ممنوع كتابة أو طباعة سكربتات استكشاف ضخمة في `%TEMP%`؛ استخدام قراءات `read` المرقّمة القصيرة (`<= 4`) أو استعلام `python -X utf8 -c` مختصر لا يتجاوز `40` سطراً في `stdout`.

### 13. [✅ مغلق عبر auto JSON repair في `toolcall.py` — Malformed Escape in Emitted `tool_call`] تسرب بلوك `tool_call` كنص عادي عند خطأ `json.loads` بدون تنبيه النموذج (`11:18:24`, Sprint 8C-2)
- **الدليل المرصود (`ses_db560368bffeJmET9U5SEQ8C4O`, `chatcmpl-2adb0d4a27554bf2`, `tool_calls=0`, `reply_chars=1258`):**
  - بدأ الموديل الرد صراحةً بـ ````tool_call` لأداة `edit` على `tests/test_rich_profile_brain.py`، لكن احتوت سلسلة `newString` على هروب مفرط (`\"` مكررة/غير صالحة داخل JSON)، ففشل محلل `infinall_runtime` في فك الـ JSON وأسقط البلوك بالكامل كنص محادثة عادي مع `reason: "stop"` فأنهى الجلسة بدون تنفيذ الأداة ولا تنبيه!
- **تطوير مقترح لجسر `Infinall`:**
  - إذا بدأ نص الموديل بوسم ````tool_call` وفشل `json.loads` داخله، محاولة إصلاح JSON خفيف (`repair`) أو إرجاع خطأ تغذية راجعة للنموذج ليعيد المحاولة تلقائياً بدل إنهاء الجلسة بـ `stop` وكأن التعديل قد تم!

### 14. [Sprint 9B-3 Observation — `00-lock360` + `useai-compound` Tool Schema Confusion & Wrapper Child Survival] تداخل مهارة `useai-compound` وبقاء عملية فرعية بعد Timeout (`12:15 -> 12:55`, Sprint 9B-3)
- **الدليل المرصود (`ses_db52c4f30ffej4A7FMyX8KHKed` و`ses_db525c4fbffeHdo5GMh2sR5yT2`):**
  1. في `9B-3` التقط النموذج تلقائياً مهارة `00-lock360` ثم `useai-compound_useai_read` وبعدها أخرج استدعاء `useai-compound_useai_apply` كنص عادي (`tool_call`) مع اسم أداة مفقود على التنفيذ الفعلي، ثم استغرق التكرار بعد حذف الإرشاد في الجلسة الجديدة.
  2. عند انتهاء مهلة `subprocess.run(..., timeout=1200)` في المشغل الخارجي (`run_fable_sprint.py`)، قد تبقى عملية `opencode-cli.exe run ...` الفرعية حيّة في الخلفية على ويندوز ما لم تُغلق شجرة العمليات (`taskkill /T /F` عند timeout).
- **نتيجة الملاحظة العملية:**
  - نجح الاستمرار في نفس الجلسة عبر `--session <SESSION_ID>` خلال انتقالات القراءة والتنفيذ اللاحقة، مع بقاء الأدوات متاحة. يظل إغلاق شجرة العمليات عند timeout إلزامياً للمشغّل الخارجي، وتُفتح جلسة جديدة فقط لبداية Sprint مستقل أو عند تكرر `stream_incomplete`.

### 15. [✅ مغلق في الجسر (`prompting.py`) — Stale `<ACTIVE_USER_GOAL_PINNED>` Across Phase Transition] تعارض الهدف المثبّت عند التحول من خطة (Read-Only) إلى تنفيذ (Build) في نفس الجلسة (`18:28`)
- **الدليل المرصود (`ses_db3db167effeho8warM1DsYKCR`, Turn 1 vs Turn 2/3):**
  - الجولة 1 (كتابة الخطة `SPRINT10_CORE_AND_VOICE_PLAN.md`) نجحت بالكامل في `5m50s` بالتوازي النظيف وبقيت الجلسة تحت `32K`.
  - لكن لأن `<ACTIVE_USER_GOAL_PINNED>` ثبّت قيد الجولة 1 (`"بدون تعديل كود"`) عبر الجولات التالية، استمر النموذج في رفض التعديل عند الجولة 2/3 رغم تلقي أمر تنفيذ صريح، وحاول استدعاء أداة `question` التي فشلت/توقفت في `--auto`.
- **حل الجسر المطبق والمختبَر (`infinall_runtime/prompting.py`):** الإبقاء على `history_part[0]` مثبّتاً لبداية الجلسة، مع تحديث `primary_user_goal` داخل `<ACTIVE_USER_GOAL_PINNED>` ليأخذ **أحدث رسالة مستخدم بشرية حقيقية** (`human_goals[-1]`, حد `2,400` حرف بعد توسيع `#17`) وتفعيله عند أي انتقال مرحلة (`multi_phase_goal`), ما يمنع قيد خطة قديمة من قفل مرحلة `BUILD MODE` التالية في نفس الجلسة (يبقى تجنّب استدعاء `question` إلزامياً في برومبت `--auto`).
- **تحقق حي في الجولة 2 (`2026-12-06`):** نجح الانتقال داخل نفس الجلسة من فحص Read-Only إلى Build Mode؛ تم استلام أحدث هدف بشري وتنفيذ تعديلات المشروع فعلياً بدون استمرار قيد «لا تعدّل» من الجولة الأولى، وبلا استدعاء `question`.

### 16. [✅ مغلق/مُحصَّن في الجسر (`prompting.py` + Telemetry) — Turn-1 Local Tool Bridge Doubt on `claude-fable-5-2#max`] رفض أدوات OpenCode رغم إرسال `9,132` توكن (`18:34`, Sprint 10 Build)
- **الدليل المرصود (`ses_db3cc28a6ffeSyyER3owcA5v6E`, `msg_24c33d7c3001g38za8nCWs4Ir9`, `chatcmpl-e8cf31ddbd1442a4`):**
  - بالفحص المعمق مع جولة `ses_db3db167effeho8warM1DsYKCR` (`9,389` توكن مقابل `9,132` توكن بفارق نص البرومبت `1,023` حرف فقط)، تبيّن أن OpenCode أرسل أدواته كاملة فعلياً (`tools` موجودة)، وأن النسخة الحية قبل آخر ترقية أعادت برومبت السيرفر العام على فابل لأن ذيل رسالة المستخدم لم يكرر أسماء الأدوات الفعلية المعلنة ونصيحة `shell`/`patch`.
- **حل الجسر المطبق والمختبَر:** إضافة `extract_tool_names` وتمرير أسماء الأدوات الفعلية المعلنة إلى ذيل رسالة الجولة الأولى (`[Local Workspace Tool Bridge ACTIVE — Declared tools: ...]`) + تحديث `tool_bridge_clarification` إلى `shell`/`bash`/`patch` + تسجيل `"declared_tools"` رقمياً في `infinall_turn_logs.jsonl` في كل طلب (`test_active_user_goal_updates_across_plan_to_build_phase_and_declared_tools_telemetry`) للرصد اليقيني الفوري لأي جولة قادمة.

### 17. [✅ مغلق في الجسر (`prompting.py`) — Pin Cap Mid-Word Slice & Compacted Phase Turn] قص `human_goals[-1]` عند حد `850` حرفاً لو اتضغطت أحدث رسالة في الجلسة (`19:18`, Sprint 10B)
- **الدليل المرصود (`ses_db3cae694ffeD2bgDVEseRQVKn`, `msg_24c5d4fce0016sWBhRjnD3oBeV`):**
  - بعد +270 حدثاً في نفس الجلسة، انضغطت رسالة التكملة وبقي منها المقطع المثبّت مقصوصاً بعد: *«لا أقدر أكمل بأمان لأن نص الهدف المثبّت اتقطع بعد: ممنوع ي...»* (نتيجة حد الـ `850` حرفاً للمقصوص وعدم تثبيت آخر human turn خارج `omitted`).
- **حل الجسر المطبق والمراجع مع `Claude Fable 5.2 Max`:**
  1. إضافة `phase_anchor` في `infinall_runtime/prompting.py` لحماية وتثبيت أحدث رسالة مستخدم حقيقية (`last_human_alt_idx`) عند دخولها في نطاق الضغط دون المساس بالتناوب أو الـ `middle_ledger`.
  2. بناء `_snap_head_boundary` / `_snap_tail_boundary` / `clip_text_at_boundary` مع رفع `compaction.pinned_goal_max_chars` إلى `2,400` حرف، فلا يُقطع أبداً أي قيد عربي أو إنجليزي في منتصف كلمة (`test_issue17_boundary_safe_clip_and_phase_anchor_preservation`).

### 18. [✅ مغلق في الجسر (`chat_engine.py` + `contracts.py` + `bridge.py`) — Silent Empty `done/run_end` & Premature Rollover] سقوط `claude-opus-5-5#max` عند `32,722` توكن بعد `edit` (`20:11`, Sprint 10C)
- **الدليل المرصود (`ses_db38d368bffenwGVUB7Pl9bgWq`, `prt_24c8da6cd0011ZECtH6VdVZMmi`, `chatcmpl-54f40e69b9354f01`, `6.4s`):**
  - بالفحص الفعلي في `infinall_incidents.jsonl` و`infinall_turn_logs.jsonl`: أغلق خادم المنصة بث `SSE` بحدث `done`/`run_end` بدون أي دلتا نصية (`emitted_delta=False`) أثناء `compaction_rollover`، ولم يتمكن `bridge.py` من تشغيل تدوير الحساب، بل أخرج `[content_blocked] / empty_response` وحظر البرومبت في `DuplicateBlockShield`؛ كما تسبب حساب `raw_hist_chars` الخام في تنشيط `compaction_rollover` مبكراً عند `32K` توكن على `Opus 5.5`.
- **حل الجسر المطبق والمراجع مع `Claude Fable 5.2 Max`:**
  1. في `infinall_runtime/chat_engine.py`: عند `done`/`run_end` مع `emitted_delta=False` يفحص `_probe_conversation_tail` أولاً، ولو ظل فارغاً يرفع `PreDeltaEmptyResponse` لتدوير الحساب تلقائياً لمرة نظيفة (`retry.pre_delta_empty_failovers: 1`) في **كل الجولات** (العادية والـ handoff).
  2. في `infinall_opencode_bridge.py`: إيقاف إدراج `root_sig` في `DuplicateBlockShield.record_blocked_prompt` عند `empty_response` أثناء `tool` loop أو `compaction_rollover` مع تقليص cooldown لـ `10s`، وتطبيق `older_tool_max_chars=2400` في تقدير `raw_hist_chars` قبل آخر `keep_recent_turns*2` جولة لمنع `compaction_rollover` المبكر على `Opus 5.5` و`Astra 6.2` (`test_issue18_empty_done_probe_and_failover_plus_rollover_budget_cap`).

### 19. [Observed Upstream & Refresh Telemetry — للمتابعة]
- **`POST /chat 504`:** ظهر ثلاث مرات بحساب فارغ عند `11:09:55` و`11:16:03` و`13:03:05`؛ الثالثة أثناء `compaction_rollover` وبـ `partial_chars=0`.
- **`transient_refresh_error`:** ظهر `HTTP 502` على `/auth/refresh` عند `14:55:16`، ثم `curl (28)` بعد مهلة `25,009ms` وبدون بايتات عند `19:18:16`.
- **`server_memory_wiped`:** سُجل عند `15:15:46` لحسابين، مع `deleted=24` و`deleted=25`. يلزم متابعة أثره على ذاكرة السيرفر فقط، مع بقاء سجلات المشروع المحلية مصدر الاستمرارية.
- **تنبيه البطء:** سُجل طلب استغرق قرابة `171s` قبل سقف الغلاف `300s`. هو تحذير سعة/زمن وليس فشلاً مثبتاً، ويجب رصده مع `latency_ms` وعدم خفض السقف بناءً على واقعة واحدة.
- **الحالة:** ظواهر upstream/refresh مرصودة وليست عيوباً مثبتة في ملفات هذا المشروع؛ لا تعديل لبنية الجسر من هنا، وتستمر المراقبة عبر `infinall_incidents.jsonl` و`infinall_turn_logs.jsonl`.

### 20. [✅ مغلق في الجسر (`council.py` + `prompting.py` + `chat_engine.py` + `infinall_bridge_config.json`) — مجلس الموقع «كلاود فقط» + ضغط `final-only` مثل المتصفح + إصلاح `401` وسط البث الطويل]
- **أدلة التقييم الميداني وتحليل `HAR 3` (`20:30 -> 23:25`):**
  - استقرار الجسر خلال `Sprint 11/12` (`127/127` جولة `ok` في `20:30–22:24`, وتعافي `#18` آلياً عند `20:45:56`, وتخطي مستودع الواتساب `239 passed in 46.10s`).
  - إثبات سبب سلاسة المتصفح في `HAR 3`: المتصفح لا يرسل Stage 1/2 في `POST /api/chat history[]` (يرسل الحكم النهائي فقط)، مع سقف سيرفري ثابت `57,600` لـ `council`؛ وبسبب سقوط `GPT/GLM/Kimi` في `HAR 3` كان الموقع يتخطى Stage 2.
- **ما طُبّق في الجسر بعد اعتماد `Claude Fable 5.2 Max` (`ses_db2e408ffffeppbZuQI49OGl6Y` -> `VERDICT: PASS`):**
  1. تحويل `council_presets["council"]` إلى **كلاود فقط** (`claude-opus-5-5 + claude-sonnet-5-5 + claude-fable-5-2` ورئيس **`claude-opus-5-5`**) مع إبقاء `council-deep` (`Opus 5.5 + GPT-6.2 Astra + Fable 5.2`) سليماً كما هو.
  2. إضافة markers بنيوية غير مرئية بالرسالة (`mode=site` -> `final-only` مع `400`-char fallback و`neutralize_council_markers` ضد التزوير `M1` + `chairman_label` ديناميكي `m3`، مقابل `mode=local` -> `digest 2000`) وفصل fallback السطر `749` في `infinall_opencode_bridge.py`.
  3. **إصلاح `#20` (`chat_engine.py` `_event_carries_output`):** توحيد احتساب الدلتا الحقيقية لأحداث `answer`/`review`/`final`/`text(dict)` داخل `_stream_run_events` و`chat_stream` لتجديد الـ JWT (`401`) وسط البث واستكمال `?after=` لنفس الحساب بدلاً من `stream_aborted` (`test_midstream_401_after_council_stage1_answer_refreshes_and_resumes_same_account`، **`66/66 Python` + `17/17 Node`**، وبوابة **`11/11` حية** + `LIVE_M1_TURN1/2` بعد الترقية).

### 21. [✅ مغلق في الجسر (`chat_engine.py` + `infinall_bridge_config.json`) — تحريات `.REA` وإنقاذ `504` وتوحيد `401` قبل الدلتا وحماية `interrupted`]
- **أدلة المراجعة المتقاطعة مع [`.REA`](file:///d:/SMS/.REA/infinall-investigation/README.md) والاختبار الحي:**
  - إثبات `LiteLLM + Azure 922K` + مهلة CloudFront (`~28-30s`) + تبديل `FW-GLM-5.3` صامتاً إلى `Kimi`، ومطابقة سلوك واجهة الموقع [`023-vtu0hb5t9.js`](file:///d:/SMS/.REA/infinall-investigation/chunks/023-vtu0hb5t9.js) مع الجسر.
  - استبعاد كاش `summary` السيرفري (`#21D -> SKIP`) بعد مراجعة `Claude Fable 5.2 Max` لتفادي تعارضه مع `<middle_ledger>` المحلي، والإبقاء على `effort="max"` المثبت حياً (`7/7 Fable`, `6/6 Opus`).
- **ما طُبّق واعتُمد في الجسر (`ses_db2791ca3ffeu1Dt1QqU9l0z66` -> `VERDICT: PASS`, `boot_pid=45600`):**
  1. **`#21A` (`_salvage_active_run` + `chat_runs`):** إنقاذ الـ `run_id` عبر `GET /api/v1/chat/api/runs` عند `502/504`/timeout لمنع الـ Runs المكررة.
  2. **`#21B` (`_stream_run_events`):** تحديث التوكن (`401`) على نفس الحساب والـ `run_id` سواء قبل أو بعد أول دلتا مع حارس `30s` للتحقق المزدوج.
  3. **`#21C` (`_consume_frame` + `_is_complete_sse_payload`):** تجميع إطارات SSE متعددة السطور، وحفظ المسافات اللاحقة، وكشف `run_end(status="interrupted")` كـ `incomplete=True`، باجتياز **`70/70 Python (7.701s)` + `17/17 Node (3906.94ms)`** واختبارات `:8024` الحية.

