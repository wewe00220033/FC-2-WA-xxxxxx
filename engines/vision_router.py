# -*- coding: utf-8 -*-
"""Dual Vision Failover Router (ChatGPT_Doko <-> ChatGPT_Shelby) with pacing and circuit breakers."""

from __future__ import annotations

import importlib.util
import pathlib
import re
import sys
import threading
import time
from typing import Any

from engines.store import load_settings, read_json, resolve_cfg_path

VISION_EXTRACT_PROMPT = (
    "أنت محلل صور دقيق لمحادثات التجارة الرقمية والألعاب (كوينز EA FC، بطاقات شحن مثل Razer Gold وPSN وXbox وiTunes، حسابات وتضمين، وإيصالات تحويل مالية).\n"
    "افحص الصورة المرفقة بدقة واستخرج بالعامية المصرية الواضحة مع الحفاظ على المصطلحات الإنجليزية:\n"
    "1) نوع الصورة: (إيصال InstaPay / فودافون كاش / Telda / تحويل بنكي / USDT / كارت شحن أو Razer Gold أو PSN / شاشة لعبة PS5-Xbox-PC / حساب Full-Primary-Secondary / ويب أب Web App / غير ذلك).\n"
    "2) كل النصوص والأرقام والفئات والتواريخ والمنصات الظاهرة في الصورة بدقة بدون اختراع أي رقم غير مرئي؛ وإذا كانت الصورة بطاقة هوية/رقم قومي فاكتفِ بذكر: «بطاقة هوية شخصية للتحقق (بيانات حساسة محجوبة)» ولا تنسخ أرقام البطاقة أو العنوان.\n"
    "3) الملخص التجاري المفيد لصاحب الشغل في سطرين."
)


