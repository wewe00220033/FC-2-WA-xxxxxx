# -*- coding: utf-8 -*-
"""Strict, serializable contracts for the puzzle execution kernel."""

from __future__ import annotations

import dataclasses
import json
import os
from typing import Any, ClassVar, get_args, get_origin, get_type_hints

_FORCE_STDLIB = os.environ.get("PUZZLE_FORCE_STDLIB", "").lower() in {"1", "true", "yes"}
try:
    if _FORCE_STDLIB:
        raise ImportError("stdlib mode requested")
    from pydantic import BaseModel, ConfigDict, Field

    PYDANTIC_AVAILABLE = True
except ImportError:
    BaseModel = object  # type: ignore[assignment,misc]
    PYDANTIC_AVAILABLE = False


def _jsonable(value: Any) -> Any:
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: _jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _schema_for(annotation: Any) -> dict[str, Any]:
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is list:
        return {"type": "array", "items": _schema_for(args[0] if args else Any)}
    if origin is dict:
        return {"type": "object"}
    if origin is not None and type(None) in args:
        inner = next((a for a in args if a is not type(None)), Any)
        return {"anyOf": [_schema_for(inner), {"type": "null"}]}
    mapping = {str: "string", int: "integer", float: "number", bool: "boolean"}
    if annotation in mapping:
        return {"type": mapping[annotation]}
    if isinstance(annotation, type) and hasattr(annotation, "json_schema_dict"):
        return annotation.json_schema_dict()
    return {}


if PYDANTIC_AVAILABLE:
    class ContractBase(BaseModel):
        model_config = ConfigDict(extra="forbid", strict=True)

        def to_dict(self) -> dict[str, Any]:
            return self.model_dump(mode="json")

        @classmethod
        def from_dict(cls, data: dict[str, Any]) -> "ContractBase":
            return cls.model_validate(data)

        @classmethod
        def validate_contract(cls, value: Any) -> "ContractBase":
            return value if isinstance(value, cls) else cls.model_validate(value)

        @classmethod
        def json_schema_dict(cls) -> dict[str, Any]:
            return cls.model_json_schema()


    class PieceInput(ContractBase):
        piece_id: str = Field(min_length=1)
        payload: dict[str, Any]


    class PuzzleContext(ContractBase):
        request_id: str = Field(min_length=1)
        piece_input: PieceInput
        metadata: dict[str, Any] = Field(default_factory=dict)


    class GuardViolation(ContractBase):
        violation_code: str = Field(min_length=1)
        expected_hint: str = Field(min_length=1)
        bad_value: Any = None
        message: str = ""


    class GuardVerdict(ContractBase):
        passed: bool
        violations: list[GuardViolation] = Field(default_factory=list)


    class PieceOutput(ContractBase):
        text: str
        data: dict[str, Any] = Field(default_factory=dict)


    class ProviderAttemptLog(ContractBase):
        provider: str = Field(min_length=1)
        attempt: int = Field(ge=1)
        accepted: bool
        candidate: PieceOutput | None = None
        violations: list[GuardViolation] = Field(default_factory=list)
        error: str = ""


    class PuzzleResult(ContractBase):
        ok: bool
        status: str
        output: PieceOutput | None = None
        provider: str = ""
        attempts: list[ProviderAttemptLog] = Field(default_factory=list)
        client_message: str = ""
