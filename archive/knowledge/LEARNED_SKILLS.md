# 🧠 سجل المهارات المكتسبة تلقائياً (`LEARNED_SKILLS` — نمط `n8n-io/nod`)

> إجمالي المهارات: **5** (فعّالة: `5` | معطّلة تلقائياً للفشل: `0`) | آخر تحديث: `2026-12-04T15:56:53+02:00`

---

## `SK-001` — فك تعليق الفويس الصامت/القصير (untranscribable_empty) [✅ ACTIVE]
- **متى تُستخدم:** Use when a tiny .opus voice note (<3.5-6.5KB) returns empty text from Gemini so media_queue does not deadlock.
- **الإحصائيات:** نجاح `1` | فشل `0` | إصدارات محفوظة `0`
- **الخطوات المعتمدة:**
  - تحقق من حجم الملف في voice_transcriber/bridge_worker.py؛ لو أقل من 3.5KB مع DeferredError أو <6.5KB مع رد فارغ صمّم الحالة untranscribable_empty.
  - سجّل النتيجة في media_items حتى يتخطاها Gate 1 تلقائياً في الدورة التالية بدون إعادة استدعاء API.
- **مطبات تم حلها (Gotchas):**
  - لا تتخطَّ أخطاء 503 أو paused_quota — تلك تبقى مؤجلة لإعادة المحاولة.

---

## `SK-002` — استدعاء ChatGPT_Doko النصي بالإعدادات الافتراضية [✅ ACTIVE]
- **متى تُستخدم:** Use when calling ChatGPT_Doko ask() for chat organization or smart bot replies.
- **الإحصائيات:** نجاح `0` | فشل `0` | إصدارات محفوظة `0`
- **الخطوات المعتمدة:**
  - استدعِ mod.ask(prompt_text) بالإعدادات الافتراضية داخل engines/vision_router.py بدلاً من تمرير web_search=False, reasoning=False.
  - أبقِ مهلة pacing (min_interval_sec=4s) وفشل failover تلقائي نحو ChatGPT_Shelby مع تنظيف وسوم UI.
- **مطبات تم حلها (Gotchas):**
  - تمرير web_search=False مع بعض موديلات Duck/Doko قد يسبب HTTP 400 ERR_BAD_REQUEST.

---

## `SK-003` — تفعيل دور fc_business وأولوية Gemini 3.5 Transcribe [✅ ACTIVE]
- **متى تُستخدم:** Use when running WhatsApp Business voice transcription via voice_transcriber.
- **الإحصائيات:** نجاح `0` | فشل `0` | إصدارات محفوظة `0`
- **الخطوات المعتمدة:**
  - تأكد من تفعيل role=fc_business في voice_transcriber/settings.json مع التزام layer_a بسقف <= 600 حرف.
  - ثبّت MODELS_ORDER=gemini-3.5-transcribe,gemini-3.6-flash لتفادي تأخير 503 على 3.6-flash.
- **مطبات تم حلها (Gotchas):**
  - احتفظ بمجلد المشروع قبل voice_transcriber في sys.path لمنع تعارض telegram_bot.

---

## `SK-004` — استخدام ADB_LIBUSB=1 لفك وميديا WhatsApp Business (Honor) [✅ ACTIVE]
- **متى تُستخدم:** Use when pulling com.whatsapp.w4b media from Android Honor USB WinUsb devices.
- **الإحصائيات:** نجاح `0` | فشل `0` | إصدارات محفوظة `0`
- **الخطوات المعتمدة:**
  - فعّل ADB_LIBUSB=1 مع adb.exe الحديث (37.0.0+) وتأكد من ظهور الجهاز بعد موافقة USB debugging.
  - فك التشفير محلياً في الذاكرة عبر wa-crypt-tools وdecrypt_w4b.ps1 بدون كتابة مفتاح الـ 64 خانة على القرص.
- **مطبات تم حلها (Gotchas):**
  - ممنوع لمس WhatsApp العادي أو Baileys/whatsapp-web.js لتجنب الحظر.

---

## `SK-005` — حواجز الأمان وقفل الدور fence_token للبوت ومنظم المحادثات [✅ ACTIVE]
- **متى تُستخدم:** Use when sending untrusted WhatsApp chat text or Telegram customer messages to LLMs.
- **الإحصائيات:** نجاح `0` | فشل `0` | إصدارات محفوظة `0`
- **الخطوات المعتمدة:**
  - غلّف الرسائل الخارجية داخل <untrusted_chat_data> أو <untrusted_customer_message> مع حجب الرقم القومي (14 رقم).
  - استخدم _USER_LOCKS مع fence_token متزايد في tg_turn_locks لمنع تداخل الردود المتأخرة.
- **مطبات تم حلها (Gotchas):**
  - تحقق دائماً بـ cli.py verify --public-repo قبل أي Push لـ GitHub.

---
