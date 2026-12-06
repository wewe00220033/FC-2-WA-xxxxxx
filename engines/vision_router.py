# -*- coding: utf-8 -*-
"""Dual Vision Failover Router (ChatGPT_Doko <-> ChatGPT_Shelby) with pacing and circuit breakers."""

from __future__ import annotations

import importlib.util
import logging
import pathlib
import re
import sys
import threading
import time
from typing import Any

from engines.net_meter import record_network_usage, track_provider_network
from engines.store import load_settings, read_json, resolve_cfg_path

_LOGGER = logging.getLogger(__name__)

VISION_EXTRACT_PROMPT = (
    "أنت محلل صور دقيق لمحادثات التجارة الرقمية والألعاب (كوينز EA FC، بطاقات شحن مثل Razer Gold وPSN وXbox وiTunes، حسابات وتضمين، وإيصالات تحويل مالية).\n"
    "افحص الصورة المرفقة فقط بدقة واستخرج بالعامية المصرية الواضحة في 3 نقاط مختصرة مع الحفاظ على المصطلحات الإنجليزية:\n"
    "1) نوع الصورة: (إيصال InstaPay / فودافون كاش / Telda / تحويل بنكي / USDT / كارت شحن أو Razer Gold أو PSN / شاشة لعبة PS5-Xbox-PC / حساب Full-Primary-Secondary / ويب أب Web App / إعلان عام غير تجاري).\n"
    "2) كل النصوص والأرقام والفئات والتواريخ والمنصات الظاهرة في الصورة بدقة بدون اختراع أي رقم غير مرئي؛ وإذا كانت الصورة بطاقة هوية/رقم قومي فاكتفِ بذكر: «بطاقة هوية شخصية للتحقق (بيانات حساسة محجوبة)» ولا تنسخ أرقام البطاقة أو العنوان.\n"
    "3) الملخص التجاري المفيد لصاحب الشغل في سطرين فقط (ممنوع البحث على الويب، وممنوع وسوم <citation> أو خطب قوانين EA أو جداول Markdown)."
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
        root_path: pathlib.Path | None = None,
    ) -> None:
        self.doko_dir = doko_dir
        self.shelby_dir = shelby_dir
        self.min_interval_sec = float(min_interval_sec)
        self.cooldown_sec = float(cooldown_sec)
        self.root_path = pathlib.Path(root_path).resolve() if root_path else None
        self._lock = threading.RLock()
        self._last_call_ts: dict[str, float] = {"doko": 0.0, "shelby": 0.0}
        self._cooldown_until: dict[str, float] = {"doko": 0.0, "shelby": 0.0}
        self._capabilities: dict[str, set[str]] = {
            "doko": {"vision", "text"},
            "shelby": {"vision", "text"},
        }
        self._health: dict[str, dict[str, Any]] = {
            "doko": {"successes": 0, "failures": 0, "consecutive_failures": 0, "last_latency_ms": 0, "last_error": ""},
            "shelby": {"successes": 0, "failures": 0, "consecutive_failures": 0, "last_latency_ms": 0, "last_error": ""},
        }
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
            root_path=root_path,
        )

    def _record_net_attempt(
        self,
        prov: str,
        net_ctx: dict[str, Any],
        acc_net: dict[str, int],
        *,
        ok: bool,
    ) -> None:
        acc_net["requests"] += int(net_ctx.get("requests", 0) or 0)
        acc_net["tx_bytes"] += int(net_ctx.get("tx_bytes", 0) or 0)
        acc_net["rx_bytes"] += int(net_ctx.get("rx_bytes", 0) or 0)
        acc_net["total_bytes"] = acc_net["tx_bytes"] + acc_net["rx_bytes"]
        if self.root_path is not None and (net_ctx.get("total_bytes", 0) > 0 or net_ctx.get("requests", 0) > 0):
            try:
                record_network_usage(self.root_path, provider=prov, stats=net_ctx, ok=ok)
            except Exception as exc:
                _LOGGER.debug("record_network_usage failed (%s): %s", prov, exc)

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

    _REFUSAL_PHRASES: tuple[str, ...] = (
        "مش قادر أعرض محتوى الصورة",
        "مش قادر افتح الرابط",
        "ارفع الصورة نفسها",
        "cannot view the image",
        "unable to view the image",
        "unable to access the url",
        "don't have access to view",
        "دون فتح الرابط عبر الويب",
    )

    def _available_order(self, *, include_cooling: bool = False) -> list[str]:
        now = time.time()
        pair = ["doko", "shelby"]
        with self._lock:
            ready = [p for p in pair if now >= self._cooldown_until.get(p, 0.0)]
            if not include_cooling:
                return ready
            cooling = [p for p in pair if p not in ready]
            cooling.sort(key=lambda p: self._cooldown_until.get(p, 0.0))
            return ready + cooling

    @classmethod
    def _is_refusal_reply(cls, text: str) -> bool:
        low = (text or "").lower()
        return any(p.lower() in low for p in cls._REFUSAL_PHRASES)

    @staticmethod
    def _clean_provider_text(raw_text: str) -> str:
        """Strip provider UI/JSX/citation tags and redact 14-digit National IDs & secrets via single-source sanitizer."""
        from guards.public_repo_sanitizer import scrub_national_ids_and_secrets

        txt = scrub_national_ids_and_secrets(raw_text or "").strip()
        return re.sub(r"\n{3,}", "\n\n", txt)

    def _apply_doko_pacing(self, prov: str) -> None:
        if prov != "doko":
            return
        with self._lock:
            now = time.time()
            last = self._last_call_ts.get("doko", 0.0)
            target_ts = max(now, last + self.min_interval_sec) if last > 0 else now
            wait = min(max(0.0, target_ts - now), 6.0)
            self._last_call_ts["doko"] = now + wait
        if wait > 0:
            time.sleep(wait)

    def _record_success(self, prov: str, latency_ms: int) -> None:
        with self._lock:
            self._cooldown_until[prov] = 0.0
            h = self._health.setdefault(prov, {})
            h["successes"] = int(h.get("successes", 0)) + 1
            h["consecutive_failures"] = 0
            h["last_latency_ms"] = int(latency_ms)
            h["last_error"] = ""

    def _record_cooldown(self, prov: str, msg: str) -> None:
        with self._lock:
            h = self._health.setdefault(prov, {})
            consec = int(h.get("consecutive_failures", 0)) + 1
            if "429" in msg or "418" in msg or "auth" in msg.lower():
                cool = self.cooldown_sec
            else:
                cool = min(300.0, 30.0 * (2 ** min(3, consec - 1)))
            self._cooldown_until[prov] = time.time() + cool
            h["failures"] = int(h.get("failures", 0)) + 1
            h["consecutive_failures"] = consec
            h["last_error"] = msg[:140]

    def _provider_sequence(
        self,
        preferred_provider: str | None = None,
        *,
        capability: str | None = None,
        allowed_providers: list[str] | None = None,
        include_cooling: bool = False,
    ) -> list[str]:
        order = self._available_order(include_cooling=include_cooling)
        if allowed_providers is not None:
            allowed_set = set(allowed_providers)
            order = [p for p in order if p in allowed_set]
        if capability:
            order = [p for p in order if capability in self._capabilities.get(p, {"vision", "text"})]
        if preferred_provider in ("doko", "shelby") and preferred_provider in order:
            return [preferred_provider] + [p for p in order if p != preferred_provider]
        return order

    def get_health_snapshot(self) -> dict[str, Any]:
        """Return live per-provider circuit breaker, capability, and latency metrics."""
        now = time.time()
        with self._lock:
            out: dict[str, Any] = {}
            for prov, stats in self._health.items():
                cool_rem = max(0, int(self._cooldown_until.get(prov, 0.0) - now))
                out[prov] = {
                    **stats,
                    "capabilities": sorted(self._capabilities.get(prov, set())),
                    "cooldown_remaining_sec": cool_rem,
                    "circuit_open": cool_rem > 0,
                }
            return out

    def analyze_image(
        self,
        image_path: str | pathlib.Path,
        *,
        question: str = VISION_EXTRACT_PROMPT,
        preferred_provider: str | None = None,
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
        acc_net: dict[str, int] = {"requests": 0, "tx_bytes": 0, "rx_bytes": 0, "total_bytes": 0}
        seq = self._provider_sequence(preferred_provider, capability="vision")
        if not seq:
            snap = self.get_health_snapshot()
            rems = [int((snap.get(x) or {}).get("cooldown_remaining_sec", 0)) for x in ("doko", "shelby") if int((snap.get(x) or {}).get("cooldown_remaining_sec", 0)) > 0]
            return {
                "status": "cooldown_open",
                "text": "",
                "provider": "",
                "model": "",
                "latency_ms": 0,
                "retry_after_sec": min(rems) if rems else int(self.cooldown_sec),
                "error": "all_vision_providers_in_cooldown",
                "net_bytes": acc_net,
            }
        for prov in seq:
            mod = None
            try:
                mod = self._load_provider(prov)
            except Exception as exc:
                errors.append(f"{prov}:load:{exc}")
                continue
            if mod is None or not hasattr(mod, "analyze_vision"):
                errors.append(f"{prov}:not_configured")
                continue

            self._apply_doko_pacing(prov)

            t0 = time.time()
            call_ok = False
            with track_provider_network(prov) as net_ctx:
                try:
                    res = mod.analyze_vision(str(p), question=question)
                    with self._lock:
                        self._last_call_ts[prov] = time.time()
                    raw_txt = (res.get("text") or "") if isinstance(res, dict) else str(res or "")
                    txt = self._clean_provider_text(raw_txt)
                    if txt and self._is_refusal_reply(txt):
                        errors.append(f"{prov}:url_refusal")
                        self._record_cooldown(prov, "url_refusal")
                    elif txt:
                        call_ok = True
                        lat = int((time.time() - t0) * 1000)
                        self._record_success(prov, lat)
                        return_payload = {
                            "status": "done",
                            "text": txt,
                            "provider": prov,
                            "model": str(res.get("model", "")) if isinstance(res, dict) else "",
                            "latency_ms": lat,
                            "error": "",
                        }
                    else:
                        errors.append(f"{prov}:empty_reply")
                        self._record_cooldown(prov, "empty_reply")
                except Exception as exc:
                    msg = f"{type(exc).__name__}:{str(exc)[:140]}"
                    errors.append(f"{prov}:{msg}")
                    self._record_cooldown(prov, msg)
            self._record_net_attempt(prov, net_ctx, acc_net, ok=call_ok)
            if call_ok:
                return_payload["net_bytes"] = dict(acc_net)
                return return_payload

        return {
            "status": "failed",
            "text": "",
            "provider": "",
            "model": "",
            "latency_ms": 0,
            "error": " | ".join(errors) or "all_vision_providers_failed",
            "net_bytes": acc_net,
        }

    def ask_text_with_failover(
        self,
        prompt_text: str,
        *,
        preferred_provider: str | None = None,
        allowed_providers: list[str] | None = None,
    ) -> dict[str, Any]:
        """Ask Doko <-> Shelby for smart text generation / chat organization with pacing and failover."""
        errors: list[str] = []
        acc_net: dict[str, int] = {"requests": 0, "tx_bytes": 0, "rx_bytes": 0, "total_bytes": 0}
        seq = self._provider_sequence(preferred_provider, capability="text", allowed_providers=allowed_providers)
        if not seq:
            snap = self.get_health_snapshot()
            rems = [int((snap.get(x) or {}).get("cooldown_remaining_sec", 0)) for x in ("doko", "shelby") if int((snap.get(x) or {}).get("cooldown_remaining_sec", 0)) > 0]
            return {
                "ok": False,
                "status": "cooldown_open",
                "text": "",
                "provider": "",
                "model": "",
                "retry_after_sec": min(rems) if rems else int(self.cooldown_sec),
                "error": "all_text_providers_in_cooldown",
                "net_bytes": acc_net,
            }
        for prov in seq:
            call_ok = False
            return_payload: dict[str, Any] = {}
            try:
                mod = self._load_provider(prov)
            except Exception as exc:
                errors.append(f"{prov}:load:{exc}")
                continue
            if mod is None or not hasattr(mod, "ask"):
                errors.append(f"{prov}:not_configured")
                continue
            self._apply_doko_pacing(prov)
            t0 = time.time()
            with track_provider_network(prov) as net_ctx:
                try:
                    res = mod.ask(prompt_text)
                    with self._lock:
                        self._last_call_ts[prov] = time.time()
                    raw_txt = (res.get("text") or "") if isinstance(res, dict) else str(res or "")
                    txt = self._clean_provider_text(raw_txt)
                    if txt and self._is_refusal_reply(txt):
                        errors.append(f"{prov}:url_refusal")
                        self._record_cooldown(prov, "url_refusal")
                    elif txt:
                        call_ok = True
                        lat = int((time.time() - t0) * 1000)
                        self._record_success(prov, lat)
                        return_payload = {
                            "ok": True,
                            "text": txt,
                            "provider": prov,
                            "model": str(res.get("model", "")) if isinstance(res, dict) else "",
                            "latency_ms": lat,
                        }
                    else:
                        errors.append(f"{prov}:empty_reply")
                        self._record_cooldown(prov, "empty_reply")
                except Exception as exc:
                    msg = f"{type(exc).__name__}:{str(exc)[:140]}"
                    errors.append(f"{prov}:{msg}")
                    self._record_cooldown(prov, msg)
            self._record_net_attempt(prov, net_ctx, acc_net, ok=call_ok)
            if call_ok:
                return_payload["net_bytes"] = dict(acc_net)
                return return_payload
        return {"ok": False, "text": "", "provider": "", "model": "", "error": " | ".join(errors), "net_bytes": acc_net}
