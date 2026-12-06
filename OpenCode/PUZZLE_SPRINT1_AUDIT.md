# 🧩 Puzzle Sprint 1: Deep Audit & Architecture Blueprint

> **المرجع:** كومِت `a20ff24` (تم التحقق بـ `git rev-parse --short HEAD`) · التاريخ `2026-12-06`.
> **النطاق:** جرد وتصميم فقط. الملف الوحيد المعدّل هو `OpenCode/PUZZLE_SPRINT1_AUDIT.md`.
> **الأدلة:** كل استنتاج مربوط بـ `ملف:سطر`. البنود الموسومة **[تحقق-S2]** يلزم إعادة قراءتها قبل البناء لأن مخرج الأداة اتضغط أو انقطع.

## 0. الملخص التنفيذي

- أساسات الحماية موجودة: حارس إعدادات التسعير (`engines/pricing_calculator.py:268-287`)، وقائمة بيضاء لأرقام رد البوت (`telegram_bot/simulator.py:409-461`)، وتبديل مزودين عند الخطأ (`engines/vision_router.py:320-389`).
- **P0:** مفيش حلقة «اكتشف المخالفة ← رجّع الخطأ للمزود ← ولّد تاني». أول نص غير فارغ وغير مرفوض بيتقبل (`engines/vision_router.py:364-388`).
- **P0:** التسعير الحي غير منشور وكل الشرائح والرسوم `null` (`config/pricing_live.json:3,21-25,34-39`).
- **P1:** أدوات عقود البازل مسجلة كـ `target` لكن غير مستوردة. `pluggy` و`pydantic` متاحان محلياً؛ `jsonschema` و`pydantic_settings` و`tenacity` غير متاحة؛ و`requirements.txt:2` يحتوي `requests` فقط.
- **P1:** ملفات المعرفة غير موحدة تحت قارئ سياق ونية واحد؛ بعضها يُكتب ولا يُستهلك وقت الرد.

## 1. المدخلات المرجعية

- `OpenCode/PUZZLE_ARCHITECTURE_BRIEF.md:8-12`: قاعدة سياق ونية تفهم المالك والعميل مسبقاً، بأنماط `Mem0 + Letta + Zep/Graphiti + nod` فوق `SQLite + FTS5 + JSON Schema` من غير Docker/Neo4j/PyTorch.
- `OpenCode/PUZZLE_ARCHITECTURE_BRIEF.md:13-14`: نواة قطع مستقلة بعقود `pluggy + Pydantic/jsonschema` وإعادة محاولة بتغذية الخطأ وإعدادات صارمة.
- `zizo/ZIZO_VERBATIM_REQUIREMENTS_360.md:105-125`: اتقرت؛ ناتج القراءة اتضغط. المتطلبات المؤكدة من نص المهمة: الأقل كمية سعر مليونها أقل، كشف `800 vs 8000`، وإعادة التوليد بتغذية الخطأ عبر المزودين الضعاف. **[تحقق-S2: إعادة قراءة حرفية]**.
- `TOOLS_AUDIT_AND_TARGETS.md:195-245`: اتقرت وقورنت بكتالوج الـ67 أداة.
- `state/organizer_status.json`: اتقرا؛ تفاصيله اتضغطت. الحالة المرجعية في `AGENTS.md` هي `5,265 / 5,265`. **[تحقق-S2]**.

## 2. جرد `archive/knowledge/*`

