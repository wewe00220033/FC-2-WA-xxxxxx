# -*- coding: utf-8 -*-
"""Ordered puzzle pieces and bounded provider repair loop."""

from __future__ import annotations

import os
import pathlib
from collections.abc import Callable
from typing import Any

from engines.puzzle_contracts import (
    GuardVerdict,
    GuardViolation,
    PieceOutput,
    ProviderAttemptLog,
    PuzzleContext,
    PuzzleResult,
)
from engines.store import load_settings

HOOK_ORDER = (
    "resolve_context",
    "compute_quote",
    "generate_candidate",
    "validate_gates",
    "feedback_repair",
    "record_outcome",
)
_FORCE_STDLIB = os.environ.get("PUZZLE_FORCE_STDLIB", "").lower() in {"1", "true", "yes"}
try:
    if _FORCE_STDLIB:
        raise ImportError("stdlib mode requested")
    import pluggy

    hookspec = pluggy.HookspecMarker("puzzle_kernel")
    hookimpl = pluggy.HookimplMarker("puzzle_kernel")
    PLUGGY_AVAILABLE = True
except ImportError:
    PLUGGY_AVAILABLE = False

    def hookspec(func: Callable[..., Any]) -> Callable[..., Any]:
        setattr(func, "_puzzle_hookspec", True)
        return func

    def hookimpl(func: Callable[..., Any]) -> Callable[..., Any]:
        setattr(func, "_puzzle_hookimpl", True)
        return func


class PuzzleHookSpec:
    @hookspec
    def resolve_context(self, state: dict[str, Any]) -> Any: ...

    @hookspec
    def compute_quote(self, state: dict[str, Any]) -> Any: ...

    @hookspec
    def generate_candidate(self, state: dict[str, Any]) -> Any: ...

    @hookspec
    def validate_gates(self, state: dict[str, Any]) -> Any: ...

    @hookspec
    def feedback_repair(self, state: dict[str, Any]) -> Any: ...

    @hookspec
    def record_outcome(self, state: dict[str, Any]) -> Any: ...


class HookRegistry:
    """Small deterministic registry, also used when pluggy is unavailable."""

    def __init__(self) -> None:
        self._plugins: list[tuple[int, int, Any]] = []
        self._serial = 0

    def register(self, plugin: Any, *, order: int = 100) -> None:
        self._plugins.append((order, self._serial, plugin))
        self._serial += 1

    def run(self, state: dict[str, Any]) -> list[str]:
        executed: list[str] = []
        plugins = [item[2] for item in sorted(self._plugins, key=lambda item: (item[0], item[1]))]
        for hook_name in HOOK_ORDER:
            for plugin in plugins:
                func = getattr(plugin, hook_name, None)
                if callable(func):
                    result = func(state=state)
                    if result is not None:
                        state[hook_name] = result
                    executed.append(hook_name)
        return executed


class PuzzleKernel:
    def __init__(self) -> None:
        self.registry = HookRegistry()
        self.plugin_manager = None
        if PLUGGY_AVAILABLE:
            self.plugin_manager = pluggy.PluginManager("puzzle_kernel")
            self.plugin_manager.add_hookspecs(PuzzleHookSpec)

    def register(self, plugin: Any, *, order: int = 100) -> None:
        self.registry.register(plugin, order=order)
        if self.plugin_manager is not None:
            self.plugin_manager.register(plugin)

    def execute(self, state: dict[str, Any]) -> list[str]:
        if self.plugin_manager is None:
            return self.registry.run(state)
        executed: list[str] = []
        for hook_name in HOOK_ORDER:
            results = getattr(self.plugin_manager.hook, hook_name)(state=state)
            if results:
                state[hook_name] = results[0] if len(results) == 1 else results
            if results or any(callable(getattr(item[2], hook_name, None)) for item in self.registry._plugins):
                executed.append(hook_name)
        return executed


