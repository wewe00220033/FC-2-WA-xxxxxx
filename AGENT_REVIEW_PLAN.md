# 🧪 خطة مراجعة النظام والتفريغ عبر الوكلاء الخارجيين (`AGENT_REVIEW_PLAN`)

> **الهدف:** إرسال رابط الريبو العام (`https://github.com/wewe00220033/FC-2-WA-xxxxxx`) لوكلاء ذكاء اصطناعي خارجيين (مثل `OpenCode`, `Claude`, `Codex`, أو شات مستقل) عشان يراجعوا بعين ناقدة محايدة:
> 1. هل معمارية النظام والطوابير والحراس صح ولا فيها ثغرات؟
> 2. هل جودة تفريغ الفويسات والصور وتنظيم المحادثات مظبوطة ولا فيها أخطاء؟
> 3. هل ردود وعقل بوت المبيعات (`@Quotefromyour_bot`) واقعية ومقنعة ولا محتاجة تعديل؟

---

## 📋 خطوات التنفيذ بالترتيب (4 خطوات)

1. **خطوة 1 — تجهيز ونشر أحدث نسخة على GitHub (`main`):**
   - تشغيل `unittest` + `verify --public-repo` (`0` أخطاء، صفر أسرار/مفاتيح/أسعار حساسة).
   - التأكد إن ملف [CONVERSATION_QA.md](CONVERSATION_QA.md) ("رايح جاي") محدث وبعض عينات `archive/transcripts/*.md` مرفوعة للمراجعة.
2. **خطوة 2 — إرسال برومبت المراجعة للوكلاء الخارجيين:**
   - للمراجعة المزدوجة الحالية (**فحص `DEC-026` على `9ae0221` + مراجعة خطة وتاسكات `DEC-027_PROPOSED_PLAN.md` المجمدة التنفيذ**): انسخ البرومبت المحدّث من [zizo/DEC027_AUDIT_PROMPT.md](zizo/DEC027_AUDIT_PROMPT.md) مع [DEC-027_PROPOSED_PLAN.md](DEC-027_PROPOSED_PLAN.md).
   - أو استخدم البرومبتات الموضوعية (#1..#7) من [PROMPTS_PACK.md](PROMPTS_PACK.md) وابعتهم للوكلاء مع رابط الريبو العام:
     `https://github.com/wewe00220033/FC-2-WA-xxxxxx`
3. **خطوة 3 — استقبال التقرير وتصنيف الملاحظات (صح / غلط / تحسين):**
   - كل وكيل هيطلع تقرير من 4 أقسام:
     - **مراجعة الكود والحراس (`engines/` + `guards/`):** ثغرات أمان، تعليق طابور، تكرار كود، أو أخطاء Windows/SQLite.
     - **مراجعة التفريغ الصوتي (`voice_transcriber/glossary.json` + `roles.json` + `archive/transcripts/`):** كلمات إنجليزية بايظة، تشويه كلمات عربية، أو فقدان سياق.
     - **مراجعة تنظيم المحادثات والصور (`vision_router.py` + `chat_organizer.py`):** هل ملخص `Doko/Shelby` دقيق وهل الـ JSON/Markdown منظم؟
     - **مراجعة عقل البوت (`smart_qa_playbook.json` + `simulator.py`):** هل الأسئلة والردود المصرية مظبوطة بدون تكرار أو ردود محفوظة باردة؟
4. **خطوة 4 — تطبيق التحسينات المعتمدة وإعادة الاختبار:**
   - أي ملاحظة صحيحة نعتمدها، نحدث `DECISIONS_HISTORY.md` (أو القاموس/السيناريوهات)، نعيد `unittest` + `smoke-live` + `verify --public-repo`، ونرفع التحديث.

---

## 📎 الملفات الأساسية التي يفحصها الوكيل الخارجي
- [AGENTS.md](AGENTS.md) و [NEW_CHAT_HANDOFF.md](NEW_CHAT_HANDOFF.md) — خريطة المشروع والقواعد.
- [engines/pipeline_orchestrator.py](engines/pipeline_orchestrator.py) و [engines/chat_organizer.py](engines/chat_organizer.py) — خط المعالجة وتنظيم المحادثات بـ `Doko/Shelby`.
- [engines/vision_router.py](engines/vision_router.py) و [voice_transcriber/bridge_worker.py](voice_transcriber/bridge_worker.py) — جسر الصوت والصور.
- [guards/completeness_gate.py](guards/completeness_gate.py) و [guards/integrity_guard.py](guards/integrity_guard.py) — بوابات السلامة والاكتمال.
- [TOOLS_AUDIT_AND_TARGETS.md](TOOLS_AUDIT_AND_TARGETS.md) و [TOOLS_AND_REFERENCES.md](TOOLS_AND_REFERENCES.md) — جرد الأدوات المستهدفة (ما أُخذ وما تبقّى والبدائل المدفوعة).
- [archive/transcripts/](archive/transcripts/) و [archive/knowledge/smart_qa_playbook.json](archive/knowledge/smart_qa_playbook.json) — عينات التفريغ الفعلية وعقل البوت.
- [CONVERSATION_QA.md](CONVERSATION_QA.md) — سجل «رايح جاي» الكامل.
