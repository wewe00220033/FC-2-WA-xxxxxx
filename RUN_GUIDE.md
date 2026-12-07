# 🚀 دليل التشغيل اليدوي الكامل من التيرمينال (`RUN_GUIDE`)

> **القاعدة الذهبية:** كل الشغل التقيل بيشتغل من شباك PowerShell خارجي على جهازك، مش من داخل جلسة الـ IDE. الإيقاف بـ `Ctrl+C` آمن لأن التقدم بيتحفظ لكل عنصر في SQLite.

## ⚡ شغّل من هنا فوراً

افتح PowerShell وشغّل الأمر المناسب:

```powershell
cd D:\WhatsApp_Bridge_Concept

# فحص المشروع
.\scripts\run_smoke_test.ps1

# العامل الكامل: فويسات + صور + تنظيم
.\scripts\start_worker.ps1

# فويسات فقط، وينام تلقائياً لحد 11:00 صباحاً بتوقيت القاهرة عند نفاد الكوتا
.\scripts\start_voices_11am.ps1

# بوت تليجرام
.\scripts\start_bot.ps1

# منظم المحادثات فقط
.\scripts\start_organizer.ps1

# تجهيز حزمة Google Drive + Colab
.\scripts\drive_voice_sync.ps1 -Action export
```

لو PowerShell منع تشغيل سكربت، استخدم لنفس المرة فقط:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_voices_11am.ps1
```

## 1. إعداد البيئة والفحص

### إعداد جهاز جديد

```powershell
pip install -r D:\WhatsApp_Bridge_Concept\requirements.txt
py -3.12 -m pip install onnxruntime numpy imageio-ffmpeg
```

راجع `.env.example`، ثم جهّز `config/local_paths.json` و`voice_transcriber/keys.json` محلياً. الملفان محجوبان في `.gitignore`.

### الفحص الكامل

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\run_smoke_test.ps1
```

أو شغّل الفحوص منفردة:

```powershell
python -X utf8 -m unittest discover -s D:\WhatsApp_Bridge_Concept\tests -v
python -X utf8 -m pytest -q
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py evals
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py verify --public-repo
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py tools-audit
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py smoke-live
```

علامات النجاح:

- `pytest`: كل الاختبارات ناجحة بدون تخطٍ.
- `verify --public-repo`: القيمة `"ok": true` و`"error_count": 0`.
- `evals`: القاموس والحقن والنوايا كلها ناجحة.
- `voice`, `vision`, `chat_organizer`, و`public_guard`: حالتها ناجحة في مخرج smoke test.

## 2. تشغيل العامل

### العامل الكامل

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_worker.ps1
```

للمراجعة والتحديث كل 30 دقيقة مع الرفع:

```powershell
.\scripts\start_worker.ps1 -AutoReviewMin 30 -AutoPush
```

### الفويسات فقط وانتظار 11:00 صباحاً

الأمر المختصر المعتمد:

```powershell
.\scripts\start_voices_11am.ps1
```

وهو يشغّل داخلياً:

```powershell
.\scripts\start_worker.ps1 -VoicesOnly -SleepUntil11Am
```

- `-SleepUntil11Am`: عند نفاد الكوتا يظل العامل شغالاً وينام حتى موعد الاستئناف التالي عند `11:00 AM` بتوقيت القاهرة.
- `-ExitOnQuota`: يحفظ حالة التوقف ثم يخرج فوراً عند نفاد الكوتا.
- ممنوع جمع `-SleepUntil11Am` و`-ExitOnQuota`؛ السكربت يرفض الجمع بينهما برمز خروج `2`.
- الإيقاف اليدوي الآمن: `Ctrl+C`.

للخروج عند نفاد الكوتا بدلاً من الانتظار:

```powershell
.\scripts\start_worker.ps1 -VoicesOnly -ExitOnQuota
```

### تسجيل مهمة Windows يومية عند 11:05

نفّذ PowerShell كحساب المستخدم الذي سيشغّل المهمة:

```powershell
cd D:\WhatsApp_Bridge_Concept
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_11am_voice_task.ps1 -Register
Get-ScheduledTask -TaskName 'WhatsAppBridge_VoicesOnly_1105'
```

لتغيير الوقت:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_11am_voice_task.ps1 -Register -At 11:05
```