- `smart_qa_playbook.json`: **مربوط فعلياً** في `telegram_bot/smart_sales_bot.py:115` و`telegram_bot/simulator.py:733`، ومعه اختبار تسميم في `tests/test_persona_guard.py:186-204`.
- `zizo_persona_style.json`: **مربوط** في `telegram_bot/simulator.py:734`، ويُضمّن في البرومبت عند `:938`.
- `business_menu_schema.json`: **مربوط**؛ إعداده `config/settings.json:163`، والمزامنة/البحث/الأسئلة الجديدة في `engines/menu_catalog.py:223,290,331`.
- `learned_skills.json` و`LEARNED_SKILLS.md`: **ربط جزئي**؛ الكتابة والتقرير في `engines/entity_memory.py:219,283`، والرندر في `:190`، والفحص في `guards/integrity_guard.py:167-169`. وقت الرد لا يدخل إلا أول ستة IDs في البرومبت (`telegram_bot/simulator.py:935`)، ولا يغيّر مسار التنفيذ.
- `entity_memories.json`: **يُكتب** من `engines/pipeline_orchestrator.py:13,668` ويُدمج من `cli.py:437-438`. لم يظهر قارئ له داخل `telegram_bot/` وقت الرد. **[تحقق-S2]**.
- `vision_patterns.json` و`loop_insights.json`: **ربط وقت البناء فقط** في `engines/bot_brain_builder.py:157-158`، وليس قراءة مباشرة من البوت.
- `session_context_schema.json`: **يُكتب ولا يُقرأ وقت التشغيل**؛ الكتابة في `engines/knowledge_miner.py:374-394` والتوثيق في `engines/dossier_sync.py:121`. ده مدخل مباشر لـ`context_intent_brain.py`.
- `faq_patterns.json`: ظهر في الاختبارات (`tests/test_bridge_core.py:258`)؛ قارئ التشغيل المباشر لم يظهر في المخرج الكامل. **[تحقق-S2]**.
- `owner_reply_audit.json` و`pricing_history.json`: لم يظهر استهلاك مباشر وقت التشغيل. ذاكرة الزمن جاهزة في `engines/bitemporal_memory.py:85,186` لكنها مستعملة حالياً في التقييمات والاختبارات (`evals/run_evals.py:17,158-171` و`tests/test_bridge_core.py:777,873-875`) لا في التسعير الحي.

**الحكم:** المربوط مباشرة 3 ملفات، والمربوط جزئياً/وقت البناء 4، وشبه المهجور أو التخطيطي 3 على الأقل: `session_context_schema`, `owner_reply_audit`, `pricing_history`.

## 3. السكريبتات والمحركات والحراس

### الموجود

- `scripts/*.ps1`: خمسة ملفات: `start_worker.ps1`, `start_organizer.ps1`, `start_bot.ps1`, `run_smoke_test.ps1`, `check_status.ps1`. مفيش سكريبت مستقل لحارس قفزات الأسعار.
- `guards/*.py`: `integrity_guard`, `completeness_gate`, `checkpoint_arbiter_guard`, `persona_guard`, `untrusted_fence`, `public_repo_sanitizer`, `prompts_pack_guard`, `tools_audit_guard`. مفيش `pricing_guard.py` مستقل.
- `guards/integrity_guard.py:23,36,63,94,107,129,151,180` يقسم الفحوص، ونقط الدخول `validate_project` و`validate_public_repo_ready` في `:209,241`.
- `tests/`: ثمانية ملفات اختبار؛ تغطية التسعير الأساسية في `tests/test_enterprise_suite.py:138-197,384-409,588-592`.
- `engines/gan_trainer.py` أقرب نمط قائم للمراجعة الذاتية: `verify_four_layers_with_self_review` مستخدمة من `cli.py:571`، و`_replies_agree` مختبرة في `tests/test_enterprise_suite.py:553,675`. يلزم تقييم إعادة استخدامه في S2.

### التسعير المتدرج

- الشرائح معرفة في `engines/pricing_calculator.py:44-57`: صغيرة `50K..<500K`، متوسطة `500K..<1M`، كبيرة `1M..50M`؛ والعتبات في `:34-43`.
- الاتجاه المطلوب ممثل في الاختبارات: قبول `small 800 < mid 900 < large 950 < sell 1000` عند `tests/test_enterprise_suite.py:591`، ورفض `small 80` مع `large 950` عند `:590`.
- حارس الحفظ `validate_pricing_config` في `pricing_calculator.py:268-287`؛ توثيقه عند `:270-271` يذكر منع الشرائح المعكوسة، قفزات `+1000`، تجاوز البيع، وهامش الربح المنخفض.
- حدود الأمان في `config/settings.json:378-380`: نسبة شراء/بيع `0.5`، هامش `25`، رسم أقصى `50%`.
- حارس الرد في `telegram_bot/simulator.py:409-461` يجمع الأرقام المسموحة من العرض النشط ويربط الاتجاه/الشريحة (`:432-440`). استخراج الأرقام معرف في `:370,393,399` ومستعمل في `:482,487,536`.

### الفجوات

