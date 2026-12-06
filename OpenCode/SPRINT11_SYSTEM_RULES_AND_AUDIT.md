# Sprint 11 — System Rules v1 + مراجعة معمارية وفنية عميقة

> **النطاق:** مراجعة قراءة فقط للكود والملفات الحالية، مع كتابة هذا التقرير كأثر التسليم الوحيد.
> **التاريخ:** 2026-12-06
> **المراجع المفحوصة فعلياً:** `config/settings.json`, `engines/menu_catalog.py`, `engines/deal_flow.py`, `engines/order_ops.py`, `engines/bot_brain_builder.py`, `telegram_bot/simulator.py`, `engines/profile_dual_store.py`, `engines/drive_media_bundle.py`, `scripts/colab_transcribe_drive.py`, `engines/infinite_worker.py`, `guards/integrity_guard.py`, ملفات `tests/`, وملفات الدخول `AGENTS.md`, `OpenCode/INDEX.md`, `NEW_CHAT_HANDOFF.md`.

---

## 1. الخلاصة التنفيذية بدون مجاملة

- المشروع ناضج وفيه حوكمة قوية بالفعل، لكن Sprint 11 محتاج يقفل فجوة مهمة: **القواعد المعمارية لسه موثقة أكثر مما هي مفروضة فيزيائياً**.
- أكبر خطر حقيقي حالياً هو **تشتت مصدر الحقيقة** بين `config/settings.json` والكود:
  - وسائل الدفع مكررة ومتعارضة: `USDT` في `settings.json` مقابل `Binance USDT` في `menu_catalog.py`.
  - مراحل الصفقة مكررة بين `settings.json` و`deal_flow.py` و`menu_catalog.py`.
  - مدى الكمية `50K -> 50M` مكرر في أكثر من مكان.
- يوجد Bug منطقي حقيقي في `deal_flow.py`: رسالة بيانات الحساب بعد تأكيد سابق أو وجود طلب مفتوح ممكن تفضل في `Stage 3` لأن شرط التأكيد الحالي يسبق شرط `account_payload_seen`، ولأن فحص الطلب المفتوح لا يحدث إلا بعد `stage >= 4`.
- `telegram_bot/simulator.py` يحقن `payment_method` من البروفايل القديم تلقائياً، وهذا يتعارض مع فلسفة `deal_flow.py` نفسها التي تقول إن الذاكرة لازم تظهر كاقتراح فقط: `زي المرة اللي فاتت ...؟`.
- `profile_dual_store.py` ينظف بعض ضوضاء الربط، لكنه لا يمنع عبارات وصفية عامة مثل `بيعلنوا عن خدمات FC`، ولا يحدث `updated_at` عند `--upgrade-tracked` رغم تغيير محتوى البروفايل.
- مسار Drive/Colab جيد كبداية للصوت، لكنه ليس جاهزاً بالكامل للتوسع للصور بدون Adapter واضح؛ فيه مخاطر إعادة المحاولة، الكتابة غير الذرية، وملفات JSON جزئية أو فاشلة تمنع إعادة التشغيل.
- `integrity_guard.py` قوي في الأسرار والمنع العام، لكنه لا يفحص حالياً وجود `System Rules v1` ولا يفرض `DRY / Config-Driven` ولا يكشف تعارضات الثوابت بين الإعدادات والكود.

---

## 2. System Rules v1 المقترحة لوضعها في أول الملفات الثلاثة

النص التالي هو المقترح كقاعدة عليا يتم وضعها حرفياً في بداية:

- `AGENTS.md`
- `OpenCode/INDEX.md`
- `NEW_CHAT_HANDOFF.md`

### System Rules v1 — قاعدة التأسيس العليا

