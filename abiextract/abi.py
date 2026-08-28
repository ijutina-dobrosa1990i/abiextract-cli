"""Canonical signatures, selectors and topics for Solidity ABI entries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Sequence

from .keccak import keccak256


class AbiError(ValueError):
    """Raised when an ABI document cannot be read or understood."""


def load_abi(path: str | Path) -> list[dict[str, Any]]:
    target = Path(path)
    try:
        raw = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise AbiError(f"cannot read {target}: {exc.strerror or exc}") from exc
    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AbiError(f"{target} is not valid json: line {exc.lineno}") from exc
    if isinstance(document, dict):
        document = document.get("abi")
    if not isinstance(document, list):
        raise AbiError(f"{target} has no abi array")
    return [entry for entry in document if isinstance(entry, dict)]


def canonical_type(param: dict[str, Any]) -> str:
    kind = param.get("type")
    if not isinstance(kind, str) or not kind:
        raise AbiError("parameter is missing its type")
    if kind.startswith("tuple"):
        components = param.get("components") or []
        inner = ",".join(canonical_type(part) for part in components)
        return f"({inner}){kind[len('tuple'):]}"
    return kind


def signature(entry: dict[str, Any]) -> str:
    name = entry.get("name")
    if not isinstance(name, str) or not name:
        raise AbiError("entry is missing its name")
    inputs = entry.get("inputs") or []
    rendered = ",".join(canonical_type(param) for param in inputs)
    return f"{name}({rendered})"


def extract(
    entries: Iterable[dict[str, Any]],
    kinds: Sequence[str] = ("function", "event"),
) -> list[dict[str, str]]:
    wanted = set(kinds)
    seen: set[str] = set()
    rows: list[dict[str, str]] = []
    for entry in entries:
        kind = entry.get("type", "function")
        if kind not in wanted:
            continue
        try:
            sig = signature(entry)
        except AbiError:
            continue
        if sig in seen:
            continue
        seen.add(sig)
        hashed = keccak256(sig.encode("utf-8")).hex()
        rows.append(
            {
                "type": kind,
                "name": entry["name"],
                "signature": sig,
                "selector": "0x" + hashed[:8],
                "topic": "0x" + hashed,
            }
        )
    return rows
