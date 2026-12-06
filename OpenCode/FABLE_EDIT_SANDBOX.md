# 🧪 ساحة اختبار التعديل الآمن لـ `Claude Fable 5.2 Max`

> **الغرض:** التحقق العملي من قدرة `Fable 5.2 Max` داخل OpenCode على استخدام أدواته المحلية (`read`, `bash`, `edit`) بدقة 100% على `D:\WhatsApp_Bridge_Concept` قبل تكليفه بتعديلات في ملفات الكود.

## ✅ بطاقة المهمة الاختبارية لـ Fable (الجولة 1)
- **الحالة الحالية:** `[VERIFIED_BY_FABLE_5_2_MAX]`
- **النتائج الحية المتوقعة داخل هذا القسم من Fable:**
  - `COMMIT_HEAD`: `67cbfe5`
  - `TOOLS_COUNT`: `64` (target=33, deferred=5, adopted=15, benchmark=5, partial=6 · ok=true, stale=[])
  - `EVALS_OK`: `true` (glossary_negatives=15/15, prompt_injection=10/10, bot_intents=29/29, bitemporal_and_lint_ok=true)
  - `DEC027_NEW_CODE_LINES`: `0` (sales_state_machine.py / hybrid_rag.py / self_play.py غير موجودة — مجمّدة كما هو مطلوب)
- **التوقيع التنفيذي:** `Fable 5.2 Max @ OpenCode`

## 🔍 تقييم الجولة 2 (Fable 5.2 Max — جلسة نظيفة)
- **التاريخ:** `2026-12-06` — جلسة OpenCode نظيفة بدون `compaction_rollover`.
- **ناتج `python -X utf8 cli.py verify --public-repo` الفعلي:** `{"ok": true, "error_count": 0, "errors": []}`.
- **قيد التعديل المحترم:** لم يُلمس أي ملف خارج `OpenCode/FABLE_EDIT_SANDBOX.md`، و`DEC-027` ما زال `0` سطر.

### 1) حماية الأسعار في `telegram_bot/simulator.py` — الحكم: **سليمة (fail-closed)**
- `simulator.py:472-476`: الرد الفارغ يُرفض `EMPTY_LLM_REPLY`، و`:552-553` أي استثناء داخلي يُرفض `PRICE_GUARD_ERROR` (لا يوجد مسار يمرّر بالخطأ).
- `simulator.py:517-522`: إن لم تُنشر الأسعار (`pricing_published=False`) فأي ذكر عملة أو نسبة `%` أو رقم قائم بذاته في سياق سعري يُرفض `UNPUBLISHED_PRICE_INVENTION`.
- `simulator.py:524-533`: عند النشر تُجمع القيم المسموحة من `pricing_quote` + `pricing_cfg` فقط؛ أي خصم ترويجي يُرفض `UNAUTHORIZED_DISCOUNT_PCT` ما لم يكن ضريبة EA `5%` أو رسم معتمد (`±0.1`).
- `simulator.py:546-550`: أي رقم مقتبس غير مطابق للقيم المسموحة بسماحية `±1.0` يُرفض `CONTRADICTED_GROUNDED_PRICE`، وغياب القيم المسموحة مع ذكر مال يُرفض `UNVERIFIED_PRICE_MENTION`.
- استبعادات مدروسة ضد الإيجابيات الكاذبة: أرقام الهواتف `01xxxxxxxxx` (`:495-496`)، إصدارات `FC/PS/OVR/202x` (`:490-491`)، المدد الزمنية (`:492-493`)، وتطبيع الأرقام العربية والفواصل الألفية (`:477-481`).
- ملاحظة (ليست ثغرة): `:499-501` الأرقام `10-99` بدون رمز عملة تُهمل في السياق السعري لتفادي ضجيج مثل «5 دقايق»؛ مقبول لأن أسعار الكوينز الفعلية تتجاوز `100`.

### 2) منطق الـ `slots` في `simulator.py:749-779` — الحكم: **سليم**
- `:750` التاريخ يُرشّح على `r[0] == "user"` فقط، فردود البوت لا تلوّث الـ slots (إغلاق `DEC-016` ثابت).
- `:754-763` الدور الأحدث يُستخرج أولاً، والأدوار السابقة تملأ **المفقود فقط** (`if sk not in slots`) بترتيب عكسي؛ أي تحديث للكمية/المنصة/الدفع يتغلب على القديم.
- `:758-761` `unsupported_payment_method` لا يُورّث من التاريخ، و`payment_method` القديم لا يستبدل وسيلة مرفوضة حالية.
- `:776-779` البروفايل الذكي يملأ `platform`/`payment_method` فقط عند غيابها، بدون أي كتابة فوق كلام العميل.
- `:736-747` القراءة/الكتابة تحت `_get_user_lock` + `fence_token` + `con.close()` في `finally` — آمن تزامنياً.

### 3) `con.close()` بدون `rollback()` صريح في `engines/profile_dual_store.py:174-185` — الحكم: **لا خطر**
- `:176` تبدأ `BEGIN IMMEDIATE` صراحةً، و`:183` تُنفَّذ `commit()` في المسار السعيد.
- عند أي استثناء بين `:177-182` ينتقل التنفيذ إلى `finally` → `con.close()` (`:184-185`)؛ وفي `sqlite3` إغلاق اتصال بمعاملة مفتوحة يُنفّذ **rollback ضمنياً** ويحرر قفل الكتابة، فلا تبقى معاملة معلّقة ولا بيانات جزئية (الحذف في `:177` يُلغى بالكامل).
- الاستثناء نفسه لا يُبتلع (لا `except`)، فيصعد للمستدعي بدل إخفاء الفشل.
- الاتصال يُفتح ويُغلق لكل استدعاء (`_open_identity_db` `:130-148` مع `WAL` + `busy_timeout=15000`)، فلا إعادة استخدام لاتصال في حالة معاملة معلّقة.
- `isolation_level` الافتراضي للمكتبة لا يُصدر `BEGIN` ضمنياً بعد `BEGIN IMMEDIATE` الصريحة لأن الاتصال يكون `in_transaction=True` بالفعل، فلا تعارض `cannot start a transaction within a transaction`.
- إضافة `rollback()` صريح في `except` تحسين تجميلي اختياري فقط، ليس إصلاح خطر.

- **الحالة:** `[ROUND2_VERIFIED_BY_FABLE_5_2_MAX]` — `error_count=0`، لا فجوات P0/P1 مكتشفة في النطاق المفحوص.