```md
<!-- SYSTEM_RULES_V1_START -->
## 🧱 System Rules v1 — القاعدة التأسيسية العليا للمشروع

هذه القواعد أعلى من أي تعليمات تشغيل يومية، وتُفرض بالكود والاختبارات والحراس، وليس بالتوثيق فقط.

1. **Config-Driven أولاً:** أي قيمة قابلة للتغيير أو التوسع يجب أن تأتي من `config/settings.json` أو ملف إعدادات موثق، وليس من ثابت صلب داخل الكود.
2. **Zero Hardcoding:** ممنوع تكرار وسائل الدفع، مراحل الصفقة، المسارات، حدود الكميات، أسماء الأدوار، مزودي التشغيل، حالات الطوابير، أو سياسات الحراسة داخل أكثر من ملف بدون مصدر حقيقة واحد.
3. **DRY بصرامة:** عند ظهور نفس القائمة أو الخريطة أو السياسة في ملفين، يتم استخراجها إلى Helper أو Config Loader واحد، ويضاف اختبار يمنع تكرارها مستقبلاً.
4. **البساطة قبل الذكاء الزائد:** أي حل جديد يجب أن يكون أسهل في الفهم والتشغيل من المشكلة الأصلية. لا نضيف طبقة جديدة إلا لو أزالت تكراراً أو منعت خطأ حقيقياً.
5. **مرونة عالية بدون فوضى:** التوسع مطلوب، لكن كل توسع يتم عبر مفاتيح إعدادات وأنواع بيانات واضحة، وليس عبر `if/else` متناثرة.
6. **سهولة الصيانة:** كل مسار حرج يجب أن يكون له اسم واضح، اختبار واحد على الأقل، ورسالة خطأ تفهمها النسخة القادمة من الوكيل أو المالك.
7. **القابلية للتوسع:** أي مسار خاص بالصوت يجب تصميمه ليستوعب الصور لاحقاً عبر `media_type` وAdapter، لا عبر نسخ دوال الصوت وتغيير أسماء فقط.
8. **الحوكمة فيزيائياً:** أي قاعدة مذكورة هنا يجب أن يكون لها Guard أو Test أو CLI verify يكشف كسرها تلقائياً.
9. **Pre-Mortem دائم:** قبل تثبيت أي تعديل، اسأل: ماذا يحدث عند انقطاع الكهرباء؟ تكرار التشغيل؟ ملف ناقص؟ كوتة مزود خلصت؟ رسالة قديمة؟ عميل غيّر رأيه؟
10. **الاحترافية العملية:** لا نكسر توافق الاختبارات الحالية إلا بقرار موثق. عند إزالة سلوك قديم، نضيف انتقال آمن واختبار يثبت السبب.
11. **لا تخمين في بيانات البيزنس:** الأسعار، وسائل الدفع، حالة الماركت، وأي قرار تجاري حي يجب أن يأتي من المصدر المعتمد أو يتحول لسؤال مالك.
12. **أمان GitHub العام:** الأسرار، مفاتيح API، بيانات التشغيل الحية، ملفات العملاء الحية، وطوابير HITL لا تدخل الريبو العام أبداً، والحارس يكشف ذلك قبل أي Push.
13. **كل Bug له قفل:** أي Bug يتكشف في مراجعة أو إنتاج يجب أن يتحول لاختبار Regression قبل اعتباره مقفولاً.
14. **تنبيهات استباقية:** أي عامل طويل التشغيل يكتب Heartbeat واضح، آخر خطأ، آخر عنصر تمت معالجته، وسبب التوقف أو الانتظار.
15. **تريكات التسريع المشروعة:** استخدم الفهارس، التجزئة، الاستئناف، البصمات، والكتابة الذرية لتسريع التشغيل بدون التضحية بصحة البيانات.

**قاعدة التنفيذ:** إذا تعارضت سرعة الإنجاز مع هذه القواعد، تكسب هذه القواعد. وإذا احتجنا استثناء، يوثق في `DECISIONS_HISTORY.md` مع سبب وانتهاء صلاحية.
<!-- SYSTEM_RULES_V1_END -->
```

---

## 3. حالة الملفات الثلاثة المطلوب وضع القاعدة في أولها

- `AGENTS.md`:
  - لا يحتوي حالياً على `System Rules v1`.
  - يبدأ مباشرة بعنوان الدليل المرجعي الشامل.
  - المطلوب: وضع البلوك المقترح فوق أول عنوان.

- `OpenCode/INDEX.md`:
  - لا يحتوي حالياً على `System Rules v1`.
  - يبدأ بعنوان مركز التعاون والرقابة.
  - المطلوب: وضع البلوك المقترح فوق أول عنوان.

- `NEW_CHAT_HANDOFF.md`:
  - لا يحتوي حالياً على `System Rules v1`.
  - يبدأ ببطاقة التسليم.
  - المطلوب: وضع البلوك المقترح فوق أول عنوان.

- الحارس المقترح:
  - دالة داخل `guards/integrity_guard.py` باسم مثل `_check_system_rules_v1_present`.
  - تفحص وجود `SYSTEM_RULES_V1_START` و`SYSTEM_RULES_V1_END` في الملفات الثلاثة.
  - تفشل لو البلوك ناقص أو ليس في أول الملف قبل أول Heading.

- اختبار مقترح:
  - `tests/test_system_rules_v1_guard.py`
  - يفحص أن `validate_project()` يفشل عند حذف البلوك في نسخة Temp، وينجح عند وجوده.

---

## 4. فحص `settings.json` مقابل `menu_catalog.py` و`deal_flow.py` و`bot_brain_builder.py`

### 4.1 عيب حقيقي: وسائل الدفع لها أكثر من اسم ومصدر

- في `config/settings.json`، `order_flow.payment_channels` تحتوي:
  - `InstaPay`
  - `Vodafone Cash`
  - `Etisalat Cash`
  - `Orange Cash`
  - `WE Pay`
  - `Telda`
  - `تحويل بنكي`
  - `USDT`