class VisionRouter:
    """Thread-safe vision analyzer routing between ChatGPT_Doko (primary base64) and ChatGPT_Shelby (fallback URL)."""

    def __init__(
        self,
        *,
        doko_dir: pathlib.Path | None = None,
        shelby_dir: pathlib.Path | None = None,
        min_interval_sec: float = 4.0,
        cooldown_sec: float = 120.0,
    ) -> None:
        self.doko_dir = doko_dir
        self.shelby_dir = shelby_dir
        self.min_interval_sec = float(min_interval_sec)
        self.cooldown_sec = float(cooldown_sec)
        self._lock = threading.RLock()
        self._last_call_ts: dict[str, float] = {"doko": 0.0, "shelby": 0.0}
        self._cooldown_until: dict[str, float] = {"doko": 0.0, "shelby": 0.0}
        self._modules: dict[str, Any] = {}

    @classmethod
    def from_project(cls, root: str | pathlib.Path) -> "VisionRouter":
        root_path = pathlib.Path(root).resolve()
        settings = load_settings(root_path)
        lp_path = resolve_cfg_path(root_path, settings, "local_paths_json")
        lp = read_json(lp_path, default={}) if lp_path.is_file() else {}
        vp = lp.get("vision_providers", {}) if isinstance(lp, dict) else {}
        d_raw = vp.get("doko_dir", "")
        s_raw = vp.get("shelby_dir", "")
        return cls(
            doko_dir=pathlib.Path(d_raw) if d_raw else None,
            shelby_dir=pathlib.Path(s_raw) if s_raw else None,
        )

    def _load_provider(self, name: str) -> Any | None:
        with self._lock:
            if name in self._modules:
                return self._modules[name]
            base_dir = self.doko_dir if name == "doko" else self.shelby_dir
            fname = "doko_chat.py" if name == "doko" else "shelby_chat.py"
            if base_dir is None or not (base_dir / fname).is_file():
                return None
            fpath = (base_dir / fname).resolve()
            mod_name = f"ext_vision_{name}"
            # Put provider dir cleanly after ensuring sys.modules avoids clobbering root config
            b_str = str(base_dir.resolve())
            if b_str not in sys.path:
                sys.path.append(b_str)
            spec = importlib.util.spec_from_file_location(mod_name, str(fpath))
            if not spec or not spec.loader:
                return None
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = mod
            spec.loader.exec_module(mod)
            self._modules[name] = mod
            return mod

    def _available_order(self) -> list[str]:
        now = time.time()
        pair = ["doko", "shelby"]
        ready = [p for p in pair if now >= self._cooldown_until.get(p, 0.0)]
        cooling = [p for p in pair if p not in ready]
        cooling.sort(key=lambda p: self._cooldown_until.get(p, 0.0))
        return ready + cooling

    def analyze_image(
        self,
        image_path: str | pathlib.Path,
        *,
        question: str = VISION_EXTRACT_PROMPT,
    ) -> dict[str, Any]:
        """Analyze one local image using Doko <-> Shelby failover without crashing the loop."""
        p = pathlib.Path(image_path)
        if not p.is_file():
            return {
                "status": "missing_on_disk",
                "text": "",
                "provider": "",
                "model": "",
                "latency_ms": 0,
                "error": "image_file_not_found",
            }
        if p.stat().st_size == 0:
            return {
                "status": "failed",
                "text": "",
                "provider": "",
                "model": "",
                "latency_ms": 0,
                "error": "empty_image_file",
            }

        errors: list[str] = []
        for prov in self._available_order():
            mod = None
            try:
                mod = self._load_provider(prov)
            except Exception as exc:
                errors.append(f"{prov}:load:{exc}")
                continue
            if mod is None or not hasattr(mod, "analyze_vision"):
                errors.append(f"{prov}:not_configured")
                continue

            # Gentle pacing for Doko to avoid 429 bursts
            if prov == "doko":
                with self._lock:
                    wait = self.min_interval_sec - (time.time() - self._last_call_ts.get("doko", 0.0))
                if wait > 0:
                    time.sleep(min(wait, 6.0))

            t0 = time.time()
            try:
                res = mod.analyze_vision(str(p), question=question)
                with self._lock:
                    self._last_call_ts[prov] = time.time()
                txt = (res.get("text") or "").strip() if isinstance(res, dict) else str(res or "").strip()
                txt = re.sub(r"</?(?:badge|AsyncImage|row|col|card|metric)\b[^>]*>", "", txt).strip()
                if txt:
                    with self._lock:
                        self._cooldown_until[prov] = 0.0
                    return {
                        "status": "done",
                        "text": txt,
                        "provider": prov,
                        "model": str(res.get("model", "")) if isinstance(res, dict) else "",
                        "latency_ms": int((time.time() - t0) * 1000),
                        "error": "",
                    }
                errors.append(f"{prov}:empty_reply")
                with self._lock:
                    self._cooldown_until[prov] = time.time() + min(self.cooldown_sec, 45.0)
            except Exception as exc:
                msg = f"{type(exc).__name__}:{str(exc)[:140]}"
                errors.append(f"{prov}:{msg}")
                with self._lock:
                    cool = self.cooldown_sec if ("429" in msg or "418" in msg or "auth" in msg.lower()) else 30.0
                    self._cooldown_until[prov] = time.time() + cool

        return {
            "status": "failed",
            "text": "",
            "provider": "",
            "model": "",
            "latency_ms": 0,
            "error": " | ".join(errors) or "all_vision_providers_failed",
        }

    def ask_text_with_failover(self, prompt_text: str) -> dict[str, Any]:
        """Ask Doko <-> Shelby for smart text generation (used by live Telegram bot brain)."""
        errors: list[str] = []
        for prov in self._available_order():
            try:
                mod = self._load_provider(prov)
                if mod is None or not hasattr(mod, "ask"):
                    errors.append(f"{prov}:not_configured")
                    continue
                if prov == "doko":
                    res = mod.ask(prompt_text, web_search=False, reasoning=False)
                else:
                    res = mod.ask(prompt_text)
                txt = (res.get("text") or "").strip() if isinstance(res, dict) else ""
                if txt:
                    return {"ok": True, "text": txt, "provider": prov, "model": str(res.get("model", ""))}
            except Exception as exc:
                errors.append(f"{prov}:{type(exc).__name__}:{str(exc)[:120]}")
                with self._lock:
                    self._cooldown_until[prov] = time.time() + 45.0
        return {"ok": False, "text": "", "provider": "", "error": " | ".join(errors)}
