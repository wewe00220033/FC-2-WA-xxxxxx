# -*- coding: utf-8 -*-
"""Dynamic contact & group entity manager with stable sequential IDs and folder classification."""

from __future__ import annotations

import pathlib
from typing import Any

from engines.store import (
    atomic_write_json,
    atomic_write_text,
    load_settings,
    normalize_identifier,
    now_iso,
    read_json,
    resolve_cfg_path,
)


def _format_entity_id(settings: dict[str, Any], seq: int) -> str:
    fmt = settings.get("id_format", {})
    prefix = str(fmt.get("prefix", "WA"))
    sep = str(fmt.get("separator", "-"))
    pad = int(fmt.get("pad_width", 6))
    return f"{prefix}{sep}{seq:0{pad}d}"


def _resolve_category_dir(
    root: pathlib.Path,
    settings: dict[str, Any],
    entity_type: str,
    category: str,
) -> tuple[pathlib.Path, dict[str, Any]]:
    classes = settings.get("classifications", {})
    if entity_type not in classes:
        raise ValueError(f"Unknown entity_type '{entity_type}'. Allowed: {list(classes)}")
    type_map = classes[entity_type]
    if category not in type_map:
        raise ValueError(f"Unknown category '{category}' for '{entity_type}'. Allowed: {list(type_map)}")
    cat_cfg = type_map[category]
    target_dir = (root / cat_cfg["dir"]).resolve()
    target_dir.relative_to(root.resolve())
    return target_dir, cat_cfg


