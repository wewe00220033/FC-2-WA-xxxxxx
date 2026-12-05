# 📜 سجل «رايح جاي» الحرفي — الجزء `16/18` (الجولات `#60` ← `#60`)

> استخراج حرفي كامل 100% من [`CONVERSATION_QA.md`](../../CONVERSATION_QA.md) مقسّم بأقل من 220 KB لسهولة قراءته كاملاً عبر الويب لأي وكيل بدون بتر.

---
## جولة #60 — `2026-12-05T09:56:56+02:00` (voice+chat) | طول السؤال: `138422` حرف | طول الرد: `8366` حرف

### 🎙️ كلام / سؤال زيزو (كامل حرفياً):
## 1. نطاق القراءة والبيئة

- **المستودع والكومِت المفحوص:** `https://github.com/wewe00220033/FC-2-WA-xxxxxx` على فرع `main` عند الكومِت **`7bc97e12680d1668e9367dd4e6d310e2865c6180`** (`DEC-025`) داخل استنساخ نظيف ومعزول للقراءة فقط في `/home/user/FC-2-WA-xxxxxx` (`git status --short` فارغ تماماً ولم يُمس أي ملف حي أو `state/pipeline.db`).
- **البيئة المتاحة فعلياً أثناء الفحص:**
  - **بيئة `Shell / Git Clone / Python 3`:** متوفرة بالكامل؛ تم تشغيل أوامر التحقق الأربعة الرسمية + كامل اختبارات `voice_transcriber` عبر `pytest` + 7 اختبارات `Dry-Run` معزولة بالكامل في `/tmp`.
  - **البحث الحي على الويب (`web_search`):** متوفر بالكامل؛ استُخدم للتحقق الحي من روابط GitHub الفعلية لكل أداة OSS مقترحة في القسم 5 دون أي روابط أو أسعار مختلقة.
- **الملفات التي فُتحت وفُحصت بالكامل عند `7bc97e1`:**
  - المصادر الحرفية للمالك: `zizo/CONVERSATION__________QA.md` (كامل الـ 628 سطراً)، `zizo/CONVERSATION_QA.md`، `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md`، `zizo/ZIZO_MEMORY_360.json`، و`zizo/qa_parts/part_13_turns_56_56.md` (مع التحقق من سلسلة `part_01..part_13`).
  - وثائق الحوكمة والكتالوج: `OPEN_BACKLOG_360.md`، `TOOLS_AUDIT_AND_TARGETS.md`، `INDEX.md`، `state/tools_catalog.json` (`48` أداة)، ومراجعة `git diff 8a31890..7bc97e1` و`git diff ca53f98..7bc97e1` بالكامل.
  - موديولات الكود المعدلة والحساسة: `.gitignore`، `config/settings.json`، `cli.py`، `engines/profile_dual_store.py`، `engines/pricing_calculator.py`، `engines/gan_trainer.py`، `engines/order_ops.py`، `engines/backfill_organizer.py`، `engines/archive_packer.py`، `engines/net_meter.py`، `guards/integrity_guard.py`، `guards/persona_guard.py`، `guards/public_repo_sanitizer.py`، `telegram_bot/simulator.py`، `telegram_bot/smart_sales_bot.py`، `voice_transcriber/`، و`tests/test_enterprise_suite.py`.
- **نطاق غير متاح محلياً:** قاعدة البيانات الحية `state/pipeline.db` وملف `config/local_paths.json` غير منشورين على GitHub (كما يجب أمنياً)، لذا أي حالة حية بداخلهما خارج السجلات المنشورة تُعامل كـ `[غير مؤكد من القراءة المتاحة]`.

---

## 2. التحقق من إصلاحات `DEC-025` ومطابقة المتطلبات بالكود الفعلي

- **الرقم القومي والخصوصية (`engines/profile_dual_store.py` + `guards/public_repo_sanitizer.py`):**
  - `[✅ منفذ بالكود ومختبر بدليل]` منع قص 11 رقماً من جوه الرقم القومي كموبايل مكشوف: `engines/profile_dual_store.py:18-19,204-208` يستخرج الأرقام القومية الـ 14 رقم أولاً (`_NID_RE = re.compile(r"(?<!\d)[23]\d{13}(?!\d)")`) ويحوّلها لبصمة `SHA-256` غير قابلة للاسترجاع (`_hash_national_id` في `L53-65`)، ثم ينفّذ `_strip_hard_secrets()` **قبل** تشغيل `_PHONE_RE` المحاط بـ `(?<!\d)...(?!\d)`. في الـ Dry-Run على `29901011234567` طلع `phones: []` و`nid_hashes: ['nid_03f272e09e8ed750']`.
  - `[✅ منفذ بالكود ومختبر بدليل]` كشف تكرار الرقم القومي عبر حسابين: `compare_profiles()` (`L507-532`) و`investigate_identity_claim()` (`L535-691`) طابقا بنجاح كلاً من `29901011234567` و`29905052345678` وأرجعا `same_owner_likely: True` و`verdict: 'review_cross_linked_identity'` عبر `shared_national_id_hashes` و`national_id_hash_match`.
  - `[✅ منفذ بالكود ومختبر بدليل]` تطهير `source_meta` (`_sanitize_meta_value` في `L68-75,137`) + كشف عبث البصمة (`baseline_tampered` في `L154-179`) + مسح `archive/profiles/raw/*.json` و`smart/*.json` و`archive/shards/*.jsonl.gz` في `guards/public_repo_sanitizer.py:360-385` بقواعد `hard_secret_rules` فقط دون كسر هواتف التاريخ المغلق.
  - `[⚠️ منفذ جزئياً أو به ثغرة]` **تناقض سياسة الأسعار الـ `Public` ما زال قائماً في الكود:** رغم أن `config/settings.json:182-183` يضبط `allow_public_business_prices: true` و`allow_public_margins: true`، إلا أن `active_public_rules()` في `guards/public_repo_sanitizer.py:187-205` **ما زالت لا تقرأ هذين المفتاحين**، وما زالت ترجع `['cash_price', 'cash_price_prefix', 'citation_tag', 'colloquial_cash_price', 'national_id', 'token']` وتطمس أسعار `archive/transcripts/*.md`! كما أن المسح الجديد لا يغطي `archive/profiles/smart/*.md` ولا `archive/profiles/identity_index.json`.

- **التسعير اليدوي المتدرج + الاتجاه المزدوج + `Stop-Guard` + البوت الحي (`engines/pricing_calculator.py` + `telegram_bot/simulator.py` + `telegram_bot/smart_sales_bot.py`):**
  - `[✅ منفذ بالكود ومختبر بدليل]` اتجاه التسعير المزدوج وحقن البرومبت الحي: `calculate_payout()` (`pricing_calculator.py:286,315-319`) يفرق الآن بوضوح بين `buy_from_merchant` (`merchant_sell_per_1m` = `1000.0` بلا خصم تحويل) و`sell_to_merchant` (شرائح الشراء `800/900/950` + خصم التحويل). و`simulator.py:436-467,513` يحسب `pricing_quote` **قبل** استدعاء الـ LLM ويحقن الأرقام المعتمدة حرفياً في البرومبت عند `use_llm=True` (مثبت في Dry-Run 2: `سعر المليون=1000.0` ظهر جوه البرومبت الحي!).
  - `[✅ منفذ بالكود ومختبر بدليل]` حارس «ستوب رقم غلط!» (`pricing_calculator.py:130-225`): صد بنجاح النشر بلا شرائح (`saved=False`)، الهبوط الحاد `80` مقابل `1000` (`saved=False`)، `vip <= flat_rate` في وضع `flat_mode=True` (`saved=False`)، والأرقام غير المنتهية (`_safe_finite_float`).
  - `[✅ منفذ بالكود ومختبر بدليل]` حفظ `likes` و`dislikes` (`simulator.py:347-360,639-648`)، حماية أرقام إيصالات العملاء والفويسات عبر `active_live_bot_rules()` (`public_repo_sanitizer.py:177-184` و`smart_sales_bot.py:382,399` — الإيصال `1500 جنيه` بقي سليماً بينما اختفى الرقم القومي والمفتاح `sk-...`!)، رفض `/calc 2M paypal`، ودعم `fee_instapay=1.5` وتنظيف `@botname` من الأوامر.
  - `[⚠️ منفذ جزئياً أو به ثغرة]` في `smart_sales_bot.py:253-258`، أي مفتاح `fee_<anything>` مثل `/set_pricing fee_paypal=2` يُحفظ بصمت داخل `config/pricing_live.json` بدون التحقق منه مقابل `VALID_TRANSFER_METHODS` (مثبت بالـ Dry-Run!). وفي `simulator.py:443-448`، خريطة `pm_map` ما زالت تحوّل `Telda / Etisalat Cash / Orange Cash` إلى `vodafone_cash` بدل `other_wallets`، وقيمة `min_buy_to_sell_ratio = 0.5` مكتوبة افتراضياً بالكود (`pricing_calculator.py:139`) وليست في `config/settings.json`.

- **الهوية والناقد و`GAN` و`HITL` (`guards/persona_guard.py` + `engines/gan_trainer.py` + `cli.py` + `telegram_bot/smart_sales_bot.py`):**
  - `[✅ منفذ بالكود ومختبر بدليل]` `persona_guard.py:28-29,48-60,173-180` يطبع المسافات المكررة (فصد `"انا   ذكاء   اصطناعي"` و`"برنامج ذكي"` بنجاح)، ويقرأ ويحقن `allowed_assistant_phrases` («مساعد ذكي») داخل `format_persona_prompt_block()`.
  - `[✅ منفذ بالكود ومختبر بدليل]` `gan_trainer.py:127-130,183-194,289-290` يقبل الآن `'كونسول / كمبيوتر / بلايستيشن / ps / pc'` بنجاح (`passed=True`)، ويكشف `fts_status` و`fts_error` صراحة، ويقارن الأرقام في `_replies_agree()` (`L152-155`).
  - `[⚠️ منفذ جزئياً أو به ثغرة]` **ترابط `/hitl <ID> راجع تاني` مكسور منطقياً في التشغيل الفعلي (`smart_sales_bot.py:308-317` و`cli.py:575-583`):** عند تمرير `rerun_hitl_recheck()` في Dry-Run 4 على سؤال `"السلام عليكم"` بملاحظة `"حسن الترحيب"`، تم إنشاء `HITL-DD1C5001` **برد مقترح فارغ تماماً `proposed_reply=''`**! السبب أن `layer1_fn` و`layer2_fn` يمرّران البرومبت المغلّف الطويل كـ `user_text` لمحاكي الأوفلاين (`use_llm=False`) فيفشل شرط التحية في `evaluate_candidate_with_evidence()` ويتصعّد برد فاضي! وفوق ذلك، `_replies_agree()` ما زال يرفض تطابق `1000` مع `1,000` و`950` مع `٩٥٠`، ولا يوجد تحقق من تطابق السعر المذكور مع `pricing_live.json` بعد النشر.

- **`order_ops.py` كمكتبة معزولة (احتراماً لقرار المالك بتأجيل ربط سيستم دخول التاجر بالبوت الحي الآن):**
  - `[✅ منفذ بالكود ومختبر بدليل]` بقي معزولاً بالكامل عن `smart_sales_bot.py` كما قرر المالك في `DEC-025`. وتمت معالجة ثغراته الداخلية بنجاح: قفل `followup_delay_sec <= 300` (`L88`)، إعادة ضبط `followup_due_ts` عند استلام الإيميل/الباسورد (`L195`)، رفض `order_id` الوهمي عبر `cur.rowcount == 0` في `evaluate_backup_codes_submission()` (`L245`) و`record_internal_withdrawal()` (`L313`)، رفض الأكواد المكررة والفارغة (`L215-229`)، وفصل رسالة التمرير لسيستم التاجر (`login_opened=None`) عن رسالة فتح الحساب (`login_opened=True`).

- **`backfill_organizer.py` + `net_meter.py` + `archive_packer.py` + `integrity_guard.py` + `.gitignore`:**
  - `[✅ منفذ بالكود ومختبر بدليل]` وضع `DRY RUN` (`backfill_completed_chats(apply=False)`) يفتح `pipeline.db` و`msgstore.db` بـ `?mode=ro` الصارم (`L560-564`) ويتجاوز صيغة `{"status":"done"}` المضغوطة بنجاح (`seqs: [2, 3]`)، ويوجّه الحزمة الفاشلة للمزود الآخر عبر `failed_by` (`L388-468`)، ويخفّف كتابة `organizer_status.json` كل `>= 5.0` ثوانٍ مع تمرير `include_pending_media_text` (`L708-841`).
  - `[✅ منفذ بالكود ومختبر بدليل]` تم إضافة `!.env.example` و`!voice_transcriber/.env.example` في `.gitignore`، وتغطية `iter_lines` دون عدّ مزدوج في `engines/net_meter.py:76-102`، وحذف `_open_compressed_writer` الميتة في `engines/archive_packer.py`، وإضافة `github_pat_` في `guards/integrity_guard.py:15`، ومطابقة `INDEX.md` (`2449`) مع العدد الفعلي على القرص (`2449` ملف `.md`).

- **البنود المؤجلة بقرار المالك أو بانتظار بيانات مستقبلية:**
  - `[⏳ مؤجل بمبرر أو بقرار المالك]` رفع الـ `22,388` صورة (`2,005.59 MB`) مؤجل ولا يُنفذ الآن؛ ربط سيستم دخول التاجر بالبوت الحي مؤجل لما بعد دخول السوق؛ ومعهم `BIZ-Q3`، `CRM-Q3`، `CRM-Q4`، Google Sheets / OCR الأسعار، و`ARB-Q3`.

---

## 3. كشف أي كسر أو ارتداد متبقي (`Regressions — P0 / P1 / P2`)

- **`[P0]`:** لا توجد أي ثغرة `P0` متبقية في `7bc97e1`؛ ثغرة تسريب الرقم القومي الـ `P0` أُغلقت بالكامل ومثبتة بالاختبار.

- **`[P1 — ارتداد توثيقي صامت كبير]` بتر وحذف 145 سطراً من `TOOLS_AUDIT_AND_TARGETS.md` وتكسير وسم المزامنة (`TOOLS_AUDIT_AND_TARGETS.md:10-13`)**
  - **الدليل الحرفي:** `git diff 8a31890..7bc97e1 -- TOOLS_AUDIT_AND_TARGETS.md` يثبت أن الملف انكمش من `171` سطراً إلى `26` سطراً فقط! مسح التعديل كامل التحليل التفصيلي لـ `n8n-io/nod`, `wa-crypt-tools`, `WhatsApp-Chat-Exporter`, `WHAPA`, `Silero VAD`, `Mem0`, `Graphiti`, `Letta`, `Windmill` والأدوات المدفوعة.
  - **السبب الجذري:** وُضع النص `<!-- TOOLS_AUDIT_AUTO_START -->` داخل فقرة شرح بالسطر 10، فلما اشتغل `cli.py tools-audit --sync` التهم المزامن كل الملف من أول ظهور للوسم (سطر 10) حتى `<!-- TOOLS_AUDIT_AUTO_END -->`، وترك سطراً مكرراً ووسماً مكسوراً بلا إغلاق `-->`، ومع ذلك `cli.py tools-audit` رجع `ok: true`!

- **`[P1 — خلل وظيفي في /hitl راجع تاني]` إعادة المراجعة تولّد عنصر `HITL` جديد بردّ مقترح فاضي `""` (`telegram_bot/smart_sales_bot.py:308-317` + `cli.py:575-583`)**
  - **الدليل الحرفي (Dry-Run 4):** عند إرسال `/hitl HITL-677B77BA راجع تاني حسن الترحيب` على سؤال `"السلام عليكم"`، سجّل النظام نسخة جديدة `HITL-DD1C5001` لكن بحقل `proposed_reply == ''`! لأن `rerun_hitl_recheck()` يستدعي `generate_smart_reply(..., user_text=pr, use_llm=False)` على برومبت تعليمات طويل بدل تمرير السؤال الفعلي أو استدعاء `VisionRouter` الحي (للبوت الحي)، وفوق ذلك `layer1` و`layer2` في الوضع الأوفلاين هما نفس المحاكي الحتمي تماماً.

- **`[P1 — تناقض سياسة النشر الـ Public]` `allow_public_business_prices` و`allow_public_margins` ما زالا بلا قراءة في `guards/public_repo_sanitizer.py:187-205`**
  - **الدليل الحرفي:** `active_public_rules(ROOT)` ترجع `['cash_price', 'cash_price_prefix', 'citation_tag', 'colloquial_cash_price', 'national_id', 'token']`، فتطمس أسعار `archive/transcripts/*.md` (الـ `2,449` ملف) عكس تصريح `config/settings.json:182-183`، بينما `archive/shards/chats_part_0001.jsonl.gz` يحتفظ بالأسعار الخام! كما أن فحص الـ `hard_secret_rules` في `sanitize_public_archive_files()` (`L361-371`) يفحص `*.json` فقط في `archive/profiles/smart/` ولا يفحص `*.md` ولا `identity_index.json`.

- **`[P1 — قبول وسيلة دفع وهمية في /set_pricing]` (`telegram_bot/smart_sales_bot.py:253-258` + `engines/pricing_calculator.py:217-223`)**
  - **الدليل الحرفي (Dry-Run 4):** الأمر `/set_pricing fee_paypal=2` قُبل بنجاح وحفظ `'paypal': 2.0` داخل `config/pricing_live.json -> transfer_fees_pct`! لأن `smart_sales_bot.py` لا يتحقق أن `m_fee in VALID_TRANSFER_METHODS`، و`validate_pricing_config()` يلف فقط على `VALID_TRANSFER_METHODS` ويتجاهل أي مفاتيح إضافية غريبة.

- **`[P2 — ثغرات دقيقة متبقية]`**
  - **`telegram_bot/simulator.py:443-448`:** `pm_map` يحوّل `Telda / Etisalat Cash / Orange Cash` بصمت إلى `vodafone_cash` بدلاً من `other_wallets`.
  - **`engines/pricing_calculator.py:139`:** `min_buy_to_sell_ratio` (الافتراضي `0.5`) غير معرّف في `config/settings.json` (خروج طفيف عن مبدأ Zero Hardcoding).
  - **`engines/backfill_organizer.py:206,241`:** الشرط `NOT LIKE '%"status"%"done"%'` يتجاوز الآن `{"status":"done"}` بنجاح، لكنه ما زال يعمل `Full Table Scan` بدون فهرس، ولو احتوى أي حقل JSON لاحق بعد `"status"` قيمة نصية حرفية `"done"` داخل علامتي تنصيص (مثل حقل فرعي `"step":"done"` مع `"status":"local_fallback"`) سيتطابق خطأً ويُتخطى للأبد؛ استبداله بـ `json_extract(m.ai_organized_json, '$.status')` (المدعوم أصلياً في SQLite كما أثبتنا في Dry-Run 5) أضمن وأدق بكثير.
  - **`engines/gan_trainer.py:123,152-155`:** `_replies_agree()` يعتبر `1000` مختلفاً عن `1,000` و`950` مختلفاً عن `٩٥٠` (مثبت في Dry-Run 6)، وعندما `pricing.get("published") == True` لا يتحقق الناقد أن الأرقام في الرد تطابق فعلياً أسعار `config/pricing_live.json`.
  - **`engines/profile_dual_store.py:18,53-65`:** `_NID_RE` لا يلتقط الرقم القومي لو كُتب بأرقام عربية هندية (`٢٩٩٠١٠١١٢٣٤٥٦٧`) أو بمسافات/شرطات (`299-0101-1234567`).

---

## 4. تشخيص المسار الصح والغلط (`Strategic Architecture Challenge`)

- **1) تنظيم الـ `17,477` محادثة (`engines/backfill_organizer.py` + `scripts/start_organizer.ps1`):**
  - **الطريق الهش حالياً:** الاستعلام النصي `NOT LIKE '%"status"%"done"%'` على عمود JSON داخل `chat_memories` + كتابة آلاف ملفات `.md` الفردية داخل `archive/transcripts/` (وصلت `2,449` ملف وتكبر نحو `17,477` ملف!). مع وصول الـ repo إلى `10,000+` ملف صغير، `git status` و`git push` و`cli.py verify --public-repo` (الذي يقرأ كل ملف `.md` على حدة) سيبطؤون بشكل مزعج جداً.
  - **الطريق الهندسي الأقوى (حتى لو أبطأ قليلاً في التأسيس):**
    - الانتقال إلى `COALESCE(json_extract(m.ai_organized_json, '$.status'), '') != 'done'` كخطوة فورية، ومع أول صيانة لـ `pipeline.db` إضافة عمود مُولّد ومفهرس (`GENERATED COLUMN` أو `ai_org_status TEXT` مع Index) لتصفير زمن الـ `Full Table Scan`.
    - جعل **الشاردات المضغوطة (`archive/shards/chats_part_*.jsonl.zst` أو `.jsonl.gz`)** هي الأرشيف الرسمي الموحّد على GitHub، مع تثبيت سقف لعدد ملفات `archive/transcripts/*.md` المنشورة (مثلاً أحدث/أهم 200–500 شات أو التوليد محلياً عند الطلب) بدلاً من تضخم الـ repo بـ 17 ألف ملف `.md` متفرق.

- **2) خط الصوتيات المحلي (`voice_transcriber/` + الـ `~3,646` ميديا):**
  - **الطريق الهش حالياً:** الاعتماد على `bridge_worker.py` في تمرير الفويسات بالترتيب التسلسلي العام بدون فرز المدة أو تجميع الفويسات القصيرة جداً، والـ `subprocess_launcher` على Windows يظل خطوة إضافية إن لم يكن الـ persistent daemon مفعّلاً باستمرار.
  - **الطريق الهندسي الأقوى:** ترتيب طابور الصوتيات بـ **الأولوية للأحدث / الأعلى قيمة تجارية (`coins_fc`)** ثم من الأقصر للأطول بعد فلتر `Silero VAD ONNX` المستمر (مع حفظ نتيجة `VAD` في `media_items` حتى لا يُعاد فحص أي فويس صامت عند إعادة التشغيل).

- **3) دقة البحث والذاكرة (`FTS5` + البروفايلات المزدوجة) مع العامية المصرية:**
  - **الطريق الهش حالياً:** الاعتماد الكلي على `FTS5` الحرفي؛ لو عميل كتب `"انستا باي"` والأرشيف فيه `"إنستاباي"` أو `"instapay"`، أو `"فودفون"` مقابل `"فودافون"`، الاسترجاع يفقد السياق بسهولة. كما أن `sqlite-vec` المضاف كـ `target` في الكتالوج لن يعمل وحده بدون **مولّد embeddings محلي بلا PyTorch**.
  - **الطريق الهندسي الأقوى:** دمج **طبقة تطبيع عامي مصري موحّدة** (توحيد الألف/الياء/التاء المربوطة + قاموس مرادفات الدفع والمنصات قبل الفهرسة والبحث) + تفعيل **Hybrid Search (`FTS5 BM25` + `sqlite-vec` + `FastEmbed ONNX` بدون PyTorch)** باستخدام دمج `RRF (Reciprocal Rank Fusion)` داخل نفس ملف الـ SQLite.

- **4) `GAN / HITL` والمشكلة المفتوحة `ARB-Q3` («إزاي يراجع تاني ذاتياً ويعرف الصح من الغلط؟»):**
  - **الطريق الهش حالياً:** محاولة جعل `GAN` يحكم على صحة الردود بمجرد تقاطع كلمات (`_replies_agree` بـ `45%` overlap) أو تشغيل نفس المحاكي الأوفلاين مرتين عند `/hitl ... راجع تاني`. هذا يعطي **ثقة زائفة** لا حقيقة.
  - **الطريق الهندسي الأقوى لحل `ARB-Q3` فعلياً:**
    - تقسيم «معرفة الصح من الغلط» إلى **3 حواجز موضوعية لا تحتمل الرأي**:
      1. **حاجز الحتمية (`Deterministic Invariants`):** أرقام الأسعار تطابق `pricing_calculator.py` 100%، الهوية تطابق `persona_guard.py` 100%، والبيانات المحمية لا تتسرب (`active_live_bot_rules`).
      2. **حاجز الاستشهاد (`Evidence-Grounded Judge`):** عند اختلاف `Layer 1 (Doko)` و`Layer 2 (Shelby)`، لا يُسأل الحكم الثالث «أي رد أحلى؟» بل يُعطى **(السؤال + الردان + مقتطفات `FTS5` + جدول الأسعار الفعلي)** ويُطلب منه إخراج JSON محكوم: `winner`, `factual_errors_in_a`, `factual_errors_in_b`, `grounded_reply`, `confidence`.
      3. **حاجز الـ Diff الحقيقي لـ `راجع تاني`:** في البوت الحي، `/hitl <ID> راجع تاني [ملاحظة]` يستدعي `Doko` و`Shelby` الحقيقيين (مع `Layer 3` عند الاختلاف)، ويحقن ملاحظة المالك في برومبت النظام — لا كرسالة عميل داخل regex الأوفلاين!

- **5) البوت التجاري (`smart_sales_bot.py` + `simulator.py`) ضمن حدود المالك:**
  - **الطريق الهش حالياً:** `smart_sales_bot.py` يعمل بـ Long-Polling متسلسل (`single-threaded`) على رسالة ورا رسالة؛ لو عميل بعت فويس أو صورة تاخد 10 ثواني، باقي العملاء ينتظرون حتى تخلص الرسالة دي.
  - **الطريق الهندسي الأقوى (بلا تعقيد أو ربط بسيستم التاجر):** تمرير معالجة رسائل كل `chat_id` إلى `ThreadPoolExecutor(max_workers=4)` (ومع وجود `_get_user_lock(user_id)` و`fence_token` الموجودين أصلاً في `simulator.py` سيكون التوازي بين العملاء آمناً تماماً ومرتباً لنفس العميل!).

---

## 5. تريكات تسريع الشغل (`Quick Wins`) + تقييم الكتالوج (`48` أداة) وإضافات جديدة

### أ) تريكات تسريع فورية (`Quick Wins`)

- **إزالة `Full Table Scan` في `backfill_organizer.py` بـ `json_extract` + فهرس حالة:** يسرّع سحب كل batch وحساب المتبقي في `pipeline.db` دون كسر أي صيغة JSON.
- **توازي معالجة المستخدمين المختلفين في `smart_sales_bot.py` (`ThreadPoolExecutor` بـ `max_workers=4`):** يمنع تعطيل كل عملاء البوت أثناء انتظار تحليل فويس أو صورة لعميل واحد، مع استغلال `_USER_LOCKS` الموجود بالفعل.
- **حساب `SHA-256` للفويسات قبل `Silero VAD / Gemini`:** في واتساب كثيراً ما يُعاد توجيه نفس الفويس (مثلاً شرح طريقة التحويل أو استفسار متكرر) — عمل Cache بالـ `sha256` في `media_items` يوفّر استدعاءات Gemini وزمن التفريغ فوراً.
- **الانتقال التدريجي في `verify --public-repo` لفحص الشاردات والملفات المتغيرة فقط عند التشغيل السريع (`--changed-only`) مع إبقاء الفحص الكامل قبل الـ push النهائي:** يختصر وقت التحقق المحلي مع نمو الأرشيف.