else:
    @dataclasses.dataclass
    class ContractBase:
        _required_nonempty: ClassVar[tuple[str, ...]] = ()

        def __post_init__(self) -> None:
            hints = get_type_hints(type(self))
            for field in dataclasses.fields(self):
                value = getattr(self, field.name)
                annotation = hints.get(field.name, Any)
                origin = get_origin(annotation)
                args = get_args(annotation)
                if field.name in self._required_nonempty and (not isinstance(value, str) or not value.strip()):
                    raise ValueError(f"{field.name} must be a non-empty string")
                if annotation is bool and type(value) is not bool:
                    raise TypeError(f"{field.name} must be bool")
                if annotation is int and type(value) is not int:
                    raise TypeError(f"{field.name} must be int")
                if annotation is str and not isinstance(value, str):
                    raise TypeError(f"{field.name} must be str")
                if origin is list and not isinstance(value, list):
                    raise TypeError(f"{field.name} must be list")
                if origin is dict and not isinstance(value, dict):
                    raise TypeError(f"{field.name} must be dict")
                if origin is list and args and isinstance(args[0], type):
                    if any(not isinstance(item, args[0]) for item in value):
                        raise TypeError(f"{field.name} contains invalid items")
            if hasattr(self, "attempt") and getattr(self, "attempt") < 1:
                raise ValueError("attempt must be >= 1")

        def to_dict(self) -> dict[str, Any]:
            return _jsonable(self)

        @classmethod
        def from_dict(cls, data: dict[str, Any]) -> "ContractBase":
            if not isinstance(data, dict):
                raise TypeError(f"{cls.__name__} requires a dict")
            allowed = {f.name for f in dataclasses.fields(cls)}
            extra = set(data) - allowed
            if extra:
                raise ValueError(f"unexpected fields: {sorted(extra)}")
            hints = get_type_hints(cls)
            converted = dict(data)
            for name, annotation in hints.items():
                if name not in converted:
                    continue
                origin, args = get_origin(annotation), get_args(annotation)
                value = converted[name]
                nested = next((a for a in args if isinstance(a, type) and issubclass(a, ContractBase)), None)
                if isinstance(annotation, type) and issubclass(annotation, ContractBase) and isinstance(value, dict):
                    converted[name] = annotation.from_dict(value)
                elif origin is list and args and isinstance(args[0], type) and issubclass(args[0], ContractBase):
                    converted[name] = [args[0].from_dict(v) if isinstance(v, dict) else v for v in value]
                elif nested is not None and isinstance(value, dict):
                    converted[name] = nested.from_dict(value)
            return cls(**converted)

        @classmethod
        def validate_contract(cls, value: Any) -> "ContractBase":
            if isinstance(value, cls):
                return value
            return cls.from_dict(value)

        @classmethod
        def json_schema_dict(cls) -> dict[str, Any]:
            hints = get_type_hints(cls)
            required = [f.name for f in dataclasses.fields(cls) if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING]
            return {"title": cls.__name__, "type": "object", "properties": {f.name: _schema_for(hints.get(f.name, Any)) for f in dataclasses.fields(cls)}, "required": required, "additionalProperties": False}


    @dataclasses.dataclass
    class PieceInput(ContractBase):
        piece_id: str
        payload: dict[str, Any]
        _required_nonempty: ClassVar[tuple[str, ...]] = ("piece_id",)


    @dataclasses.dataclass
    class PuzzleContext(ContractBase):
        request_id: str
        piece_input: PieceInput
        metadata: dict[str, Any] = dataclasses.field(default_factory=dict)
        _required_nonempty: ClassVar[tuple[str, ...]] = ("request_id",)


    @dataclasses.dataclass
    class GuardViolation(ContractBase):
        violation_code: str
        expected_hint: str
        bad_value: Any = None
        message: str = ""
        _required_nonempty: ClassVar[tuple[str, ...]] = ("violation_code", "expected_hint")


    @dataclasses.dataclass
    class GuardVerdict(ContractBase):
        passed: bool
        violations: list[GuardViolation] = dataclasses.field(default_factory=list)


    @dataclasses.dataclass
    class PieceOutput(ContractBase):
        text: str
        data: dict[str, Any] = dataclasses.field(default_factory=dict)


    @dataclasses.dataclass
    class ProviderAttemptLog(ContractBase):
        provider: str
        attempt: int
        accepted: bool
        candidate: PieceOutput | None = None
        violations: list[GuardViolation] = dataclasses.field(default_factory=list)
        error: str = ""
        _required_nonempty: ClassVar[tuple[str, ...]] = ("provider",)


    @dataclasses.dataclass
    class PuzzleResult(ContractBase):
        ok: bool
        status: str
        output: PieceOutput | None = None
        provider: str = ""
        attempts: list[ProviderAttemptLog] = dataclasses.field(default_factory=list)
        client_message: str = ""


def export_contract_schemas() -> dict[str, Any]:
    return {cls.__name__: cls.json_schema_dict() for cls in (PieceInput, PuzzleContext, GuardViolation, GuardVerdict, PieceOutput, ProviderAttemptLog, PuzzleResult)}


def contracts_json_schema() -> str:
    return json.dumps(export_contract_schemas(), ensure_ascii=False, sort_keys=True)
