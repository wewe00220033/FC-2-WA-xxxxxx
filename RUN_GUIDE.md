# 🚀 دليل التشغيل اليدوي الكامل من التيرمينال (`RUN_GUIDE`)

> **القاعدة الذهبية:** كل الشغل التقيل (تفريغ الفويسات + قراءة الصور + تنظيم المحادثات + بوت تليجرام) بيشتغل من **شباك PowerShell عندك إنت** على جهازك (`0%` استهلاك كوتة Antigravity).
> - **تفريغ الفويس:** `Gemini` (`voice_transcriber/` بـ `28` مفتاح في `keys.json`).
> - **قراءة الصور:** `ChatGPT_Doko` ↔ `ChatGPT_Shelby` (`engines/vision_router.py`).
> - **تنظيم وتفريغ المحادثات كامل:** `ChatGPT_Doko` ↔ `ChatGPT_Shelby` (`engines/chat_organizer.py` -> FTS5 + `archive/transcripts/*.md`).

---

## 1️⃣ فحص إن كل حاجة شغالة الأول (أمر واحد بيختبر كله ويقفل لوحده)

افتح PowerShell واكتب:
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\run_smoke_test.ps1
```
**أو مباشرة ببايثون:**
```powershell
python -X utf8 -m unittest discover -s D:\WhatsApp_Bridge_Concept\tests -v
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py smoke-live
```
**إزاي تتأكد من الشاشة إن كله تمام:**
- `Ran 16 tests ... OK` ← كل الاختبارات والأمان سليمة.
- قسم `"voice"` ← `"status": "done"` ومعاه نص تفريغ عربي/مصطلحات إنجليزية مظبوطة.
- قسم `"vision"` ← `"doko": {"status": "done"}` و`"shelby": {"status": "done"}` الاتنين بيقروا الصور.
- قسم `"chat_organizer"` ← `"status": "done"` ومعاه `summary_preview` و`role_guess` منظمين من المحادثة.
- قسم `"public_guard"` ← `"ok": true, "error_count": 0`.

---

## 2️⃣ تشغيل عامل تفريغ الفويسات والصور وتنظيم المحادثات (في تيرمينال مستقل)

افتح شباك PowerShell واكتب:
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_worker.ps1
```
**ولو عاوز كمان يحدث عقل البوت والملفات ويرفع على GitHub تلقائياً كل 30 دقيقة من غير أي Cron جوه IDE:**
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_worker.ps1 -AutoReviewMin 30 -AutoPush
```
**أو مباشرة ببايثون:**
```powershell
python -X utf8 -u D:\WhatsApp_Bridge_Concept\engines\infinite_worker.py
```

**هتشوف إيه في التيرمينال (دليل التشغيل الحي قدام عينك):**
- `[WORKER] Started (PID=...) | Voice=Gemini | Vision+ChatOrganizer=ChatGPT_Doko<->ChatGPT_Shelby`
- وبعد كل شات بيخلص: `[MEDIA] seq=41 status=complete topic=... organizer=done/doko | total media_done=... voices=... images=...`
- لو مفاتيح Gemini دخلت تهدئة مؤقتة: `[QUOTA] Cooldown at seq=...; sleeping 45s` وهيكمل لوحده بعدها.
- **للتوقف في أي لحظة بدون ضياع حرف:** اضغط `Ctrl+C` (كل فويس وصورة وشات بيتحفظ لحظياً في `state/pipeline.db`).

---

## 2️⃣ب تشغيل منظم المحادثات المتوازي (`Doko + Shelby` مع قياس النت)

لتنظيم كل المحادثات المكتملة في `text_queue` و`media_queue` باستخدام **المزودين الاتنين بالتوازي معاً (`ChatGPT_Doko` + `ChatGPT_Shelby`)** مع حساب بايتات وميجابايت الإنترنت بدقة لحظياً:
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_organizer.ps1
```
**أو مباشرة ببايثون (أو فحص استهلاك النت فقط):**
```powershell
python -X utf8 -u D:\WhatsApp_Bridge_Concept\cli.py run-organizer
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py net-usage
```

---

## 3️⃣ تشغيل بوت تليجرام الذكي (`@Quotefromyour_bot`)

افتح شباك PowerShell تاني واكتب:
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_bot.ps1
```
**أو مباشرة ببايثون:**
```powershell
python -X utf8 -u D:\WhatsApp_Bridge_Concept\telegram_bot\smart_sales_bot.py
```
- بيدعم أوامر المتابعة من تليجرام: `/status` و`/brain` و`/loop`، وبيرد على النصوص والفويسات وصور الإيصالات.
- للتوقف في أي لحظة: اضغط `Ctrl+C`.

---

## 4️⃣ متابعة الحالة والفحص الأمني والرفع على GitHub

### فحص الحالة والأرقام الحية في أي وقت:
```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\check_status.ps1
```

### تشغيل دورة مراجعة + تحديث ملفات المشروع + رفع على GitHub (`main`) بدون تشغيل خلفيات:
```powershell
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py loop-cycle
```
*(أو لو عاوز مراجعة وبناء عقل البوت محلياً بدون Push: أضف `--no-push`).*

---

## 5️⃣ استخدام LazyGit (أو بديله GitUI) لمراجعة الشغل من التيرمينال بسهولة

**LazyGit** (`https://github.com/jesseduffield/lazygit`) هيفيدك جداً في المشروع ده عشان:
1. تتفرج على فروق تفريغات `archive/transcripts/*.md` وتعديلات `glossary.json` و`CONVERSATION_QA.md` بعينك جوه التيرمينال من غير ما تفتح IDE تقيل.
2. تعمل Stage لملفات أو سطور معينة (بضغطة `Space`) وتعمل Commit أو Squash لكوميتات `Loop review` الكتيرة بسرعة.
3. تحل أي Merge Conflict بسرعة لو رفعت تعديلات من أكتر من شباك.

**التثبيت والتشغيل في Windows PowerShell:**
```powershell
winget install JesseDuffield.lazygit
```
*(أقفل التيرمينال وافتحه تاني بعد التثبيت، وبعدين جوه مجلد المشروع اكتب `lazygit` — وللبديل الأسرع في الريبوهات الضخمة: `winget install extrawurst.gitui`).*

**اختصارات أساسية جوه LazyGit:**
- الأسهم / `Tab`: التنقل بين الملفات والفروع والـ Commits.
- `Space`: اختيار ملف أو جزء (Stage / Unstage).
- `c`: كتابة رسالة Commit ثم `Enter`.
- `P` (حرف كبير): Push على GitHub | `p` (صغير): Pull.
- `q`: خروج من LazyGit.