- **W1/P0:** `ask_text_with_failover` يقبل أي نص غير فارغ وغير مرفوض (`engines/vision_router.py:364-388`). مفيش feedback من حارس الأسعار للمزود.
- **W2/P0:** كشف القفزة عند حفظ الإعدادات، أما رد المزود فيُرفض بعضوية `set[float]` (`simulator.py:413`) من غير تصنيف `x10/extra_zero/wrong_tier`، وبالتالي مفيش تغذية دقيقة.
- **W3/P0:** `config/pricing_live.json` غير منشور وفارغ (`:3,21-25,34-39`). كمان `AGENTS.md` يعتبر `state/pricing_live.json` المسار الحي؛ مطلوب مصدر حقيقة واحد. **[تحقق-S2]**.
- **W4/P1:** مطلوب فرض `small ≤ mid ≤ large ≤ sell` واختبار property-based يغطي `50K..50M` ويتأكد إن إجمالي السعر لا ينخفض مع زيادة الكمية. باقي جسم `validate_pricing_config` بعد `:296` يلزم إعادة قراءته. **[تحقق-S2]**.
- **W5/P1:** `pricing_calculator.py:42` يذكر `reject_mid_small_labels: [100K,200K]` بينما `tests/test_enterprise_suite.py:409` يحسب `100K`. لازم تحديد المعنى المقصود.
- **W6/P1:** المزودان hard-coded في `telegram_bot/simulator.py:921` كـ`doko,shelby`، ضد `Zero Hardcoding`.
- **W7/P2:** حارس التسعير موزع بين المحرك والمحاكي، ومش Gate مستقل داخل `guards/` مربوط بـ`cli.py verify`.

## 4. مقارنة كتالوج الـ67 أداة

### موجودة في الكتالوج وغير مربوطة

- فحص imports الفعلي وجد `requests` (`telegram_bot/smart_sales_bot.py:16`)، و`zstandard` (`engines/archive_packer.py:22`; `guards/public_repo_sanitizer.py:483`)، و`onnxruntime/imageio_ffmpeg` (`voice_transcriber/vad_gate.py:158,68`).
- لم يظهر import لـ: `pluggy`, `jsonschema`, `pydantic`, `pydantic_settings`, `tenacity`, `instructor`, `rapidfuzz`, `PyArabic`, `transitions`, `python-statemachine`, `DuckDB`, `bm25s`, `model2vec`, `semhash`, `FastEmbed`, `LightRAG`, `DSPy`, `pytest-rerunfailures`.
- فحص البيئة: المتاح `pluggy=True`, `pydantic=True`. وغير المتاح `jsonschema`, `pydantic_settings`, `tenacity`, `instructor`, `rapidfuzz`, `transitions`, `statemachine`, `hypothesis`, `bm25s`, `model2vec`, `semhash`, `mem0`, `letta`, `graphiti_core`, `sqlite_vec`, `fastembed`.
- `requirements.txt:1-10` لا يسجل أي مكتبة من دول؛ الاعتماد الأساسي الوحيد `requests>=2.31,<3.0` عند `:2`.

### التوصية

- S2: استخدام `pluggy` و`pydantic v2` المتاحين، مع fallback محلي لو dependency ناقصة.
- S3: retry loop محلية محدودة المحاولات بدل إضافة `tenacity` فوراً.
- S4: `SQLite + FTS5 + bitemporal_memory.py` الموجودين؛ `RapidFuzz/PyArabic` اختياريان لاحقاً.
- أدوات مفتوحة المصدر تستحق التقييم: `hypothesis` لاختبارات رتابة السعر، و`python-statemachine` أو `transitions` لمراحل المحادثة. قبل إضافتها لازم بحث حي GitHub/Reddit/HN طبقاً لـ`AGENTS.md`.

## 5. ملاحظات اتساق

- `NEW_CHAT_HANDOFF.md:14` يقول المتبقي `3,646` من `3,682`، بينما `:60` يقول `3,662`. المصدر لازم يكون `state/organizer_status.json` فقط.
- `config/settings.json:156-169` يسجل ملفات المعرفة لكن لا يسجل `loop_insights.json`؛ المسار مبني يدوياً في `bot_brain_builder.py:158`.
- التسعير يُستدعى من `simulator.py:863,870,895`، و`smart_sales_bot.py:307,438`، و`cli.py:557,562`. عقد S3 لازم يغطي كل نقاط الدخول.