- في `engines/menu_catalog.py`، `DEFAULT_PAYMENT_CHANNELS` يحتوي نفس القائمة تقريباً لكن بفرق مهم:
  - يستخدم `Binance USDT` بدل `USDT`.

- في `telegram_bot/simulator.py` توجد خريطة إضافية تربط `USDT`, `Binance USDT`, و`Binance / USDT` إلى `binance_usdt`.

- في `engines/profile_dual_store.py` يوجد اسم رابع داخل `_PAYMENT_HINTS`:
  - `Binance / USDT`

- الخطر:
  - نفس وسيلة الدفع ممكن تظهر للعميل بثلاث صيغ.
  - استخراج الـ Slot قد يعطي قيمة لا تطابق القائمة المعتمدة.
  - الاختبارات ممكن تعدي لأن كل ملف متسامح محلياً، لكن النظام ككل يكوّن ذاكرة غير موحدة.

- الحل:
  - جعل `settings.json` هو مصدر الحقيقة الوحيد.
  - إضافة `canonical_name` و`aliases` داخل الإعدادات، مثال:
    - `canonical: Binance USDT`
    - `aliases: [USDT, Binance / USDT, باينانس, كريبتو]`
  - كل الملفات تستخدم Helper واحد مثل `load_payment_channels(settings)` و`normalize_payment_method(value, settings)`.

### 4.2 عيب حقيقي: مراحل الصفقة مكررة

- `config/settings.json` يحتوي `order_flow.stages` كقائمة:
  - `discovery`
  - `execution_terms`
  - `pricing_confirmation`
  - `account_intake`
  - `execution_followup`

- `engines/deal_flow.py` يحتوي `ORDER_FLOW_STAGES` كثابت صلب بنفس المعنى.

- `engines/menu_catalog.py` يحتوي `DEFAULT_DEAL_STAGES` بنفس المراحل.

- الخطر:
  - تعديل اسم مرحلة في الإعدادات لن يغير FSM الحقيقي.
  - أي مرحلة جديدة في Sprint لاحق ستتطلب تعديل 3 أماكن.
  - الحارس لن يكتشف الاختلاف حالياً.

- الحل:
  - تحويل `ORDER_FLOW_STAGES` إلى Loader من `settings.order_flow.stages`.
  - ترك Fallback داخلي للاختبارات المعزولة فقط، مع Guard يضمن تطابقه مع الإعدادات.

### 4.3 عيب حقيقي: مدى الكمية `50K -> 50M` مكرر

- `settings.json` يحتوي `order_flow.amount_range`.
- `menu_catalog.py` يحتوي `DEFAULT_AMOUNT_RANGE`.
- `bot_brain_builder.py` يستخدم `DEFAULT_AMOUNT_RANGE` في النصوص.

- الخطر:
  - تغيير حد الكمية في الإعدادات لا ينعكس بالضرورة في الردود أو كتالوج المنيو.

- الحل:
  - `menu_catalog.py` يبني كتالوجه من `settings.order_flow.amount_range`.
  - `bot_brain_builder.py` لا يستورد Constant ثابت، بل يستقبل `order_flow_config` أثناء البناء.

### 4.4 عيب مهم: `persona_guard` غير موجود كقسم واضح في `settings.json`

- البحث المباشر عن المفتاح `"persona_guard"` لم يجد أي تطابق داخل `config/settings.json`.
- في الكود، `menu_catalog.py` و`profile_dual_store.py` يستخدمان `persona_config(settings)` من `guards/persona_guard.py`.

- الخطر:
  - إعدادات الهوية التجارية موزعة أو ضمنية.
  - من الصعب على وكيل جديد معرفة أين يغير هوية المتحدث أو قواعد المنع.

- الحل:
  - إضافة قسم صريح في `settings.json` باسم `persona_guard` أو تثبيت الاسم الفعلي المستخدم حالياً وتوثيقه.
  - إضافة Guard يمنع غياب المفاتيح الأساسية مثل `store_name`, `handle`, `forbidden_self_names`, `required_voice_role` لو كانت معتمدة من `persona_config`.

### 4.5 ملاحظة على `paths`

- `config/settings.json` يحتوي مسارات مهمة مثل:
  - `worker_status_json` عند `state/worker_status.json`.
  - `dual_profiles_dir` عند `archive/profiles`.
  - `live_profiles_dir` عند `state/live_profiles`.
  - `order_ops_db` عند `state/order_ops.db`.

- `engines/order_ops.py` يستخدم `resolve_cfg_path` لو `order_ops_db` موجود، لكنه يحتفظ بـ fallback صلب إلى `state/order_ops.db`.

- التقييم:
  - الـ fallback مقبول للاختبارات النظيفة، لكن لازم يكون موثق كـ fallback وليس مصدر حقيقة.
  - الحارس يجب أن يفشل لو `order_ops_db` اختفى من `settings.json` في بيئة الإنتاج.

---