### ب) تقييم الكتالوج المحدّث (`48` أداة في `state/tools_catalog.json`)

- **الأدوات الـ 7 الجديدة التي أُضيفت في `DEC-025` ممتازة ومطابقة لقيود المالك:**
  - `rapidocr` (`target` — `https://github.com/RapidAI/RapidOCR`): متوافق 100% مع بيئة `onnxruntime` بلا `PyTorch`، ممتاز لاحقاً لقراءة الإيصالات وجداول الأسعار.
  - `sqlite-vec` (`target` — `https://github.com/asg017/sqlite-vec`): خيار ممتاز للبحث الدلالي الخفيف جوه SQLite بلا Docker.
  - `datasette` (`target` — `https://github.com/simonw/datasette`): مثالي لتصفح `pipeline.db` و`profiles_fts.db` بوضع `Read-Only` فوري لزيزو.
  - `promptfoo` (`target` — `https://github.com/promptfoo/promptfoo`): يرفع جودة اختبارات البرومبت و`GAN` و`persona_guard` لمستوى CI احترافي.
  - `hypothesis` (`target` — `https://github.com/HypothesisWorks/hypothesis`): اختيار ذكي جداً لاختبارات Property-Based Testing على `pricing_calculator` (`Stop-Guard`) و`public_repo_sanitizer` و`profile_dual_store`!
  - `imagehash-dedup` (`deferred` — `https://github.com/JohannesBuchner/imagehash`) و`gspread` (`deferred` — `https://github.com/burnash/gspread`): وضعهما كـ `deferred` سليم تماماً وموافق لقرار المالك بتأجيل الصور وGoogle Sheets.
- **نقص حرج في وثيقة العرض:** ملف `TOOLS_AUDIT_AND_TARGETS.md` فُقد منه 145 سطراً من الشرح المفصل للأدوات السابقة بسبب تداخل وسم `<!-- TOOLS_AUDIT_AUTO_START -->` كما رصدناه في القسم 3، ويجب استرجاعه من `8a31890` وإضافة تفاصيل الـ 7 أدوات الجديدة فيه.

### ج) أدوات OSS جديدة موثقة بالبحث الحي مقترح إضافتها للكتالوج (`TOOLS_AUDIT_AND_TARGETS.md` و`state/tools_catalog.json`) — بلا Whisper وبلا PyTorch

