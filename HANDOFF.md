# كوبري التسليم واستئناف الجلسات (`HANDOFF`)

> **آخر تحديث:** `2026-12-07T11:45:59+02:00` | **الحالة الآن:** المرحلة 4/5 — السحب وفك التشفير وطابور النصوص (`17477/17477`) مكتملة 100%؛ طابور الميديا عند `36/3682` (`887` فويس + `1646` صورة) والحالة الآن `paused_by_user`.

## ✅ ما تم إنجازه وتحقق منه
- بطاقة التسليم الكاملة لأي شات جديد: [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md).
- سجل **رايح جاي** الحرفي الكامل (`107` جولات في [CONVERSATION_QA.md](CONVERSATION_QA.md)).
- سجل القرارات التاريخي (الأقدم فوق + Snapshots + Rollback) بعدد **26** قرارات في [DECISIONS_HISTORY.md](DECISIONS_HISTORY.md).
- طابور النصوص (`text_queue`): `17477/17477` مكتمل بالكامل مع فهرس بحث لحظي `SQLite FTS5` (`5286` سجل).
- طابور الميديا (`media_queue`): `36/3682` شات مكتمل (`887` فويس مفرغ بـ Gemini + `1646` صورة محللة بـ `Doko <-> Shelby` + `5285` ملف تفريغ في `archive/transcripts/`).
- منظومة الصوت المدمجة [voice_transcriber/](voice_transcriber/) (`141` قاعدة قاموس + إصلاح `.opus` + `fc_business` في `roles.json` + عزل `28` مفتاح محلياً) وعقل بوت التليجرام (`10` سيناريوهات في [smart_qa_playbook.json](archive/knowledge/smart_qa_playbook.json) على `@Quotefromyour_bot`).

## 🚧 قيود وممنوعات ملزمة لأي وكيل قادم
- **ممنوع فتح Cron/Schedule تلقائي داخل شات Antigravity** (يستهلك كوتة السياق الطويل بسرعة) — تشغيل `infinite_worker.py` و`smart_sales_bot.py` يتم من نافذة PowerShell خارجية (`0%` كوتة Antigravity).
- **ممنوع** استخدام `Whisper` (`faster_whisper` / `openai-whisper`) — التفريغ بـ Gemini فقط.
- **ممنوع** اختصار كلام زيزو أو رد الوكيل عند التوثيق في `CONVERSATION_QA.md`، وممنوع لمس `.agents/memory/CHANGELOG_DECISIONS.md` أو `00-EXAMPLES.md`.
- **ممنوع** كشف أي مفاتيح أو توكنات أو أرقام أسعار نقدية في المستندات أو GitHub العام.
- **ممنوع** استخدام جداول Markdown العادية في الشات (التزم بالقوائم النقطية RTL-safe وبالعامية المصرية).

## 🚀 الخطوات التالية (المتبقي فعلياً)
1. تشغيل العامل التسلسلي `engines/infinite_worker.py` من نافذة PowerShell خارجية (بدون Cron داخل الشات لتفادي سحب كوتة Antigravity) لاستكمال الـ `3646` شات المتبقية في `media_queue`.
2. تشغيل بوت تليجرام `telegram_bot/smart_sales_bot.py` (`@Quotefromyour_bot`) واختباره بردود حية من زيزو لتنقيح اللهجة وسيناريوهات `smart_qa_playbook.json`.
3. مراجعة التفريغات الجديدة دورياً عند طلب زيزو وإضافة أي مصطلحات/أسعار جديدة بأمان ثم تشغيل `unittest` و`cli.py loop-cycle`.
