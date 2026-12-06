# FABLE 5.2 — Sprint 9A: مراجعة شاملة للنظام والقوالب والـ 5,286 محادثة

- التاريخ: `2026-12-06` · الموديل: `infinall/claude-fable-5-2#max` · الجولة `#82` · الـ commit: `4ac2cb7` · `160 passed, 0 skipped`
- النطاق: قراءة فقط (`mode=ro`) · المخرج الوحيد: هذا الملف · ممنوع تعديل أي كود.
- مفتاح الثقة: ✅ رقم مباشر من DB/AST · ⚠️ استنتاج بدليل جزئي · 🔴 ثغرة حقيقية · 🟧 تحذير · 🟨 ملاحظة

## 0. ملاحظات صدق الفحص
- ⚠️ محاولتا `shell` الأوليان فشلتا بأخطاء اقتباس PowerShell قبل أي قراءة؛ الاستعلامان الفعليان نجحا بخرج `30` و`15` سطراً، ثم تمريرة تحقق ثالثة `15` سطراً.
- ⚠️ تمريرة التحقق صححت `4` بنود كانت موروثة من تدقيق `#80`: `identity_index.db` صار `61,440` بايت، `temporal_facts=678`، وسم `organizer_fallback` موجود، ومفاتيح schema `1.1` موجودة في الكود. البنود أدناه محدثة.

## 1. أرقام الـ 5,286 محادثة (مباشر من `state/pipeline.db`)

- ✅ `chat_memories=5,286` كل `seq_num/chat_row_id/canonical_jid` مميز، صفر يتيم.
- ✅ `queue_chats=21,159`: `text_queue/complete=16,837` · `text_queue/empty_closed=640` · `media_queue/complete=36` · `media_queue/pending=3,646`.
- ✅ `ai_organized_json`: صالح `5,284` · فارغ `2` (seq=1,82) · فاسد `0`.
- ✅ المزودون: `shelby=4,273 (80.9%)` · `doko=1,011 (19.1%)` · `status=done` كلهم.
- ✅ `organized_sections` ممتلئ `5,284/5,284 = 100%` · إجمالي النقاط `35,936`.
- ✅ `faq_cues` ممتلئ `5,149/5,284 = 97.45%` · إجمالي `28,982` cue فريدة `18,977`.
- ✅ `suggested_terms` ممتلئ `5,211/5,284 = 98.62%` · إجمالي `59,527` مصطلح فريد `3,867`.
- ✅ `reply_audit` ممتلئ `5,242/5,284 = 99.21%` · فريد `5,227` = تقريباً كل محادثة تقييم منفصل.
- ✅ `supplier_cues` ممتلئ `3,843/5,284 = 72.73%` · إجمالي `17,643`.
- 🟧 `supplier_cues` فارغ في `27.27%` (1,441 سجل) — جزء منها محادثات عملاء بحتة لا موردين فيها.
- ⚠️ `21 pending_mem`: كلها `media_queue/pending` بمحادثات حية (أكبرها seq=68 `raw=3,529`).
- 🔴 `EMPTY_JSON seq=1` (media/pending `raw=2`) و`seq=82` (media/pending `raw=1,003`) — `ai_organized_json` فارغ.
- 🔴 `TRANSCRIPTS files=5,262` مقابل `memories=5,286` → فرق `24` سجل مفقود الملف:
  - `1` pending (seq=1 مفهوم) · `23 complete` بدون ملف `.md` في `archive/transcripts/`.
  - أسماء مفقودة عيّنة: seq=11,33,34,87,88,270,352,634,1177,1372 وغيرها.
  - صفر ملف زائد في `archive/transcripts/` (لا يوجد عكس).
- 🟧 `42` سجل `PLAIN_SIG`: `role_guess=general` + `organized_sections` موجود لكن `faq_cues=[] + reply_audit='' + suggested_terms=[] + supplier_cues=[]`.
  - عيّنة: seq=649,867,911,956,979,1221,1516… — محادثات خالية من محتوى تجاري قابل للاستخلاص.
- ✅ `HOLLOW` (بلا sections + بلا faq + بلا audit): `0` — لا توجد ذاكرة فارغة كلياً.

## 2. توزيع `role_guess` وأفضل الأنماط المستخرجة