def load_puzzle_settings(root: str | pathlib.Path) -> dict[str, Any]:
    raw = load_settings(root).get("puzzle_kernel", {})
    if not isinstance(raw, dict):
        raise TypeError("settings.puzzle_kernel must be an object")
    chain = raw.get("provider_chain", ["doko", "shelby"])
    attempts = raw.get("max_attempts_per_provider", 2)
    if not isinstance(chain, list) or not chain or any(not isinstance(x, str) or not x for x in chain):
        raise ValueError("puzzle_kernel.provider_chain must be a non-empty string list")
    if type(attempts) is not int or attempts < 1:
        raise ValueError("puzzle_kernel.max_attempts_per_provider must be >= 1")
    return {
        "enabled": bool(raw.get("enabled", True)),
        "shadow_mode": bool(raw.get("shadow_mode", True)),
        "max_attempts_per_provider": attempts,
        "provider_chain": list(chain),
        "max_tier_step_pct": float(raw.get("max_tier_step_pct", 25.0)),
        "fail_closed_fallback_ar": str(raw.get("fail_closed_fallback_ar", "ثواني هراجع التسعير وأرجعلك بالسعر المظبوط من غير أي لخبطة.")),
    }


def _feedback(violations: list[GuardViolation]) -> str:
    lines = ["صحّح الأخطاء التالية فقط ولا تخمّن أي أرقام:"]
    for item in violations:
        lines.append(f"violation_code={item.violation_code}; expected_hint={item.expected_hint}; bad_value={item.bad_value!r}")
    return "\n".join(lines)


def _contract_violation(code: str, hint: str, bad: Any) -> GuardViolation:
    return GuardViolation(violation_code=code, expected_hint=hint, bad_value=bad, message="contract validation failed")


def execute_with_guard_loop(
    root: str | pathlib.Path,
    *,
    context: PuzzleContext | dict[str, Any],
    providers: dict[str, Callable[[PuzzleContext, str | None], PieceOutput | dict[str, Any]]],
    guards: list[Callable[[PieceOutput, PuzzleContext], GuardVerdict | dict[str, Any]]],
) -> PuzzleResult:
    settings = load_puzzle_settings(root)
    try:
        ctx = PuzzleContext.validate_contract(context)
    except Exception as exc:
        violation = _contract_violation("INVALID_PUZZLE_CONTEXT", "provide a valid PuzzleContext contract", str(exc))
        return PuzzleResult(ok=False, status="invalid_input", attempts=[ProviderAttemptLog(provider="contract", attempt=1, accepted=False, violations=[violation], error=str(exc))], client_message=settings["fail_closed_fallback_ar"])

    logs: list[ProviderAttemptLog] = []
    for provider_name in settings["provider_chain"]:
        provider = providers.get(provider_name)
        if provider is None:
            logs.append(ProviderAttemptLog(provider=provider_name, attempt=1, accepted=False, error="provider_not_bound"))
            continue
        feedback: str | None = None
        for attempt in range(1, settings["max_attempts_per_provider"] + 1):
            try:
                candidate = PieceOutput.validate_contract(provider(ctx, feedback))
            except Exception as exc:
                violation = _contract_violation("INVALID_PIECE_OUTPUT", "return PieceOutput with text:str and data:object", str(exc))
                logs.append(ProviderAttemptLog(provider=provider_name, attempt=attempt, accepted=False, violations=[violation], error=str(exc)))
                feedback = _feedback([violation])
                continue

            violations: list[GuardViolation] = []
            for guard in guards:
                try:
                    verdict = GuardVerdict.validate_contract(guard(candidate, ctx))
                    if not verdict.passed:
                        violations.extend(verdict.violations)
                except Exception as exc:
                    violations.append(_contract_violation("INVALID_GUARD_VERDICT", "guard must return a GuardVerdict contract", str(exc)))
            if not violations:
                logs.append(ProviderAttemptLog(provider=provider_name, attempt=attempt, accepted=True, candidate=candidate))
                return PuzzleResult(ok=True, status="accepted", output=candidate, provider=provider_name, attempts=logs, client_message=candidate.text)
            logs.append(ProviderAttemptLog(provider=provider_name, attempt=attempt, accepted=False, candidate=candidate, violations=violations))
            feedback = _feedback(violations)

    return PuzzleResult(ok=False, status="fail_closed", attempts=logs, client_message=settings["fail_closed_fallback_ar"])