## 5. فحص `deal_flow.py` + `order_ops.py` + `telegram_bot/simulator.py`

### 5.1 Bug حقيقي: بيانات الحساب بعد تأكيد سابق لا تتقدم تلقائياً إلى Stage 4

- في `engines/deal_flow.py`، ترتيب المنطق داخل `deal_stage_for_slots` هو:
  - لو Slots ناقصة: Stage 1 أو Stage 2.
  - لو لا يوجد تأكيد صريح في الرسالة الحالية: Stage 3.
  - بعدها فقط يفحص `account_payload_seen` ليعيد Stage 4.

- المشكلة:
  - لو العميل أكد الطلب في جولة سابقة، ثم أرسل رسالة جديدة مثل:
    - `ahmed@gmail.com باسورد pass123`
  - الرسالة الجديدة لا تحتوي `تمام` أو `ننفذ`.
  - `confirmed` الحالي يصبح False.
  - الدالة ترجع Stage 3 قبل أن تستفيد من `account_payload_seen`.

- المشكلة الثانية:
  - `get_active_customer_order()` لا يتم استدعاؤه إلا داخل كتلة `if writes_enabled and stage["stage"] >= 4`.
  - يعني لو فيه طلب مفتوح فعلاً، لكن Stage الحالية رجعت 3، الكود لن يرى الطلب المفتوح أصلاً.

- النتيجة:
  - سؤال زيزو صحيح: هذا المسار ممكن يرجع لورا لـ Stage 3 بدل ما يكمل Stage 4.

- الإصلاح المقترح:
  - قبل حساب Stage أو داخل `deal_stage_for_slots`، أدخل مفهوم `already_confirmed`:
    - True لو يوجد active order.
    - True لو آخر حالة محفوظة للعميل بعد pricing confirmation.
    - True لو الرسالة الحالية تحتوي Payload حساب واضح مع كل Slots المطلوبة.
  - ترتيب القرار الأفضل:
    - إذا Slots الأساسية ناقصة: لا تتخطى.
    - إذا `account_payload_seen` ومعه طلب مفتوح أو تأكيد سابق: Stage 4.
    - إذا `account_payload_seen` وكل شروط الطلب مكتملة حتى بدون كلمة `تمام`: Stage 4 مع Action يطلب تأكيد سريع لو السياسة تتطلب ذلك.
    - إذا لا يوجد Payload ولا تأكيد: Stage 3.

- اختبار Regression مطلوب:
  - `test_deal_flow_payload_after_existing_open_order_goes_stage4`
  - ينشئ طلب مفتوح في `order_ops.db`.
  - يستدعي `advance_deal_flow()` برسالة `ahmed@gmail.com باسورد pass123` بدون `تمام`.
  - يتوقع `stage == 4` ووجود Action من نوع `advance_account_intake`.

### 5.2 Bug تصميمي: `payment_method` يتم حقنه من البروفايل تلقائياً في `simulator.py`

- في `telegram_bot/simulator.py`:
  - السطر الخاص بالمنصة يملأ `platform` من البروفايل لو غير موجودة.
  - السطر الخاص بالدفع يملأ `payment_method` من البروفايل لو غير موجودة.

- في `engines/deal_flow.py`، توجد دالة `summarize_profile_suggestions` التي تقول صراحة إن الذاكرة تظهر كاقتراح فقط:
  - `زي المرة اللي فاتت ...؟`

- التقييم:
  - إبقاء `platform` من البروفايل مقبول مؤقتاً للتوافق، خصوصاً مع اختبارات `tests/test_enterprise_suite.py`.
  - إزالة حقن `payment_method` التلقائي أفضل وأأمن، لأن وسيلة الدفع قرار مالي حساس وقد تتغير بين طلب وآخر.

- الإصلاح المقترح:
  - احذف أو عطل:
    - `slots["payment_method"] = str(cust_profile["payment_methods"][0])`
  - اترك `platform` فقط حالياً.
  - اعرض وسيلة الدفع القديمة داخل `profile_suggestions` أو الرد:
    - `زي المرة اللي فاتت InstaPay؟ لو تحب نكمل بيها أكدلي.`

- اختبار Regression مطلوب:
  - `test_simulator_does_not_autofill_payment_method_from_profile`
  - يتأكد أن الرد يطلب اختيار وسيلة الدفع ولا يعتبرها مؤكدة.
  - اختبار آخر يثبت استمرار حقن `platform` لو مطلوب لتوافق `enterprise_suite`.

### 5.3 تقييم `order_ops.py`

- نقاط قوية موجودة:
  - يستخدم SQLite WAL عبر `PRAGMA journal_mode=WAL`.
  - يستخدم `busy_timeout=10000`.
  - جدول `customer_orders` واضح ويحتوي حالات الحساب والأكواد والرصيد.
  - `SAVED_TRANSFER_REPLIES` موجود لحفظ ردود التحويل.