- ✅ `customer_seller=3,652 (69.1%)` — البائعون هم الأغلبية الساحقة.
- ✅ `customer_target=971 (18.4%)` — مشترون محتملون.
- 🟧 `general=251 (4.75%)` + `merchant_wa=251 (4.75%)` — قد يوجد تداخل في التصنيف.
- ✅ `supplier_external=113` · `group_traders=39` · `account_security=7`.
- ✅ TOP FAQ (تكرار حقيقي من `faq_cues` المستخرجة عبر الـ AI):
  - «هل الماركت مفتوح؟» `846` تكرار — الأعلى بفارق كبير.
  - «مواعيد العمل والرد على الرسائل؟» `197+99 = 296`.
  - «سعر المليون كام؟» / «سعر المليون كوينز كام؟» `95+92 = 187` — سؤالان متطابقان غير مدمجين.
  - «المنصات المدعومة؟» `94` · «السحب فوري؟» `92` · «الحد الأدنى للبيع؟» `81`.
  - كلمة `كوينز` في `faq_cues`: `5,672` ظهور · `سعر` `4,459` · `حساب` `2,769` · `تحويل` `1,431`.
- ✅ TOP TERMS (من `suggested_terms` AI): `Coins 3,656` · `PC 2,898` · `Xbox 2,385` · `FC 26 1,672` · `PS5 1,610` · `Minimum Quantity 1,601` · `Console 1,344` · `FC 25 1,135` · `Sniping 987` · `Instant Transfer 922`.
- 🟧 TOP AUDIT pattern: أعلى `5` سجلات متكررة هي «مفيش رد من صاحب الحساب في المقتطف» — نص قالبي لمحادثات غياب الرد وليس تحليلاً حقيقياً.
- ✅ AUDIT_KW: «تحسين» `2,756` · «واضح» `2,875` — نصف التقييمات تطلب تحسيناً ونصفها يصف الرد بالوضوح.
- ✅ AUDIT_KW «آلي» `626` — ربع الردود المقيَّمة وُصفت بأنها ردود تلقائية لا بيعية مباشرة.
- 🟧 AUDIT_KW «مختصر» `794` — ثغرة في عمق الردود تحتاج تدريب في Sprint 9B.

## 3. تقييم `archive/knowledge/*.json` والربط الحي

- ✅ `smart_qa_playbook.json` (22KB): مرتبط بـ `simulator.py + bot_brain_builder.py + context_intent_brain.py` — الملف الأكثر حيوية · `10 intents` كلها موجودة في `simulator.py` بلا فجوة.
- ✅ `zizo_persona_style.json` (7KB): مرتبط بـ `simulator.py + bot_brain_builder.py + context_intent_brain.py + run_evals.py`.
- ✅ `faq_patterns.json` (2KB): مرتبط بـ `bot_brain_builder + knowledge_miner + menu_catalog`.
- ✅ `owner_reply_audit.json` (1.4KB): مرتبط بـ `bot_brain_builder + context_intent_brain + knowledge_miner + prompts_pack`.
- ✅ `pricing_history.json` (1.9KB): مرتبط بـ `context_intent_brain + knowledge_miner + menu_catalog + prompts_pack`.
- ✅ `business_menu_schema.json` (9.5KB): يصل لـ `simulator.py` عبر `menu_catalog.py` — غير مهجور.
- ✅ `entity_memories.json` (107KB — الأكبر): `context_intent_brain + entity_memory` — حي.
- 🟧 `vision_patterns.json` (4.4KB): مرجع واحد فقط (`bot_brain_builder`) — لا يصل `simulator.py` مباشرة.
- 🟧 `loop_insights.json` (623B): مرجع واحد (`bot_brain_builder`) · `auto_added_glossary_terms=0` — الحلقة لم تضف مصطلحاً واحداً للقاموس.
- 🟧 `session_context_schema.json` (646B): مرجعان فقط — schema stub لم يُكتمل.
- 🟧 `learned_skills.json` (4.6KB): `entity_memory + integrity_guard` فقط — ليس في Bot الحي.
- ✅ `PB ai_discovered_faq_cues=15` · `ai_reply_audits=12` · `faq_top=6` · تحديث `2026-12-06T02:29`.

## 4. البروفايلات الذكية (`archive/profiles/smart/`)