لإلغاء المهمة:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_11am_voice_task.ps1 -Unregister
```

مهم:

- الوقت هو وقت ويندوز المحلي، فاضبط المنطقة الزمنية على القاهرة.
- الجهاز لازم يكون شغال وصاحي، والمستخدم مسجل الدخول وفق إعداد المهمة الحالي.
- `StartWhenAvailable` يشغّل المهمة عند أول فرصة لو فات موعدها، لكنه لا يوقظ جهازاً مطفياً.
- المهمة تستخدم `ExecutionPolicy Bypass` لهذه العملية فقط، ولا تغيّر سياسة الجهاز دائماً.

## 3. حزمة Google Drive + Colab للفويسات

### الخطوة 1: معاينة التصدير بدون كتابة

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\drive_voice_sync.ps1 -Action export -Limit 100 -BatchSize 500 -DryRun
```

### الخطوة 2: تصدير الحزمة

```powershell
.\scripts\drive_voice_sync.ps1 -Action export -Limit 0 -BatchSize 500
```

المسار الافتراضي:

```text
D:\WhatsApp_Bridge_Concept\workspaces\drive_voice_bundle
```

يمكن تحديد مسار آخر بـ `-BundleDir`. قيمة `-Limit 0` تعني كل العناصر المتبقية، و`-BatchSize` يقسم الملفات إلى مجلدات `batch_001`, `batch_002` وهكذا.

قبل الرفع تأكد أن الحزمة تحتوي على:

- `manifest.jsonl`.
- `colab_transcribe_drive.py`.
- `glossary.json` ومعه ملفات القاموس/الأدوار المتاحة.
- `README_COLAB_UPLOAD.md`.
- لا تحتوي على `keys.json` أو `.env` أو أي مفاتيح API حية.

### الخطوة 3: رفع الحزمة إلى Google Drive

ارفع مجلد `drive_voice_bundle` كاملاً إلى `MyDrive` بدون تغيير بنية مجلدات `batch_*` أو `manifest.jsonl`.

### الخطوة 4: تشغيل خلايا Colab

الخلية الأولى:

```python
from google.colab import drive
drive.mount('/content/drive')
```

الخلية الثانية:

```python
!pip install -q google-generativeai
```

أضف Secret باسم `GEMINI_API_KEYS` من لوحة Secrets في Colab، وفعّل إتاحته للـ notebook. لا تكتب المفتاح داخل الخلية.

الخلية الثالثة:

```python
import os
from google.colab import userdata

os.environ['GEMINI_API_KEYS'] = userdata.get('GEMINI_API_KEYS')
os.environ['GEMINI_MODEL'] = 'gemini-2.5-flash'
BUNDLE_DIR = '/content/drive/MyDrive/drive_voice_bundle'
```

الخلية الرابعة:

```python
!python "$BUNDLE_DIR/colab_transcribe_drive.py" "$BUNDLE_DIR"
```

يمكن تغيير `GEMINI_MODEL` عند الحاجة. الافتراضي داخل السكربت هو `gemini-2.5-flash`.

### الخطوة 5: الاستئناف التلقائي

- النتائج تُكتب داخل `outputs/`.
- `outputs/run_state.json` يسجل حالة التشغيل.
- الملف المكتمل لا يُتخطى إلا لو `status=done` والنص غير فارغ وبصمة `sha256` مطابقة للملف الأصلي.
- إعادة تشغيل خلية التنفيذ آمنة: العناصر السليمة المكتملة تُتخطى، والفاشلة أو الناقصة يعاد التعامل معها.

### الخطوة 6: تنزيل النتائج والاستيراد

