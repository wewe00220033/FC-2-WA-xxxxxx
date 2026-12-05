# 🧭 بوابة زيزو الموحّدة للوكلاء المراجعين (`zizo/CONVERSATION_QA`)

> **مرحباً أيها الوكيل المراجع 👋:** إذا وصلت إلى هنا لفحص مشروع `WhatsApp_Bridge_Concept` ومطابقة كلام المالك (زيزو) بالكامل مع ما نُفّذ في الكود والذاكرة، اقرأ الروابط الصغيرة التالية بالترتيب — لأن ملف [`../CONVERSATION_QA.md`](../CONVERSATION_QA.md) الكامل في الجذر حجمه **1.74 MB** (`14,394+` سطر) وقد يتعرّض للبتر إذا حاولت جلبه دفعة واحدة عبر رابط GitHub ويب بدون `git clone`.

---

## 🎯 1. نقطة البداية السريعة والأدق (مقروءة 100% دفعة واحدة)
1. **[`ZIZO_VERBATIM_REQUIREMENTS_360.md`](ZIZO_VERBATIM_REQUIREMENTS_360.md)** — خلاصة حرفية شاملة 100% لكل متطلب وتفصيلة ومثال وحالة تلاعب وسياسة ذكرها زيزو (مع بيان `[✅ منفذ بالكود]` مقابل `[⏳ مفتوح مستقبلياً / بانتظار بيانات]`).
2. **[`ZIZO_MEMORY_360.json`](ZIZO_MEMORY_360.json)** — الذاكرة المنظمة (Machine-Readable Memory JSON) لكل البنود والسياسات والأدوار.
3. **[`../OPEN_BACKLOG_360.md`](../OPEN_BACKLOG_360.md)** — قائمة المهام المفتوحة والمغلقة.
4. **[`../DECISIONS_HISTORY.md`](../DECISIONS_HISTORY.md)** + **[`../AGENT_REVIEW_PLAN.md`](../AGENT_REVIEW_PLAN.md)** — سجل القرارات التاريخي وخطة المراجعة.

---

## 📚 2. أجزاء سجل «رايح جاي» الحرفي الكامل (`54` جولة في `11` أجزاء صغيرة بدون حذف حرف واحد)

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

---

## ✅ 3. تعليمات التحقق الصريح المطلوبة من الوكيل المراجع
1. قارن كل بند في [`ZIZO_VERBATIM_REQUIREMENTS_360.md`](ZIZO_VERBATIM_REQUIREMENTS_360.md) و[`qa_parts/`](qa_parts/) مع الملفات الفعلية داخل `engines/` و`guards/` و`telegram_bot/` و`config/` و`dossiers/`.
2. اذكر صراحةً: هل يوجد **حرف أو تفصيلة أو شرط** من فويسات زيزو لم يُسجل لا ككود ولا كبند مفتوح في الذاكرة/الملفات؟
3. تأكد من تشغيل `python -X utf8 -m unittest -v` و`cli.py evals` و`cli.py verify --public-repo` و`cli.py tools-audit` عند التشغيل المحلي.
