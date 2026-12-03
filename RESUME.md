# بطاقة الاستئناف الفوري للجلسة (`RESUME`)

> **تاريخ اللقطة:** `2026-12-03T17:39:31+02:00` | لو فتحت شات جديد في Antigravity أو لأي وكيل — ابدأ بالترتيب ده فوراً:

## 1️⃣ ترتيب القراءة الإلزامي (في 30 ثانية)
1. اقرأ [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md) — الخلاصة الكاملة: إيه خلص، إيه فاضل، تعديلات `voice_transcriber/`، وتشغيل بدون حرق كوتة.
2. اقرأ [AGENTS.md](AGENTS.md) و[PROGRESS.md](PROGRESS.md) و[HANDOFF.md](HANDOFF.md).
3. عند التعديل راجع `DECISIONS_HISTORY.md` (*القرارات الفعّالة حالياً*) وأحدث دورة في `state/loop_journal.md`.

## 2️⃣ أوامر الفحص والتشغيل الخارجي (بدون سحب كوتة Antigravity)
```powershell
python -X utf8 -m unittest discover -s D:\WhatsApp_Bridge_Concept\tests -v
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py verify --public-repo

# تشغيل العامل وبوت تليجرام في نوافذ PowerShell مستقلة بدون Cron داخل الشات:
Start-Process python -ArgumentList '-X','utf8','-u','D:\WhatsApp_Bridge_Concept\engines\infinite_worker.py' -WorkingDirectory 'D:\WhatsApp_Bridge_Concept'
Start-Process python -ArgumentList '-X','utf8','-u','D:\WhatsApp_Bridge_Concept\telegram_bot\smart_sales_bot.py' -WorkingDirectory 'D:\WhatsApp_Bridge_Concept'
```

## 3️⃣ بانتظار المالك الآن
- متابعة `3662` شات في `media_queue` من PowerShell الخارجي + تجربة `@Quotefromyour_bot` وإضافة أي ملاحظات جديدة.