- ✅ `100` ملف · كلها `schema_version=1.0` · JSON صالح.
- 🔴 تغطية `100/5,265 = 1.9%` فقط — البروفايل غير ممتد للقاعدة الكاملة.
- ✅ المفاتيح الموجودة: `role_classification, platforms, payment_methods, governorate, phones, emails`.
- 🟧 الكود في `profile_dual_store.py` يدعم schema `1.1` (`game_accounts` 17 مرجعاً · `linked_friends` 12 · `linked_suppliers` 12 · `preferred_tone` 22)، لكن الـ `100` ملف على القرص ما زالت `1.0` بلا هذه المفاتيح — لم تُعد التوليد.
- ✅ `state/identity_index.db` = `61,440` بايت · جدول `profile_identities=210` (كان `0` في `#80`) · 🟧 `210/5,286 = 4%` تغطية فقط.
- ✅ `temporal_facts=678` · `temporal_fact_events=678` في `pipeline.db` (كان `0` في `#80`) · 🟧 `678/5,284 = 12.8%` من المنظم فقط.
- 🔴 الكاتب الزمني في `pipeline_orchestrator.py:674-677` ينتهي بـ `except Exception: pass` — أي فشل في كتابة حقيقة يُبتلع صامتاً، وهذا مرشح مباشر لتفسير التغطية `12.8%`.
- ✅ `state/live_profiles/` غير موجود على القرص (`0` ملف) — متسق مع `.gitignore` ولا تسريب.

## 5. فحص AST للكود الحي (`engines/ + guards/ + telegram_bot/`)

- ✅ `47` موديول · `314` دالة رئيسية · `UNUSED_IMPORTS=0` — لا imports زائدة.
- 🟨 دالة ميتة كاملة: `puzzle_contracts.py:contracts_json_schema` (line 248) — صفر استخدام في أي مكان.
- 🟧 `14` دالة `TEST_ONLY` (تُستدعى من الاختبارات فقط دون ربط حي):
  - `chat_organizer.py:audit_organized_memories` — أداة تدقيق جاهزة غير مُتاحة من `cli.py`.
  - `profile_dual_store.py:sync_temporal_facts_from_memories` — تُنقل البيانات للطبقة الزمنية لكنها غير مشغّلة.
  - `profile_dual_store.py:compare_profiles + attempt_mutate_raw_profile`.
  - `gan_trainer.py:run_gan_self_play_session` — الحلقة التكرارية الكاملة غير مشغّلة.
  - `order_ops.py` (4 دوال) · `dossier_sync.py:upsert_dossier` · `entity_memory.py` (2 دوال).
- 🔴 `EXCEPT_PASS=19` (استثناء صامت بـ `pass`):
  - `archive_packer.py:130,135,139` · `backfill_organizer.py:1069,1078` · `net_meter.py:108,134,151,313`.
  - `pipeline_orchestrator.py:677` · `profile_dual_store.py:1162` · `persona_guard.py:305` · `pricing_jump_guard.py:175`.
- 🟧 `EXCEPT_CONTINUE_OR_RETURN=11`: `backfill_organizer.py:849` · `bot_brain_builder.py:264` · `context_intent_brain.py:128` · `gan_trainer.py:286` · `loop_reviewer.py:56,79,84` · `memory_compactor.py:66`.

## 6. تقييم القوالب الحالية vs الأفضل في السوق

- ✅ قالب `chat_organizer.py` (7 حقول) أقوى من معظم بدائل المفتوحة؛ يستخرج role+platforms+faq+audit+terms+supplier+sections في مرور واحد.
- 🔴 نقص: القالب يقص المحادثات فوق 60 رسالة عند `0.14%` فقط من المحتوى (مثال seq=38: 60 من 41,726 رسالة).
- 🔴 نقص: `10,000` حرف حد الملخص الخام يغطي `55%` بداية + `40%` نهاية فقط — الوسط غائب.
- ✅ وسم `organizer_fallback` موجود في `chat_organizer.py:223,245,276` ويُعدّ في `audit_organized_memories` (`:335,385`) — فجوة `#80` مغلقة.
- ⚠️ الـ `42` حالة PLAIN_SIG لم تُقارن بالوسم في هذا الفحص؛ إن كانت `organizer_fallback=false` فهي محادثات فارغة تجارياً وليست فشل تنظيم.
- 🟧 `business_menu_schema.json` يحوي `4 faq_entries` فقط مقابل `18,977` cue فريدة من DB — الجسر بين الاثنين ضعيف.
- 🟧 `smart_qa_playbook.json`: `15 ai_discovered_faq_cues` فقط مقابل `28,982` إجمالي — الفلتر `compacted_count >= 4 LIMIT 120` يحذف أغلب الثروة.
- 🟧 «هل الماركت مفتوح؟» `846` ضربة بلا رد قالبي مؤتمت في `business_menu_schema.json`.
- 🟧 `Coins` (generic) `3,656` ظهور — يحتاج normalization إلى `FC Coins / FC 26 Coins`.
- 🟨 «سعر المليون كام» و«سعر المليون كوينز كام» سؤالان متطابقان — dedup في `faq_patterns.json` يوفر ضوضاء.

## 7. قائمة الفجوات الحقيقية (P0 / P1 / P2) لـ Sprint 9B