## 6. Blueprint الدفعات القادمة

### Sprint 2: نواة البازل والعقود

- إنشاء `engines/puzzle_kernel.py` و`engines/puzzle_contracts.py`.
- `PuzzleSpec` وhooks: `resolve_context`, `quote_price`, `guard_reply`, `regenerate`.
- عقود Pydantic: `PieceInput`, `PieceOutput`, `GuardVerdict`.
- إعداد `puzzle_kernel` في `config/settings.json` لترتيب القطع والمزودين، وحل W6.
- تشغيل Shadow Mode من غير تغيير السلوك الحالي.
- اختبار: قطعة بعقد مكسور تُرفض، الترتيب ثابت، والنظام يعمل من غير `jsonschema`.

### Sprint 3: التسعير وحارس القفزات وإعادة التوليد

- إنشاء `guards/pricing_jump_guard.py` بتصنيفات `x10`, `x0.1`, `extra_zero`, `wrong_tier`, `wrong_direction`, `not_in_whitelist`.
- إعادة استخدام `_collect_allowed_pricing_values` (`simulator.py:409`) وأنماط استخراج الأرقام (`:370,393,399`).
- فرض `small ≤ mid ≤ large ≤ sell` وحد أقصى للفرق بين الشرائح (اقتراح `25%` يحتاج موافقة المالك).
- wrapper: `generate → guard → feedback(نوع الخطأ + القيمة الصحيحة) → retry`، بحد `N=2` لكل مزود ثم المزود التالي.
- Fail-safe: رد قالب بلا رقم + تسجيل سؤال للمالك لو فشل الجميع.
- اختبارات `800/8000`، صفر زائد، اتجاه معكوس، ومزود يخطئ ثم يصحح.

### Sprint 4: قاعدة السياق والنية

- إنشاء `engines/context_intent_brain.py` بدالة `build_context_card(actor_id, role)`.
- دمج `entity_memories`, `session_context_schema`, `bitemporal_memory.get_fact_as_of` (`:186`), `learned_skills`, و`menu_catalog.lookup_menu_answer` (`:290`).
- مصنف نية حتمي أولاً (قواعد + FTS5)، والـLLM احتياطي داخل `untrusted_fence`.
- فصل صارم بين ذاكرة المالك/المفوّض وذاكرة العميل؛ ممنوع تسريب بطاقة المالك للعميل.

### Sprint 5: الربط والاختبارات الشاملة

- ربط النواة بنقاط التسعير في `simulator.py`, `smart_sales_bot.py`, `cli.py` خلف feature flag.
- إضافة Gate تسعير إلى `cli.py verify` وسكريبت `scripts/run_pricing_guard_tests.ps1`.
- إضافة حقن وقفزات أسعار إلى `evals/run_evals.py` واختبارات property-based.
- توحيد أرقام الـhandoff من `organizer_status.json`.
- تشغيل `unittest`, `pytest`, `cli.py verify`, و`cli.py verify --public-repo` بعد آخر تعديل.

## 7. قرارات مطلوبة قبل Sprint 2/3

- تأكيد اتجاه التدرج `small < mid < large`.
- تحديد أقصى نسبة قفزة بين شريحتين.
- حسم هل `100K/200K` مقبولان أم المقصود رفضهما كـlabels فقط.
- تحديد مصدر الحقيقة: `config/pricing_live.json` أم `state/pricing_live.json`.
- إدخال أسعار الشرائح الحقيقية قبل تفعيل النشر.

## 8. الخطوات التالية

1. إعادة قراءة كل بند **[تحقق-S2]** حرفياً قبل أي تعديل كود.
2. بحث حي GitHub/Reddit/HN قبل إضافة `hypothesis` أو state-machine للكتالوج.
3. تنفيذ Sprint 2 في ملفات جديدة أولاً وبـShadow Mode.
4. استمرار منع لمس `.agents/memory/CHANGELOG_DECISIONS.md` و`D:\SMS\.Open-Code-InfinAll.ai` أو تغيير الموديل.

<!-- END OF PUZZLE_SPRINT1_AUDIT -->
