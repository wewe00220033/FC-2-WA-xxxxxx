# 🧭 بوابة زيزو الموحّدة للوكلاء المراجعين (`zizo/CONVERSATION_QA`)

> **مرحباً أيها الوكيل المراجع 👋:** إذا وصلت إلى هنا لفحص مشروع `WhatsApp_Bridge_Concept` ومطابقة كلام المالك (زيزو) بالكامل مع ما نُفّذ في الكود والذاكرة، اقرأ الروابط الصغيرة التالية بالترتيب — لأن ملف [`../CONVERSATION_QA.md`](../CONVERSATION_QA.md) الكامل في الجذر حجمه يتجاوز **`1.75 MB`** وقد يتعرّض للبتر إذا حاولت جلبه دفعة واحدة عبر رابط GitHub ويب بدون `git clone`.

---

## 🎯 1. نقطة البداية السريعة والأدق (مقروءة 100% دفعة واحدة)
1. **[`CONVERSATION__________QA.md`](CONVERSATION__________QA.md)** — الرسالة الحرفية المركّزة والخرائط الذهنية وروابط `n8n-io/nod` المرفوعة مباشرة من المالك (`~114 KB` / `628` سطراً — يُقرأ كاملاً بدون أي بتر).
2. **[`ZIZO_VERBATIM_REQUIREMENTS_360.md`](ZIZO_VERBATIM_REQUIREMENTS_360.md)** — خلاصة حرفية شاملة 100% لكل متطلب وتفصيلة ومثال وحالة تلاعب وسياسة ذكرها زيزو (مع بيان `[✅ منفذ بالكود]` مقابل `[⏳ مفتوح مستقبلياً / بانتظار بيانات]`).
3. **[`ZIZO_MEMORY_360.json`](ZIZO_MEMORY_360.json)** — الذاكرة المنظمة (Machine-Readable Memory JSON) لكل البنود والسياسات والأدوار.
4. **[`../OPEN_BACKLOG_360.md`](../OPEN_BACKLOG_360.md)** — قائمة المهام المفتوحة والمغلقة.
5. **[`../DECISIONS_HISTORY.md`](../DECISIONS_HISTORY.md)** + **[`../AGENT_REVIEW_PLAN.md`](../AGENT_REVIEW_PLAN.md)** — سجل القرارات التاريخي وخطة المراجعة.

---

## 📚 2. أجزاء سجل «رايح جاي» الحرفي الكامل (`55` جولة في `12` جزءاً صغيراً بدون حذف حرف واحد)

- **[part_01_turns_01_09.md](qa_parts/part_01_turns_01_09.md)** — الجولات **`#1` ← `#9`** (`204.7 KB`)
- **[part_02_turns_10_22.md](qa_parts/part_02_turns_10_22.md)** — الجولات **`#10` ← `#22`** (`163.5 KB`)
- **[part_03_turns_23_34.md](qa_parts/part_03_turns_23_34.md)** — الجولات **`#23` ← `#34`** (`106.8 KB`)
- **[part_04_turns_35_35.md](qa_parts/part_04_turns_35_35.md)** — الجولات **`#35` ← `#35`** (`176.3 KB`)
- **[part_05_turns_36_37.md](qa_parts/part_05_turns_36_37.md)** — الجولات **`#36` ← `#37`** (`130.7 KB`)
- **[part_06_turns_38_39.md](qa_parts/part_06_turns_38_39.md)** — الجولات **`#38` ← `#39`** (`174.3 KB`)
- **[part_07_turns_40_42.md](qa_parts/part_07_turns_40_42.md)** — الجولات **`#40` ← `#42`** (`169.1 KB`)
- **[part_08_turns_43_47.md](qa_parts/part_08_turns_43_47.md)** — الجولات **`#43` ← `#47`** (`140.5 KB`)
- **[part_09_turns_48_50.md](qa_parts/part_09_turns_48_50.md)** — الجولات **`#48` ← `#50`** (`200.3 KB`)
- **[part_10_turns_51_51.md](qa_parts/part_10_turns_51_51.md)** — الجولات **`#51` ← `#51`** (`115.2 KB`)
- **[part_11_turns_52_54.md](qa_parts/part_11_turns_52_54.md)** — الجولات **`#52` ← `#54`** (`125.8 KB`)
- **[part_12_turns_55_55.md](qa_parts/part_12_turns_55_55.md)** — الجولة **`#55`** (`CONVERSATION__________QA.md` + البرومبت بالدليل ومنع الارتداد)

---

## ✅ 3. تعليمات التحقق الصريح المطلوبة من الوكيل المراجع
1. قارن كل بند في [`CONVERSATION__________QA.md`](CONVERSATION__________QA.md) و[`ZIZO_VERBATIM_REQUIREMENTS_360.md`](ZIZO_VERBATIM_REQUIREMENTS_360.md) و[`qa_parts/`](qa_parts/) مع الملفات الفعلية داخل `engines/` و`guards/` و`telegram_bot/` و`scripts/` و`config/` و`cli.py` و`tests/` و`dossiers/`.
2. تحقّق من **عدم كسر أي ميزة قديمة (`Anti-Regression`)**: راجع الربط بين الموديولات واذكر صراحةً أي ثغرة أو حرف/تفصيلة غير مغطاة لا ككود ولا كبند مفتوح في الذاكرة/الملفات.
3. التزم بقانون **الاختبار بدليل فقط**: عند توفر بيئة تنفيذ شغّل `python -X utf8 -m unittest -v` و`cli.py evals` و`cli.py verify --public-repo` و`cli.py tools-audit` وأرفق المخرج الفعلي (وإلا صرّح بوضوح `[غير مختبر تشغيلّياً لعدم توفر بيئة تنفيذ]` بدون تخمين).