- 🔴 P0-1: `23` ذاكرة `complete` بلا ملف `.md` في `archive/transcripts/` — يجب إعادة توليدها من `ai_organized_json`.
- 🔴 P0-2: `seq=1` و`seq=82` فارغا `ai_organized_json` وهما `media_queue/pending` — يلزم إعادة تنظيم.
- 🔴 P0-3: `pipeline_orchestrator.py:677` يبتلع فشل كتابة `temporal_facts` بـ `pass`؛ و`pricing_jump_guard.py:175` يبتلع فشل تحميل الأسعار المسموحة — كلاهما في مسار الإنتاج والتسعير.
- 🔴 P1-1: `temporal_facts=678/5,284` فقط — `sync_temporal_facts_from_memories` بلا مرجع في `cli.py` (`0`)، فلا طريقة يدوية لإكمال الـ `87%` الباقية.
- 🔴 P1-2: البروفايلات `100/5,265 = 1.9%` وكلها schema `1.0` على القرص رغم دعم `1.1` في الكود؛ و`identity_index` يغطي `210` فقط. لا أمر CLI لـ `upsert_smart_profile` أو إعادة بناء الفهرس (`0` مراجع).
- 🔴 P1-3: `audit_organized_memories` بلا مرجع في `cli.py` (`0`) — لا يستطيع زيزو تشغيل تدقيق جودة التنظيم يدوياً.
- 🟧 P1-4: «هل الماركت مفتوح؟» `846` ضربة بلا إجابة أوتوماتيكية — أعلى سؤال بلا تغطية في `business_menu_schema`.
- 🟧 P1-5: `faq_cues LIMIT 15` في `bot_brain_builder` يستخرج `0.05%` من الثروة — رفعه إلى `50` وإضافة dedup clustering.
- 🟨 P1-6 (مخفض): مقارنة الـ `42 PLAIN_SIG` بوسم `organizer_fallback` داخل `audit_organized_memories` وطباعة قائمتها؛ الوسم نفسه موجود بالفعل.
- 🟧 P1-7: `21 pending memories` كلها `media_queue` — لا تُنظَّم حتى تُعالَج الميديا؛ يلزم قرار المالك: هل تُنظَّم بالنص المتاح الآن؟
- 🟧 P1-8: `EXCEPT_PASS` في `backfill_organizer.py + net_meter.py + archive_packer.py` (16 موقعاً) — تحويلها لـ `log warning` بحد أدنى.
- 🟨 P2-1: دمج `«سعر المليون كام»` + `«سعر المليون كوينز كام»` وما يشابههما في `faq_patterns.json` بـ canonical clustering.
- 🟨 P2-2: `loop_insights.json:auto_added_glossary_terms=0` — الحلقة لم تضف مصطلحاً؛ ربط `knowledge_miner` بـ `glossary.json`.
- 🟨 P2-3: `vision_patterns.json` غير موجود في `simulator.py` — محادثات الصور تمر بدون سياق vision مسبق.
- 🟨 P2-4: `puzzle_contracts.py:contracts_json_schema` دالة ميتة — يمكن حذفها بأمان في Sprint 9B.
- 🟨 P2-5: `merchant_wa=251` = `general=251` بالضبط — احتمال تداخل في الـ prompt أو fallback يُصنِّف كليهما برقم متساوٍ.

## 8. ترتيب Sprint 9B المقترح

- الخطوة 1: إعادة توليد `23` ملف `.md` ناقص من `ai_organized_json` المحفوظ (بلا استدعاء مزود).
- الخطوة 2: ربط `audit_organized_memories` و`sync_temporal_facts_from_memories` بأوامر `cli.py` (`audit-org` / `sync-temporal`).
- الخطوة 3: تحويل `pipeline_orchestrator.py:677` و`pricing_jump_guard.py:175` إلى `log.warning` ثم إعادة تشغيل المزامنة الزمنية لرفع `678` نحو `5,284`.
- الخطوة 4: إعادة توليد الـ `100` بروفايل بـ schema `1.1` وتوسيع `identity_index` من `210` إلى كل المحادثات.
- الخطوة 5: إضافة «هل الماركت مفتوح» + ساعات العمل + الحد الأدنى لـ `business_menu_schema.json` كـ `faq_entries`.
- الخطوة 6: رفع `faq_cues LIMIT` إلى `50` + dedup clustering في `bot_brain_builder`.
- DoD: `>= 160` اختبار لم يُكسر + `temporal_facts >= 5,000` + `profile_identities >= 5,000` + `audit-org` يعمل من CLI + `0` ملف transcript ناقص + `0` JSON فارغ.
