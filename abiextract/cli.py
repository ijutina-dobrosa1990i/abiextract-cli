"""Command line entry point for abiextract."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .abi import AbiError, extract, load_abi


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="abiextract",
        description="Print selectors and topics from a contract ABI file.",
    )
    parser.add_argument("abi", help="path to a contract ABI json file")
    parser.add_argument("--selectors", action="store_true", help="only function selectors")
    parser.add_argument("--events", action="store_true", help="only event topics")
    parser.add_argument("--json", action="store_true", help="machine readable output")
    parser.add_argument("--sort", action="store_true", help="sort rows by signature")
    return parser


def render(rows: list[dict[str, str]], as_json: bool, sort: bool) -> str:
    if sort:
        rows = sorted(rows, key=lambda row: row["signature"])
    if as_json:
        return json.dumps(rows, indent=2) + "\n"
    lines = []
    for row in rows:
        head = row["selector"] if row["type"] == "function" else row["topic"]
        lines.append(f"{head}  {row['signature']}")
    return "\n".join(lines) + ("\n" if lines else "")


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    kinds: list[str] = []
    if args.selectors:
        kinds.append("function")
    if args.events:
        kinds.append("event")
    if not kinds:
        kinds = ["function", "event"]
    try:
        entries = load_abi(args.abi)
    except AbiError as exc:
        print(f"abiextract: {exc}", file=sys.stderr)
        return 1
    rows = extract(entries, kinds=tuple(kinds))
    if not rows:
        print("abiextract: no matching entries", file=sys.stderr)
        return 1
    sys.stdout.write(render(rows, args.json, args.sort))
    return 0


def run() -> None:
    raise SystemExit(main())