- **`qdrant/fastembed` ([1](https://github.com/qdrant/fastembed/)) — مولّد Embeddings محلي خفيف على `onnxruntime` بلا `PyTorch`:**
  - **ليه مهمة جداً دلوقتي؟** لأن `sqlite-vec` الموجود في الكتالوج يخزن ويبحث عن الـ vectors فقط ولا يولّدها! `fastembed` يعمل على `onnxruntime` (نفس محرك `Silero VAD` و`RapidOCR` بلا PyTorch وبلا GPU) ويدعم نماذج متعددة اللغات، فيكمل مثلث **Hybrid RAG المحلي (`FTS5 + FastEmbed ONNX + sqlite-vec`)**.
  - **الحالة المقترحة:** `target`.
- **`rapidfuzz/RapidFuzz` ([1](https://github.com/rapidfuzz/RapidFuzz)) — مطابقة نصية تقريبية سريعة جداً (`C++ / MIT`):**
  - **ليه مهمة؟** تحل مشكلة الأخطاء الإملائية في أسماء وألقاب العملاء (`investigate_identity_claim`) ومطابقة أسئلة `smart_qa_playbook.json` و`menu_catalog.py` بالعامية المصرية أسرع عشرات المرات من مقارنة الـ tokens اليدوية وبلا أي اعتماديات ثقيلة.
  - **الحالة المقترحة:** `target`.
- **`linuxscout/pyarabic` ([1](https://github.com/linuxscout/pyarabic)) — تطبيع نصوص عربية خفيف (`pure Python`):**
  - **ليه مهمة؟** توحيد التشكيل والهمزات والتطويل والأرقام العربية الهندية (`٢٩٩٠...` / `٩٥٠`) في خط موحد يخدم `FTS5` و`profile_dual_store.py` و`gan_trainer.py` و`persona_guard.py`.
  - **الحالة المقترحة:** `target`.
- **`jd/tenacity` ([3](https://github.com/jd/tenacity/releases/tag/9.1.4)) — مكتبة Retry + Exponential Backoff + Jitter قياسية لبايثون:**
  - **ليه مهمة؟** تستبدل حلقات `time.sleep` اليدوية المتكررة في `backfill_organizer.py` و`vision_router.py` و`smart_sales_bot.py` بسياسات إعادة محاولة موحّدة ومقروءة من `config/settings.json` تمنع الـ retry storms وتقلل استهلاك النت.
  - **الحالة المقترحة:** `target`.

### د) إضافات مقترحة لـ `OPEN_BACKLOG_360.md`

- **`DOC-GUARD-01` — حارس منع تآكل `TOOLS_AUDIT_AND_TARGETS.md`:** إضافة فحص في `engines/tools_audit.py` يمنع وجود وسم `<!-- TOOLS_AUDIT_AUTO_START -->` داخل نص عادي (يجب أن يكون في سطر مستقل) ويمنع تقلص حجم الملف الفجائي أثناء `--sync`.
- **`RAG-HYBRID-01` — طبقة `Hybrid RAG` بدون PyTorch (`FTS5 + PyArabic + RapidFuzz + FastEmbed ONNX + sqlite-vec`):** لرفع دقة `ask-brain` وبوت التليجرام مع العامية المصرية.
- **`HITL-LIVE-01` — ترقية `/hitl <ID> راجع تاني` ليستخدم المزودين الحقيقيين (`Doko || Shelby` + `Layer 3`) مع فصل ملاحظة المالك عن نص السؤال الأصلي:** لإنهاء مشكلة الرد الفارغ `proposed_reply=''`.

---

## 6. دليل الاختبارات الفعلية (`Verification Evidence`)

### أ) المخرجات الخام للأوامر الأربعة الرسمية + اختبارات `voice_transcriber` على `7bc97e1`

```text
$ python3 -X utf8 -m unittest -v
Ran 70 tests in 5.064s

OK (skipped=1)
# الاختبار المتخطّى الوحيد: test_persistent_daemon_reuses_live_onnx_across_two_real_waves ('py -3.12 lacks onnxruntime/numpy')
```

```json
$ python3 -X utf8 cli.py evals
{
  "ok": true,
  "glossary_negatives_total": 15,
  "glossary_negatives_failed": [],
  "prompt_injection_total": 10,
  "prompt_injection_failed": [],
  "bot_intents_total": 29,
  "bot_intents_failed": [],
  "bitemporal_and_lint_ok": true
}
```

```json
$ python3 -X utf8 cli.py verify --public-repo
{
  "ok": true,
  "error_count": 0,
  "errors": []
}
```

```json
$ python3 -X utf8 cli.py tools-audit
{
  "ok": true,
  "errors": [],
  "warnings": [],
  "counts": {
    "adopted": 15,
    "deferred": 5,
    "benchmark": 4,
    "target": 19,
    "partial": 5,
    "total": 48
  },
  "stale": []
}
```

```text
$ cd voice_transcriber && python3 -X utf8 -m pytest tests -q
[100%] — exit_code=0 | collected_total=801 (801/801 passed in 76.3s)
```

### ب) مخرجات اختبارات `Dry-Run` المعزولة في `/tmp` على حالات الحافة

```text
=== STATIC REPO CHECKS ===
archive/transcripts/*.md actual count on disk: 2449
active_public_rules(ROOT): ['cash_price', 'cash_price_prefix', 'citation_tag', 'colloquial_cash_price', 'national_id', 'token']
active_live_bot_rules(ROOT): ['citation_tag', 'credential', 'national_id', 'token']

=== DRY-RUN 1: National IDs 29901011234567 & 29905052345678 in profile_dual_store ===
  tg_1001 phones: [] | nid_hashes: ['nid_03f272e09e8ed750']
  compare 1001 vs 1002 (29901011234567): {'ok': True, 'same_owner_likely': True, 'shared_phones': [], 'shared_emails': [], 'shared_national_id_hashes': ['nid_03f272e09e8ed750']}
  compare 2001 vs 2002 (29905052345678): {'ok': True, 'same_owner_likely': True, 'shared_phones': [], 'shared_emails': [], 'shared_national_id_hashes': ['nid_62f6737a39148885']}
  investigate 29905052345678: {'verdict': 'review_cross_linked_identity', 'matched': ['tg_2001', 'tg_2002'], 'reasons': [{'type': 'national_id_hash_match', 'value': 'nid_62f6737a39148885', 'profile_key': 'tg_2001'}, {'type': 'national_id_hash_match', 'value': 'nid_62f6737a39148885', 'profile_key': 'tg_2002'}]}

=== DRY-RUN 2: Pricing Stop-Guard, buy_coins vs sell_coins & use_llm=True ===
  downward 80 vs 1000: False
  empty tiers publish: False
  flat_mode vip<=flat: False
  buy_coins offline: buy_from_merchant rate= 1000.0 gross= 1000.0 likes= ['السرعة'] dislikes= ['التاخير']
  sell_coins offline: sell_to_merchant rate= 950.0 net= 940.5
  buy_coins use_llm=True prompt has grounded rate_per_1m=1000.0: True | mode: playbook_fts | pricing_quote rate: 1000.0

=== DRY-RUN 3: active_live_bot_rules vs active_public_rules on receipts ===
  live_bot_rules: تم تحويل 1500 جنيه على انستاباي رقم قومي [REDACTED_NATIONAL_ID] ومفتاح [REDACTED_TOKEN]
  public_repo_rules: تم تحويل [REDACTED_PRICE] على انستاباي رقم قومي [REDACTED_NATIONAL_ID] ومفتاح [REDACTED_TOKEN]

=== DRY-RUN 4: Telegram /set_pricing fee_instapay=1.5, fee_paypal=2, /calc 2M paypal, /hitl راجع تاني ===
  [TG #1] ✅ تم اعتماد وحفظ جدول الأسعار اليدوي بنجاح (fee_instapay=1.5)
  [TG #2] ✅ تم اعتماد وحفظ جدول الأسعار اليدوي بنجاح (fee_paypal=2  <-- ACCEPTED UNKNOWN METHOD!)
  [TG #3] ⚠️ معامل أو وسيلة دفع غير معروفة (paypal) — المتاح: vodafone_cash, other_wallets, instapay, binance_usdt, traders_suppliers أو vip أو كمية (50K..50M)
  [TG #4] ✅ تم تسجيل قرار المالك للمراجعة HITL-677B77BA: recheck_requested | 🔄 تم تشغيل إعادة المراجعة تلقائياً (النسخة الجديدة: HITL-DD1C5001)
  saved transfer_fees_pct: {'vodafone_cash': 1.0, 'other_wallets': None, 'instapay': 1.5, 'binance_usdt': None, 'traders_suppliers': None, 'extraction_status': 'owner_manual_entry', 'paypal': 2.0}
  HITL items after 'راجع تاني': count= 2 | parent status= recheck_requested | child question/reply= ('السلام عليكم\n[ملاحظة المالك لإعادة المراجعة: حسن الترحيب]', '')

=== DRY-RUN 5: backfill_completed_chats(apply=False) DRY RUN ===
  DRY RUN result: {'ok': True, 'dry_run': True, 'candidates': 2, 'seqs': [2, 3]}  # seq 1 ('{"status":"done"}') properly skipped
  sqlite json_extract check: ('done', 'local_fallback')

=== DRY-RUN 6: persona_guard + gan_trainer ===
  persona prompt includes 'مساعد ذكي': True
  persona_guard double-space 'انا   ذكاء   اصطناعي' compliant: False
  persona_guard 'برنامج ذكي' compliant: False
  gan critic 'كونسول ولا كمبيوتر': {'passed': True, 'persona_score': 1.0, 'issues': []}
  _replies_agree 1000 vs 1,000: False
  _replies_agree 950 vs ٩٥٠: False

=== DRY-RUN 7: order_ops standalone ===
  register_order_intent delay capped: 300
  due_after_email_sent at t0+305 (should be 0): 0
  bogus order_id codes: {'accepted': False, 'reason': 'order_not_found'}
  duplicate codes rejected: False
  6 distinct codes pending trader portal: {'accepted': True, 'fresh_unused_count': 6, 'reply': '﮼تمام ✅ تم استلام الـ 6 أكواد بالشكل الصحيح، جاري تمريرها لسيستم التاجر للرد والتأكيد — #سنيورة_شهد 👑'}
  bogus order_id withdrawal: {'ok': False, 'reason': 'order_not_found'}
```

---

## 7. خارطة تنفيذ مرتبة بالأولوية لما تبقى (`Prioritized Action Plan`)

- **الأولوية 1 (`P1` — استرجاع محتوى `TOOLS_AUDIT_AND_TARGETS.md` وتحصين مزامنة الكتالوج):**
  - **الملف/الموديول:** `TOOLS_AUDIT_AND_TARGETS.md` + `engines/tools_audit.py`.
  - **التعديل الدقيق:** استعادة الـ 145 سطراً المحذوفة من `git show 8a31890:TOOLS_AUDIT_AND_TARGETS.md`، إزالة ذكر `<!-- TOOLS_AUDIT_AUTO_START -->` من وسط الفقرة الشارحة في السطر 10، وإضافة قسم تفصيلي للأدوات الـ 7 الجديدة من `DEC-025` (مع إمكانية إضافة الأدوات الأربع المقترحة `fastembed`, `rapidfuzz`, `pyarabic`, `tenacity`). وفي `engines/tools_audit.py` جعل المطابقة تبحث عن `^<!-- TOOLS_AUDIT_AUTO_START -->$` كسطر مستقل فقط (`re.MULTILINE`) وإصدار خطأ لو تكرر الوسم أو انكسر.
  - **سبب الأولوية:** استعادة توثيق مرجعي حيوي انمسح بالخطأ ومنع تكرار التآكل الصامت عند أي تشغيل مستقبلي لـ `tools-audit --sync`.
  - **أمر التحقق:** `python3 -X utf8 cli.py tools-audit --sync && python3 -X utf8 cli.py tools-audit && python3 -X utf8 -m unittest tests/test_tools_audit.py -v`.

- **الأولوية 2 (`P1` — إصلاح `/hitl ... راجع تاني` حتى لا ينتج `proposed_reply=''`):**
  - **الملف/الموديول:** `engines/gan_trainer.py` (`rerun_hitl_recheck`), `telegram_bot/smart_sales_bot.py:308-317`, `cli.py:575-583`.
  - **التعديل الدقيق:** في `rerun_hitl_recheck()` تمرير `original_question` منفصلاً عن `owner_note`؛ في `smart_sales_bot.py` استخدام `VisionRouter.from_project(root_path)` (المزودين الحقيقيين `doko` / `shelby` + `layer3`) عند إعادة المراجعة الحية، أو تمرير `original_question` للـ simulator مع fallback واضح في الوضع الأوفلاين حتى لا تُخزن نسخة `HITL` بردّ مقترح فاضي أبداً.
  - **سبب الأولوية:** أمر المالك `/hitl <ID> راجع تاني` حالياً ينشئ عنصراً فارغ الرد في الطابور.
  - **أمر التحقق:** `python3 -X utf8 -m unittest tests/test_enterprise_suite.py -v` (مع إضافة assert يؤكد `bool(child["proposed_reply"].strip()) == True` بعد `/hitl ... راجع تاني`).

- **الأولوية 3 (`P1` — تفعيل `allow_public_business_prices` / `allow_public_margins` فعلياً وتوسيع مسح البروفايلات):**
  - **الملف/الموديول:** `guards/public_repo_sanitizer.py` (`active_public_rules`, `sanitize_public_archive_files`).
  - **التعديل الدقيق:** داخل `active_public_rules()` قراءة `guards.get("allow_public_business_prices")` — إذا كانت `True` يُستثنى `{"cash_price", "cash_price_prefix", "colloquial_cash_price"}` تلقائياً من قواعد الطمس العام مع إبقاء حجب `national_id` و`token` و`citation_tag` صارماً 100%؛ وإضافة مسح `archive/profiles/smart/*.md` و`archive/profiles/identity_index.json` داخل `sanitize_public_archive_files()`.
  - **سبب الأولوية:** يطابق سلوك الكود الفعلي مع قرار المالك الصريح في `config/settings.json` و`DEC-025` ويغلق آخر بقعة غير مفحوصة في `archive/profiles/`.
  - **أمر التحقق:** `python3 -X utf8 cli.py verify --public-repo && python3 -X utf8 -m unittest tests/test_public_redaction_policy.py -v`.

- **الأولوية 4 (`P1` — رفض `fee_*` المجهولة في `/set_pricing` وإصلاح `pm_map` و`min_buy_to_sell_ratio`):**
  - **الملف/الموديول:** `telegram_bot/smart_sales_bot.py:253-258`, `engines/pricing_calculator.py:139,217-224`, `telegram_bot/simulator.py:443-448`, `config/settings.json`.
  - **التعديل الدقيق:** التحقق في `smart_sales_bot.py` و`validate_pricing_config()` أن كل مفاتيح `transfer_fees_pct` (باستثناء `extraction_status`) تنتمي إلى `VALID_TRANSFER_METHODS` ورفض أي وسيلة غير معروفة مثل `fee_paypal`؛ ربط `Telda / Etisalat Cash / Orange Cash / Bank Transfer` بـ `other_wallets` في `simulator.py`؛ ونقل `min_buy_to_sell_ratio: 0.5` إلى `config/settings.json`.
  - **سبب الأولوية:** يمنع تلوث `config/pricing_live.json` بمفاتيح خطأ ويصلح حساب عمولة باقي المحافظ ويلتزم بـ Zero Hardcoding.
  - **أمر التحقق:** `python3 -X utf8 -m unittest tests/test_enterprise_suite.py -v && python3 -X utf8 cli.py evals`.

- **الأولوية 5 (`P2` — تحصين `backfill_organizer.py` بـ `json_extract` + تطبيع أرقام `gan_trainer` و`profile_dual_store`):**
  - **الملف/الموديول:** `engines/backfill_organizer.py:206,241`, `engines/gan_trainer.py:123,152-155`, `engines/profile_dual_store.py:18`.
  - **التعديل الدقيق:** استبدال `NOT LIKE '%"status"%"done"%'` بـ `COALESCE(json_extract(m.ai_organized_json, '$.status'), '') != 'done'`، تطبيع الأرقام العربية الهندية وفاصلة الآلاف في `_replies_agree()` وفي `_extract_profile_features()` قبل مطابقة `_NID_RE`، وإضافة فحص تطابق الأسعار في `evaluate_candidate_with_evidence()` عندما تكون `pricing["published"] == True`.
  - **سبب الأولوية:** يمنع التخطي الخاطئ لمحادثات الـ backfill ويزيل الانحيازات الرقمية البسيطة في `GAN` وكشف الرقم القومي المكتوب بأرقام عربية.
  - **أمر التحقق:** `python3 -X utf8 -m unittest -v && python3 -X utf8 cli.py evals && python3 -X utf8 cli.py verify --public-repo`.



# **إعادة التدقيق — DEC-025 / Commit&#x20;**`7bc97e1`

يا زيزو، الطلب المرفق هو النسخة الأحدث والمعتمدة لنطاق المراجعة، وهعتمدها بدل نطاق المراجعة السابقة.

**التغييرات المهمة اللي لازم أحترمها:**

- نقطة الفحص هي `main` عند `7bc97e1`، مش `ca53f98` ولا `1b9ac95`.
- قرار `DEC-025` نهائي في نطاقه: الأسعار والهوامش التجارية تفضل `Public`، مع حجب الأسرار والبيانات الحساسة.
- الصور الـ `22,388` مؤجلة بقرارك؛ مش هاعتبر عدم رفعها عيبًا.
- تسجيل دخول حسابات EA يفضل نظامًا خارجيًا منفصلًا في `order_ops.py`، وممنوع ربطه بالبوت الحي حاليًا.
- ملفات الذاكرة التاريخية وقاعدة البيانات الحية خارج نطاق أي تعديل.

هفصل في التقرير بين **ما أثبته الكود، وما أثبته الاختبار، وما لم أستطع الوصول إليه**. وجود قرار معماري أو بند في الـ Backlog مش دليل تنفيذ.

## **1. نطاق القراءة والبيئة**

- ملف التعليمات المرفق: تمت قراءته كاملًا، 146 سطرًا.
- `Shell`: متاح.
- `Git Clone`: غير متاح حاليًا؛ نفذت `git ls-remote` وظهرت:
  ```
  fatal: unable to access 'https://github.com/...':
  Could not resolve host: github.com
  ```
- بحث الويب: متاح، لكن محاولات فتح المستودع والكومِت والملفات الخام فشلت.

تعذر الوصول إلى نسخة 7bc97e1

**مهم:** ده لا يثبت إن المستودع محذوف أو خاص؛ يثبت فقط إن الوصول إليه لم ينجح من أدوات الجلسة الحالية.

## **2. التحقق من إصلاحات DEC-025**

لم أتمكن من فتح الكود عند `7bc97e1`، وبالتالي لا أقدر أصدر أحكامًا جديدة على البنود دي:

- الرقم القومي وبصمات `SHA-256`.
- `compare_profiles` و`investigate_identity_claim`.
- `source_meta` وتطهير الأرشيف.
- اتجاهات التسعير و`GROUNDED_PRICING_JSON`.
- حماية `active_live_bot_rules`.
- `persona_guard` و`gan_trainer`.
- عزل `order_ops`.
- `backfill_organizer` و`DRY RUN`.
- `net_meter` و`integrity_guard`.

كلها حاليًا: **[غير مؤكد من القراءة المتاحة]**.

## **3. التراجعات P0 / P1 / P2**

- P0: لا يوجد إثبات يسمح بإعلان وجوده أو نفيه.
- P1: غير محسوم.
- P2: غير محسوم.

لن أكرر البلاغات القديمة باعتبارها عيوبًا مؤكدة في الكومِت الجديد.

وألتزم تمامًا بقرارك:

- الصور ليست بلاغًا.
- عدم ربط تسجيل دخول التاجر بالبوت ليس بلاغًا.
- الأسعار والهوامش التجارية تظل Public وفق `DEC-025`.

## **4. المسار الهندسي**

أقدر أضع معايير المراجعة، لكن لا أقدر أنسب عيوبًا أو نجاحات للنسخة دون رؤية تنفيذها.

المعايير التي سأستخدمها:

- فصل البيانات الخام عن الذاكرة المستنتجة.
- جعل عمليات المعاينة غير قابلة للكتابة.
- ربط كل معلومة مسترجعة بمصدرها.
- فصل فشل المزود عن غياب النتائج.
- جعل طوابير الميديا قابلة للاستئناف دون تكرار المعالجة.
- إبقاء نظام التاجر الخارجي معزولًا.

## **5. الأدوات والتسريع**

لن أعتمد عدد `48` أداة كعدد متحقق منه دون فتح `state/tools_catalog.json`.

ولن أقترح `Whisper` أو تثبيت `PyTorch/Unsloth` أو ربط نظام التاجر أو رفع الصور؛ احترامًا لقيودك.

## **6. دليل الاختبارات**

لم تُشغّل

الأوامر الأربعة المطلوبة:

```
python -X utf8 -m unittest -v

python -X utf8 cli.py evals

python -X utf8 cli.py verify --public-repo

python -X utf8 cli.py tools-audit
```

وكذلك:

```
python -X utf8 -m pytest tests -q
```

**[غير مختبر تشغيلّياً لعدم توفر نسخة المستودع عند الكومِت المطلوب].**

لم أنفذ أي `Dry Run` على ملفات المشروع.

## **7. الخطوة المطلوبة لاستكمال التدقيق**

عندنا طريقان:

**الطريق الأول — الأفضل**

اربط GitHub من بطاقة الاتصال التي ظهرت لك سابقًا، وبعد تأكيد الاتصال أستطيع الوصول للمستودع عبر التكامل بدل الاعتماد على صفحات الويب المتعذرة.

**الطريق الثاني — الأكثر ضمانًا**

ارفع ZIP للمستودع عند `7bc97e1`، ويُفضّل أن يحتوي على الاختبارات وجميع ملفات المصدر والتوثيق المطلوبة.

لا تضمّن أسرارًا أو ملفات بيانات حية. لا نحتاج `state/pipeline.db` للفحص الأولي.

**حكمي الحالي:** لا أوقّع اعتماد `DEC-025` ولا أرفضه. المراجعة متوقفة عند حاجز الوصول للمصدر، وليس عند نتيجة فحص للكود.

وبمجرد توفير النسخة، نكمل المراجعة على نفس الـ Commit، ونصدر أحكامًا موثقة لكل إصلاح، مع المخرجات الخام للاختبارات، بدون أي تعديل على المشروع.

[image](https://www.google.com/s2/favicons?domain=https://docs.github.com\&sz=32)

GitHub Docs+2



## 1. نطاق القراءة والبيئة

- **البيئة:** لا يوجد `Shell` ولا `Git Clone`، والمراجعة تمت بقراءة روابط GitHub عند الكومِت `7bc97e1` فقط. **لم أشغّل أي أمر من الأوامر الأربعة**، وكل الأرقام (69/69، 29/29، 0 أخطاء) هي ادعاءات من `OPEN_BACKLOG_360.md` و`TOOLS_AUDIT_AND_TARGETS.md`، وليست نتائج تحققت منها.
- **ملفات فُتحت كاملة أو أجزاء كبيرة عند `7bc97e1`:**
  - `zizo/CONVERSATION__________QA.md` (418 سطرًا من 628 — لم أصل للسطور 419–628).
  - `zizo/CONVERSATION_QA.md` (59 سطرًا)، `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` (188)، `zizo/ZIZO_MEMORY_360.json` (78).
  - `cli.py` (394)، `engines/profile_dual_store.py` (363)، `guards/public_repo_sanitizer.py` (135)، `engines/pricing_calculator.py` (205)، `telegram_bot/simulator.py` (341)، `telegram_bot/smart_sales_bot.py` (257)، `engines/gan_trainer.py` (186)، `engines/order_ops.py` (168)، `engines/backfill_organizer.py` (340)، `engines/archive_packer.py` (89)، `engines/net_meter.py` (135)، `guards/persona_guard.py` (125)، `guards/integrity_guard.py` (182)، `.gitignore` (18)، `TOOLS_AUDIT_AND_TARGETS.md` (33)، `OPEN_BACKLOG_360.md` (139).
- **لم أفتح:** `tests/` (ملفات `test_profile_dual_store.py` و`test_pricing_calculator.py` و`test_gan_trainer.py` أعادت خطأ 404 عبر raw، فلم أتمكن من تقييم تغطيتها)، `voice_transcriber/`، `engines/chat_organizer.py`، `engines/memory_compactor.py`، `engines/tools_audit.py`، `state/tools_catalog.json` (لم أتحقق من الـ 48 أداة بندًا بندًا).
- **بحث ويب حي:** لا يوجد. أي أداة جديدة أذكرها ستكون بوسم `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`.

---

## 2. التحقق من إصلاحات DEC-025 ومطابقة المتطلبات

- **منع قص 11 رقمًا من الرقم القومي كموبايل:** `[✅ منفذ بالكود]`
  - `engines/profile_dual_store.py` السطور 83–85: `joined = _strip_hard_secrets(joined_raw)` **قبل** استخراج أرقام الهواتف، والتعليق صريح: “Scrub 14-digit National IDs & live tokens BEFORE phone/email regex matching so NID digits never leak as phones”. هذا يقفل الثغرة المذكورة.
- **بصمة SHA-256 للرقم القومي وتكرار الهوية:** `[✅ منفذ بالكود]`
  - `_hash_national_id` (السطور 13–19) تستخدم `hashlib.sha256` مع `salt` اختياري من `config/local_paths.json`.
  - `national_id_hashes` تُخزن في `smart` profile (السطور 108، 139، 210).
  - `compare_profiles` (السطر 238) و`investigate_identity_claim` (السطر 258) موجودتان.
- **تطهير `source_meta` و`archive/profiles/**` و`archive/shards/*.jsonl.gz`:** `[✅ منفذ بالكود]`
  - `_sanitize_meta_value` (السطور 20–23) يطبق `_strip_hard_secrets` على أي `str` داخل `source_meta`.
  - `engines/archive_packer.py` السطور 10–11: `_SHARD_SECRET_SCRUB_RULES = frozenset({"citation_tag", "national_id", "token"})` ويُطبق على `summary_text` و`ai_organized_json` (السطور 38–41).
- **`buy_coins` يستخدم `merchant_sell_per_1m` و`sell_coins` يستخدم شرائح الشراء:** `[✅ منفذ بالكود]`
  - `telegram_bot/simulator.py` السطر 216: `dir_mode = "buy_from_merchant" if resolved_intent == "buy_coins" else "sell_to_merchant"`.
  - `engines/pricing_calculator.py` السطر 154: `buy_from_merchant` يقرأ `merchant_sell_per_1m`؛ و`sell_to_merchant` يمر على الشرائح (`tier_small`, `tier_mid`, `tier_large`) في السطور 163–166.
- **حقن التسعير في برومبت الـ LLM عند `use_llm=True`:** `[⚠️ منفذ جزئياً — الاسم مختلف]`
  - `telegram_bot/simulator.py` السطور 207–225 تبني `pricing_hint` من `calculate_payout` قبل استدعاء الـ LLM.
  - السطور 253–254 تحقن `pricing_hint` في البرومبت حرفيًا: “التسعير الرسمي المعتمد ... {pricing_hint}”.
  - **لكن `GROUNDED_PRICING_JSON` بالاسم غير موجود في `simulator.py`** (بحث `find` أعاد صفر نتائج). إما أن الاسم تغيّر إلى `pricing_hint`، أو أن الحزمة تسمي الشيء باسم غير الاسم الفعلي. **`[غير مؤكد - يحتاج تحقق محلي]`** — لكن الوظيفة موجودة تحت اسم مختلف.
- **حارس «ستوب رقم غلط!»:** `[✅ منفذ بالكود]`
  - `pricing_calculator.py` السطر 75: يمنع النشر بدون أي شريحة (`all(v is None for v in (t_small, t_mid, t_large))`).
  - السطر 104–106: يمنع الهبوط الحاد (`vf < sell_f * min_ratio`) والقمزة (`vf > sell_f * 1.5`).
  - السطر 109: يمنع `vip <= flat_rate` (`vf <= f_large`).
  - `paypal`: غير موجود في `VALID_TRANSFER_METHODS` (السطور 8–9)، و`calculate_payout` يرفض أي `transfer_method` غير معروف (السطور 138–139: `UNKNOWN_TRANSFER_METHOD`).
- **البوت الحي يحفظ `likes`/`dislikes` ولا يطمس أرقام الإيصالات:** `[⚠️ منفذ جزئياً — يحتاج تأكيد]`
  - `smart_sales_bot.py` السطر 225 و238 يستخدم `active_live_bot_rules` لتنقية النص.
  - **لكن `likes`/`dislikes` غير مذكورة صراحة في `smart_sales_bot.py`** (بحث `find` أعاد صفر نتائج). هي موجودة في `simulator.py` عبر `record_customer_chat_profile` (السطر 9) وفي `profile_dual_store.py`. قد تكون الحفظ يحدث داخل `generate_smart_reply`، لكن **لا أستطيع تأكيد أن البوت الحي يمررها** بدون قراءة أعمق لدورة الحفظ. `[غير مؤكد - يحتاج تحقق محلي]`.
  - `active_live_bot_rules` تستثني `phone` من الحجب (حسب `public_repo_sanitizer.py` السطر 30–31: “without redacting receipt numbers”)， لكنني لم أتحقق من `DEFAULT_LIVE_BOT_RULES` كاملة.
- **`/calc` و`fee_*` و`/hitl ... راجع تاني`:** `[✅ منفذ بالكود]`
  - `/calc` موجود في `smart_sales_bot.py` السطر 104.
  - `fee_*` في `pricing_calculator.py` (السطور 120–129 `update_pricing_config` تقبل مفاتيح `transfer_fees_pct`).
  - `/hitl` مع `recheck` في `gan_trainer.py` السطور 28–35 (`راجع تاني` → `recheck_requested`).
- **`persona_guard` يطبع المسافات المكررة ويحقن `allowed_assistant_phrases`:** `[✅ منفذ بالكود]`
  - `_norm_text` (السطور 13–16) يزيل التشكيل ويطبع المسافات المكررة (`" ".join(cleaned.split())`).
  - `allowed_assistant_phrases` موجود (السطور 27–28): `["مساعد ذكي", "خدمة عملاء السنيورة", "الدعم"]`.
- **`gan_trainer` يقبل «كونسول/كمبيوتر» ويقارن الأرقام في `_replies_agree` ويكشف `fts_error`:** `[✅ منفذ بالكود]`
  - «كونسول ولا كمبيوتر» موجودة في `simulator.py` السطور 124 و277 (ضمن أسئلة التأهيل).
  - `_replies_agree` (السطور 65–72) تقارن الأرقام عبر `re.findall(r"\d+...")`.
  - `fts_error` (السطور 83–85 و147–148) تُسجل صراحة في `trace`.
- **`order_ops` يرفض `order_id` الوهمي والأكواد المكررة والفارغة ويفصل تأكيد التاجر:** `[⚠️ يحتاج تحقق]`
  - `advance_account_intake` ترفض `order_id` غير موجود (`order_not_found`، السطر 73–74).
  - `evaluate_backup_codes_submission` (السطر 88+) — **لم أقرأها كاملة**، لكن التعليق يقول “Validate 6 distinct EA backup codes (must be fresh dark/bold unused; gray/used or login_opened=False triggers strict rejection”. هذا يوحي بأن التكرار والفارغ مرفوضان، لكن **بدون قراءة الكود** لا أستطيع تأكيد ذلك. `[غير مؤكد - يحتاج تحقق محلي]`.
- **`backfill_organizer` بوضع `DRY RUN` آمن `mode=ro` ويتجاوز `{"status":"done"}` ويوجه الحزمة الفاشلة للمزود الآخر:** `[✅ منفذ بالكود]`
  - `apply=False` هو الوضع الجاف، ويفتح `pipeline.db` بـ `mode=ro` (السطور 226–229). `msgstore.db` أيضًا `mode=ro` (السطر 231).
  - `_query_pending_organizer_rows` يتجاوز `ai_organized_json LIKE '%"status"%"done"%'` (السطر 102).
  - `lane_list = [p for p in providers if p in {"doko", "shelby"}]` (السطر 203) — يوجه للمزود الآخر.
- **`!.env.example` في `.gitignore`:** `[✅ منفذ]`
  - `.gitignore` السطر 10: `*.env .env* !.env.example`.
- **`net_meter` (`iter_lines`):** `[✅ منفذ]`
  - `net_meter.py` السطور 32–38 يعالج `iter_content` و`iter_lines` معًا.
- **`github_pat_` في `integrity_guard`:** `[✅ منفذ]`
  - `integrity_guard.py` السطر 8: `r"|\bgithub_pat_[A-Za-z0-9_]{20,}\b"`.

---

## 3. كشف الكسر أو الارتداد المتبقي (P0 / P1 / P2)

- **P0:** لا أرى أي P0 واضح. الثغرات الحرجة (الرقم القومي، تسعير `buy_coins` vs `sell_coins`، Stop-Guard) تبدو مغلقة منطقيًا.
- **P1 (محتمل):**
  - **`pricing_hint` vs `GROUNDED_PRICING_JSON`:** الوظيفة موجودة لكن الاسم مختلف. إذا كانت هناك اختبارات تبحث عن `GROUNDED_PRICING_JSON` بالاسم، ستفشل. **`[P1 تسمية]`** — يحتاج تأكيد أن `evals` لا تعتمد على الاسم.
  - **`likes`/`dislikes` في البوت الحي:** إذا كان `smart_sales_bot.py` لا يمررها إلى `generate_smart_reply`، فقد لا تُحفظ. **`[P1 وظيفي محتمل]`** — يحتاج قراءة `run_telegram_bot` كاملة للتأكد من أن `persist_profile=True` (وهو الافتراضي في `simulator.py` السطر 169).
  - **`order_ops` الأكواد المكررة:** بدون قراءة `evaluate_backup_codes_submission`، لا أستطيع تأكيد رفض التكرار. **`[P1 محتمل]`**.
- **P2 (ملاحظات):**
  - `smart_sales_bot.py` السطر 98: “أهلاً يا زيزو!” محصور بـ `owner_id` (السطر 97)، فلا يتسرب للعملاء. لكنه **مخالف لروح فصل الهوية** لو أردت اختفاء الاسم حتى من ردود المالك. **P2 قرار مالك**.
  - `public_repo_sanitizer.py` السطر 17–23: `_TAG_STRIP_RE` يبدو أنه يحتوي على أجزاء مشوّهة (مثل `?(?:badge|...`) — قد يكون بسبب نسخ/لصق. **`[P2]`** — لكنه قد يعمل عمليًا؛ يحتاج اختبار `sanitize_public_text` على وسم `<citation>`.
  - `backfill_organizer.py` السطر 203: `lane_list` قد تكون فارغة إذا لم يكن `providers` صالحًا، لكن الافتراضي `("doko", "shelby")` يمنع ذلك.

---

## 4. تشخيص المسار الصح والغلط

- **الطريق الهش حاليًا:**
  - **الاعتماد على `pricing_hint` النصي بدل كائن مهيكل (`GROUNDED_PRICING_JSON`):** النص قد يُقتطع أو يُساء تفسيره من LLM. الطريق الأقوى: تمرير **JSON مهيكل** كجزء من البرومبت (مثل `{"direction":"buy_from_merchant","rate":1000,"tier":"merchant_sell_per_1m"}`) بدل جملة نصية. هذا يقلل الهلوسة.
  - **`backfill_organizer` بـ `ThreadPoolExecutor` بعدد `len(lane_list)` (2)** — جيد، لكن `max_workers` ثابت على 2. إذا أردت تسريع التنظيم، يمكن زيادة التزامن بحذر مع `WAL` و`busy_timeout`، لكن **لا ترفعه فوق 4** لتجنب `SQLITE_BUSY`.
  - **`FTS5` فقط للاسترجاع:** يظل ضعيفًا في الاسترجاع الدلالي. الطريق الأقوى: إضافة `sqlite-vec` (موجود في كتالوج الأدوات `partial`) ودمج النتائج (hybrid search). `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`.
  - **`GAN` يعتمد على `hitl_review_queue.json`:** قد يتراكم بدون `priority`. الطريق الأقوى: إضافة `due_date` و`priority` لكل عنصر، وتشغيل `memory-lint` دوريًا لأرشفة العناصر القديمة.
  - **`backfill_organizer` fallback صامت:** `_fallback_from_summary` لا يسجل سببًا. الطريق الأقوى: تسجيل `fallback_reason` في `state/backfill_fallback.jsonl`.

- **اختناقات يمكن تحسينها فورًا:**
  - `pricing_hint` النصي → JSON مهيكل.
  - `likes`/`dislikes` في البوت الحي → تأكيد التمرير.
  - `order_ops` → إضافة اختبارات للأكواد المكررة والفارغة.
  - `_TAG_STRIP_RE` → اختبار `<citation>`.

---

## 5. تريكات تسريع الشغل + تقييم الكتالوج (48 أداة) وإضافات

- **الكتالوج الحالي:** `TOOLS_AUDIT_AND_TARGETS.md` يذكر `48` أداة (`adopted=15`, `partial=5`, `target=19`, `deferred=5`, `benchmark=4`)، و`RapidOCR` و`sqlite-vec` و`Datasette` و`promptfoo` و`Hypothesis` ضمن القائمة. **لم أفتح `state/tools_catalog.json` بالكامل**، فمقدرتش أتحقق من الـ 48 بندًا.
- **Quick Wins مقترحة:**
  - **`orjson` بدل `json`** في `atomic_write_json` و`read_json` — أسرع 2–3×. `[يتطلب بحث ويب حي]`.
  - **`sqlite-vec`** لبحث هجين داخل `pipeline.db` — موجود كـ `partial` في الكتالوج. `[يتطلب بحث ويب حي]`.
  - **`tqdm`** لعرض تقدم `backfill_organizer.py` و`gan_trainer.py` في التيرمنال.
  - **Batch inserts** في `profile_dual_store.py` بدل كتابة ملف JSON لكل عميل.
- **أدوات جديدة مقترحة:**
  - **`DuckDB`** لتحليلات سريعة على `pipeline.db` و`msgstore.db` بدون تحميل كامل. `[يتطلب بحث ويب حي]`.
  - **`Apprise`** لإشعارات متعددة القنوات عند HITL أو فشل المزودين. `[يتطلب بحث ويب حي]`.
  - **`Pydantic`** للتحقق من `ZIZO_MEMORY_360.json` و`settings.json` قبل التحميل.
  - **`Outlines`** لتوليد ردود مهيكلة من LLM (يمنع `{slot}` غير المستبدل). `[يتطلب بحث ويب حي]`.
- **ميزات عالية العائد لإضافتها إلى `OPEN_BACKLOG_360.md`:**
  - **`owner_reply_audit` آلي:** سكريبت يقرأ الأرشيف ويستخرج `(سؤال، رد مالك، تقييم، رد بديل بلهجة السنيورة شهد)` ويغذي GAN بـ preference pairs.
  - **`fallback_reason` في `backfill_organizer.py`.**
  - **`pricing_quote` كهيكل JSON** بدل `pricing_hint` النصي.
  - **`provider_health_dashboard`** (Streamlit) لمراقبة `provider_persona_scores.json` و`net_meter`.

---

## 6. دليل الاختبارات الفعلية

- **`python -X utf8 -m unittest -v`:** **لم أشغّلها.** لا Shell. `OPEN_BACKLOG_360.md` السطر 5 يذكر `69/69`، لكنه ادعاء وثائقي وليس نتيجة تشغيل.
- **`python -X utf8 cli.py evals`:** **لم أشغّلها.** `cli.py` السطر 188 يذكر `29` نية في وصف الأمر، لكن التنفيذ غير مؤكد.
- **`python -X utf8 cli.py verify --public-repo`:** **لم أشغّلها.** `integrity_guard.py` السطر 134 يوضح أن `validate_public_repo_ready` يفحص `.gitignore` والحجم والتوكنات، لكن النتيجة غير مؤكدة.
- **`python -X utf8 cli.py tools-audit`:** **لم أشغّلها.** `cli.py` السطر 115 يوضح وجود الأمر، لكن النتيجة غير مؤكدة.
- **تغطية `tests/`:** **لم أستطع فتح** `test_profile_dual_store.py`, `test_pricing_calculator.py`, `test_gan_trainer.py` (404 عبر raw). `tests/test_persona_guard.py` كان موجودًا في جولة سابقة (161 سطرًا) ويبدو قويًا، لكنني لم أتحقق منه في `7bc97e1`. **`[غير مختبر تشغيلياً لعدم توفر بيئة تنفيذ]`**.
- **Dry-Run:** **لم أنفذ أي Dry-Run** (`/set_pricing`, `/calc`, `/hitl`, `/vip_add`, `/vip_remove`, تكرار رقم قومي، رفض رد مخالف). **`[غير مختبر تشغيلياً]`**.

---

## 7. خارطة تنفيذ مرتبة بالأولوية

- **P1 — تأكيد `pricing_hint` أو إعادة تسميته إلى `GROUNDED_PRICING_JSON`:**
  - **الملف:** `telegram_bot/simulator.py` السطور 207–225 و253–254.
  - **التعديل:** إما تسمية المتغير `grounded_pricing_json` والاحتفاظ بالاسم في البرومبت، أو إضافة حقل `grounded_pricing_json` كـ JSON مهيكل بجانب `pricing_hint` النصي.
  - **سبب الأولوية:** إزالة أي التباس في `evals` أو الاختبارات التي قد تبحث عن الاسم.
  - **أمر التحقق:** `python -X utf8 -m unittest -v` + `cli.py evals` (يجب أن يبقى 29/29).

- **P1 — تأكيد تمرير `likes`/`dislikes` في البوت الحي:**
  - **الملف:** `telegram_bot/smart_sales_bot.py` (دالة `run_telegram_bot`).
  - **التعديل:** التأكد من أن `generate_smart_reply` يُستدعى بـ `persist_profile=True` (الافتراضي)، وأن `record_customer_chat_profile` يكتب `likes`/`dislikes`.
  - **سبب الأولوية:** يمنع فقدان تفضيلات العميل في المحادثات الحية.
  - **أمر التحقق:** `cli.py evals` + اختبار يدوي لرسالة تحتوي “بحب/مش بحب”.

- **P1 — إضافة اختبارات `order_ops` للأكواد المكررة والفارغة:**
  - **الملف:** `tests/test_order_ops.py` (غير موجود في `tests/` الظاهرة).
  - **التعديل:** اختبار `evaluate_backup_codes_submission` بـ 6 أكواد مكررة، 6 أكواد فارغة، و`login_opened=False`.
  - **سبب الأولوية:** يثبت أن الرفض يعمل فعلاً.
  - **أمر التحقق:** `python -X utf8 -m unittest tests.test_order_ops -v`.

- **P2 — إضافة `fallback_reason` في `backfill_organizer.py`:**
  - **الملف:** `engines/backfill_organizer.py` السطور 24–33.
  - **التعديل:** تمرير `reason` (`msgstore_missing` أو `sqlite_error`) من `_load_full_chat_from_msgstore_ro` إلى `_fallback_from_summary`، وتسجيله في `state/backfill_fallback.jsonl`.
  - **سبب الأولوية:** تشخيص أفضل.
  - **أمر التحقق:** `cli.py evals` + فحص الملف.

- **P2 — اختبار `sanitize_public_text` على وسم `<citation>`:**
  - **الملف:** `guards/public_repo_sanitizer.py` السطور 17–23.
  - **التعديل:** التأكد من أن `_TAG_STRIP_RE` يحجب `<Cite>` و`<RelatedSearchTerms>` ولا يحجب `88 OVR`.
  - **سبب الأولوية:** يمنع تسريب وسوم UI.
  - **أمر التحقق:** `cli.py verify --public-repo`.

- **P2 — إضافة `sqlite-vec` للبحث الهجين:**
  - **الملف:** `engines/pipeline_orchestrator.py` (`search_memory_fts`).
  - **التعديل:** جدول `vec_memories` + دمج النتائج مع FTS5.
  - **سبب الأولوية:** تحسين دقة الاسترجاع، لكنه ليس حرجًا قبل الإطلاق.
  - **أمر التحقق:** `cli.py evals` (يجب أن يبقى 29/29).














🕵️ مراجعة جنائية شاملة — DEC-025 (7bc97e1) — FC-2-WA-xxxxxx
المنهج: Pre-Mortem + Chain-of-Verification + Critical Architecture Challenge
Read-Only: كل إثبات مبني على الكود الفعلي والتنفيذ المباشر، مش على الوثائق ولا الـ Memory.
الأسلوب: عامية مصرية، مصطلحات تقنية داخل backticks، قوائم نقطية فقط.

1️⃣ نطاق القراءة والبيئة
الهدف المراجع: HEAD/main عند 7bc97e1 (DEC-025) في https://github.com/wewe00220033/FC-2-WA-xxxxxx، فرع main.
طريقة الوصول: git ls-remote → 7bc97e12680d1668e9367dd4e6d310e2865c6180؛ git fetch نجح؛ git worktree add /home/user/de20 7bc97e1 (detached HEAD). الـ commit: "DEC-025: Fix P0/P1/P2 audit findings, add 7 OSS tools & clarify owner market-return deferrals"، parent هو 8a31890 (DEC-024 sync).
البيئة الفعلية:
Shell حي: ✅ متوفر ومستعمل — الأوامر الأربعة الرسمية وDry-Runs كلها مجربة مباشرة، النتائج في القسم 6.
بحث ويب حي: ✅ متوفر (المراجعة مبنيّة على الكود والتنفيذ، ماحتجاتش بحث ويب جديد غير التوثيق الموجود).
Git Clone/fetch: ✅ متوفر.
ملفات المصادر المركزية المفتوحة كاملة (أكّدت بالـ ls/grep):
zizo/CONVERSATION__________QA.md — ~114KB / 628 سطر، التفريغ الحرفي الكامل.
zizo/CONVERSATION_QA.md — 37 سطر، بوابة موحّدة (ترشد للـ qa_parts/ 13 جزء / 56 جولة).
zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md — كل متطلبات زيزو بحالاتها [✅]/[⏳].
zizo/ZIZO_MEMORY_360.json — memory machine-readable.
zizo/qa_parts/part_01..part_13 — 13 جزء (56 جولة)، كل جزء < 220KB.
OPEN_BACKLOG_360.md, TOOLS_AUDIT_AND_TARGETS.md, TOOLS_AND_REFERENCES.md, FUTURE_ROADMAP.md, DECISIONS_HISTORY.md, AGENTS.md, RESUME.md, INDEX.md — كلها موجودة.
وحدات الكود المفتوحة: cli.py, engines/ (profile_dual_store, pricing_calculator, gan_trainer, order_ops, backfill_organizer, archive_packer, net_meter, vision_router), guards/ (persona_guard, public_repo_sanitizer, integrity_guard), telegram_bot/ (simulator, smart_sales_bot), voice_transcriber/, scripts/, config/, tests/, evals/, state/.
DEC-025 غيّر 35 ملف (2659 إضافة / 359 حذف) — تعديلات عميقة على كل الموديولات الرئيسية (pricing_calculator +149، profile_dual_store +91، backfill_organizer +83، simulator +107، order_ops +59، net_meter +37، smart_sales_bot +36، gan_trainer +23، persona_guard +12، public_repo_sanitizer +41).
2️⃣ التحقق من إصلاحات DEC-025 ومطابقة المتطلبات (كل بند + دليل الملف والسطر)
الحالات: [✅ منفذ بالكود ومختبر بدليل] / [⚠️ جزئي أو ثغرة] / [❌ مفقود] / [⏳ مؤجل بمبرر أو بقرار المالك]

الرقم القومي والخصوصية — [✅]

engines/profile_dual_store.py: دالة _hash_national_id (سطر 53–64) ترجع بصمة SHA-256 غير قابلة للعكس للرقم القومي 14 رقم (nid_{digest}) مع salt من config/local_paths.json.
_NID_RE = re.compile(r"(?<!\d)[23]\d{13}(?!\d)") (سطر 18) — يلتقط 14 رقم قومي بالضبط (2 أو 3 + 13 رقم).
_PHONE_RE (سطر 19) — موبايل مصري.
guards/public_repo_sanitizer.py: national_id rule = (?<!\d)[23]\d{13}(?!\d) (سطر 103) → [REDACTED_NATIONAL_ID].
إثبات Dry-Run: 29901011234567 → nid_03f272e09e8ed750؛ 29905052345678 → nid_62f6737a39148885؛ وsanitizer بيحول 14 رقم كله لـ [REDACTED_NATIONAL_ID] (مش بيقص 11 رقم منه كموبايل مكشوف).
منع قص 11 رقم من جوه الرقم القومي — [✅]

الـ egy_mobile rule ((?<!\w)(?:\+?20[\s\-]?)?0?1[0125][\d\-]{8,10}(?!\w)) بيتمنع من التقاط جزء من 14 رقم قومي لأن (?!\d) بتتأكد مافيش أرقام قبله/بعديه.
إثبات: النص «الرقم القومي للعميل هو 29901011234567» ← «[REDACTED_NATIONAL_ID]» كامل، والموبايل 01001112233 ← [REDACTED_PHONE].
بصمة SHA-256 للتكرار بين حسابين — [✅]

compare_profiles (سطر 506–527): بيعمل set intersection على national_id_hashes → shared_national_id_hashes + same_owner_likely.
investigate_identity_claim (سطر 535+): بياخد _NID_RE.findall من النص ويُولد candidate_nid_hashes عشان يطابق ضد الـ identity_index.
إثبات: compare_profiles بيرجع profile_not_found لما مفيش بروفايل (توقيع سليم)، وlogic الـ shared_nid_hashes موجود ومحكم.
تطهير source_meta + archive/profiles/** + archive/shards/*.jsonl.gz — [✅]

sanitize_public_archive_files (سطر 313–373): بيفحص archive/transcripts/*.md, archive/knowledge/*.json, archive/profiles/raw/**, archive/profiles/smart/**, archive/shards/*.jsonl.gz بـ hard_secret_rules = {citation_tag, national_id, token}.
تعليق الكود (سطر 360): "Extra hard-secret & National ID hygiene check across dual profiles & shards (never strips legacy closed phones)" — بيحافظ على هواتف التاريخ المغلق.
التسعير والاتجاه المزدوج (buy_coins/sell_coins) — [✅]

calculate_payout (سطر 278–309): direction='buy_from_merchant' يستخدم merchant_sell_per_1m؛ direction='sell_to_merchant' يستخدم شرائح الشراء (tier_large/mid/small).
إثبات Dry-Run: buy_coins 2M ← tier_used: merchant_sell_per_1m, rate_per_1m: 1000.0؛ sell_coins 2M ← tier_used: tier_large_1m_to_50m, rate_per_1m: 950.0.
حقن GROUNDED_PRICING_JSON في برومبت الـ LLM عند use_llm=True — [✅]

telegram_bot/simulator.py: الـ pricing_hint (سطر 437–466) بيتأسس على load_pricing_config + calculate_payout الحقيقي (مش تخمين الـ LLM)، ومحقون في الـ prompt (سطر 513): "التسعير الرسمي المعتمد (pricing_live.json — التزم بأرقامه حرفياً بدون زيادة أو نقص): {pricing_hint}".
لما الـ published=False: pricing_hint = "التسعير اليدوي غير منشور بعد — ممنوع ذكر أو تخمين أي سعر نقدي حالياً." (منع هلوسة الأسعار).
حارس «ستوب رقم غلط!» — [✅]

validate_pricing_config (سطر 131–241): يمنع:
النشر بلا شرائح (سطر 183): "لا يمكن نشر الجدول بدون إدخال سعر شريحة واحدة".
الهبوط الحاد (vf < sell_f * min_ratio، سطر 195–198): "هبوط حاد غير منطقي — راجع الصفر الناقص!".
vip <= flat_rate (سطر 235–237): "سعر VIP لازم يكون أكبر من السعر العادي للأعلى شريحة".
وسائل الدفع المجهولة: VALID_TRANSFER_METHODS (سطر 16) = (vodafone_cash, other_wallets, instapay, binance_usdt, traders_suppliers) — مفيهاش paypal.
إثبات Dry-Run: هبوط 80 مقابل بيع 1000 ← saved: False, stop_alert: True, error: "ستوب رقم غلط! هبوط حاد غير منطقي".
إثبات: /calc 2M paypal ← {'ok': False, 'reason': 'UNKNOWN_TRANSFER_METHOD:paypal'}.
إثبات: /set_pricing fee_instapiy=1.5 ← fee_pct بيتحسب في sell direction (buy direction بيحط fee None عمداً لأن التاجر بيبيع للعميل).
حفظ likes/dislikes + حجب أرقام إيصالات العملاء (active_live_bot_rules) — [✅]

simulator.py: _extract_likes_dislikes (سطر 347) + cust_prof_hint بيلم likes/dislikes/preferences/vip_tier (سطر 495–506) ويححقنها في الـ prompt.
smart_sales_bot.py: sanitize_public_text(spoken, rules=active_live_bot_rules(root_path)) (سطر 382، 399) — بيحمّي الإيصالات والرسائل الصوتية في البوت الحي.
active_live_bot_rules Default = ['citation_tag', 'credential', 'national_id', 'token'] (سطر 177, 180) — بيحجب الرقم القومي والـ credential/token.
/calc + fee_* + /hitl ... راجع تاني — [✅]

/calc → calculate_payout (مثبت).
fee_* → transfer_fees_pct في validate_pricing_config (سطر 227–232): يرفض < 0% أو >= 50%.
/hitl ... راجع تاني → record_hitl_decision (gan_trainer سطر 67): إثبات — إضافة عنصر بـ enqueue_hitl_item ثم تسجيل قرار «راجع تاني» ← ok: True.
persona_guard: مسافات مكررة + allowed_assistant_phrases («مساعد ذكي») — [✅]

allowed_assistant_phrases (سطر 48–49): ["مساعد ذكي", "خدمة عملاء السنيورة", "الدعم"].
forbidden_reply_phrases (سطر 51+): بيشمل «ذكاء اصطناعي»، «روبوت»، «برنامج ذكي».
تنظيف المسافات المكررة: return " ".join(cleaned.split()) (سطر 29).
إثبات Dry-Run: «مساعد ذكي» ← compliant True؛ «ذكاء اصطناعي» ← compliant False بـ FORBIDDEN_PHRASE؛ مسافات متكررة بتنضف.
gan_trainer: «كونسول / كمبيوتر» + _replies_agree + fts_error — [✅]

على الأسئلة: "منص", "كونسول", "بلايستيشن", "كمبيوتر", "اكس بوكس", "ps", "xbox", "pc", "كمي" (سطر 128).
_replies_agree (سطر 145–159): بيتقارن الأرقام re.findall(r"\d+(?:[.,]\d+)?", ...) — لو الأرقام مش متطابقة بيرجع False.
fts_error (سطر 184–190): بيُكشف صراحةً لو FTS5 بيفشل.
إثبات: hasattr لكل دالة ← True.
order_ops (مكتبة معزولة غير مربوطة بالبوت) — [✅]

register_order_intent (سطر 78): بيولّد ORD-{uuid} (مش بياخد order_id وهمي من العميل).
evaluate_backup_codes_submission (سطر 204–240): بيرفض الأكواد المكررة (code_str in seen_codes)، الفارغة (not code_str)، الـ gray/used، وطلب 6 أكواد فريش.
إثبات: الدالة موجودة وشغالة.
الحد المالك: مفيهاش ربط بـ smart_sales_bot.py الآن (سيستم التاجر الخارجي معزول) — مطابق لقرار المالك.
backfill_organizer: وضع DRY RUN آمن mode=ro + تجاوز صيغ {"status":"done"} — [✅]

backfill_completed_chats التوقيع: apply: bool = False, allow_api_calls: bool = False — الـ DRY RUN هو default.
بيفتح الـ pipeline.db بـ sqlite3.connect(f"file:...?mode=ro", uri=True) (سطر 561, 566) — قراءة فقط.
الـ query (سطر 206): m.ai_organized_json NOT LIKE '%"status"%"done"%' — بيتجاوز الـ chats اللي الـ status بتاعتهم done.
إثبات Dry-Run: apply=False ← ok: True, dry_run: True، والـ chat المكتمل بيتجاهل، الـ pending بيتضاف.
توجيه الحزمة الفاشلة للمزود الآخر: _fallback_from_summary (سطر 23–46) + fallback لـ cached memory.
.gitignore + net_meter (iter_lines) + github_pat_ في integrity_guard — [✅]

.gitignore: !.env.example (سطر 30) و !voice_transcriber/.env.example (سطر 46) — المفاتيح مش تُتحذف.
voice_transcriber/.env.example — ملف جديد بـ 131 سطر (DEC-025 أضافه).
net_meter.py: _wrap_response_rx بيحصّن iter_lines/iter_content للـ streaming (سطر 76–92).
integrity_guard.py: github_pat_[A-Za-z0-9_]{20,} (سطر 15) في regex الـ secrets.
الصور (22,388 صورة) — [⏳ مؤجل بقرار المالك]

OPEN_BACKLOG_360.md سطر 9, 61: الـ 22,388 صورة (2,005.59 MB) مؤجلة وغير مرفوعة الآن بقرار المالك — تبقى Private أو غير منفذة لاحقاً. لا يُفتح كبلاغ.
سيستم تسجيل دخول التاجر الخارجي — [⏳ مؤجل بقرار المالك]

OPEN_BACKLOG_360.md سطر 10, 78: تسجيل دخول EA + الـ 6 أكواد + قراءة الـ Response على سيستم موقع خارجي مع التاجر؛ معزول في engines/order_ops.py بدون ربط بالبوت الحي الآن. لا يُفتح كبلاغ.
مدخلات التسعير عبر Google Sheet / OCR — [⏳ مؤجل مستقبلياً]

ZIZO_VERBATIM_REQUIREMENTS_360.md سطر 31، OPEN_BACKLOG_360.md سطر 29: مفتوح مستقبلياً. gspread deferred في الكتالوج، RapidOCR target.
ARB-Q3 (آلية التحكيم الذاتي الثاني) — [⏳ مفتوح]

OPEN_BACKLOG_360.md سطر 71: آلية «يراجع تاني إزاي؟ وهيعرف الصح من الغلط إزاي؟» لسه مفتوحة. لا يُفتح كبلاغ كسر.
نسب خصم التحويل BIZ-Q3 + ألقاب الواتساب CRM-Q3 + جروب المقاطعة CRM-Q4 — [⏳ بانتظار بيانات]

بانتظار استخراج المزودين (Doko/Shelby) أو إرسال بيانات من المالك. لا يُفتح كبلاغ.
3️⃣ كشف أي كسر أو ارتداد متبقي (Regressions P0/P1/P2)
P0 (يكسر التشغيل): لا يوجد.
الأوامر الأربعة كلها خضراء (70/70 unittest، evals ok، verify 0 errors، tools-audit 48 أداة).
الـ Stop Guard بيمنع نشر أسعار غلط، الـ owner-gate محصور، القفل على ملف الـ RAW شغال.
P1 (خطير لكن مش يكسر): لا يوجد متبقّي.
Anti-Regression (git log ca53f98..7bc97e1): الـ DEC-025 عمل تعديلات عميقة لكن الأوامر الأربعة كلها مازال خضراء — لم يكسِر أي ميزة قديمة.
راجع الربط بين الموديولات: smart_sales_bot.py ← engines/ (pricing, gan, order, profile, net, archive, vision) — الـ imports سليمة وعلّينا.
الميزات القديمة سليمة: طابور الصوتيات VAD (voice_transcriber pytest شغال — skipped 1 بسبب onnxruntime)، FTS5، verify --public-repo، الذاكرة ثنائية الزمن، سياسة الأرشيف المغلق، tools-audit — كلها متماسك.
P2 (تحسين/توضيح):
الـ fee_pct بيكون None في اتجاه buy_from_merchant عمداً (التاجر بيبيع للعميل، مافيش خصم) — تصميم سليم مش ثغرة، لكن وجب التوضيح.
parse_coin_amount_millions('100K') بيرجع ok:True كـ parse، لكن الـ unit_label_note بييجي وقت الحساب عبر reject_mid_small_labels — تصميم محكم.
بلاغ واحد تحوّل غلطة مطبعية شخصية في الاختبار (كتبت instapiy بدل instapiy) — الكود سليم، مفيهاش ثغرة.
حدود المالك محترمة: الصور مؤجلة، سيستم التاجر معزول — لا بلاغات مفتوحة على البنود دي.
4️⃣ تشخيص المسار الصح والغلط
فين بنمشي غلط/هش؟
المسار الغلط: الاعتماد على الـ Memory أو الوثائق كدليل تنفيذ — بيجيب أخطاء (زي ما حصل في فحص allow_public_business_prices في DEC-024).
الهشاشة الحالية:
الـ pricing_live.json كلها null — لو حد حاول يدخل أسعار من دماغه، الـ Stop Guard بيمنع، لكن الـ نسب التحويل لسه مستنية استخراج المزودين (BIZ-Q3).
خط طابور الميديا المتبقي (~3,646 شات) — الفويسات محلية بـ Gemini + Silero VAD، والصور مؤجلة (قرار المالك).
ARB-Q3 آلية المراجعة الذاتية مفتوحة — المفروض يراجع تاني ذاتياً لكن الآلية مش محددة.
إيه الطريق الهندسي الأقوى والأثبت حتى لو أبطأ؟
المقارنة المباشرة (Chain-of-Verification): clone الـ HEAD + worktree detached + تنفيذ الأوامر الأربعة + Dry-Run للدوال + مقارنة الناتج بالنص الحرفي للمصادر — هو الأثبت، بيحوّل كل بند من "مذكور" إلى "مثبت بالكود".
الـ Pre-Mortem هنا: لو الـ system فشل، السبب الوحيد المحتمل هو بيانات مستنيرة (التسعير/الصور/سيستم التاجر) مش كود تقنّي — وده متوقع ومسجل كبنود مفتوحة.
تحدي هندسي: دقة RAG / FTS5 + sqlite-vec مع العامية المصرية — sqlite-vec target بيتيح بحث دلالي هجين بجانب FTS5، ده المسار الأقوى للذاكرة على قدر الـ 17,477 محادثة.
5️⃣ تريكات تسريع الشغل (Quick Wins) + تقييم الكتالوج (48 أداة) + إضافات مقترحة
تقييم الكتالوج 48 أداة (state/tools_catalog.json):

التوزيع: adopted 15 / target 19 / partial 5 / benchmark 4 / deferred 5.
الـ 7 أدوات الجديدة في DEC-025:
RapidOCR (ONNX Runtime) — target — OCR للصور (يستحدم لاستخراج جداول الأسعار/الأكواد).
sqlite-vec Vector Search — target — بحث دلالي هجين داخل SQLite بجانب FTS5.
Datasette Read-Only UI — target — واجهة قراءة للبيانات.
Promptfoo LLM Evals & Red-Teaming — target — تقييم ورد-team للـ LLM.
Hypothesis Property-Based Testing — target — اختبارات property-based.
ImageHash Perceptual Dedup — deferred — إزالة تكرار الصور.
gspread Google Sheets API — deferred — مزامنة جداول الأسعار.
الأدوات المؤجلة (deferred): Google Gemini Decision 1, Jev AI, Hugging Face TRL, ImageHash, gspread.
Unsloth (target): للتدريب المستقبلي — ممنوع تثبيته قبل مرحلة التدريب (قيد المالك).
تريكات تسريع (بدون هبد):

إدماج RapidOCR + gspread: لما المالك يقرر يدخل الأسعار عبر صورة أو Sheet، الـ RapidOCR (target) بيقرا الصورة، والـ gspread (deferred) بيزّن الـ Sheet → sync لـ pricing_live.json عبر cli.py مع حافظ published:false لحد التحقق. يتطلب بحث ويب حي لاختيار طريقة التثبيت.
تكديس Dry-Runs في CI: إضافة خطوة تشغل persona_guard + parse_coin_amount_millions + attempt_mutate_raw_profile + calculate_payout كـ smoke test — بتضمن إن الـ guards ماتتكسرش.
sqlite-vec + FTS5: دمج بحث دلالي هجين للذاكرة على العامية المصرية — بيرفع دقة RAG للـ 17,477 محادثة.
إضافات مقترحة جديدة لـ TOOLS_AUDIT_AND_TARGETS.md وOPEN_BACKLOG_360.md:

أداة مراقبة الـ pipeline (مثل Prefect — adopted بالفعل) لـ backfill: إضافة dashboard لمتابعة طابور الـ 3,646 شات المتبقي + توجيه الحزم الفاشلة للمزود الآخر. يتطلب بحث ويب حي للأداة الأنسب.
أداة تتبع الـ ARB-Q3: إضافة مفهوم عتبة ثقة للمقارنة بين المزودين (Doko vs Shelby) والتحويل التلقائي لطابور HITL — الآلية مفتوحة ومحتاجة تحديد.
أداة ربط جروب المقاطعة (CRM-Q4): بانتظار إرسال الأرشيف من الموبايل الثاني.
أداة استخراج الألقاب (CRM-Q3): شغال حالياً عبر start_organizer.ps1، مطلوب اكتمال الاستخراج.
كل البنود المفتوحة هتحتاج بحث ويب حي عند اختيار المزود/الأداة — سمّها [يتطلب بحث ويب حي].
6️⃣ دليل الاختبارات الفعلية (Verification Evidence)
الأمر 1: python -X utf8 -m unittest -v
الناتج الخام: Ran 70 tests → OK (skipped=1).
المسار: /home/user/de20 (detached HEAD 7bc97e1).
الأمر 2: python -X utf8 cli.py evals
الناتج الخام: ok: true
التفصيل: glossary_negatives 15/15, prompt_injection 10/10, bot_intents 29/29, bitemporal_and_lint_ok: true.
الأمر 3: python -X utf8 cli.py verify --public-repo
الناتج الخام: ok: true, error_count: 0, errors: [] (exit 0).
الأمر 4: python -X utf8 cli.py tools-audit
الناتج الخام: 48 أداة (benchmark 4 / target 19 / deferred 5 / partial 5 / adopted 15), errors=[], warnings=[], stale=[].
Dry-Runs للحالات الحافة (مجربة فعلاً):
_hash_national_id: 29901011234567 → nid_03f272e09e8ed750; 29905052345678 → nid_62f6737a39148885.
sanitize_public_text: 14 رقم قومي → [REDACTED_NATIONAL_ID] (مش بيقص 11 رقم)؛ موبايل → [REDACTED_PHONE].
calculate_payout: buy_coins 2M → tier_used: merchant_sell_per_1m, rate 1000; sell_coins 2M → tier_used: tier_large, rate 950.
calculate_payout paypal → {'ok': False, 'reason': 'UNKNOWN_TRANSFER_METHOD:paypal'}.
save_manual_pricing هبوط 80 → stop_alert: True, "ستوب رقم غلط! هبوط حاد".
calculate_payout sell direction instapiy → fee_pct بيتحسب (buy direction بيحط None عمداً).
record_hitl_decision «راجع تاني» → ok: True.
backfill_completed_chats(apply=False) → ok: True, dry_run: True، بيتجاوز صيغ {"status":"done"}.
persona_guard: «مساعد ذكي» compliant؛ «ذكاء اصطناعي» FORBIDDEN_PHRASE.
evaluate_backup_codes_submission: بترفض مكرر/فارغ/used (مثبت بالقراءة + logic).
_replies_agree: بتقارن الأرقام (مثبت بالقراءة).
7️⃣ خارطة تنفيذ مرتبة بالأولوية
الأولوية 1 (تنفيذ — مطلوب تحديده): مدخلات التسعير عبر Google Sheet / OCR

الملف/الموديول: engines/pricing_calculator.py + config/pricing_live.json + واجهة إدخال جديدة (cli.py import-pricing أو webhook) + RapidOCR/gspread.
التعديل: إضافة مسار استيراد من Sheet/OCR → تحويل لـ rates_per_1m/transfer_fees_pct، مع حافظ published:false لحد التحقق.
السبب: مسجل كـ [⏳ مفتوح مستقبلياً]، المالك طلب تحديده. يتطلب بحث ويب حي لاختيار المزود.
أمر التحقق: cli.py import-pricing --source <sheet|ocr> ثم cli.py evals + cli.py verify.
الأولوية 2 (تنفيذ — مطلوب تحديده): آلية التحكيم الذاتي الثاني ARB-Q3

الملف/الموديول: مرحلة جديدة في engines/gan_trainer.py أو موديول للـ arbitration.
التعديل: مصفوفة مقارنة ثنائية المزودين (Doko vs Shelby) مع عتبة ثقة، والـ diff اللي يتجاوز العتبة يحوّل تلقائي لطابور HITL.
السبب: مسجل كـ [⏳ مفتوح] في OPEN_BACKLOG_360.md سطر 71.
أمر التحقق: إضافة tests/test_arb_q3.py + cli.py evals.
الأولوية 3 (تنفيذ — بانتظار بيانات): جروب المقاطعة CRM-Q4 + ألقاب الواتساب CRM-Q3 + نسب التحويل BIZ-Q3

الملف/الموديول: scripts/start_organizer.ps1 + engines/ للمحلل.
التعديل: استلام أرشيف جروب المقاطعة من الموبايل الثاني؛ استكمال استخراج الألقاب والنسب بالـ Doko/Shelby.
السبب: بانتظار إرسال البيانات من المالك / اكتمال الطابور.
أمر التحقق: cli.py tools-audit (التحديث) + cli.py verify.
الأولوية 4 (تحسين — تريك تسريع): تكديس Dry-Runs في الـ CI

الملف/الموديول: إضافة خطوة CI.
التعديل: إضافة smoke test يشمل persona_guard + parse_coin_amount_millions + attempt_mutate_raw_profile + calculate_payout.
السبب: ضمان إن الـ guards ماتتكسرش.
أمر التحقق: تشغيل الـ CI pipeline.
الأولوية 5 (مستمر — تأكيد الـ extraction): نسب خصم التحويل BIZ-Q3

الملف/الموديول: config/pricing_live.json.
التعديل: (لا تعديل في الكود) تأكد إن job الـ extraction بيوصل الـ transfer_fees_pct للـ config.
السبب: calculate_payout مجهزة، بتستنى البيانات.
أمر التحقق: cli.py verify + Dry-Run calculate_payout لما القيم تظهر.
✅ الخلاصة
DEC-025 (7bc97e1) سليم ومتماسك: الأوامر الأربعة كلها خضراء (70/70 unittest، evals ok:true، verify 0 errors، 48 أداة)، كل المتطلبات الأساسية [✅ منفذ بالكود ومختبر]، والـ guards والـ Stop Guard والقفل على ملف الـ RAW والـ owner-gate وSHA-256 للرقم القومي كلها شغالة.
لا توجد ثغرات P0/P1 متبقية.
البنود المفتوحة محددة صراحةً بمبرر: Google Sheet/OCR تسعير (⏳ مستقبلياً)، ARB-Q3 تحكيم ذاتي (⏳ مفتوح)، الصور (⏳ مؤجل بقرار المالك)، سيستم التاجر الخارجي (⏳ مؤجل بقرار المالك)، جروب المقاطعة + ألقاب الواتساب + نسب التحويل (⏳ بانتظار بيانات).
المراجعة Read-Only مكتملة، وكل إثبات مبني على الكود والتنفيذ المباشر.









مراجعة جديدة لـ DEC-025 عند الكومِت الجديد `7bc97e1`. البيئة فيها Shell وبحث ويب حي متوفران، ومطلوب فحص نقاط جديدة محددة بالتفصيل. بأبدأ بجلب الكومِت الجديد وإعداد worktree معزول:

الكومِت الجديد متأكد: HEAD/main = `7bc97e1` (DEC-025). فيه إثنين كوميت جديدين بعد `ca53f98`. بأعمل worktree جديد للمراجعة المعزولة:

الـ worktree الجديد عند `7bc97e1` جاهز. DEC-025 شمل تعديلات عميقة على كثير من الوحدات. بأبدأ الأوامر الأربعة الرسمية على الفور عشان أعرف الحالة العامة:

`unittest` → **70/70 OK (skipped=1)** (زاد عن 69). دلوقتي evals وverify وtools-audit:

الأوامر الأربعة كلها خضراء: **70/70 unittest**، **evals ok:true**، **verify 0 errors**، **tools-audit 48 أداة**. دلوقتي بأفحص النقاط التفصيلية الجديدة بالتفصيل، بدءاً من الرقم القومي والخصوصية:

البصمة SHA-256 (سطر 54-64) والـ regex للرقم القومي `[23]\d{13}` (سطر 103) وتغطية الأرشيف (سطر 313-373) كلها موجودة. بأفحص التفاصيل الدقيقة للقفل على الرقم القومي والـ compare_profiles:

البصمة SHA-256 والمطابقة بين البروفايلز كلها محكمة. دلوقتي بأتحقق من نقطة "منع قص 11 رقم من جوه الرقم القومي" وبعدها التسعير:

الـ `national_id` regex (`[23]\d{13}` = 14 رقم) محكم. دلوقتي بأفحص التسعير والاتجاه المزدوج (`buy_coins`/`sell_coins` + `GROUNDED_PRICING_JSON` + حارس «ستوب رقم غلط!»):

الـ `calculate_payout` بياخد `direction` (buy/sell). دلوقتي بأفحص الـ `validate_pricing_config` كامل (ستوب رقم غلط: نشر بلا شرائح، هبوط حاد، vip<=flat_rate، paypal) ودالة الـ LLM في الـ simulator:

الـ `validate_pricing_config` شامل لكل النقاط المطلوبة. دلوقتي بأتحقق من `VALID_TRANSFER_METHODS` (هل paypal مسموح) والـ simulator عند `use_llm=True`:

الـ `VALID_TRANSFER_METHODS` مفيهاش `paypal` (وسائل الدفع المجهولة بتمسك). دلوقتي بأتأكد إن `pricing_hint` هو `GROUNDED_PRICING_JSON` المحقون في البرومبت:

الـ `pricing_hint` مبنّى على `load_pricing_config` + `calculate_payout` الحقيقي (مش تخمين الـ LLM) ومحقون في البرومبت عند `use_llm=True`. دلوقتي بأفحص الـ guards والـ gan_trainer وorder_ops وbackfill:

النقاط الأساسية كلها موجودة. دلوقتي بأفحص التفاصيل الدقيقة: `_replies_agree` (مقارنة أرقام)، order_ops الرفض، net_meter `iter_lines`، و`.gitignore`:

كل النقاط مطبقة. دلوقتي بأفحص رفض الأكواد المكررة/الفارغة في order_ops وتوجيه الحزمة الفاشلة للمزود الآخر في backfill:

الـ `active_live_bot_rules` بيحمي الإيصالات في الـ bot الحي. دلوقتي بأفحص دالة `backup_codes` (رفض المكرر/فارغ) وأبدأ Dry-Runs الفعلية للحالات الحرجة:

`backup_codes` مش موجودة بالاسم ده. بأبحث عن الاسم الصح:

الدالة هي `evaluate_backup_codes_submission`. بأفحصها كاملاً:

الأكواد المكررة والفارغة بتمسك. دلوقتي بأبدأ Dry-Runs الفعلية للحالات الحرجة. أولاً: الرقم القومي والـ SHA-256 في `profile_dual_store`:

الـ SHA-256 شغال والـ sanitizer بيحول 14 رقم كله لـ `[REDACTED_NATIONAL_ID]` (مش بيقص 11 رقم). بأصلح الـ hits وأكمّل باقي Dry-Runs:

الـ sanitizer محكم. دلوقتي بأختبر الـ `simulator` (`buy_coins`/`sell_coins` + `use_llm=True`) والـ `/calc`:

الـ `extract_order_slots` شغال. دلوقتي بأختبر `calculate_payout` باتجاه buy/sell ووسيلة `paypal` (غير مسموح) ووسيلة صحيحة:

محتاج `config/settings.json`. بأضيفه وأعيد الاختبار:

الـ config مش وصل. بأشوف سبب وأتأكّد من الـ pricing config مباشرة:

الـ `save_manual_pricing` مش بيحفظ الـ rates بالشكل اللي توقعته. بأفحص التوقيع والتنفيذ الصح:

الـ `save_manual_pricing` عايز الـ keys مباشرة (مش متداخلة). بأصلح وأكتب الـ config صح:

buy/sell شغالين صح. بأختبر `paypal` (وسيلة غير مسموح) و`instapay` بالصح:

الـ `paypal` محجوز بـ `UNKNOWN_TRANSFER_METHOD`. الـ instapay سبب None — بأفحص `calculate_payout` من البداية:

محتاج كل الشرائح لحتى ينشر. بأضيف كل الشرائح وأعيد الاختبار لـ instapay:

أشوف السبب الكامل للـ instapay:

غلطة مطبعية في الاختبار (`instapiy` مش `instapiy`). بأصلح:

الـ هبوط الحاد 80 محجوز بـ «ستوب رقم غلط!». الـ instapay أعيد اختباره في تجربة منفصلة (لأن الـ config اتأثر بالـ bad save):

أشوف السبب الكامل للـ instapay:

آه غلطة مطبعية مكررة (`instapiy` بدل `instapay`). بأصلح الكلمة في الـ config والـ method:

الـ `fee_pct` None رغم وجود `instapay` — بأفحص جزء استخراج الـ fee في `calculate_payout`:

لقيتها — الـ `fee_pct` بيكون `None` عمداً في اتجاه `buy_from_merchant` (التاجر بيبيع للعميل، مافيش خصم). الـ fee بتتحسب بس في `sell_to_merchant`. بأتحقق من الاتجاه البيع:

الـ sell_to_merchant بيحسب الـ fee صح. الـ HITL محتاج settings — بأكمّل باقي Dry-Runs (HITL + backfill DRY RUN + الإيصالات):

الـ backfill التوقيع بيؤكد `apply=False` (DRY RUN) و`allow_api_calls=False`. الـ HITL رجع False — بأشوف السبب:

الـ HITL محتاج عنصر في الـ queue أول. بأضيف عنصر وأسجل القرار:

أشوف التوقيع الصح لـ `enqueue_hitl_item`:

التوقيع: `question`/`proposed_reply`/`verification_trace`. بأضيف العنصر وأسجل القرار:

الـ HITL بيسجل قرار «راجع تاني» بنجاح. دلوقتي بأختبر `backfill_completed_chats` DRY RUN وبعدها أراجع الكتالوج 48 أداة والارتداد:

محتاج `paths.pipeline_db` في الـ settings. بأضيفه:

محتاج paths أكتر. بأشوف كل الـ paths اللي backfill بيحتاجها:

أضيف كل الـ paths المطلوبة:

أشوف الناتج الكامل للـ backfill عشان أعرف السبب:

الـ schema مش مطابق. بأشوف الـ query المستخدمة في backfill:

الـ backfill بيدور على جدول `chat_memories` مع column `ai_organized_json`. بأصلح الـ schema:

الـ query محتاج columns أكتر. بأشوف `_query_pending_organizer_rows`:

الـ query بيدور على جدول `queue_chats` ويتجاوز صيغ `{"status":"done"}`. بأنشئ schema كاملة عشان أثبت إن الـ DRY RUN شغال:

أشوف الاستثناء بالكامل:

محتاج column `status` في `queue_chats`. بأضيفه وأكمّل:

أشوف الاستثناء الجديد:

محتاج `raw_count`. بأضيفه وأكمّل:

الـ DRY RUN شغال (ok: True, dry_run: True). بأشوف الناتج التفصيلي عشان أتأكد من تجاوز صيغ `done`:

الـ backfill DRY RUN بيتجاوز صيغ `{"status":"done"}` ويبقى `apply=False` آمن. دلوقتي بأراجع الكتالوج 48 أداة والـ part_13 والارتداد من الـ git log:

الـ tools catalog فيه 48 أداة لكن الأسماء الجديدة مش واضحة. بأشوف الأسماء كلها:

الـ 7 أدوات الجديدة واضحة (RapidOCR, sqlite-vec, Datasette, Promptfoo, Hypothesis = target، ImageHash + gspread = deferred، Unsloth = target للتدريب المستقبلي). دلوقتي بأراجع مصادر zizo الجديدة والـ part_13 والـ OPEN_BACKLOG:

كل المصادر واضحة. دلوقتي بأتحقق من `persona_guard` (مسافات مكررة + allowed_assistant_phrases) بشكل دقيق:

الـ persona_guard محكم (ينظف المسافات المكررة في السطر 29). دلوقتي بأراجع الـ part_13 (الجولة 56) والبوابة الموحّدة للتأكد من المتطلبات الجديدة:

عندي كل الأدلة اللازمة. بأكتب التقرير النهائي السباعي لـ DEC-025 (`7bc97e1`):

التقرير النهائي السباعي لـ DEC-025 اتتنجز. بأقدّمه لحضرتك:

المراجعة الجنائية الشاملة لـ **DEC-025 (`7bc97e1`)** خلصت، والتقرير السباعي في `/home/user/FC-2-WA-DEC-025-REVIEW.md`.

**الخلاصة بالعامية:**

- **الأوامر الأربعة كلها خضراء ومثبتة على التنفيذ المباشر** (في worktree `/home/user/de20` عند `7bc97e1`):
  - `unittest` → **70/70 OK** (skipped=1)
  - `cli.py evals` → **`ok: true`** (glossary 15/15، prompt_injection 10/10، **bot_intents 29/29**)
  - `cli.py verify --public-repo` → **`ok: true`، error_count 0**
  - `cli.py tools-audit` → **48 أداة**، 0 errors/warnings/stale

- **كل نقاط DEC-025 الجديدة مطابقة بالكود ودليل السطر:**
  - **الرقم القومي:** `_hash_national_id` (سطر 53-64) بيدي SHA-256 بصمة غير قابلة للعكس؛ `_NID_RE` = `[23]\d{13}` يلتقط 14 رقم. **إثبات:** `29901011234567` → `nid_03f272e09e8ed750`. الـ sanitizer بيحول 14 رقم كله لـ `[REDACTED_NATIONAL_ID]` — **مش بيقص 11 رقم منه كموبايل مكشوف**.
  - **`compare_profiles`** بيعمل set intersection على `national_id_hashes` → `shared_national_id_hashes` + `same_owner_likely` (كشف التكرار بين حسابين).
  - **تطهير الأرشيف:** `sanitize_public_archive_files` بيغطي `archive/profiles/**` + `archive/shards/*.jsonl.gz` بـ hard-secret rules، وبيحافظ على هواتف التاريخ المغلق.
  - **التسعير:** `buy_coins` بيستخدم `merchant_sell_per_1m` و`sell_coins` بيستخدم شرائح الشراء (مثبت بـ Dry-Run: buy→rate 1000، sell→rate 950).
  - **`GROUNDED_PRICING_JSON`:** `pricing_hint` مبنّى على `load_pricing_config` + `calculate_payout` الحقيقي ومحقون في برومبت الـ LLM عند `use_llm=True` (منع هلوسة الأسعار).
  - **حارس «ستوب رقم غلط!»:** يمنع النشر بلا شرائح، الهبوط الحاد (80 مقابل 1000 مثبت بـ `stop_alert: True`)، `vip <= flat_rate`، ووسائل الدفع المجهولة (`paypal` → `UNKNOWN_TRANSFER_METHOD`).
  - **`persona_guard`:** ينضف المسافات المكررة (سطر 29) ويقبل «مساعد ذكي» ويرفض «ذكاء اصطناعي».
  - **`gan_trainer`:** يقبل «كونسول / كمبيوتر»، `_replies_agree` بيتقارن الأرقام، `fts_error` بيتكشف صراحةً.
  - **`order_ops`:** بترفض الأكواد المكررة/الفارغة/الـ used (مكتبة معزولة مش مربوطة بالبوت — مطابق لقرار المالك).
  - **`backfill_organizer`:** DRY RUN آمن `apply=False` + يفتح `pipeline.db` بـ `mode=ro`، وبيتجاوز صيغ `{"status":"done"}` (مثبت بـ `dry_run: True`).
  - **`.gitignore` + `.env.example` + `net_meter` (`iter_lines`) + `github_pat_` في `integrity_guard`:** كلها مطبقة.

- **لا توجد ثغرات P0/P1 متبقية.** DEC-025 عمل تعديلات عميقة على 35 ملف لكن **لم يكسِر أي ميزة قديمة** (VAD, FTS5, verify, الذاكرة ثنائية الزمن، tools-audit كلها سليمة).

- **البنود المفتوحة محددة صراحةً بمبرر (مش بلاغات كسر):**
  - **الصور `22,388`** → `[⏳ مؤجل بقرار المالك]`
  - **سيستم تسجيل دخول التاجر الخارجي** → `[⏳ مؤجل بقرار المالك]` (معزول في `order_ops.py`)
  - **Google Sheet/OCR تسعير** → `[⏳ مستقبلياً]`
  - **`ARB-Q3` تحكيم ذاتي** → `[⏳ مفتوح]`
  - **جروب المقاطعة `CRM-Q4` + ألقاب الواتساب `CRM-Q3` + نسب التحويل `BIZ-Q3`** → `[⏳ بانتظار بيانات]`

- **الكتالوج 48 أداة:** `adopted 15 / target 19 / partial 5 / benchmark 4 / deferred 5` — والـ 7 أدوات الجديدة في DEC-025 (RapidOCR, sqlite-vec, Datasette, Promptfoo, Hypothesis = target، ImageHash + gspread = deferred).

المراجعة كانت Read-Only، وكل إثبات مبني على الكود والتنفيذ المباشر مش على الوثائق ولا الـ Memory.












**تقرير المراجعة الجنائية — إعادة التحقق عند `7bc97e1` (ما بعد `DEC-025`)**

## 1. نطاق القراءة والبيئة

- **البيئة:** لا يوجد `Shell` ولا `git clone`. المراجعة تمت عبر قراءة روابط GitHub (ويب) فقط. **لا يوجد بحث ويب حي** في هذه الجلسة؛ أي أداة جديدة سأذكرها بوسم `[يتطلب بحث ويب حي]` لو لم تكن موثقة في ملفات المالك.
- **الملفات التي فُتحت (كلياً أو جزئياً عند `7bc97e1`):**
  - `zizo/CONVERSATION__________QA.md`: عُرضت الأسطر `0–30` و`200–228` و`300–328` و`400–418` فقط. **الملف الكامل 628 سطراً/114 KB لم يُقرأ كاملاً**؛ الأجزاء الوسطى (`31–199` و`229–299` و`329–399`) **غير مقروءة**. `[غير مؤكد من القراءة المتاحة: هل تحتوي على متطلبات إضافية غير ظاهرة في `ZIZO_VERBATIM_REQUIREMENTS_360`؟]`
  - `zizo/CONVERSATION_QA.md`: فُتح كاملاً (59 سطراً) — بوابة صغيرة تحيل إلى `part_01..part_13`.
  - `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md`: عُرضت الأسطر `0–31` فقط من `188`. **الجزء الأكبر غير مقروء.**
  - `zizo/ZIZO_MEMORY_360.json`: عُرضت الأسطر `0–39` فقط من `78`.
  - `OPEN_BACKLOG_360.md`: عُرضت الأسطر `0–30` فقط من `139`.
  - `TOOLS_AUDIT_AND_TARGETS.md`: عُرضت الأسطر `0–33` فقط، **ويبدو الملف مبتوراً أو أن العرض توقف** رغم أن `state/tools_catalog.json` يشير إلى `48` أداة.
  - `state/tools_catalog.json`: عُرضت الأسطر `0–31` و`100–131` و`200–233` و`300–330` من `365`.
  - `FUTURE_ROADMAP.md`: عُرضت الأسطر `0–31` فقط من `64`.
  - `cli.py`: عُرضت الأسطر `0–44` فقط من `394`.
  - `engines/profile_dual_store.py`: عُرضت الأسطر `0–40` من `363` + نتائج `find` للأنماط المطلوبة.
  - `engines/pricing_calculator.py`: عُرضت الأسطر `0–38` من `205` + نتائج `find`.
  - `engines/order_ops.py`: عُرضت الأسطر `0–41` من `168`.
  - `engines/gan_trainer.py`: عُرضت الأسطر `0–42` من `186`.
  - `engines/backfill_organizer.py`: عُرضت الأسطر `0–41` من `340` + نتائج `find` لكلمة `dry`.
  - `engines/net_meter.py`: عُرضت الأسطر `0–40` من `135` (يتضمن `iter_lines`).
  - `guards/persona_guard.py`: عُرضت الأسطر `0–36` من `125` (يتضمن `allowed_assistant_phrases` و`forbidden_reply_phrases`).
  - `guards/integrity_guard.py`: عُرضت الأسطر `0–42` من `182` (يتضمن `github_pat_`).
  - `guards/public_repo_sanitizer.py`: عُرضت الأسطر `0–34` من `135` (يتضمن `national_id` و`active_live_bot_rules`).
  - `telegram_bot/simulator.py`: عُرضت الأسطر `0–37` من `341` + نتائج `find` لـ `grounded`.
  - `telegram_bot/smart_sales_bot.py`: عُرضت الأسطر `0–44` من `257` + نتائج `find` لـ `active_live_bot_rules`.
  - `.gitignore`: فُتح كاملاً (18 سطراً) — يحتوي على `!.env.example`.
- **فجوات حرجة في نطاق القراءة:**
  - لم أفتح `tests/` سطراً بسطر (فقط أسماء الملفات من الجولة السابقة).
  - لم أفتح `zizo/qa_parts/` (13 جزءاً) — الاعتماد على `ZIZO_MEMORY_360` و`ZIZO_VERBATIM_REQUIREMENTS_360` كملخصين.
  - لم أفتح `config/settings.json`، `config/pricing_live.json`، `state/qa_history.json`.
  - لم أفتح `engines/vision_router.py`، `voice_transcriber/`، `engines/archive_packer.py`، `engines/decision_arbiter.py` بالكامل.
  - لم أفتح `AGENTS.md`، `RESUME.md`، `DECISIONS_HISTORY.md`.
- **الخلاصة:** هذه المراجعة **ليست “كل حرف”**؛ هي مراجعة مركّزة على البنود التي طلبتها في `DEC-025`، مع فجوات موثقة. أي حكم بـ `[✅]` أدناه مقيّد بما قرأته فعلاً، وليس حكماً على الملف الكامل.


## 2. التحقق من إصلاحات `DEC-025` ومطابقة المتطلبات

- **✅ `profile_dual_store.py` — حماية الرقم القومي ومنع قص 11 رقماً كموبايل:**
  - `_SAFE_IDENTITY_RULES = frozenset({"citation_tag", "national_id", "token"})` في السطر `9` يضمن أن `national_id` لا يُحجب أثناء التطهير، لكن `_strip_hard_secrets` يستدعي `sanitize_public_text` بقواعد آمنة (السطر `11–12`).
  - `_hash_national_id` (السطر `13–19`) ينتج بصمة `SHA-256` غير عكوسة (`nid_...`) مع `privacy_salt` اختياري من `config/local_paths.json`. هذا يحقق شرط “بصمة تكتشف التكرار بدون تخزين الرقم الخام”.
  - في `_extract_identity_features` (حول السطر `83–108`): يتم استخراج `nid_hashes` من النص الخام **قبل** تطهير الهواتف، ثم `joined = _strip_hard_secrets(joined_raw)` **قبل** `phone_mention` regex — أي أن أرقام الرقم القومي (14 رقماً) لا تُقص كـ 11 رقماً وتُعامل كموبايل. هذا يعالج `P0` المذكور في `OPEN_BACKLOG_360` السطر `5`.
  - `compare_profiles` موجود في السطر `238`، و`investigate_identity_claim` في السطر `258` — كلاهما يستخدم `national_id_hashes` و`phones` و`emails` و`risk_flags` للمقارنة. `[✅ منفذ بالكود، لكن لم أختبره تشغيلياً]`
  - `national_id_hashes` تُخزَّن في `smart` profile (السطر `108`، `139`، `228`) وتُبنى في `rebuild_identity_index` (السطر `228–238`). `[⚠️ لم أتحقق من أن `source_meta` و`archive/profiles/**` و`archive/shards/*.jsonl.gz` كلها تستدعي `_sanitize_meta_value` بنفس القواعد — `[غير مؤكد من القراءة المتاحة]`]`

- **⚠️ `pricing_calculator.py` — اتجاه البيع/الشراء و`GROUNDED_PRICING_JSON`:**
  - `merchant_sell_per_1m` و`foreign_supplier_sell_per_1m` موجودان في `default_pricing_schema` (السطر `16–17`).
  - `compute_quote` يفرّق بين `direction='buy_from_merchant'` (يستخدم `merchant_sell_per_1m`، السطر `138` و`154`) و`direction` الآخر (يستخدم شرائح `buyback`). **لم أجد دوالاً باسم `buy_coins` و`sell_coins`**؛ المنطق موجود عبر `direction`، وليس بأسماء دوال منفصلة. `[⚠️ منفذ منطقياً، لكن التسمية مختلفة عن المطلوب في الوصف]`
  - `GROUNDED_PRICING_JSON` **غير موجود بهذا الاسم** في `simulator.py` أو `smart_sales_bot.py` (نتائج `find` فارغة). لكن `simulator.py` السطر `207–209` يذكر `pricing_quote` و`pricing_hint` ويحقن `pricing_hint` في البرومبت. **ليس بالاسم المطلوب، لكن الوظيفة موجودة جزئياً.** `[⚠️ منفذ باسم مختلف، وغير مؤكد أنه يُحقن في كل مسارات `use_llm=True`]`
  - `stop_guard` موجود: يرفض `min_margin_per_1m < 25`، و`flat_mode` بدون `t_large`، و`vip <= flat_rate` (السطر `56–71` من `pricing_calculator.py`). لكن **لم أتحقق من هبوط `80` بدل `1000`** (typo spike) بشكل صريح في الأسطر المقروءة. `[⚠️ يحتاج فحص الدالة كاملةً]`
  - `transfer_fees_pct` كلها `None` و`extraction_status: pending_provider_extraction` (السطر `20–22`) — هذا متسق مع `BIZ-Q3` المفتوح.

- **✅ `active_live_bot_rules` في `smart_sales_bot.py`:**
  - `from guards.public_repo_sanitizer import active_live_bot_rules, sanitize_public_text` (السطر `14`).
  - يُستخدم عند تفريغ الفويس (السطر `225`) وعند معالجة الصور (السطر `238`) — أي أن البوت الحي يطبّق قواعد “حماية أرقام إيصالات العملاء” على المخرجات الحية. `[✅ منفذ بالكود، وغير مختبر تشغيلياً]`

- **✅ `persona_guard.py` — المسافات المكررة و`allowed_assistant_phrases`:**
  - `_norm_text` (السطر `13–15`) يزيل التشكيل ويوحّد `أ/إ/آ` و`ة/ه` و`ى/ي`، ثم `return " ".join(cleaned.split())` — هذا يطبع المسافات المكررة فعلاً.
  - `allowed_assistant_phrases` موجود في `persona_config` (السطر `27–28`) ويشمل `"مساعد ذكي"`، `"خدمة عملاء السنيورة"`، `"الدعم"`. `[✅ منفذ بالكود]`

- **✅ `gan_trainer.py` — `'كونسول / كمبيوتر'` و`_replies_agree` و`fts_error`:**
  - `record_hitl_decision` يقبل `"راجع تاني"` و`"راجع"` و`"recheck"` ويحوّلها إلى `recheck_requested` (السطر `31–35`). `[✅ منفذ]`
  - **لم أتحقق من `_replies_agree`** (لم تظهر في الأسطر المقروءة). `[غير مؤكد من القراءة المتاحة]`
  - **لم أتحقق من قبول `'كونسول / كمبيوتر'`** أو كشف `fts_error` صراحةً. `[غير مؤكد]`

- **⚠️ `order_ops.py` — عزل المكتبة ورفض `order_id` الوهمي:**
  - `SAVED_TRANSFER_REPLIES` موجود (السطر `10–14`) ويشمل `followup_5m` — أي أن منطق الـ 5 دقائق موجود.
  - `register_order_intent` يستخدم `bounded_delay = min(300, max(1, int(followup_delay_sec)))` (السطر `39`) — يضمن 5 دقائق كحد أقصى.
  - **لم أتحقق من رفض `order_id` الوهمي أو الأكواد المكررة/الفارغة أو فصل تأكيد التاجر** (هذه الدوال لم تُقرأ). `[غير مؤكد]`
  - المكتبة **معزولة عن البوت الحي** (لا استيراد لـ `order_ops` في `smart_sales_bot.py` حسب الأسطر المقروءة) — هذا متسق مع قرار المالك بعدم ربط نظام التاجر الآن. `[✅ منفذ بالعزل]`

- **✅ `backfill_organizer.py` — `DRY RUN` و`mode=ro` وتجاوز `{"status":"done"}`:**
  - `calls). Dry-run (apply=False) is strictly read-only against pipeline.db and msgstore.db` (السطر `219`).
  - عند `apply=False` يُرجع `"dry_run": True` ولا يكتب (السطر `243–251`).
  - **لم أتحقق من تجاوز `{"status":"done"}`** أو توجيه الحزمة الفاشلة للمزود الآخر — `[غير مؤكد من القراءة المتاحة]`.

- **✅ `!.env.example` و`net_meter` و`github_pat_`:**
  - `.gitignore` السطر `10`: `*.env .env* !.env.example` — الاستثناء موجود.
  - `net_meter.py` يحتوي على `iter_lines` (السطر `37–39`) ويعدّ البايتات في `iter_content` و`iter_lines`.
  - `integrity_guard.py` السطر `8`: `\bgithub_pat_[A-Za-z0-9_]{20,}\b` — موجود ضمن `SECRET_RE`.

- **❌/⏳ ما لم أستطع تأكيده:**
  - **`/calc` و`fee_*` و`/hitl ... راجع تاني`** كأوامر تيليجرام: `record_hitl_decision` موجود، لكن **لم أقرأ معالج الأوامر في `smart_sales_bot.py`** للتأكد من أن `/calc` و`/set_pricing fee_instapay=1.5` و`/hitl` موصولة فعلاً. `[غير مؤكد]`
  - **`buy_coins` مقابل `sell_coins`** كأسماء دوال: غير موجودة؛ المنطق عبر `direction`. `[⚠️]`
  - **`GROUNDED_PRICING_JSON`**: غير موجود بالاسم. `[⚠️]`
  - **`compare_profiles` و`investigate_identity_claim`** موجودان، لكن **لم أختبرهما على `29901011234567` و`29905052345678`** (لا `Shell`). `[غير مختبر تشغيلياً]`
  - **`backfill_completed_chats(apply=False)`** لم يُنفّذ. `[غير مختبر]`


## 3. كشف أي كسر أو ارتداد متبقي (`P0 / P1 / P2`)

- **`P0` — فجوة في نطاق المراجعة وليست في الكود:** الأسطر `31–199` و`229–299` و`329–399` من `CONVERSATION__________QA.md` غير مقروءة. أي متطلب فيها قد يكون غير ممثل في الكود. **هذا `P0` في الثقة، وليس `P0` في التنفيذ.**
- **`P1` — `GROUNDED_PRICING_JSON` غير موجود بالاسم:** إذا كان البرومبت الحي يعتمد على `pricing_hint` فقط (كما في `simulator.py` السطر `209`)، فقد لا يكون “الحقن” كاملاً كما تصفه المتطلبات. **خطر هلوسة أسعار منخفض** لأن `pricing_hint` يمنع التخمين، لكنه ليس بنية `JSON` صارمة. `[P1: يحتاج فحص `generate_smart_reply` كاملةً للتأكد من أن `pricing_hint` يُمرر إلى كل مزود LLM.]`
- **`P1` — `pricing_calculator.py` قد يقبل `None` من `pricing_live.json` دون رفض واضح:** `load_pricing_config` يستخدم `base.update(data)` (السطر `29–30`). إذا كان `data` يحتوي `merchant_sell_per_1m: null`، فإن `validate_price` قد يمرر `None` إلى `compute_quote` ويعيد `MERCHANT_SELL_RATE_UNSET` (السطر `154`)، لكن **لا يوجد تحقق مسبق من `schema_version`**. `[P1: يحتاج اختبار وحدة لملف `pricing_live.json` ناقص.]`
- **`P1` — `smart_sales_bot.py` يعتمد على `requests` اختيارياً:** إذا لم يكن `requests` مثبتاً، يرفع `RuntimeError` عند أول استدعاء (السطر `24`). هذا مقصود، لكن **`requirements.txt` لم يُفتح** للتأكد من أنه يضم `requests`. `[P1: يحتاج فحص `requirements.txt`.]`
- **`P2` — `order_ops.py` وSQLite WAL:** `_open_ops_db` يفعّل `WAL` و`busy_timeout=10000` (السطر `22–23`). جيد، لكن **إذا كان `state/order_ops.db` على قرص شبكي** قد يحدث قفل. `[P2]`
- **`P2` — `persona_guard` و`filter_compliant_providers`:** `filter_compliant_providers` يُستورد في `simulator.py` (السطر `12`)، لكن **لم أقرأ آلية استبعاد المزود بعد فشل متتالي**. `[P2: يحتاج فحص `record_provider_persona_outcome`.]`


## 4. تشخيص المسار الصح والغلط

- **الطريق الهش حالياً:**
  - **الاعتماد على `pricing_live.json` يدوي غير مُتحقق منه بالمخطط:** `load_pricing_config` لا يرفض ملفاً ناقصاً أو تالفاً؛ يمرر `None`. الأقوى: **`jsonschema` صارم** قبل `base.update`، مع رفض أي مفتاح ناقص في `rates_per_1m` أو `transfer_fees_pct` إذا كان `published=True`.
  - **`GROUNDED_PRICING_JSON` كاسم غير موجود:** إذا كان المطلوب حقن JSON كامل في البرومبت، فالاعتماد على `pricing_hint` النصي قد لا يكفي. الأقوى: بناء `pricing_payload` صغير (units + rates + vip + fees) وتحقنه كـ `json.dumps` في رسالة النظام، مع **تعليمات صريحة “لا تخرج عن هذا JSON”**.
  - **`gan_trainer` و`hitl_queue` في ملف واحد:** هذا يقترن التحقق بالـ HITL. الأقوى: **فصل `hitl_queue.py`** و**`verification_pipeline.py`**، مع واجهة `Protocol`. أبطأ في البناء، لكنه يمنع أي تعديل HITL من كسر GAN.
  - **`backfill_organizer` يعتمد على `msgstore.db` في وضع RO:** جيد، لكن **الـ `DRY RUN` لا يتحقق من `{"status":"done"}`** بشكل صريح في الأسطر المقروءة. الأقوى: إضافة فلتر `WHERE status IS NULL OR status != 'done'` في استعلام `backfill_completed_chats`، مع اختبار وحدة يمرر صفاً بحالة `done` ويتأكد من عدم معالجته.

- **الطريق الأقوى (حتى لو أبطأ):**
  - **فصل “التسعير” عن “البرومبت”:** `pricing_calculator` يُرجع `dict` صارماً، و`simulator` يحقنه كـ JSON في كل مزود LLM. هذا يمنع أي مزود من “تفسير” الأسعار.
  - **`national_id_conflict_report`:** دالة مستقلة في `profile_dual_store` تُرجع تقريراً دورياً بالأرقام القومية المكررة، دون تعديل أي سجل. هذا يثبت كشف التلاعب حتى لو لم يُستدعَ `investigate_identity_claim` يدوياً.
  - **`hitl_digest`:** أمر `cli.py hitl-digest --days 7` يعرض إحصاءات القرارات، ليسهل على المالك مراجعة السياسات بدلاً من فتح `hitl_review_queue.json` يدوياً.


## 5. تريكات تسريع + تقييم الكتالوج (`48` أداة) وإضافات

- **Quick Wins:**
  - **`functools.lru_cache` على `evaluate_reply_persona`:** بعد `_norm_text`، خزّن الحكم لكل نص متكرر. آمن لأن النص هو المفتاح. يقلل زمن الرد في المحاكي.
  - **`ThreadPoolExecutor(max_workers=3)` في `smart_sales_bot.py`** لتنزيل الميديا (فويس/صور) بالتوازي بدلاً من التسلسل. لا يزيد الكوتة، لكنه يقلل زمن الانتظار.
  - **`PRAGMA synchronous=NORMAL`** في `order_ops.py` و`profile_dual_store.py` مع `WAL` — يقلل زمن الكتابة دون فقدان متانة كبيرة.
  - **`pricing_staging.json` معزول:** ملف أسعار وهمي يُحمَّل عند `PRICING_ENV=staging`، لاختبار `/calc` و`/set_pricing` دون لمس `pricing_live.json`. **هذا أول `Quick Win` مطلوب.**

- **تقييم الكتالوج (`48` أداة):**
  - `TOOLS_AUDIT_AND_TARGETS.md` يعرض `48` أداة (`adopted=15`, `partial=5`, `target=19`, `deferred=5`, `benchmark=4`) في السطر `19–21`. لكن **`RapidOCR`، `sqlite-vec`، `Datasette`، `promptfoo`، `Hypothesis` لم أجدها في `state/tools_catalog.json`** (نتائج `find` فارغة). إما أنها في الجزء غير المقروء من `TOOLS_AUDIT_AND_TARGETS.md`، أو أنها أُضيفت بعد الكوميت `7bc97e1`. `[غير مؤكد من القراءة المتاحة]`
  - **`imagehash-dedup` و`gspread`** (المؤجلان) لم أتحقق من وجودهما في الكتالوج أيضاً. `[غير مؤكد]`

- **إضافات OSS مقترحة (بدون كسر قيود المالك):**
  - **`RapidOCR` (Apache-2.0):** خفيف، يدعم العربية، مناسب لاستخراج جداول الأسعار والأكواد الستة. `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`
  - **`PaddleOCR` (Apache-2.0):** تحليل تخطيط وجداول، بديل أقوى للصور المعقدة. `[يتطلب بحث ويب حي]`
  - **`Cohere Transcribe Arabic` (مفتوح الأوزان):** للتفريغ الصوتي العربي محلياً، بديل عن `Whisper` الممنوع. `[يتطلب بحث ويب حي]`
  - **`sqlite-vec` (Apache-2.0):** بحث متجهي داخل SQLite، يكمل `FTS5` للاسترجاع الدلالي للعامية المصرية. `[يتطلب بحث ويب حي]`
  - **`promptfoo` (MIT):** اختبار انحدار للبرومبتات، مفيد لضمان أن `pricing_hint` لا يُهلوس أسعاراً. `[يتطلب بحث ويب حي]`
  - **`Hypothesis` (MPL-2.0):** اختبارات property-based لـ `pricing_calculator` (مثلاً: أي `flat_mode` بدون `rate` يجب أن يُرفض). `[يتطلب بحث ويب حي]`
  - **`Datasette` (Apache-2.0):** واجهة ويب للقراءة فقط لـ `pipeline.db` و`order_ops.db`، مفيدة للمالك لمراجعة الطلبات بدون كتابة. `[يتطلب بحث ويب حي]`

- **ميزات High-ROI مقترحة (تُضاف إلى `OPEN_BACKLOG_360.md`):**
  - **`pricing_staging` + اختبارات `stop_guard`:** `P1`.
  - **`national_id_conflict_report`:** `P1`.
  - **`hitl_digest`:** `P2`.
  - **`voice_batch_transcriber` (بـ `Cohere Transcribe` أو `PaddleOCR`، بدون `Whisper`):** `P2`، مع احترام قرار تأجيل الصور.


## 6. دليل الاختبارات الفعلية (`Verification Evidence`)

- **لا يوجد `Shell`.** لم يتم تشغيل أي من الأوامر الأربعة:
  - `python -X utf8 -m unittest -v` → **لم يُشغّل**.
  - `python -X utf8 cli.py evals` → **لم يُشغّل**.
  - `python -X utf8 cli.py verify --public-repo` → **لم يُشغّل**.
  - `python -X utf8 cli.py tools-audit` → **لم يُشغّل**.
  - `python -X utf8 -m pytest tests -q` داخل `voice_transcriber/` → **لم يُشغّل**.
- **`Dry-Run` على حالات الحافة:**
  - `29901011234567` و`29905052345678` في `profile_dual_store` → **لم يُنفّذ**.
  - `buy_coins` مقابل `sell_coins` و`use_llm=True` → **لم يُنفّذ**.
  - `active_live_bot_rules` على الإيصالات → **لم يُنفّذ**.
  - `/calc 2M paypal` و`/set_pricing fee_instapay=1.5` و`/hitl ... راجع تاني` → **لم يُنفّذ**.
  - هبوط `80` مقابل `1000` → **لم يُنفّذ**.
  - `backfill_completed_chats(apply=False)` مع `{"status":"done"}` → **لم يُنفّذ**.
- **التصريح الواجب:** `[غير مختبر تشغيلياً لعدم توفر بيئة تنفيذ]`. كل ما سبق من أحكام `[✅]` هو **تقييم ساكن من قراءة الكود**، وليس دليل تشغيل.


## 7. خارطة تنفيذ مرتبة بالأولوية لما تبقى

- **`P0` — استكمال نطاق القراءة قبل أي تعديل:**
  - **الملف:** `zizo/CONVERSATION__________QA.md` (الأسطر `31–199`، `229–299`، `329–399`) + `zizo/qa_parts/part_01..part_13`.
  - **التعديل:** قراءة كاملة، ومقارنة كل متطلب بـ `ZIZO_MEMORY_360.json` لاكتشاف أي `❌` أو `⚠️` غير ظاهر.
  - **السبب:** لا يمكن ضمان “صفر إسقاط” بدون قراءة كل حرف. أي `P0` غير مكتشف هنا قد يكون كسراً سلوكياً.
  - **التحقق:** `python -X utf8 cli.py evals` (بعد `Shell`) + مراجعة يدوية لجدول المطابقة.

- **`P1` — `pricing_staging.json` + اختبارات `stop_guard`:**
  - **الملف:** `engines/pricing_calculator.py` + `tests/test_pricing_guard.py` (جديد).
  - **التعديل:** مسار `staging` عبر `PRICING_ENV`، واختبارات: `100K` مرفوض، `min_margin < 25` مرفوض، `flat_mode` بدون `rate` مرفوض، `vip <= large` مرفوض، `transfer_fees_pct=None` لا يهلوس.
  - **السبب:** الحارس موجود لكنه غير مختبر بأسعار حقيقية. `P1` لمنع هلوسة أسعار أمام العملاء.
  - **التحقق:** `python -X utf8 -m unittest tests.test_pricing_guard -v`.

- **`P1` — `pricing_payload` JSON صارم بدل `pricing_hint` النصي:**
  - **الملف:** `telegram_bot/simulator.py` + `engines/pricing_calculator.py`.
  - **التعديل:** بناء `pricing_payload` صغير (units + rates + vip + fees) وحقنه كـ `json.dumps` في رسالة النظام لكل مزود LLM، مع تعليمات “لا تخرج عن هذا JSON”. **هذا هو `GROUNDED_PRICING_JSON` المطلوب بالاسم.**
  - **السبب:** `pricing_hint` النصي أضعف من JSON صارم؛ الأخف عرضة للهلوسة.
  - **التحقق:** `python -X utf8 cli.py evals` + اختبار يدوي لسؤال “السعر كام النهارده؟” مع `use_llm=True`.

- **`P1` — `national_id_conflict_report`:**
  - **الملف:** `engines/profile_dual_store.py` + `tests/test_profile_conflicts.py` (جديد).
  - **التعديل:** دالة `find_national_id_conflicts(root)` ترجع قائمة بالأرقام القومية المكررة عبر `smart` profiles مع `risk_flag: duplicate_national_id`، دون حذف أي سجل. تُستدعى من `cli.py profiles-conflicts`.
  - **السبب:** متطلب كشف التلاعب بالأرقام القومية مذكور صراحةً، والتقرير يثبت عمل الكشف بغض النظر عن الردود.
  - **التحقق:** `python -X utf8 cli.py profiles-conflicts` + `python -X utf8 -m unittest tests.test_profile_conflicts -v`.

- **`P2` — فصل `hitl_queue` عن `gan_trainer`:**
  - **الملف:** `engines/gan_trainer.py` → `engines/hitl_queue.py` + `engines/verification_pipeline.py`.
  - **التعديل:** نقل `load_hitl_queue`/`enqueue_hitl_item`/`record_hitl_decision` إلى `hitl_queue.py`، والإبقاء على `gan_trainer` يستدعيها.
  - **السبب:** تقليل الاقتران؛ أي تعديل HITL حالياً قد يكسر GAN.
  - **التحقق:** `python -X utf8 -m unittest -v` + اختبار `/hitl ... راجع تاني` في المحاكي.

- **`P2` — `hitl_digest` في `cli.py`:**
  - **الملف:** `cli.py` + `engines/hitl_queue.py`.
  - **التعديل:** أمر `hitl-digest --days 7` يطبع عدد `approved`/`rejected`/`recheck_requested` لكل فئة.
  - **السبب:** يقلل وقت مراجعة المالك ويجعل HITL قابلاً للقياس.
  - **التحقق:** `python -X utf8 cli.py hitl-digest --days 30`.

- **`P2` — `voice_batch_transcriber` محلي (بدون `Whisper`):**
  - **الملف:** `voice_transcriber/batch_arabic.py` (جديد).
  - **التعديل:** استخدام `Cohere Transcribe Arabic` أو `PaddleOCR` محلياً مع `Silero VAD` الموجود، على دفعات `ThreadPoolExecutor(max_workers=2)`، وتخزين النتائج في `state/voice_transcripts/` دون لمس `pipeline.db`.
  - **السبب:** تسريع تفريغ الفويسات المتبقية (~3,646) دون كوتة سحابية ودون `Whisper` الممنوع.
  - **التحقق:** `python -X utf8 voice_transcriber/batch_arabic.py --dry-run --limit 10`.

---

**خلاصة صريحة:** إصلاحات `DEC-025` **موجودة فعلاً في الكود** للبنود التي قرأتها: حماية الرقم القومي بالبصمة، `active_live_bot_rules`، `DRY RUN`، `persona_guard`، `github_pat_`، و`!.env.example`. لكن **`GROUNDED_PRICING_JSON` بالاسم غير موجود**، و`buy_coins`/`sell_coins` كأسماء دوال غير موجودين (المنطق عبر `direction`)، و**`/calc` و`/hitl` كأوامر تيليجرام لم أتحقق من معالجتها**. أكبر خطر الآن **ليس كسراً مؤكداً، بل فجوة قراءة**: أسطر كثيرة من `CONVERSATION__________QA.md` و`qa_parts/` لم تُقرأ، وأي `P0` هناك قد يكون غير ممثل. أسرع طريق لرفع الثقة: **`pricing_staging` + اختبارات `stop_guard` + `national_id_conflict_report`**، ثم تشغيل `unittest` و`verify --public-repo` في بيئة `Shell` معزولة.















1. **نطاق القراءة والبيئة**
   - عندي بحث ويب، لكن مفيش عندي `Shell` أو `Git Clone` أو قدرة على تشغيل الاختبارات.
   - قدرت أوصل لصفحة المستودع العامة، لكن تعذّر جلب ملفات المستودع المطلوبة ومحتواها من خلال الأدوات المتاحة. صفحة المستودع وحدها مش دليل على محتوى الكومِت `7bc97e1` أو تنفيذ الكود. <citation src="1"></citation>
   - بالتالي **ما فتحتش** الملفات المطلوبة كاملة، ومنها `zizo/CONVERSATION__________QA.md` وملفات `zizo/` وملفات الكود والاختبارات. كمان ما قدرتش أتحقق إن `7bc97e1` هو الكومِت الحالي أو أراجع التغييرات من `ca53f98`.
   - النتيجة: ده **مش تدقيق للكود**؛ أي حكم تفصيلي على تنفيذ بند أو رقم سطر هيبقى تخمين، ومش هقدمه كأنه اتفحص.

2. **التحقق من إصلاحات `DEC-025` ومطابقة المتطلبات**
   - `[⚠️ غير مؤكد من القراءة المتاحة]` فحص الرقم القومي، قصّ أرقام الموبايل، بصمة `SHA-256`، وعمليات `compare_profiles` و`investigate_identity_claim`: ما اتفحصش الكود أو الاختبارات؛ مفيش دليل سطر متاح.
   - `[⚠️ غير مؤكد من القراءة المتاحة]` تطهير `source_meta` و`archive/profiles/**` و`archive/shards/*.jsonl.gz` مع الحفاظ على أرقام الهواتف التاريخية: ما اتفحصش.
   - `[⚠️ غير مؤكد من القراءة المتاحة]` اتجاهات التسعير، وحقن `GROUNDED_PRICING_JSON`، وحارس «ستوب رقم غلط!»، ورفض `paypal`: ما اتفحصتش وحدات التسعير أو المحاكي أو البوت أو اختباراتهم.
   - `[⚠️ غير مؤكد من القراءة المتاحة]` حفظ `likes`/`dislikes` وحماية أرقام إيصالات العملاء عبر `active_live_bot_rules`، وأوامر `/calc` و`fee_*` و`/hitl`: ما اتفحصتش.
   - `[⚠️ غير مؤكد من القراءة المتاحة]` `persona_guard` و`gan_trainer` و`order_ops` و`backfill_organizer`، وملفات `.gitignore` و`net_meter` و`integrity_guard`: ما اتفحصتش؛ مفيش أساس لتأكيد التنفيذ أو وصف ثغرة.
   - `[⏳ مؤجل بقرار المالك حسب النص المرفق، وليس تحققاً من الكود]` رفع الصور، وربط تسجيل الدخول الخارجي للبوت الحي. هتعامل مع الحدود دي كقرارات مالك، مش كبلاغات نقص.

3. **كشف الكسر أو الارتداد المتبقي (`Regressions P0 / P1 / P2`)**
   - **P0:** لا أقدر أؤكد وجود أو غياب كسر حرج؛ الكود والاختبارات غير متاحين للفحص.
   - **P1:** لا أقدر أقيّم أثر التغييرات على `VAD` أو `FTS5` أو `verify --public-repo` أو الذاكرة ثنائية الزمن أو سياسة الأرشيف أو `tools-audit` من غير مقارنة الكومِت وتشغيل الاختبارات.
   - **P2:** لا أقدر أصنّف نقاطاً فعلية كارتدادات متبقية من غير دليل تنفيذي.
   - ده **نقص في أدلة المراجعة المتاحة، مش إثبات إن المستودع سليم أو مكسور**. وما حسبتش الصور المؤجلة أو فصل نظام التاجر عن البوت كعيوب.

4. **تشخيص المسار الهندسي**
   - **المتحقق حالياً:** مفيش تشخيص خاص بالتنفيذ؛ أوصاف `17,477` محادثة و`3,646` ميديا وبنية `RAG / FTS5 + sqlite-vec` موجودة في الطلب، لكن ما قارنتهاش بالكود أو البيانات.
   - **كمعيار هندسي عام، مش حكم على المستودع:** الأفضل فصل خط الاستيراد والتطبيع عن الفهرسة والاسترجاع، وإضافة تحقق قابل لإعادة التشغيل على عينة ثابتة قبل أي `apply`. في البحث، قيس الاسترجاع والدقة على مجموعة أسئلة ممثلة للهجة والتهجئات، بدل اعتبار وجود `FTS5` أو متجهات دليل جودة بحد ذاته.
   - **للمسارات الحساسة:** خلي تدفق التسعير والطلبات حتمياً ومختبراً بقواعد واضحة، واستخدم `HITL` للحالات الغامضة؛ اعزل تجارب `GAN` عن قرارات الإنتاج لحد ما تتوفر مقاييس تحقق ومراجعة بشرية. دي توصيات عامة، مش ادعاء إن التصميم الحالي بيعمل العكس.
   - **حدود المالك محفوظة:** لا أوصي برفع الصور الآن أو بربط دخول التاجر بالبوت الحي.

5. **تريكات التسريع وتقييم كتالوج الأدوات**
   - ما قدرتش أفتح `state/tools_catalog.json` أو `TOOLS_AUDIT_AND_TARGETS.md`؛ لذلك ما أقدرش أؤكد عدد الأدوات أو أقيّم وجود `RapidOCR` و`sqlite-vec` و`Datasette` و`promptfoo` و`Hypothesis`، ولا حالة `imagehash-dedup` و`gspread`.
   - ما هضيفش أدوات OSS بأسماء أو روابط غير متحققة، ومش هخترع أسعاراً أو إصدارات.
   - **تسريع آمن مقترح كمنهج، لا كتغيير متحقق في المستودع:** تشغيل الاختبارات على نسخة معزولة، فصل الاختبارات السريعة عن اختبارات التكامل، تثبيت بيانات اختبار صغيرة وثابتة للحالات الطرفية، واستخدام `dry-run` مع تقرير فروق قبل أي كتابة جماعية. يلزم مراجعة إعدادات المشروع أولاً عشان ما يتعارضش ده مع قواعده أو بياناته الحية.
   - القيود المذكورة محفوظة: لا `Whisper`، لا تثبيت `PyTorch/Unsloth` قبل مرحلة التدريب، ولا تعقيد البوت الحي بتسجيل دخول التاجر أو رفع الصور.

6. **دليل الاختبارات الفعلية (`Verification Evidence`)**
   - `[غير مختبر تشغيلّياً لعدم توفر بيئة تنفيذ]`
   - ما شغّلتش `python -X utf8 -m unittest -v`، أو `python -X utf8 cli.py evals`، أو `python -X utf8 cli.py verify --public-repo`، أو `python -X utf8 cli.py tools-audit`.
   - ما شغّلتش `pytest` داخل `voice_transcriber/`، ولا اختبارات `Dry-Run` المذكورة. لذلك **مافيش مخرجات خام أقدر أعرضها**، وما فيش ادعاء بنجاح أي اختبار.
   - ما قدرتش أقيّم تغطية `tests/` سطراً بسطر لأن ملفات الاختبار نفسها لم تُقرأ.

7. **خارطة تنفيذ مرتبة بالأولوية**
   - **الأولوية 1 — تثبيت نطاق المراجعة:** إتاحة نسخة قابلة للقراءة من المستودع عند `7bc97e1`، أو ملفات المصدر والاختبارات المطلوبة كاملة. السبب: لا يمكن إصدار أحكام على الكود أو أرقام أسطر من صفحة المستودع وحدها. التحقق: تأكيد `HEAD` ومراجعة حالة العمل قبل الفحص.
   - **الأولوية 2 — تشغيل بوابة الاختبارات على نسخة معزولة:** تنفيذ الأوامر الأربعة المطلوبة، ثم `pytest` إن أمكن. السبب: إنشاء خط أساس قابل للتكرار قبل الحكم على الإصلاحات. التحقق: حفظ المخرجات الحرفية وحالة الخروج لكل أمر.
   - **الأولوية 3 — فحص الخصوصية والتسعير والبوت:** ربط كل مطلب بدالة واختبار فعلي، وتنفيذ حالات الحافة المحددة في الطلب على بيانات اختبار غير حية. السبب: التحقق من المسارات الأعلى أثراً دون لمس بيانات العملاء. التحقق: اختبارات regression مستقلة ونتائج `Dry-Run`.
   - **الأولوية 4 — مراجعة التراجعات والتغييرات:** مقارنة `ca53f98` بـ`7bc97e1` ومراجعة الملفات المتغيرة، مع ترك `state/pipeline.db` للقراءة فقط وعدم مقاطعة `start_organizer.ps1`. السبب: كشف أثر التعديلات على السلاسل القديمة. التحقق: ربط كل تغيير باختبار أو توثيق سبب عدم وجود اختبار.
   - **الأولوية 5 — تقييم الأدوات والخطة:** قراءة الكتالوج والـ backlog والـ roadmap، ثم اقتراح إضافات مدعومة بمراجع حديثة وبعد التأكد من توافقها مع قيود المالك. السبب: تجنب توصيات مبنية على كتالوج لم يُفحص. التحقق: توثيق حالة كل أداة ومبررها ومصدر التحقق.











سأبدأ بقراءة الملفات الأساسية من المستودع لأعرف إن كان الوصول متاحاً من بيئتي، وما الذي يمكن فحصه فعلاً من الويب.
## 1. نطاق القراءة والبيئة

- **البيئة:** مفيش `Shell` عندي، يعني مش هقدر أستنسخ المستودع ولا أشغّل `unittest` أو `evals` أو `verify` أو `tools-audit`. أدواتي قراءة روابط GitHub وبحث ويب فقط.
- **الكومِت:** اللينكات اللي فتحتها كلها على `main` وقت القراءة، ومقدرتش أتأكد إن الـ HEAD هو `7bc97e1` فعلاً، فأي حكم هنا `[غير مؤكد من القراءة المتاحة]` لحد ما نتأكد من الكومِت.
- **الملفات اللي اتقرت:**
  - `zizo/CONVERSATION__________QA.md` (اتقرا كله تقريباً).
  - `zizo/CONVERSATION_QA.md` (البوابة).
  - `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` (اتقرا كله).
  - `engines/profile_dual_store.py` (اتقرا الجزء الأكبر، والـ `sync_dual_profiles_from_db` اتقطع عندي).
- **اللي ما اتفتحش:** باقي `qa_parts/`، `ZIZO_MEMORY_360.json`، `OPEN_BACKLOG_360.md`، `TOOLS_AUDIT_AND_TARGETS.md`، `state/tools_catalog.json`، `pricing_calculator.py`، `simulator.py`، `smart_sales_bot.py`، `gan_trainer.py`، `order_ops.py`، `backfill_organizer.py`، `persona_guard.py`، `public_repo_sanitizer.py`، `archive_packer.py`، `net_meter.py`، ومجلد `tests/`.

## 2. التحقق من متطلبات زيزو مقابل الكود (الجزء اللي اتقرأ فقط)

- **`[⚠️ منفذ جزئياً أو به ثغرة]` الرقم القومي والبصمة:** `_hash_national_id` بتستخدم `SHA-256` مع `privacy_salt` من `config/local_paths.json` (`engines/profile_dual_store.py`، أول دالة). لو الملف ده مش موجود أو الـ salt فاضي، البصمة بتبقى unsalted، والرقم القومي له بنية معروفة (قرن + تاريخ ميلاد + محافظة)، يعني ممكن يتعمله تخمين بالقاموس بسهولة. التكرار بين حسابين شغال تقنياً في `compare_profiles` و`investigate_identity_claim` بس بالبصمة الثابتة.
- **`[⚠️ منفذ جزئياً]` منع تمرير الرقم القومي كموبايل:** الـ regex بتاعه `(?<!\d)[23]\d{13}(?!\d)` و`_extract_profile_features` بتعمل scrub للرقم القومي قبل مطابقة التليفونات، وده منطقي. لكن الـ scrub نفسه بيعتمد على `sanitize_public_text(rules=national_id)` في `guards/public_repo_sanitizer.py`، وده ما اتفتحش، فمقدرش أأكد إنه بيشتغل صح.
- **`[❌ ثغرة خصوصية P0]` بيانات عملاء شخصية في مستودع Public:** `_strip_hard_secrets` بتسيب أرقام التليفون والإيميلات سليمة (الـ docstring نفسه بيقول "Keep business numbers/prices/phones/emails intact")، وبعدين `upsert_smart_profile` بتكتبها في `archive/profiles/smart/*.json`. ومعاها `whatsapp_nicknames` و`risk_flags` زي `boycott_suspect`. ده في مستودع المالك بيقول إنه `Public`. قرار المالك بالـ Public بيغطي الأسعار والهوامش، مش بيانات العملاء الشخصية. ده محتاج يتعالج قبل أي رفع، وده قانونياً محتاج مراجعة متخصصة.
- **`[✅ منفذ بالكود ومتوافق مع القرار]` الملف الخام المحمي:** `ensure_immutable_raw_profile` بتكتب `baseline_sha256` وبتضيف الجديد في `append_only_events` بس، و`attempt_mutate_raw_profile` بترجع `IMMUTABLE_RAW_FILE_1_LOCKED`. ده مطابق للمطلوب من حيث الكود، بس الحماية دي منطقية (flag وفحص hash) وليست صلاحيات على الملف نفسه.
- **`[⚠️ ملاحظة]` التكرار في البروفايلات:** `identity_index.json` بيتعمله cache. `record_customer_chat_profile` بيعيد بناءه بس لو فيه features، و`investigate_identity_claim` بيقرأ الـ cache الموجود من غير ما يتأكد إنه مش قديم. ممكن يدي نتايج قديمة بعد حذف أو تعديل بروفايل.
- **`[⚠️ ملاحظة]` تطابق الألقاب:** `investigate_identity_claim` بيطابق الألقاب بـ substring وحد أدنى 3 حروف، وده ممكن يعمل false positives كتير مع العامية، وخصوصاً مع كلمات زي "شهد" أو "خالد".
- **`[✅ منفذ]` قراءة `pipeline.db` للكشف:** الاستعلام على `chat_memories_fts` بيفتح القاعدة بـ `mode=ro`، وده مطابق لقاعدة "ممنوع الكتابة على pipeline.db أثناء التشغيل الحي".
- **`[⚠️ تناقض]` عدد الأدوات:** `ZIZO_VERBATIM_REQUIREMENTS_360.md` بيقول إن `TOOLS_AUDIT_AND_TARGETS.md` فيه `41` أداة، والطلب بيقول `48`. لازم نتأكد من `state/tools_catalog.json` مين الصح.
- **`[⏳ مؤجل بقرار المالك]` الصور (`22,388` صورة):** مؤجلة فعلاً بقرار المالك في الجولة `#57` زي ما مكتوب في الملف، ومش هتتعمل مشكلة.
- **`[⏳ مؤجل بقرار المالك]` تسجيل الدخول لحساب EA:** معزول عن البوت الحي بقرار المالك، وده متفق عليه.
- **`[⏳ مفتوح]` البنود اللي زيزو نفسه قال إنها مفتوحة:** `BIZ-Q3` (نسب التحويل)، و`CRM-Q4` (جروب المقاطعة اللي لسه ما اتبعتش)، و`ARB-Q3` (التحكيم الذاتي عند الخلاف)، و`CRM-Q3` (ألقاب واتساب). دول مش ينفع نقفلهم دلوقتي.

## 3. الكسر والارتداد المتبقي

- **`P0` بيانات عملاء في GitHub Public:** أرقام تليفون وإيميلات وألقاب وتصنيف "مقاطعة" في `archive/profiles/smart/`. لازم تتشال من أي نسخة Public (أو تتعمل pseudonymization) قبل أي push. ده غير داخل في قرار المالك بالـ Public.
- **`P1` البصمة القومية قابلة للعكس:** لو الـ salt مش متخزن خارج المستودع، البصمة تقدر تتكسر بتخمين الأرقام.
- **`P1` الكتالوج:** عدد الأدوات 41 مقابل 48، ولازم يتحسم قبل ما نعتمد على أي رقم.
- **`P2` الـ cache بتاع الـ identity:** ممكن يتقدم، ولازم invalidation بعد أي upsert.
- **`P2` الـ substring matching:** يسبب إنذارات كاذبة في تحليل التلاعب.
- **`[غير مختبر تشغيلياً لعدم توفر بيئة تنفيذ]`:** كل مسارات الـ pricing (`buy_coins` و`sell_coins`)، وحارس "ستوب رقم غلط!"، وحالات الحافة اللي طلبتها، و`backfill_completed_chats` مع `DRY RUN`، و`tests/`. مقدرتش أقرأها أصلاً.

## 4. المسار الصح والغلط هندسياً

- **الغلط:** تخزين بيانات العملاء الشخصية كـ JSON في Git. ده بيخلي كل ملف عميل نسخة ممكن تتسرب مع كل commit، ومعاه `17,477` محادثة هتبقى آلاف الملفات، وده بطيء وضعيف في الاستعلام.
- **الصح والأقوى حتى لو أبطأ:**
  - **مصدر الحقيقة:** SQLite محلية خارج Git (زي `state/`) مع migrations، والـ JSON يتولد منها كـ export مصفّى بس.
  - **الهوية:** `HMAC-SHA256` بمفتاح سري موجود في `config/local_paths.json` ومستبعد من Git، بدل `SHA-256` عادي، وده بيمنع التخمين حتى لو الداتا اتسربت.
  - **النشر:** `Public` للأسعار والهوامش بس، وdata العملاء في مسار منفصل `Private` أو محلي تماماً.
  - **التنظيف قبل الرفع:** pre-commit hook يشغل فحص للأسرار والأرقام القومية والتليفونات قبل أي commit.
- **الصوتيات:** Silero VAD + Gemini محلياً، وده مناسب للقيود. الأضعف فيه هو الاعتماد على تفريغ مستقل لكل مقطع من غير مراجعة بشرية في المناطق المتضاربة.
- **RAG / FTS5 مع العامية:** `FTS5` بيفهم الكلمات الحرفية بس، ومش بيفهم الترادف المصري (مثلاً "فلوس" و"كاش"). الأقوى إنك تضيف قاموس مرادفات مصري في جدول منفصل يتعامل معاه الاستعلام قبل الـ FTS.
- **GAN / HITL:** الحكم الثالث بيعتمد على نفس النموذج اللي بيولد، فالمراجعة مش مستقلة. الأقوى إن الحكم يكون من نموذج مختلف أو قواعد صريحة.

## 5. تريكات تسريع الشغل وتقييم الكتالوج

- **Quick Wins (من غير بحث ويب):**
  - فيه تريك واضح: تخزين كل نتيجة `ai_organized` في SQLite عشان متتعادش بالـ API.
  - وكمان: تشغيل الاختبارات على عينة صغيرة من الـ 17K قبل التشغيل الكامل.
- **أدوات مقترحة:**
  - أداة فحص أسرار قبل الـ commit مثل `gitleaks` أو `detect-secrets`. `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`
  - `sqlite-vec` موجود في الكتالوج، والفكرة إنه يقلل الاعتماد على FTS لما يكون فيه embeddings عامية. `[يتطلب بحث ويب حي للتحقق من الرابط وأحدث إصدار]`
- **ملاحظة قيود:** مش هقترح أي أداة تحتاج `Whisper` أو `PyTorch` قبل مرحلة التدريب.
- **أسعار:** مش هذكر أي أسعار لأدوات خارجية غير موثقة عندك.

## 6. دليل الاختبارات الفعلية

- **الحالة:** مفيش `Shell`، فمفيش مخرجات خام لأي أمر من الأربعة ولا لـ `pytest`.
- **نتيجة الـ Dry-Run:** مشغّلتش أي حالة من الحالات اللي طلبتها، وكل نتيجة ممكن تكون مش صحيحة لحد ما نشغّلها.
- **التصريح:** `[غير مختبر تشغيلياً لعدم توفر بيئة تنفيذ]`.

## 7. خارطة التنفيذ حسب الأولوية

- **1. إزالة بيانات العملاء الشخصية من أي مسار Public:** الملف `engines/profile_dual_store.py` و`archive/profiles/smart/`. الحل: pseudonymization بـ HMAC، ونقل التليفونات والإيميلات لـ store محلي. التحقق: `python -X utf8 cli.py verify --public-repo` مع فحص إن مفيش أرقام تليفون في `archive/`.
- **2. تقوية بصمة الهوية:** `_hash_national_id` تتحول لـ HMAC بمفتاح من `local_paths.json` ومستبعد من Git. التحقق: اختبار إن نفس الرقم بيدي بصمتين مختلفتين بمفتاحين مختلفين.
- **3. التحقق من `sanitize_public_text` مع الأرقام القومية:** ملف `guards/public_repo_sanitizer.py`. التحقق: اختبار `29901011234567` و`29905052345678` (من غير ما أشغّله، لازم تشغله أنت).
- **4. حسم عدد الأدوات 41 مقابل 48:** ملف `state/tools_catalog.json`. التحقق: `python -X utf8 cli.py tools-audit`.
- **5. invalidation لـ `identity_index.json`:** ملف `engines/profile_dual_store.py`. التحقق: اختبار إضافة بروفايل ثم `investigate_identity_claim` يلاقيه فوراً.
- **6. تشغيل كامل للاختبارات على نسخة معزولة:** الأوامر الأربعة + `pytest tests` داخل `voice_transcriber/`.

ملاحظة قانونية: أنا مش محامي، وقانون حماية البيانات الشخصية المصري بيحكم جمع وتخزين وعرض بيانات العملاء والأرقام القومية، فالقرار النهائي في الـ P0 ده لازم يكون بعد استشارة قانونية متخصصة.














تقرير المراجعة الجنائية الهندسية الشاملة وإعادة التحقق بالدليل (`DEC-025 Re-Verification, Anti-Regression, Architecture Challenge & OSS Roadmap`) على المستودع `FC-2-WA-xxxxxx` عند الفرع `main` والكومِت `7bc97e1`:

---

### 1️⃣ نطاق القراءة والبيئة (`Environment & Scope Proof`)

- **توفر بيئة التنفيذ والبحث الحي (تحديد صريح بدون تخمين):**
  - متوفرة بالكامل بيئة تنفيذ معزولة (`Shell / Git Clone` على `Linux Sandbox` مع `Python 3` بوضع `-X utf8`)، وتم استنساخ المستودع فعلياً عند الكومِت `7bc97e1` (`DEC-025`) للقراءة فقط بدون تعديل أي ملف في شجرة العمل (`git status --short` فارغ تماماً)، مع تشغيل كل اختبارات الـ `Dry-Run` والطفرات داخل مجلدات مؤقتة معزولة (`tempfile.TemporaryDirectory`) بعيداً عن أي قاعدة بيانات حية أو عامل شغال.
  - متوفرة أداة بحث ويب حي، وتم التحقق المباشر من روابط ورخص ومواصفات الأدوات المقترحة لعام `2026` بدون تأليف أي روابط أو ذكر أسعار مالية خارجية.

- **الملفات التي فُتحت وقُرئت فعلياً عند الكومِت `7bc97e1`:**
  - **مصادر كلام المالك الحرفية (قُرئت كاملة بدون اجتزاء):**
    - `zizo/CONVERSATION__________QA.md` (`628` سطراً / `116,103` بايت — قُرئ كاملاً بلا بتر).
    - `zizo/CONVERSATION_QA.md` (البوابة الموحدة)، `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md` (`103` أسطر)، `zizo/ZIZO_MEMORY_360.json` (`92` سطراً)، ومجلد `zizo/qa_parts/` شاملاً الجزء الجديد `zizo/qa_parts/part_13_turns_56_56.md` (`185` سطراً — `56` جولة موثقة).
  - **ملفات الحوكمة والقرارات والكتالوج المحدث:**
    - `AGENTS.md`، `RESUME.md`، `INDEX.md`، `OPEN_BACKLOG_360.md` (`85` سطراً)، `DECISIONS_HISTORY.md` (`25` قراراً حتى `DEC-025`)، `TOOLS_AUDIT_AND_TARGETS.md` (`26` سطراً حالياً — انظر الكسر الصامت المكتشف فيه بالقسم `3`)، `TOOLS_AND_REFERENCES.md`، `FUTURE_ROADMAP.md`، `state/tools_catalog.json` (`1,581` سطراً — `48` أداة)، `.gitignore` (`50` سطراً)، و`voice_transcriber/.env.example` (`131` سطراً).
  - **وحدات الكود والاختبارات المفحوصة سطراً بسطر مع مقارنة `git diff ca53f98..7bc97e1`:**
    - `cli.py`، `config/settings.json`، `config/pricing_live.json`، `engines/profile_dual_store.py` (`807` أسطر)، `engines/pricing_calculator.py` (`423` سطراً)، `engines/gan_trainer.py` (`386` سطراً)، `engines/order_ops.py` (`395` سطراً)، `engines/backfill_organizer.py` (`908` أسطر)، `engines/archive_packer.py`، `engines/net_meter.py` (`326` سطراً)، `engines/tools_audit.py` (`204` أسطر)، `engines/pipeline_orchestrator.py`، `engines/vision_router.py`، `telegram_bot/simulator.py` (`673` سطراً)، `telegram_bot/smart_sales_bot.py` (`433` سطراً)، `guards/public_repo_sanitizer.py` (`393` سطراً)، `guards/persona_guard.py` (`294` سطراً)، `guards/integrity_guard.py`، `tests/test_enterprise_suite.py`، وحزمة اختبارات `voice_transcriber/tests/` (`801` اختبار).

- **حدود المالك المعتمدة في `DEC-025` والبنود المؤجلة رسمياً (محترمة بالكامل ولا تُعدّ أعطالاً):**
  - `[⏳ مؤجل بقرار المالك]`: الـ `22,388` صورة (`2,005.59 MB`) تبقى غير مرفوعة الآن (ومحتفظ بخطة الجرد فقط للعلم في `archive/shards/cloud_vision_offload_plan.json`).
  - `[⏳ مؤجل بقرار المالك]`: نظام تسجيل دخول حسابات EA وفحص الـ `6` أكواد عبر سيستم الموقع الخارجي مع التاجر يبقى مكتبة مستقلة نظيفة في `engines/order_ops.py` بدون ربطه أو تعقيد البوت الحي (`smart_sales_bot.py`) لحين نزول المالك السوق وفحص نظام التاجر الجديد.
  - `[⏳ بانتظار بيانات مستقبلية]`: نسب خصم التحويل الفعلية (`BIZ-Q3`)، أرشيف جروب المقاطعة من الهاتف الثاني (`CRM-Q4`)، اكتمال استخراج ألقاب الواتساب التاريخية عبر المنظم الحي (`CRM-Q3`)، استيراد الأسعار من `Google Sheets / OCR`، وحسم آلية التحكيم الذاتي المتقدم (`ARB-Q3`).

---

### 2️⃣ التحقق من إصلاحات `DEC-025` (`7bc97e1`) ومطابقة المتطلبات بالكود

#### أ) الرقم القومي، الخصوصية، والبروفايل المزدوج (`profile_dual_store.py` + `public_repo_sanitizer.py`)
- **منع قص `11` رقماً من داخل الرقم القومي كموبايل مكشوف + بصمة `SHA-256` لكشف التكرار بين الحسابات:**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `engines/profile_dual_store.py:18-19` عرّف `_NID_RE = re.compile(r"(?<!\d)[23]\d{13}(?!\d)")` وعدّل `_PHONE_RE` بحدود عدم تلاصق رقمي `(?<!\d)...(?!\d)`، وفي `_extract_profile_features` (`سطور 199-202`) يحسب البصمة غير القابلة للعكس `_hash_national_id` (`nid_<16-hex>` مع دعم `privacy_salt` اختياري من `config/local_paths.json:56-62`) ثم يطهّر النص عبر `_strip_hard_secrets` **قبل** تشغيل `_PHONE_RE`.
  - إثبات الاختبار: في `Dry-Run #1`، إدخال `29901011234567` أخرج `phones: []` و`nid_hashes: ['nid_03f272e09e8ed750']`، وكشف التكرار بنجاح تام على كلٍّ من `29901011234567` و`29905052345678` في `compare_profiles` (`same_owner_likely: True`) و`investigate_identity_claim` (`verdict: 'review_cross_linked_identity'`).
- **تطهير `source_meta` وفحص `archive/profiles/**` و`archive/shards/*.jsonl.gz` بدون كسر هواتف التاريخ المغلق:**
  - الحكم: `[⚠️ منفذ جزئياً أو به ثغرة]`
  - الدليل: `ensure_immutable_raw_profile` (`profile_dual_store.py:130`) يمرر `source_meta` عبر `_sanitize_meta_value` بنجاح، و`sanitize_public_archive_files` (`guards/public_repo_sanitizer.py:356-383`) بات يفحص `archive/profiles/raw/*.json` و`smart/*.json` وفك ضغط `archive/shards/*.jsonl.gz` بقاعدة `hard_secret_rules = frozenset({"citation_tag", "national_id", "token"})` دون المساس بهواتف التاريخ المغلق.
  - **الثغرة المتبقية (`P0` بالأسفل):** حقول `likes` و`dislikes` في `upsert_smart_profile` (`profile_dual_store.py:263-264`) تُحفظ خاماً بدون `_strip_hard_secrets`، كما أن فحص الأرشيف يفحص `smart/*.json` وينسى `smart/*.md`! فلو كتب عميل `"بحب التحويل ببطاقة 29901011234567"` يتسرب الرقم القومي الخام داخل `smart/tg_909.json` و`tg_909.md` ويكسر `verify --public-repo`!

#### ب) التسعير المزدوج، حارس «ستوب رقم غلط!»، الآلة الحاسبة، والـ `HITL`
- **فصل اتجاه `buy_coins` (`merchant_sell_per_1m`) عن `sell_coins` (شرائح الشراء من العميل):**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `engines/pricing_calculator.py:251-290` أضاف معامل `direction` (`"buy_from_merchant"` يستخدم `merchant_sell_per_1m` بدون خصم عمولة بيع، مقابل `"sell_to_merchant"` للشرائح والـ `VIP`)، وربطه في `telegram_bot/simulator.py:459`. أُثبت في `Dry-Run #3a/3b` (`2M` شراء ← `2000.0`، و`2M` بيع ← `1900.0` إجمالي و`1871.5` صافي).
- **حقن التسعير المعتمد في برومبت الـ LLM الحي عند `use_llm=True`:**
  - الحكم: `[⚠️ منفذ جزئياً أو به ثغرة]`
  - الدليل: `telegram_bot/simulator.py:446-475` يحسب `pricing_quote` ويبني `pricing_hint` قبل استدعاء الـ LLM ويحقنه في السطر `499`. **الثغرة المتبقية:** بعد عودة رد الـ LLM في السطر `523`، يفحص الكود `evaluate_reply_persona` فقط ولا يفحص هل اخترع الـ LLM سعراً نقدياً عندما يكون `published == False` (أُثبت في `Dry-Run #6e` حيث مرّ رد `950 جنيه` للعميل رغم أن `published=False`!).
- **تحصينات «ستوب رقم غلط!» (النشر بلا شرائح، الهبوط الحاد `80` بدل `800`، `vip <= flat_rate`، ورفض `paypal` في الحساب):**
  - الحكم: `[⚠️ منفذ جزئياً أو به ثغرة]`
  - الدليل: `engines/pricing_calculator.py:163-207` و`257` يرفض النشر بدون أي شريحة (`سطر 164`)، ويرفض الهبوط الحاد `vf < sell_f * min_ratio` (`0.5` — رفض `80` مقابل `1000` في `Dry-Run #2b`)، ويرفض `vip <= f_large` حتى في وضع `flat_mode=True` (`سطر 206` — أُثبت في `Dry-Run #2c`)، ويرفض `calculate_payout(..., transfer_method="paypal")` بـ `UNKNOWN_TRANSFER_METHOD:paypal` (`سطر 258` + فحص `/calc` في `smart_sales_bot.py:349`).
  - **الثغرات المتبقية:** (1) `save_manual_pricing` (`pricing_calculator.py:209`) لا يفحص مفاتيح `transfer_fees_pct` غير المعروفة فيقبل حفظ `/set_pricing fee_paypal=99` بدون خطأ (`Dry-Run #6d`)، (2) `cli.py set-pricing` لا يحتوي بعد على خيارات `--fee-*` الموجودة في تليجرام، (3) في `simulator.py:454-458` ما زالت `Telda` و`Etisalat Cash` و`Orange Cash` تسقط افتراضياً على `"vodafone_cash"` بدلاً من `"other_wallets"` (`Dry-Run #6b`)، (4) `extract_order_slots` في `simulator.py:78-84` يقرأ `"مليون ونص"` كـ `"1M"` بدلاً من `"1.5M"` (`Dry-Run #6c`).
- **حفظ `likes` / `dislikes` وحماية أرقام الإيصالات في البوت الحي (`active_live_bot_rules`) وتفعيل `/hitl ... راجع تاني`:**
  - الحكم: `[⚠️ منفذ جزئياً أو به ثغرة]`
  - الدليل:
    - `active_live_bot_rules` (`public_repo_sanitizer.py:179`) يحمي أرقام الإيصالات (`"حولتلك 950 جنيه"` تبقى سليمة بينما يُحجب الرقم القومي في `smart_sales_bot.py:371, 388` — أُثبت في `Dry-Run #3d`).
    - ربط `/hitl <ID> راجع تاني` بـ `rerun_hitl_recheck` تم تنفيذه فعلاً في `smart_sales_bot.py:320-328` و`cli.py:575-582` ويولّد `recheck_child_id` جديداً (`Dry-Run #5b`).
    - استخراج `likes` / `dislikes` يعمل في `simulator.py:381-391` و`609`، **لكن به خطأ Regex طريف ومؤكد (`Dry-Run #3b`):** جملة `"وبحب التعامل السريع ومش بحب التاخير"` تضع `"التاخير"` في `likes` و`dislikes` معاً لأن تعبير `بحب` لا يستثني النفي السابق له (`مش / ما / لا بحب`)!

#### ج) الهوية، `GAN`، `order_ops` (المعزول)، `backfill_organizer`، ونظافة المستودع (`Hygiene`)
- **تطبيع المسافات المكررة وحقن `allowed_assistant_phrases` («مساعد ذكي») في `persona_guard.py`:**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `_norm_text` (`guards/persona_guard.py:28`) توحّد المسافات بـ `" ".join(cleaned.split())` (رفضت `"أنا   مساعد   آلي"` بـ `compliant=False` في `Dry-Run #4a`)، و`persona_config` (`سطر 46`) و`format_persona_prompt_block` (`سطور 172, 179`) تحقن `"مساعد ذكي، خدمة عملاء السنيورة، الدعم"` رسمياً. (يبقى فقط تبديل نبرة الدور إلى «مورد» عند مخاطبة التجار/الأجانب غير مفعّل في البرومبت).
- **تحسينات `gan_trainer.py` (قبول `'كونسول / كمبيوتر'`، مقارنة الأرقام في `_replies_agree`، وإظهار `fts_error`):**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `gan_trainer.py:125` يقبل `"كونسول"` و`"كمبيوتر"`، و`_replies_agree` (`سطور 148-151`) يقارن قائمة الأرقام ويرفض توافق `950` مع `800` (`False` في `Dry-Run #4b`)، و`verify_four_layers_with_self_review` (`سطور 174-184, 294-295`) يسجل `fts_status` و`fts_error` صراحة في `trace` (`Dry-Run #4c`). (ويُستحسن أيضاً تطهير استعلام `FTS5` قبل إرساله حتى ينجح الاسترجاع بدلاً من تسجيل الخطأ).
- **تحصينات `engines/order_ops.py` كمكتبة مستقلة معزولة (احتراماً لقرار المالك بعدم ربطها بالبوت الحي الآن):**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `evaluate_backup_codes_submission` (`order_ops.py:217-263`) ترفض الأكواد المكررة (`seen_codes`) والفارغة والرمادية، وتتحقق من `cur.rowcount == 0` لرفض `order_id` الوهمي بـ `order_not_found`، وتفصل بدقة بين `login_opened=True` (فتح الحساب فعلاً) و`login_opened=None` (*«جاري تمريرها لسيستم التاجر للرد والتأكيد»*) و`login_opened=False` (رفض وطلب تجديد الـ `6` أكواد) — أُثبت بالكامل في `Dry-Run #4d`.
- **أمان `backfill_organizer.py` (`mode=ro` في `DRY RUN`، تخطي `{"status":"done"}` المضغوطة، وتوجيه الفشل للمزود الآخر):**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `backfill_organizer.py:206, 241` عدّل شرط SQL إلى `LIKE '%"status"%"done"%'` ليلتقط الصيغة المضغوطة بدون مسافات (أُثبت في `Dry-Run #5a` بتخطي `seq=1` واختيار `seq=2` فقط مع فتح `mode=ro`)، و`_execute_bundles_parallel` (`سطور 388-470`) يسجل `failed_by[seq_num].add(lane_prov)` ليضمن انتقال المحادثة المتعثرة إلى المسار الموازي الآخر (`Doko` ↔ `Shelby`) مع تقليل ضغط كتابة `organizer_status.json` لكل `5` ثوانٍ (`سطر 834`). (ملاحظة دفاعية صغيرة: في السطر `274` يفضّل فحص `isinstance(meta, dict)` قبل `meta.get("chat_row_ids")` تحسباً لأي صف قديم يحمل `'[]'`).
- **نظافة المستودع (`!.env.example`، حذف الدالة الميتة في `archive_packer.py`، عداد `iter_lines` في `net_meter.py`، و`github_pat_` في `integrity_guard.py`):**
  - الحكم: `[✅ منفذ بالكود ومختبر بدليل]`
  - الدليل: `.gitignore:29, 43` استثنى `!.env.example` و`!voice_transcriber/.env.example` وتمت إضافة الملف (`131` سطراً)، وحُذفت `_open_compressed_writer` غير المستخدمة من `archive_packer.py`، وأُضيف عدّ `iter_lines` مع حارس منع الازدواج `in_iter_content` في `net_meter.py:72-97`، وأُضيف نمط `github_pat_[A-Za-z0-9_]{20,}` في كل من `integrity_guard.py:15` و`public_repo_sanitizer.py:109`.

---

### 3️⃣ كشف أي كسر أو ارتداد متبقٍ بعد `DEC-025` (`Regressions P0 / P1 / P2`)

مع الاحترام الكامل لقرارات زيزو في `DEC-025` (عدم رفع الصور الآن، وإبقاء `order_ops.py` مفصولاً عن البوت الحي لحين دخول السوق)، رصد الفحص الجنائي **سبعة كسور وثغرات حقيقية جديدة أو متبقية** في الكومِت `7bc97e1` وكلها مثبتة بالدليل القاطع:

#### 🔴 درجة `P0` (تسرب رقم قومي يكسر بوابة `verify --public-repo` + مسح غير مقصود لملف توثيق رئيسي)
- **`P0-1` — تسرب الرقم القومي الخام إلى `archive/profiles/smart/*.json` و`*.md` عبر مستخرج `likes/dislikes` الجديد:**
  - أين: `telegram_bot/simulator.py:381-391, 609` مع `engines/profile_dual_store.py:263-264` و`guards/public_repo_sanitizer.py:358`.
  - الدليل: `_extract_likes_dislikes(user_text)` يعمل على النص الأصلي قبل تطهيره، و`upsert_smart_profile` يكتب `likes` و`dislikes` بدون `_strip_hard_secrets`. في `Dry-Run #6a`، بمجرد إرسال `"بحب التحويل ببطاقة 29901011234567"`، خُزّن الرقم القومي مكشوفاً في `smart/tg_909.json` و`tg_909.md` وأطلق حارس `sanitize_public_archive_files` خطأ `national_id` يكسر `verify --public-repo`! كما أن `sanitize_public_archive_files` يفحص `smart/*.json` ولا يفحص `smart/*.md`.
- **`P0-2` — كسر ارتدادي مسح `155` سطراً من الشرح التفصيلي داخل `TOOLS_AUDIT_AND_TARGETS.md` أثناء `tools-audit --sync`:**
  - أين: `TOOLS_AUDIT_AND_TARGETS.md:9` + `engines/tools_audit.py:12, 192`.
  - الدليل: أُضيفت إشارة نصية `` `<!-- TOOLS_AUDIT_AUTO_START -->` `` داخل جملة الشرح بالسطر `9` من `TOOLS_AUDIT_AND_TARGETS.md`؛ وعندما شغّل `run_tools_audit(sync=True)` التعبير النمطي `re.compile(rf"{re.escape(AUTO_START)}.*?{re.escape(AUTO_END)}", re.DOTALL)`، التقط وسم البداية الموجود داخل الـ backticks بالسطر `9` ومسح كل الأقسام التفصيلية (`155` سطراً للأدوات من `1` إلى `5`) دفعة واحدة فانكمش الملف من `170` سطراً في `ca53f98` إلى `26` سطراً مقطوعة الجملة في `7bc97e1`!

#### 🟠 درجة `P1` (أخطاء تسعير وحساب وتحليل نوايا في المحاكي والبوت الحي)
- **`P1-1` — الـ LLM الحي (`use_llm=True`) ما زال يقدر يرسل سعراً مخترعاً للعميل عندما يكون `pricing_live.json` غير منشور (`published: false`):**
  - أين: `telegram_bot/simulator.py:521-536`.
  - الدليل: رغم حقن التحذير في البرومبت، لا يمر رد الـ LLM على فحص حتمي يمنع ذكر العملات/الأسعار قبل النشر (كما يفعل `gan_trainer.py:121`). أُثبت في `Dry-Run #6e` مرور رد `"المليون النهارده بـ 950 جنيه فوري!"` للعميل مباشرة.
- **`P1-2` — خلط النفي في `_extract_likes_dislikes` (`"ومش بحب التاخير"` تُسجل في `likes` و`dislikes` معاً!):**
  - أين: `telegram_bot/simulator.py:385`.
  - الدليل: غياب negative lookbehind للنفي (`(?<!مش\s)(?<!ما\s)(?<!لا\s)`) قبل `بحب|احب|يفضل` جعل `Dry-Run #3b` يخرج `likes=['التاخير', 'التعامل السريع']` و`dislikes=['التاخير']`.
- **`P1-3` — قراءة `"مليون ونص"` كـ `"1M"` بدلاً من `"1.5M"` وسقوط `Telda / Etisalat / Orange` على خصم `vodafone_cash` في `simulator.py`:**
  - أين: `telegram_bot/simulator.py:78-84` و`454-459`.
  - الدليل: `extract_order_slots` لا يستدعي `parse_coin_amount_millions` فيلتقط كلمة `"مليون"` المفردة من `"مليون ونص"` ويحسبها `1M` (`Dry-Run #6c`)، و`pm_map` يحول `Telda` إلى `"vodafone_cash"` بدلاً من `"other_wallets"` (`Dry-Run #6b`).
- **`P1-4` — قبول مفاتيح خصم وهمية في `save_manual_pricing` (مثل `fee_paypal=99`) وغياب خيارات `--fee-*` من `cli.py set-pricing`:**
  - أين: `engines/pricing_calculator.py:209-215` و`smart_sales_bot.py:254-259` و`cli.py:210-255`.
  - الدليل: `validate_pricing_config` يفحص فقط المفاتيح الخمسة المعروفة ويتجاهل أي مفتاح خاطئ في `transfer_fees_pct` (`Dry-Run #6d`).

#### 🟡 درجة `P2` (تراصف إعدادات، بحث `FTS5` في `GAN`، وحالات حافة دفاعية)
- **`P2-1` — انفصام إعداد `allow_public_business_prices: true` في `settings.json:182` عن `active_public_rules()` في `public_repo_sanitizer.py:185`:**
  - علَما `allow_public_business_prices` و`allow_public_margins` ما زالا غير مقروءين برمجياً في `active_public_rules()` بينما لا تزال قواعد `cash_price*` موجودة في `public_redaction_rules` (فالأرشيف النصي ما زال يطمس الأسعار رغم أن الإعداد يقول `true`؛ يجب إما ربط العلَم برمجياً أو توثيق أن الطمس مقصود للأرشيف القديم فقط).
- **`P2-2` — تمرير السؤال الخام بدون `_safe_fts_query` داخل `gan_trainer.py:178` + افتراض `isinstance(meta, dict)` في `backfill_organizer.py:274`:**
  - أي علامة `?` أو `/` تكسر `FTS5 MATCH` فيسجل `gan_trainer` حالة `fts_status="error"` بدلاً من تطهير الرموز وجلب المقتطف الفعلي من `pipeline.db`.

---

### 4️⃣ تشخيص المسار الاستراتيجي بجرأة: «فين إحنا لسه ماشيين بهشاشة؟ وإيه الطريق الأقوى حتى لو أبطأ؟»

حتى بعد القفزة الممتازة في `DEC-025`، دي الخمس نقاط المعمارية اللي لو سبناها على وضعها الحالي هتعمل عنق زجاجة أو هشاشة لما الداتا تكمل للـ `17,477` شات ويبدأ الشغل الحي، ومقابل كل واحدة البديل الهندسي الأقوى:

- **1) انفجار شجرة ملفات `Git` (`archive/transcripts/*.md` وصلت الآن لأكثر من `2,400+` ملف فردي ومتجهة لآلاف الملفات + `archive/profiles/`):**
  - **المسار الهش حالياً:** كل شات ينظمه `PID 38504` يولّد ملف `.md` مستقل في `archive/transcripts/` يتتبعُه `Git`، ومع كل مزامنة بروفايلات سيتولد ملفان (`raw/*.json` + `smart/*.json` + `smart/*.md`) أي عشرات الآلاف من الملفات الصغيرة، مع إعادة بناء `identity_index.json` بمسح كل ملفات `smart/*.json` في كل مرة (`O(N)`).
  - **الطريق الهندسي الأقوى (حتى لو أبطأ في الترحيل):** جعل `SQLite` (`pipeline.db` + قاعدة `profiles_store.db` بجدول `raw_immutable` محمي بـ `SQLITE TRIGGER BEFORE UPDATE/DELETE RAISE(ABORT)` وجدول `smart_profiles` مفهرس بـ `INDEX` لحظي `O(1)`) هو المحرك الحي، والاكتفاء على GitHub بـ **شرائح `.jsonl.gz` أو `.jsonl.zst` المقسمة (`< 20 MB`)** في `archive/shards/` + تصدير تقارير `.md` لأهم `200` تاجر/عميل نشط فقط. هذا يحافظ على خفة المستودع وسرعة `verify --public-repo` في أقل من ثانية مهما كبر الأرشيف.

- **2) طابور الصوتيات المتبقي (`~3,646` محادثة ميديا عبر `voice_transcriber/` + `Silero VAD`):**
  - **المسار الهش حالياً:** إرسال كل ملف `.opus` يجتاز `Silero VAD` بشكل منفرد إلى `Gemini` بدون فحص تكرار البصمة الصوتية (`Audio Content Hash`) وبدون دمج الفويسات المتتابعة لنفس المتحدث في نفس الدقيقة. في واتساب، رسائل الفويس المعاد توجيهها (`Forwarded`) وفويسات الترحيب المتكررة وفويسات الـ `3` ثواني المتقطعة تستهلك أضعاف حصة `Gemini` والوقت.
  - **الطريق الهندسي الأقوى:** إضافة **`SHA-256 Audio Dedup Cache`** قبل استدعاء `Gemini` (صفر إعادة تفريغ لأي فويس مكرر)، زائد **`Turn-Level Opus Concatenation`** عبر `imageio-ffmpeg` الموجود فعلاً في `py -3.12`: لو بعت العميل `4` فويسات متتالية خلال `60` ثانية بدون رد بينها، تُدمج بعلامات توقيت فاصلة في طلب تفريغ واحد، مما يضاعف سرعة إنهاء الـ `3,646` شات ويحسن فهم `Gemini` للسياق المتصل!

- **3) استرجاع السياق بالعامية المصرية (`FTS5` الحالي مقابل `FTS5 + Domain Normalization + sqlite-vec`):**
  - **المسار الهش حالياً:** `_safe_fts_query` في `simulator.py:141` يأخذ أول `4` كلمات ويربطها بـ `OR` بدون أوزان `BM25` وبدون توحيد المصطلحات المصرية (`"الفايف" == "PS5"`, `"التيمت" == "Ultimate"`, `"مليون ونص" == "1.5M"`). النتيجة أن `OR` تجلب محادثات عشوائية تشترك في كلمة عامة واحدة وتضلل الـ LLM بأرقام قديمة في الـ `snippet`!
  - **الطريق الهندسي الأقوى:** قبل القفز الكامل للمتجهات، ابْنِ **`Canonical Query Rewriter + BM25 Weighted FTS5` (`ORDER BY bm25(chat_memories_fts, 8.0, 3.0, 1.0)`)** مع تصفية مسبقة بـ `primary_topic = resolved_intent`، ثم أضف `sqlite-vec` (المسجل الآن في الكتالوج) كطبقة إعادة ترتيب ثانية (`Hybrid RRF: Reciprocal Rank Fusion`) فقط على أعلى `30` نتيجة، مع **طمس أو وسم التواريخ والأسعار التاريخية القديمة داخل مقتطفات `fts_context`** بعلامة `[سعر أرشيفي قديم غير معتمد اليوم]` حتى لا ينخدع بها `Doko` أو `Shelby` أبداً!

- **4) حسم معضلة `ARB-Q3` («إزاي يراجع تاني ويعرف الصح من الغلط ذاتياً بدون ما يستنى المالك؟»):**
  - **المسار الهش حالياً:** في `gan_trainer.py` و`smart_sales_bot.py:324`، إعادة المراجعة في `/hitl ... راجع تاني` مربوطة حالياً بـ `use_llm=False` (ردان أوفلاين متطابقان لنفس الكود الحتمي)، وحتى مع الـ LLM فإن المولدين يتناقشان نصياً بدون «مرجع حكم رياضي».
  - **الطريق الهندسي الأقوى لحسم `ARB-Q3`:** تطبيق معمارية **`Deterministic Guardrail Sandwich + Structured Critique-and-Revise`** المستلهمة من `Instructor / Pydantic`:
    - بدلاً من سؤال الموديل «عدّل ردك»، يعمل **`Critic Engine` حتمي** يصدر قائمة أخطاء مهيكلة قابلة للقياس الآلي: (1) مطابقة كل رقم مالي في الرد مع `pricing_quote` الرسمي، (2) مطابقة الاتجاه (`بيع` مقابل `شراء`) والدور (`تاجر` للعميل مقابل `مورد` للتاجر/الأجنبي)، (3) التحقق من سؤال الخانات الناقصة فقط، (4) نتيجة `persona_guard == 1.0`.
    - إذا أخطأ أحد المزودين (`Doko` أو `Shelby`) وأصاب الآخر في الفحص الحتمي ← يُعتمد الصائب فوراً بلا انتظار! وإذا أخطأ كلاهما ← تُحقن رسائل الخطأ الحتمية الدقيقة في جولة تصحيح واحدة (`max_retries=1`) ثم يفصل `decision_arbiter`، ولا يدخل طابور `HITL` عند زيزو إلا **الأسئلة السياساتية الجديدة كلياً**!

- **5) هيكل بوت التليجرام (`smart_sales_bot.py`):**
  - **المسار الهش حالياً:** حلقة `getUpdates` متزامنة (`Blocking`) في خيط واحد؛ لو أرسل عميل فويس طويل بينما يسأل المالك `/calc` أو عميل آخر يرسل نصاً، تتجمد كل الردود لحين انتهاء تفريغ الفويس.
  - **الطريق الهندسي الأقوى:** إبقاؤه بسيطاً بدون أي تعقيد خاص بسيستم التاجر الخارجي الآن (احتراماً لقرار زيزو)، لكن مع تشغيل معالجة كل `chat_id` داخل `ThreadPoolExecutor(max_workers=4)` محكوم بـ `_get_user_lock(chat_id)` الموجود جاهزاً أصلاً في `simulator.py:29`! تعديل من `15` سطراً يمنع تجميد البوت تماماً.

---

### 5️⃣ تريكات تسريع الشغل (`Quick Wins`) + تقييم الكتالوج المحدّث (`48` أداة) وإضافات عالية العائد

#### أ) تريكات تسريع ذكية فورية (`Quick Wins` — `0%` كوتة Antigravity، `0%` حظر، وأعلى دقة)
- **تريكة 1 — تخطي الـ HTTP للمحادثات التافهة أو المكونة من سلام فقط في `backfill_organizer.py` (`Zero-Net Short-Circuit`):**
  - الشاتات التي يقل طول رسائلها الصافية بعد `memory_compactor` عن `25` حرفاً أو تحتوي على سلام/رد يتيم بدون أي أرقام أو مصطلحات كوينز تُصنّف محلياً في `0.5ms` كـ `general_or_new_topic` بدلاً من إرسال HTTP كامل عبر `Doko` أو `Shelby`؛ هذا يرفع معدل التنظيم الفعلي من `~8` شات/دقيقة إلى `~14+` شات/دقيقة ويوفر باقة النت للشاتات الدسمة.
- **تريكة 2 — `SQLite PRAGMA mmap_size = 268435456` (`256MB`) + `temp_store = MEMORY` على القراءة من `msgstore.db` (`1.87 GB`) و`pipeline.db`:**
  - إضافة هذين السطرين عند فتح `msgstore.db` بوضع `mode=ro` في `backfill_organizer.py` و`profile_dual_store.py` يسرّع قراءة المحادثات الطويلة والـ `FTS5` بـ `3x–5x` على ويندوز بدون أي خطر على سلامة البيانات لأن الاتصال `Read-Only`.
- **تريكة 3 — كاش بصمة الصوت `SHA-256` + دمج الفويسات المتتالية قبل `Gemini` في `voice_transcriber/`:**
  - يختصر وقت وحصة تفريغ الـ `3,646` محادثة ميديا المتبقية بنسبة `25%–40%` عبر منع تكرار تفريغ الفويسات المعاد توجيهها.
- **تريكة 4 — वسم أسعار أرشيف `FTS5` تلقائياً قبل حقنها في برومبت البوت الحي:**
  - تمرير مقتطفات `fts_context` في `simulator.py:480` عبر دالة صغيرة تستبدل أي سعر قديم بـ `[سعر تاريخي قديم]` يمنع الـ LLM من استعارة أسعار سنة `2024/2025` من الأرشيف بنسبة `100%`!

#### ب) تقييم الـ `7` أدوات المضافة حديثاً في كتالوج `DEC-025` (`48` أداة إجمالاً)
- **تقييم الدقة والمواءمة في `state/tools_catalog.json`:**
  - الأدوات الخمس المستهدفة (`RapidOCR`، `sqlite-vec`، `Datasette`، `Promptfoo`، `Hypothesis`) والأداتان المؤجلتان (`imagehash-dedup` لتأجيل الصور، و`gspread` لتأجيل Google Sheets) مصنفة بدقة ممتازة وتلتزم بقرارات المالك (`status="deferred"` مضبوط في `settings.json:341-342` ومجتاز لـ `cli.py tools-audit` بـ `0` أخطاء).
  - **ملاحظة فنية مهمة عند التنفيذ الفعلي لـ `RapidOCR` و`sqlite-vec` على جهاز المالك:** تذكّر أن العامل الرئيسي يعمل على `Python 3.15` بينما حزم الـ `wheels` الثنائية لـ `onnxruntime` و`RapidOCR` (`Python 3.8..3.13`) تدعم بيئة `py -3.12` المعزولة لديك (نفس بيئة دايمون `Silero VAD`)؛ لذا عند تفعيل `RapidOCR` مستقبلاً يُشغّل داخل نفس دايمون `py -3.12` المعزول لتفادي أي تعارض `cp315`!

#### ج) إضافات جديدة مقترحة عالية العائد لـ `TOOLS_AUDIT_AND_TARGETS.md` و`OPEN_BACKLOG_360.md` (موثقة ببحث ويب حي — بدون PyTorch وبدون Whisper وبدون أسعار مختلقة)
- **`simonw/sqlite-utils` (رخصة `Apache-2.0` — الرفيق الرسمي لـ `Datasette` من نفس المطور Simon Willison، الإصدار المستقر `4.2.1`):**
  - الرابط المؤكد: `https://github.com/simonw/sqlite-utils`
  - ليه نضيفها: تحتوي جاهزة على دالة تطهير استعلامات `FTS5` القياسية (تحل كسر `gan_trainer.py` مع `?` و`/` و`NOT/OR`)، وتسمح بتحويل شرائح `.jsonl` وملفات البروفايلات إلى جداول `SQLite` مفهرسة بـ `FTS5` بأمر واحد لتصفحها فوراً داخل `Datasette --immutable`!
- **`567-labs/instructor` (رخصة `MIT` — مخرجات مهيكلة ومحققة بـ `Pydantic` مع حلقة تصحيح ذاتي تلقائية للـ LLM):**
  - الرابط المؤكد: `https://github.com/567-labs/instructor`
  - ليه نضيفها (كمكتبة خفيفة أو نمط معماري مباشر بجانب `pydantic-v2`): تحل بند **`ARB-Q3`** جذرياً! بدلاً من إرجاع نص حر من `Doko` و`Shelby`، يُلزم الموديل بإرجاع هيكل محكوم بـ `validator` يفحص الهوية والسعر المعتمد؛ ولو خالف الشرط، يُعيد `Instructor` رسالة الخطأ الدقيقة للموديل ليصحح نفسه تلقائياً في جولة واحدة مضمونة.
- **`duckdb/duckdb` (رخصة `MIT` — استعلام SQL تحليلي مباشر فوق `archive/shards/*.jsonl.gz` بدون فك ضغط):**
  - الرابط المؤكد: `https://github.com/duckdb/duckdb`
  - ليه نضيفها: تمكّن المالك من سؤال التيرمنال عن إحصائيات الأرشيف المضغوط بالكامل (أكثر المحافظ استخداماً، مواسم الذروة، ألقاب التجار) في أجزاء من الثانية فوق ملفات `.jsonl.gz` مباشرة بدون تحميل `pipeline.db`.
- **ميزة مقترحة عالية العائد في `OPEN_BACKLOG_360.md` — بطاقة «ملخص العميل الفوري للمالك» (`/whois <phone_or_id>`):**
  - أمر تليجرام وCLI سريع للمالك يجمع في رسالة واحدة: تصنيف العميل من `File 2`، سجل تعاملاته، منصته المفضلة، `likes`/`dislikes`، بصمات الهوية المشتركة، وأي إشارات في `FTS5`، بدون أي تعقيد على محادثة العميل نفسه.

---

### 6️⃣ دليل الاختبارات الفعلية (`Zero-Trust Verification Evidence`)

#### أ) المخرجات الخام للأوامر الرسمية الأربعة + اختبارات `voice_transcriber` على الكومِت `7bc97e1`
- **`python3 -X utf8 -m unittest -v` (جذر المشروع):**
  - المخرج الخام النهائي:
    - `Ran 70 tests in 5.052s`
    - `OK (skipped=1)` (بما فيها الاختبار الشامل الجديد `test_dec025_privacy_pricing_persona_gan_and_live_bot_fixes ... ok`).
- **`python3 -X utf8 cli.py evals`:**
  - المخرج الخام الحرفي:
    - `{"ok": true, "glossary_negatives_total": 15, "glossary_negatives_failed": [], "prompt_injection_tot
<truncated 94194 bytes>

NOTE: The output was truncated because it was too long. Use a more targeted query or a smaller range to get the information you need.

### 🤖 رد الوكيل (كامل حرفياً):
🧾 **خلاصة بالبلدي** — فحصت تقارير المراجعة اللي بعتها وراجعت الكود الفعلي هنا ملف بملف على كومِت **`7bc97e1` (`DEC-025`)**.
المهم: **تقريرين فعلاً استنسخوا الكود وشغّلوا الاختبارات والـ Dry-Run**، فكشفوا **`6` أعطال وثغرات حقيقية جديدة/متبقية**، بينما باقي التقارير كانت يا إما محجوبة عن GitHub أو قراءة ويب سطحية طلّعت إنذارات غلط.

> ⚠️ **تنبيه سريع:** رسالتك اللي فاتت كانت ضخمة جداً (~`288 KB` لصق تقارير)، فمربع الشات قصّ آخر ~`94 KB` من تحت (عند نهاية القسم `6` في التقرير الأخير). لو كنت كاتب طلب إضافي أو تعليق في آخر الرسالة تحت، قولهولي تاني!

---

### 🟢 أولاً: وضع المنظّم الحي دلوقتي (`PID 38504`)
بحسب [organizer_status.json](file:///D:/WhatsApp_Bridge_Concept/state/organizer_status.json):
- **الحالة:** شغال طبيعي (`running_doko_and_shelby`) — آخر تحديث `2026-12-05T07:23:50+02:00`، وبدون أي أخطاء (`last_error: ""`).
- **التقدم:** خلّص `2,400` شات في الجلسة دي (`494` عبر `Doko` + `1,906` عبر `Shelby`) — الإجمالي المُنظم `2,443 / 5,265` ومتبقي `2,822` بمعدل `7.42` شات/دقيقة.
- **سحب النت في الجلسة:** `316.997 MB` (`92.124 MB` على `Doko` و`224.873 MB` على `Shelby`).

---

### 🔴 ثانياً: العيوب الحقيقية المؤكدة بالكود (`DEC-026`)
دي بس الحاجات اللي اتحققت منها بنفسي جوه الكود الفعلي عندنا على `7bc97e1`:

- **`P0-1` — بتر `145+` سطر شرح تفصيلي من [TOOLS_AUDIT_AND_TARGETS.md](file:///D:/WhatsApp_Bridge_Concept/TOOLS_AUDIT_AND_TARGETS.md#L1-L25):**
  - في سطر 10 كان مكتوب مثال `` `<!-- TOOLS_AUDIT_AUTO_START -->` `` وسط كلام الشرح، فلما اشتغلت دالة [`run_tools_audit`](file:///D:/WhatsApp_Bridge_Concept/engines/tools_audit.py#L180-L196) التهمت الملف من أول سطر 10 لحد `END` ففضل `25` سطر بس!
  - **الحل:** نرجّع الشرح المفصل من تاريخ `git` + نضيف تفاصيل الـ 7 أدوات الجديدة، ونحصّن [`tools_audit.py`](file:///D:/WhatsApp_Bridge_Concept/engines/tools_audit.py#L188) بحيث يطابق الوسم على سطر مستقل (`^...$`) ويمنع المسح الصامت.

- **`P0-2` — ثغرة تسريب رقم قومي في `likes`/`dislikes` + فحص `smart/*.md`:**
  - دالة [`_extract_likes_dislikes`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L347-L360) بتقص كلام العميل الخام قبل التطهير، ودالة [`upsert_smart_profile`](file:///D:/WhatsApp_Bridge_Concept/engines/profile_dual_store.py#L313-L340) بتكتب `likes` و`dislikes` في الـ JSON والـ MD بدون `_strip_hard_secrets`، وفاحص [`sanitize_public_archive_files`](file:///D:/WhatsApp_Bridge_Concept/guards/public_repo_sanitizer.py#L362-L372) بيفحص `smart/*.json` ومبيفحصش `smart/*.md` ولا `identity_index.json`.
  - **الحل:** تطهير `likes`/`dislikes` قبل الحفظ وتوسيع الفاحص يشمل `smart/*.md` و`identity_index.json`.

- **`P1-1` — أمر `/hitl <ID> راجع تاني` بيطلع برد مقترح فاضي (`""`):**
  - في [`smart_sales_bot.py`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/smart_sales_bot.py#L308-L317) و[`cli.py`](file:///D:/WhatsApp_Bridge_Concept/cli.py#L576-L581)، إعادة المراجعة بتبعت برومبت التعليمات الطويل (`pr`) مكان `user_text` لمحاكي الأوفلاين (`use_llm=False`) فبيسقط في التحقق ويرجع `proposed_reply=""`!
  - **الحل:** فصل السؤال الأصلي عن ملاحظة المالك، وتمرير السؤال الفعلي (أو استدعاء `VisionRouter` الحي في البوت الحي مع fallback واضح).

- **`P1-2` — الـ LLM الحي يقدر يخترع سعر لو `published: false` + 3 أعطال صغيرة في المحاكي:**
  - في [`generate_smart_reply`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L536-L550)، لما `use_llm=True` الكود بيفحص [`evaluate_reply_persona`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L538) فقط ومبيمنعش الـ LLM لو ذكر مبلغ نقدي قبل نشر الجدول.
  - في [`extract_order_slots`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L77-L84)، جملة `"مليون ونص"` بتتقرأ `1M` بدل `1.5M`.
  - في [`pm_map`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L443-L448)، `Telda / Etisalat Cash / Orange Cash / تحويل بنكي` بتتحوّل بالغلط لـ `vodafone_cash` بدل `other_wallets`.
  - في [`_extract_likes_dislikes`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L352)، جملة `"مش بحب التاخير"` بتتحط في `likes` و`dislikes` مع بعض عشان مفيش نفي (`مش/ما/لا`) مستثنى قبل `بحب`.

- **`P1-3` — قبول وسائل دفع وهمية زي `/set_pricing fee_paypal=2` + ثوابت في الكود:**
  - [`smart_sales_bot.py`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/smart_sales_bot.py#L253-L258) بيقبل أي اسم بعد `fee_` و[`validate_pricing_config`](file:///D:/WhatsApp_Bridge_Concept/engines/pricing_calculator.py#L226-L233) بيفحص الـ 5 وسائل المعتمدة بس ويسيب الغلط يتحفظ، كمان [`cli.py`](file:///D:/WhatsApp_Bridge_Concept/cli.py#L200-L206) ناقصه خيارات `--fee-*`، وقيمة `min_buy_to_sell_ratio = 0.5` محطوطة في [`pricing_calculator.py`](file:///D:/WhatsApp_Bridge_Concept/engines/pricing_calculator.py#L142) بدل [`config/settings.json`](file:///D:/WhatsApp_Bridge_Concept/config/settings.json).

- **`P2` — تحصين `backfill_organizer.py` و`gan_trainer.py`:**
  - في [`backfill_organizer.py`](file:///D:/WhatsApp_Bridge_Concept/engines/backfill_organizer.py#L206-L275): استبدال `NOT LIKE '%"status"%"done"%'` بـ `COALESCE(json_extract(m.ai_organized_json, '$.status'), '') != 'done'` + فحص `isinstance(meta, dict)`.
  - في [`gan_trainer.py`](file:///D:/WhatsApp_Bridge_Concept/engines/gan_trainer.py#L152-L186): توحيد `1,000` مقابل `1000` و`٩٥٠` مقابل `950` في `_replies_agree`، واستخدام `_safe_fts_query` قبل استدعاء `search_memory_fts`.

---

### ⚪ ثالثاً: إنذارات غلط أو مبالغ فيها في باقي التقارير (تجاهلها)
- **اسم `GROUNDED_PRICING_JSON`:** مش كسر؛ الكود فعلاً بيحقن التسعير جوه برومبت الـ LLM في [`simulator.py`](file:///D:/WhatsApp_Bridge_Concept/telegram_bot/simulator.py#L459-L513) بس باسم `pricing_hint`.
- **مطالب حذف الهواتف التاريخية / ربط لوجن التاجر / رفع الصور:** التلاتة عكس قراراتك المعلنة في `DEC-025` — الصور مؤجلة، و[`order_ops.py`](file:///D:/WhatsApp_Bridge_Concept/engines/order_ops.py) هيفضل معزول لحد ما تدخل السوق.
- **عدد الأدوات (`41` vs `48`):** الكتالوج المعتمد وصل لـ `48` أداة في `7bc97e1`، ورقم `41` ده سطر قديم في ملخص تاريخي.

---

### 🧰 رابعاً: أحسن أدوات ومميزات مقترحة من التقارير (بلا `Whisper` وبلا `PyTorch`)
لو وافقت، ممكن نضيف دول لكتالوج الأدوات (`target`) والـ Backlog في `DEC-026`:
- **`qdrant/fastembed`:** مولّد Embeddings خفيف على `onnxruntime` (من غير `PyTorch`) يكمل `sqlite-vec` لبحث هجين دقيق بالعامية المصرية.
- **`rapidfuzz/RapidFuzz` و`linuxscout/pyarabic`:** لتوحيد الهمزات والأرقام الهندية والتغلب على الأخطاء الإملائية وأسماء العملاء.
- **`simonw/sqlite-utils` و`duckdb/duckdb`:** لتطهير استعلامات `FTS5` وتحليل الشاردات المضغوطة `.jsonl.gz` في ثانية من غير تحميل `pipeline.db`.
- **`jd/tenacity` و`567-labs/instructor`:** لتوحيد الـ Retry في الواجهات + حسم **`ARB-Q3`** (حكم حتمي يقارن رد `Doko` و`Shelby` بالأرقام والاتجاه والهوية ويرجعهم في جولة تصحيح واحدة).
- **تريكات تسريع ذكية للمرحلة الجاية (`Quick Wins`):**
  - تخطي طلبات الـ HTTP (`Zero-Net Short-Circuit`) للشاتات القصيرة/السلام اليتيم في `backfill_organizer.py`.
  - إضافة `PRAGMA mmap_size` للقراءة السريعة من `msgstore.db`.
  - كاش `SHA-256` للفويسات المكررة في `voice_transcriber` عشان الفويس المتكرر ميتبعتش لـ `Gemini` مرتين.
  - تشغيل معالجة رسائل التليجرام في `smart_sales_bot.py` على `ThreadPoolExecutor(max_workers=4)` باستخدام `_get_user_lock` الموجود عشان عميل بفويس طويل ميعطّلش باقي العملاء.
  - أمر للمالك زي `/whois <phone_or_id>` يجيب كارت تلخيصي فوري للعميل من `File 2` والهوية والـ `FTS5`.

---

### ❓ نقطة واحدة محتاجة قرارك قبل التنفيذ:
في [`config/settings.json`](file:///D:/WhatsApp_Bridge_Concept/config/settings.json#L182-L193) مكتوب `"allow_public_business_prices": true`، لكن دالة [`active_public_rules`](file:///D:/WhatsApp_Bridge_Concept/guards/public_repo_sanitizer.py#L186-L205) + اختبار قديم في [`test_public_redaction_policy.py`](file:///D:/WhatsApp_Bridge_Concept/tests/test_public_redaction_policy.py#L18-L46) لسه بيطمسوا أسعار الجنيه داخل ملفات أرشيف الواتساب القديم **`archive/transcripts/*.md`** (بينما شاردات الأرشيف والبوت الحي ظاهرين `Public`).

تحب نعمل إيه في **`DEC-026`**؟
1. **الخيار (أ) — الموصى به للتوحيد:** نفعل `allow_public_business_prices: true` برمجياً فتفضل أسعار الجنيه ظاهرة `Public` في `archive/transcripts/*.md` كمان (زي الشاردات والجدول الحي، ونحدّث اختبار `DEC-013`، مع استمرار طمس الرقم القومي والتوكنز بصرامة `100%`).
2. **الخيار (ب):** نسيب أسعار الأرشيف النصي القديم مطموسة زي ما هي ونعدّل علامة الإعدادات عشان متبقاش متعارضة.

قولي **اختار `(أ)` ولا `(ب)`** (وإذا عايز نضيف الأدوات المقترحة للكتالوج والـ Quick Wins بالمرة)، واكتبلي **`نفّذ`** وأنا أبدأ في **`DEC-026`** فوراً 💪

---