نزّل أو زامن مجلد `outputs/` مع بقاء `manifest.jsonl` متاحاً في الحزمة، ثم نفّذ:

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\drive_voice_sync.ps1 -Action import
```

لو نزّلت الحزمة لمسار مختلف:

```powershell
.\scripts\drive_voice_sync.ps1 -Action import -BundleDir 'D:\Path\To\drive_voice_bundle'
```

الاستيراد idempotent، ويتحقق من `msg_id`, `status=done`, النص، و`sha256` قبل تحديث قاعدة البيانات.

- **استيراد مخرجات مسارات Google Drive الأربعة مباشرة بدون `manifest.jsonl` (`msgstore_fallback`):** لو نزّلت مجلد `outputs/` (ملفات `<file_stem>.json` أو `.md` مثل تشغيل `pijsal1 | 0%_أمامي` وبقية المسارات الـ 4) مباشرة داخل مجلد على جهازك بدون `manifest.jsonl`، نفّذ نفس الأمر:

```powershell
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py import-voice-drive --input-dir 'D:\Path\To\outputs'
```

المحرك يربط `file_stem` أو `rel_path` تلقائياً بـ `msgstore.db` في الذاكرة (`O(1)` lookup)، يقبل `"msg_id": null`، يتجاهل ملفات التحكم (`run_state.json`, `_voices_index.json`, `manifest.json`), ويسجّل `provider="drive_scheduled"` واسم الـ `account_lane` بدون حذف أو تكرار.

## 4. تشغيل منظم المحادثات

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_organizer.ps1
```

أو:

```powershell
python -X utf8 -u D:\WhatsApp_Bridge_Concept\cli.py run-organizer
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py net-usage
```

شغّل `start_organizer.ps1` أو `start_worker.ps1` كل واحد على حدة لتقليل الضغط على `state/pipeline.db` وحصة المزودين.

## 5. تشغيل بوت تليجرام

```powershell
cd D:\WhatsApp_Bridge_Concept
.\scripts\start_bot.ps1
```

أو:

```powershell
python -X utf8 -u D:\WhatsApp_Bridge_Concept\telegram_bot\smart_sales_bot.py
```

الإيقاف الآمن بـ `Ctrl+C`. لفحص العمليات والحالة:

```powershell
.\scripts\check_status.ps1
```

## 6. مزامنة المشروع بعد انتهاء المنظم

بعد تأكيد `state: "all_organized_done"` في `state/organizer_status.json`:

```powershell
cd D:\WhatsApp_Bridge_Concept
python -X utf8 cli.py bot-brain
python -X utf8 cli.py export-missing-transcripts
python -X utf8 cli.py sync-temporal --limit 6000
python -X utf8 cli.py rebuild-index --upgrade-tracked
python -X utf8 cli.py audit-org
python -X utf8 cli.py sync
python -X utf8 cli.py tools-audit --sync
python -X utf8 cli.py pack-shards
python -X utf8 cli.py verify --public-repo
```

## 7. المراجعة وGitHub

دورة مراجعة وتحديث ورفع:

```powershell
python -X utf8 D:\WhatsApp_Bridge_Concept\cli.py loop-cycle
```

للمراجعة بدون Push أضف `--no-push`.

لتثبيت LazyGit وتشغيله:

```powershell
winget install JesseDuffield.lazygit
cd D:\WhatsApp_Bridge_Concept
lazygit
```

الاختصارات الأساسية: الأسهم و`Tab` للتنقل، `Space` للـ Stage، `c` للـ Commit، `P` للـ Push، `p` للـ Pull، و`q` للخروج.

---

## 8. أوامر Sprint 13 الجديدة (`Hybrid RAG` + `Sales FSM Shadow` + `Self-Play`)

```powershell
cd D:\WhatsApp_Bridge_Concept

# 1) بناء الفهرس الهجين المشتق (SQLite FTS5 BM25 + الحقائق ثنائية الزمن + تطبيع الفرانكو Arabizi)
python -X utf8 cli.py build-rag --max-transcripts 500

# 2) بحث عربي أو فرانكو فوري في المعرفة والتفريغات
python -X utf8 cli.py search-rag --query "3ayz PS5 bkam" --top-k 5

# 3) اختبار المبيعات والاعتراضات عبر آلة الحالات الحتمية (وضع الظل read-only افتراضياً)
python -X utf8 cli.py sales-fsm --customer test_1 --text "السعر غالي اوي"

# 4) تشغيل محاكاة Self-Play المعزولة (12 سيناريو ذهبي + 12 اختبار حقن واحتيال في Sandbox نظيف)
python -X utf8 cli.py self-play --probe-rag
```