- عيوب ومخاطر:
  - `SAVED_TRANSFER_REPLIES` ثابت صلب داخل الكود، والأفضل نقله إلى `settings.order_ops.saved_replies` أو ملف قوالب.
  - جدول `customer_orders` يملك `order_id` فقط كمفتاح رئيسي. لا يوجد قيد قاعدة بيانات يمنع أكثر من طلب نشط لنفس `customer_id`.
  - منع التكرار يعتمد على منطق التطبيق مثل `get_active_customer_order()` وليس Constraint في SQLite.
  - لا توجد حالات إغلاق موحدة ظاهرة في المصدر المقروء مثل `closed`, `cancelled`, `completed`, `expired` مرتبطة بحارس يمنع إعادة استخدام طلب مغلق.

- الإصلاح المقترح:
  - إضافة حقل أو Index منطقي مثل `active_key` أو Partial Unique Index لو إصدار SQLite يدعم:
    - يمنع أكثر من طلب Active لكل عميل.
  - توحيد الحالات في Config:
    - `active_states`
    - `terminal_states`
    - `retryable_states`
  - إضافة دوال صريحة:
    - `close_order(order_id, reason)`
    - `cancel_order(order_id, reason)`
    - `is_terminal_state(state)`

---

## 6. فحص `profile_dual_store.py`

### 6.1 سبب ظهور `linked_suppliers` بقيم عامة رديئة

- الملف الحالي `archive/profiles/smart/chat_20_120363163900477592.json` يحتوي:
  - `بيعلنوا عن خدمات FC`
  - `بيعلنوا عن خدمات`

- سبب المشكلة من الكود:
  - `_SUPPLIER_RE` يلتقط بعد كلمات مثل `مورد`, `تاجر`, `جروب`, `جملة`.
  - `_clean_linked_entities` يمنع رموز، أسماء المتجر، وعبارات طلب مثل `عاوز`, `عايز`, `محتاج`.
  - لكنه لا يمنع عبارات وصفية عامة مثل:
    - `بيعلنوا عن خدمات`
    - `بيعلنوا عن خدمات FC`
    - `خدمات FC`
    - `بيقدموا خدمات`

- النتيجة:
  - المنظف الحالي يعتبر العبارة صالحة لأنها قصيرة وفيها حروف وليست من قائمة المنع.

- الإصلاح المقترح:
  - إضافة Stopwords / Noise phrases خاصة بالروابط:
    - `بيعلنوا`
    - `بيعلن عن`
    - `خدمات`
    - `خدمات FC`
    - `شراء الكوينز`
    - `بيع الكوينز`
    - `الصفحة الجديدة`
  - منع أي linked entity لا تحتوي اسم شخص أو اسم جروب واضح أو Handle أو رقم/معرف دال.
  - عند وجود `role_classification = merchant_wa`، لا تعتبر وصف النشاط نفسه `linked_supplier`.

### 6.2 سبب عدم تحديث `updated_at` عند `--upgrade-tracked`

- داخل `upgrade_tracked_smart_profiles`:
  - يتم بناء `updated = dict(current)`.
  - يتم تعديل `schema_version`, `platforms`, `game_accounts`, `linked_friends`, `linked_suppliers`, `preferred_tone`, `summary_ar`, `known_summary_ar`.
  - لا يوجد تحديث لـ `updated_at` قبل `atomic_write_json(fp, updated)`.

- النتيجة:
  - حتى لو تم تعديل محتوى البروفايل، يظل `updated_at` كما هو.
  - المثال الحالي يظهر `created_at` و`updated_at` بنفس التاريخ القديم رغم schema `1.1`.

- الإصلاح المقترح:
  - عند `updated != current`، اضبط:
    - `updated["updated_at"] = now_iso()`
  - مع مراعاة عدم تغيير `updated_at` لو لم يتغير أي شيء فعلاً.

- اختبار Regression مطلوب:
  - `test_upgrade_tracked_cleans_generic_linked_suppliers`
  - `test_upgrade_tracked_updates_updated_at_when_profile_changes`

---

## 7. فحص Drive/Colab/Infinite Worker وقابلية التوسع للصور

### 7.1 نقاط قوة موجودة في `drive_media_bundle.py`

- `export_voice_drive_bundle` يقبل `kind`، وليس محصوراً لفظياً في الصوت فقط.
- يحدد `msg_type = 2` للصوت و`msg_type = 1` لغير الصوت، وهذا يفتح باب الصور.
- اسم الملف المصدر داخل Bundle قوي لأنه يحتوي:
  - `seq_num`
  - `chat_row_id`
  - `msg_id`
- `manifest.jsonl` يحتوي `sha256`.
- `import_voice_drive_outputs` يتحقق من `sha256` قبل الاستيراد.
- الاستيراد يستخدم `ON CONFLICT(msg_id) DO UPDATE` وهذا جيد للاستئناف.

### 7.2 مخاطر حقيقية في Drive/Colab