def ensure_archive_structure(root: str | pathlib.Path) -> list[str]:
    """Create all configured contact/group classification directories and initial registry dynamically."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    created: list[str] = []
    for entity_type, cats in settings.get("classifications", {}).items():
        for category, cat_cfg in cats.items():
            d = (root_path / cat_cfg["dir"]).resolve()
            d.relative_to(root_path)
            d.mkdir(parents=True, exist_ok=True)
            created.append(f"{entity_type}/{category} -> {cat_cfg['dir']}")
    reg_path, reg = _load_registry(root_path, settings)
    if not reg_path.is_file():
        _save_registry(root_path, settings, reg_path, reg)
    return created


def _render_entity_markdown(entity: dict[str, Any], label_ar: str) -> str:
    lines = [
        f"# بطاقة كيان `{entity['entity_id']}` — {entity.get('display_name') or entity['identifier']}",
        "",
        f"- **المعرف الثابت (`ID`):** `{entity['entity_id']}`",
        f"- **النوع:** `{entity['entity_type']}` | **التصنيف الحالي:** `{entity['category']}` ({label_ar})",
        f"- **المعرّف الأصلي (رقم/جروب):** `{entity['identifier']}`",
        f"- **تاريخ التسجيل:** `{entity['created_at']}` | **آخر تحديث:** `{entity['updated_at']}`",
        f"- **الملفات المرتبطة:** فويسات: `{entity.get('voices_count', 0)}` | صور: `{entity.get('images_count', 0)}`",
        "",
        "## 📝 الملاحظات وسياق الشغل",
        entity.get("notes") or "_(لا توجد ملاحظات مسجلة بعد)_",
        "",
        "## 🔄 سجل تغيّر التصنيف والحالة (الأقدم فوق ← الأحدث تحت)",
    ]
    for h in entity.get("history", []):
        lines.append(f"- `{h['timestamp']}` — `{h['action']}`: {h.get('detail', '')}")
    return "\n".join(lines)


def _render_archive_index(registry: dict[str, Any], settings: dict[str, Any]) -> str:
    entities = list(registry.get("entities", {}).values())
    counts: dict[str, int] = {}
    for ent in entities:
        key = f"{ent['entity_type']}/{ent['category']}"
        counts[key] = counts.get(key, 0) + 1

    lines = [
        "# فهرس أرشيف العملاء والتجار والجروبات (`ARCHIVE_INDEX`)",
        "",
        f"> إجمالي الحسابات والجروبات المسجلة بـ `ID` فريد: **{len(entities)}** | آخر تحديث: `{registry.get('updated_at', '-')}`",
        "",
        "## 📂 التوزيع حسب التصنيف (ديناميكي من `config/settings.json`)",
        "",
    ]
    for etype, cats in settings.get("classifications", {}).items():
        for cat, cfg in cats.items():
            c = counts.get(f"{etype}/{cat}", 0)
            lines.append(f"- **{cfg['label_ar']}** (`{etype}/{cat}`): `{c}` ملف في `{cfg['dir']}`")

    lines.extend(["", "## 🆔 قائمة الحسابات والجروبات المسجلة", ""])
    for ent in sorted(entities, key=lambda x: x["entity_id"]):
        lines.append(
            f"- **`{ent['entity_id']}`** — {ent.get('display_name') or ent['identifier']} "
            f"(`{ent['category']}`) ← `{ent['json_rel_path']}`"
        )
    return "\n".join(lines)


def _load_registry(root_path: pathlib.Path, settings: dict[str, Any]) -> tuple[pathlib.Path, dict[str, Any]]:
    reg_path = resolve_cfg_path(root_path, settings, "registry_json")
    reg = read_json(
        reg_path,
        default={"schema_version": "1.0", "updated_at": "", "key_to_id": {}, "entities": {}},
    )
    return reg_path, reg


def _save_registry(root_path: pathlib.Path, settings: dict[str, Any], reg_path: pathlib.Path, reg: dict[str, Any]) -> None:
    reg["updated_at"] = now_iso()
    atomic_write_json(reg_path, reg)
    archive_root = resolve_cfg_path(root_path, settings, "archive_root")
    atomic_write_text(archive_root / "ARCHIVE_INDEX.md", _render_archive_index(reg, settings))


def register_or_update_entity(
    root: str | pathlib.Path,
    *,
    identifier: str,
    entity_type: str,
    category: str,
    display_name: str = "",
    notes: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create or update a standalone entity file with an immutable sequential ID."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    target_dir, cat_cfg = _resolve_category_dir(root_path, settings, entity_type, category)
    target_dir.mkdir(parents=True, exist_ok=True)

    reg_path, reg = _load_registry(root_path, settings)
    lookup_key = f"{entity_type}:{normalize_identifier(identifier)}"
    ts = now_iso()

    existing_id = reg["key_to_id"].get(lookup_key)
    if existing_id:
        meta_rec = reg["entities"][existing_id]
        old_json = (root_path / meta_rec["json_rel_path"]).resolve()
        entity = read_json(old_json)
        if entity["category"] != category:
            reclassify_entity(root_path, entity_id=existing_id, new_category=category, reason="تحديث التصنيف عند الإدخال")
            _, reg = _load_registry(root_path, settings)
            meta_rec = reg["entities"][existing_id]
            old_json = (root_path / meta_rec["json_rel_path"]).resolve()
            entity = read_json(old_json)
        if display_name:
            entity["display_name"] = display_name.strip()
        if notes:
            entity["notes"] = notes.strip()
        if metadata:
            entity.setdefault("metadata", {}).update(metadata)
        entity["updated_at"] = ts
        entity["history"].append({"timestamp": ts, "action": "updated", "detail": "تحديث البيانات"})
        old_md = old_json.with_suffix(".md")
        atomic_write_json(old_json, entity)
        atomic_write_text(old_md, _render_entity_markdown(entity, cat_cfg["label_ar"]))
        meta_rec["display_name"] = entity["display_name"]
        _save_registry(root_path, settings, reg_path, reg)
        return {"entity_id": existing_id, "created": False, "path": str(old_json)}

    counter_path = resolve_cfg_path(root_path, settings, "id_counter_json")
    counter = read_json(counter_path, default={"last_seq": 0})
    next_seq = int(counter.get("last_seq", 0)) + 1
    entity_id = _format_entity_id(settings, next_seq)
    counter["last_seq"] = next_seq
    counter["updated_at"] = ts
    atomic_write_json(counter_path, counter)

    json_file = target_dir / f"{entity_id}.json"
    md_file = target_dir / f"{entity_id}.md"
    entity = {
        "entity_id": entity_id,
        "identifier": identifier.strip(),
        "normalized_identifier": normalize_identifier(identifier),
        "entity_type": entity_type,
        "category": category,
        "display_name": display_name.strip(),
        "notes": notes.strip(),
        "voices_count": 0,
        "images_count": 0,
        "metadata": metadata or {},
        "created_at": ts,
        "updated_at": ts,
        "history": [
            {
                "timestamp": ts,
                "action": "created",
                "detail": f"تسجيل مبدئي في تصنيف {category}",
            }
        ],
    }
    atomic_write_json(json_file, entity)
    atomic_write_text(md_file, _render_entity_markdown(entity, cat_cfg["label_ar"]))

    rel_json = json_file.relative_to(root_path).as_posix()
    reg["key_to_id"][lookup_key] = entity_id
    reg["entities"][entity_id] = {
        "entity_id": entity_id,
        "identifier": entity["identifier"],
        "entity_type": entity_type,
        "category": category,
        "display_name": entity["display_name"],
        "json_rel_path": rel_json,
    }
    _save_registry(root_path, settings, reg_path, reg)
    return {"entity_id": entity_id, "created": True, "path": str(json_file)}


def reclassify_entity(
    root: str | pathlib.Path,
    *,
    entity_id: str,
    new_category: str,
    reason: str = "",
) -> dict[str, Any]:
    """Move an existing entity file to a new category directory while keeping its ID immutable."""
    root_path = pathlib.Path(root).resolve()
    settings = load_settings(root_path)
    reg_path, reg = _load_registry(root_path, settings)
    meta_rec = reg["entities"].get(entity_id)
    if not meta_rec:
        raise KeyError(f"Unknown entity_id: {entity_id}")

    entity_type = meta_rec["entity_type"]
    old_cat = meta_rec["category"]
    new_dir, new_cfg = _resolve_category_dir(root_path, settings, entity_type, new_category)
    new_dir.mkdir(parents=True, exist_ok=True)

    old_json = (root_path / meta_rec["json_rel_path"]).resolve()
    old_md = old_json.with_suffix(".md")
    entity = read_json(old_json)

    ts = now_iso()
    entity["category"] = new_category
    entity["updated_at"] = ts
    entity["history"].append({
        "timestamp": ts,
        "action": "reclassified",
        "detail": f"{old_cat} -> {new_category}" + (f" ({reason})" if reason else ""),
    })

    new_json = new_dir / f"{entity_id}.json"
    new_md = new_dir / f"{entity_id}.md"
    atomic_write_json(new_json, entity)
    atomic_write_text(new_md, _render_entity_markdown(entity, new_cfg["label_ar"]))

    if old_json != new_json and old_json.exists():
        old_json.unlink()
    if old_md != new_md and old_md.exists():
        old_md.unlink()

    meta_rec["category"] = new_category
    meta_rec["json_rel_path"] = new_json.relative_to(root_path).as_posix()
    _save_registry(root_path, settings, reg_path, reg)
    return {"entity_id": entity_id, "old_category": old_cat, "new_category": new_category, "path": str(new_json)}