- في `scripts/colab_transcribe_drive.py`:
  - يكتب JSON مباشرة بـ `write_text` بدون كتابة مؤقتة ثم Rename.
  - لو Colab قطع أثناء الكتابة، ممكن ينتج ملف JSON ناقص.
  - عند إعادة التشغيل، السطر الذي يتخطى الملف لو `out_json.is_file()` سيعتبر الملف الجزئي أو الفاشل Done-like ويتخطاه.

- عند فشل `sha256` أو خطأ Transcribe:
  - يتم إنشاء JSON بحالة `failed`.
  - التشغيل التالي يتخطاه لأنه موجود، فلا توجد Retry تلقائية.

- عند كوتة Gemini:
  - `quota_stopped=True` ويخرج، لكن لا يكتب Checkpoint منفصل يوضح آخر عنصر متوقف عنده غير الملفات الموجودة.

- عند بطء Colab أو انقطاع Drive Sync:
  - لا يوجد ملف `run_state.json` أو `in_progress` lock.
  - لا يوجد تمييز بين `done`, `failed_retryable`, `failed_terminal`, `partial`.

### 7.3 هل التصميم قابل للتوسع للصور؟

- الإجابة: **جزئياً فقط**.

- ما يساعد:
  - `media_type` موجود في Manifest.
  - `msg_type` يدعم غير الصوت.
  - `infinite_worker.py` يحسب `images_done` ويفرق `voices_only`.

- ما يمنع التوسع النظيف:
  - اسم الدوال ما زال صوتياً: `export_voice_drive_bundle`, `import_voice_drive_outputs`.
  - Colab script اسمه وسلوكه Transcribe، ويفترض `audio_path` و`raw_text` و`polished_text`.
  - لا يوجد Adapter حسب `media_type`:
    - `voice -> transcribe -> raw_text/polished_text`
    - `image -> vision -> caption/ocr/semantic_json`
  - لا يوجد Schema موحد لنتائج الصور.

- الإصلاح المقترح:
  - إعادة تسمية تدريجية بدون كسر CLI:
    - إبقاء الأسماء القديمة كـ wrapper.
    - إنشاء `export_media_drive_bundle` و`import_media_drive_outputs`.
  - إنشاء Adapter map:
    - `voice: VoiceTranscriptionAdapter`
    - `image: ImageVisionAdapter`
  - Manifest يحتوي:
    - `media_type`
    - `expected_output_schema`
    - `processor`
    - `retry_policy`
  - Outputs تستخدم حالات واضحة:
    - `done`
    - `failed_retryable`
    - `failed_terminal`
    - `partial`

### 7.4 ملاحظات على `infinite_worker.py`

- نقاط جيدة:
  - Heartbeat موجود عبر `write_worker_heartbeat`.
  - يكتب حالات مثل `processing_text_queue`, `processing_media_queue`, `paused_until_11am_cairo`, `recovering_error`.
  - يمنع تشغيل نسخة ثانية إذا وجد PID نشط.

- مخاطر:
  - `MODELS_ORDER` ثابت صلب داخل الكود، والأفضل نقله إلى `settings`.
  - `rebuild_bot_brain` يبتلع الاستثناء بصمت داخل `except Exception: pass`، وهذا يخفي مشاكل مهمة.
  - كتابة PID تتم بـ `write_text` مباشرة وليست Atomic.
  - `batch_size=150` للنص و`batch_size=1` للميديا ثوابت صلبة، والأفضل Config.

---

## 8. ربط قواعد الحوكمة والمعمارية فيزيائياً داخل الحراس والاختبارات

### 8.1 ما يفعله `integrity_guard.py` حالياً

- يفحص منع Whisper وأشباهه.
- يفحص الأسرار والتوكنات في ملفات محددة.
- يفحص Imports ممنوعة مثل `faster_whisper`, `whisper`, `baileys`.
- يفحص بعض ملفات الصوت المطلوبة.
- يستدعي `prompts_pack_guard` و`tools_audit_guard`.

### 8.2 ما لا يفعله حالياً ويجب إضافته

- لا يفحص وجود `System Rules v1` في الملفات الثلاثة.
- لا يفحص تطابق `settings.order_flow.payment_channels` مع `menu_catalog.DEFAULT_PAYMENT_CHANNELS`.
- لا يفحص تطابق مراحل الصفقة بين `settings` و`deal_flow.py`.
- لا يفحص غياب Hardcoded fallback لقيم قابلة للإعداد.
- لا يفحص وجود `persona_guard` أو مفاتيح الهوية الأساسية في `settings.json`.
- لا يفحص أن مسارات `paths` المستخدمة في الكود موجودة في `settings.json`.
- لا يفحص أن الثوابت التجارية لا تظهر داخل `bot_brain_builder.py` كنصوص مستقلة عن Config.

### 8.3 حراس مقترحة

1. `_check_system_rules_v1_present`
   - يفحص الملفات الثلاثة.
   - يفشل إذا البلوك ناقص أو ليس في أول الملف.

2. `_check_order_flow_config_parity`
   - يحمل `settings.order_flow`.
   - يقارن:
     - `payment_channels`
     - `amount_range`
     - `stages`
   - ضد Loader أو مصدر موحد، لا ضد Constants بعد إزالتها.

3. `_check_no_business_constants_drift`
   - يبحث Regex عن قوائم دفع أو مراحل صفقة صلبة داخل ملفات محددة.
   - يسمح فقط بملف Config أو Helper واحد.

4. `_check_required_paths_declared`
   - يبحث عن `resolve_cfg_path(root, settings, "...")`.
   - يتأكد أن كل مفتاح موجود في `settings.paths`.

5. `_check_profile_upgrade_invariants`
   - يفحص أن `upgrade_tracked_smart_profiles` يحدث `updated_at` عند أي تغيير.
   - يمكن جعله اختبار وحدة بدلاً من Guard عام لتجنب كلفة تشغيل كبيرة.

6. `_check_drive_bundle_retry_safety`
   - يفحص وجود حالات `failed_retryable`, `partial`, أو كتابة ذرية في سكربت Colab.
   - أو على الأقل اختبار ثابت يمنع `if out_json.is_file(): continue` بدون فحص Status.

### 8.4 اختبارات Regression مطلوبة

- `tests/test_system_rules_v1_guard.py`
  - `test_system_rules_v1_present_in_entry_docs`
  - `test_integrity_guard_fails_when_system_rules_missing`

- `tests/test_order_flow_config_driven.py`
  - `test_payment_channels_loaded_from_settings_only`
  - `test_order_flow_stages_match_settings`
  - `test_amount_range_match_settings`
  - `test_usdt_aliases_normalize_to_canonical_payment_channel`

- `tests/test_deal_flow_regressions.py`
  - `test_payload_after_open_order_advances_to_account_intake_without_new_confirmation_word`
  - `test_payload_after_prior_confirmation_does_not_return_to_pricing_confirmation`

- `tests/test_simulator_profile_memory.py`
  - `test_platform_can_be_inherited_for_compatibility`
  - `test_payment_method_is_suggested_not_autofilled`

- `tests/test_profile_upgrade_hygiene.py`
  - `test_generic_supplier_noise_is_removed`
  - `test_upgrade_tracked_updates_updated_at_when_json_changes`

- `tests/test_drive_bundle_resilience.py`
  - `test_colab_existing_failed_retryable_file_is_not_skipped_forever`
  - `test_colab_writes_outputs_atomically`
  - `test_import_rejects_sha_mismatch`
  - `test_image_bundle_uses_media_adapter_not_voice_schema`

---

## 9. قائمة العيوب والتحسينات بالأولوية

### P0 — لازم قبل تثبيت القواعد النهائية

1. إضافة `System Rules v1` في أول `AGENTS.md`, `OpenCode/INDEX.md`, `NEW_CHAT_HANDOFF.md`.
2. إضافة Guard يفشل لو `System Rules v1` غير موجودة أو ليست في أول الملفات.
3. إصلاح `deal_flow.py` حتى لا يرجع Stage 3 بعد وجود طلب مفتوح أو Payload حساب واضح.
4. منع حقن `payment_method` تلقائياً من البروفايل في `telegram_bot/simulator.py`.
5. توحيد وسائل الدفع بمصدر واحد وأسماء Canonical + Aliases.
6. إضافة Regression Tests للـ Deal Flow والـ Payment Autofill.

### P1 — مهم جداً لتقليل الأعطال المستقبلية

1. توحيد مراحل الصفقة ومداها من `settings.order_flow` بدل Constants مكررة.
2. نقل `SAVED_TRANSFER_REPLIES` إلى Config أو Templates.
3. إضافة Active Order uniqueness على مستوى قاعدة البيانات أو منطق مغلق باختبار قوي.
4. تنظيف `linked_suppliers` من العبارات العامة، وتحديث `updated_at` عند upgrade.
5. تحويل Drive/Colab إلى كتابة ذرية وRetry-aware statuses.
6. نقل `MODELS_ORDER`, `batch_size`, وMedia worker settings من الكود إلى Config.

### P2 — تحسينات احترافية وقابلية توسع

1. إعادة تسمية تدريجية من `voice_drive` إلى `media_drive` مع wrappers للتوافق.
2. إضافة Adapter للصور بدل نسخ سكربت الصوت.
3. جعل `rebuild_bot_brain` لا يبتلع الأخطاء بصمت، بل يكتب warning في heartbeat.
4. إضافة `run_state.json` في Colab outputs لتسهيل الاستئناف بعد انقطاع.
5. إضافة Pre-Mortem checklist داخل PR template أو `OpenCode/INDEX.md`.

---

## 10. تريكات عملية وحيل تسريع آمنة

- **Canonical Registry:** اعمل ملف Helper واحد يطلع:
  - وسائل الدفع Canonical.
  - Aliases.
  - مراحل الصفقة.
  - حدود الكمية.
  - حالات الطلب.

- **Config Fingerprint:** احسب Hash لقسم `order_flow` واكتبه في `business_menu_schema.json` و`bot_brain`، ولو تغير Hash يتم Rebuild تلقائي.

- **Preflight سريع قبل أي تعديل:** أمر واحد يشغل:
  - `python -X utf8 cli.py verify`
  - اختبارات Sprint المتأثرة فقط.
  - فحص System Rules.

- **Golden Regression Fixtures:** اعمل Fixtures صغيرة لسيناريوهات زيزو الحرجة:
  - تأكيد ثم بيانات حساب.
  - بروفايل فيه وسيلة دفع قديمة.
  - linked_suppliers فيها ضوضاء.
  - Colab output فاشل ثم retry.

- **Atomic Output Pattern:** في Colab:
  - اكتب `file.json.tmp`.
  - اعمل flush.
  - ثم Rename إلى `file.json`.
  - لا تتخطى ملف موجود إلا لو `status == done` و`sha256` صحيح.

- **Heartbeat غني:** أي عامل طويل يكتب:
  - آخر `seq_num`.
  - آخر `msg_id`.
  - آخر حالة.
  - آخر خطأ.
  - وقت آخر نجاح.
  - سبب الانتظار.

---

## 11. أدلة الفحص التي تم تنفيذها

- تم فحص وجود `System Rules v1` في الملفات الثلاثة وكانت النتيجة:
  - `AGENTS.md`: غير موجود.
  - `OpenCode/INDEX.md`: غير موجود.
  - `NEW_CHAT_HANDOFF.md`: غير موجود.

- تم فحص ثوابت الدفع والمراحل وظهر:
  - `settings.order_flow.payment_channels` يحتوي `USDT`.
  - `menu_catalog.DEFAULT_PAYMENT_CHANNELS` يحتوي `Binance USDT`.
  - `deal_flow.py` يحتوي `ORDER_FLOW_STAGES`.
  - `menu_catalog.py` يحتوي `DEFAULT_DEAL_STAGES` و`DEFAULT_AMOUNT_RANGE`.
  - `bot_brain_builder.py` يستخدم ثوابت الدفع والكمية في نصوص الردود.

- تم فحص ملف البروفايل المحدد وظهر فعلاً:
  - `linked_suppliers` يحتوي `بيعلنوا عن خدمات FC` و`بيعلنوا عن خدمات`.
  - `updated_at` يساوي `created_at` رغم schema `1.1`.

- تم تشغيل اختبارات مستهدفة:
  - `tests/test_sprint10_deal_flow.py` و`tests/test_sprint10d_review.py`: عدد `24` اختباراً نجحوا.
  - `tests/test_sprint10_deal_flow.py` و`tests/test_sprint10_voice_drive.py` و`tests/test_sprint10d_review.py`: عدد `35` اختباراً نجحوا.

- تم عد اختبارات pytest-style الحالية تقريبياً:
  - `214` دالة اختبار بنمط `def test_`.

---

## 12. خطة تنفيذ مقترحة بعد موافقة زيزو

1. إضافة `System Rules v1` للملفات الثلاثة.
2. إضافة Guard واختبار وجود القاعدة.
3. استخراج `order_flow` إلى Loader موحد.
4. توحيد Canonical/Aliases لوسائل الدفع.
5. إصلاح `deal_flow.py` لمسار Payload بعد الطلب المفتوح.
6. تعديل `simulator.py` لإزالة Autofill الخاص بـ `payment_method` فقط.
7. إضافة Regression Tests قبل أو مع الإصلاحات.
8. إصلاح `profile_dual_store.py` لتنظيف linked suppliers وتحديث `updated_at`.
9. تقوية Drive/Colab بالكتابة الذرية والـ Retry statuses.
10. تشغيل:
    - `python -X utf8 cli.py verify`
    - `python -X utf8 -m unittest discover -s tests -v`
    - `python -X utf8 -m pytest tests -q`

---

## 13. الحكم النهائي

- المشروع قريب من مرحلة ضبط نهائي قوية، لكن لا أنصح بتثبيت Sprint 11 قبل إغلاق P0.
- أهم قرار معماري الآن: **كل ما هو تجاري أو قابل للتغيير يجب أن ينتقل من Constants متناثرة إلى Config + Helper + Guard + Test**.
- أكبر Bug تشغيلي يجب إصلاحه فوراً هو مسار `deal_flow.py` عند إرسال بيانات الحساب بعد تأكيد سابق أو طلب مفتوح.
- أكبر Bug حوكمي يجب إصلاحه فوراً هو غياب فرض `System Rules v1` فيزيائياً.
