#!/usr/bin/env python3
"""Validate Decision ID references and governance decision ledger."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DECISION_RE = re.compile(r"decision\.[a-z0-9_]+\.[a-z0-9_]+(?:\.[a-z0-9_]+)*")
BACKTICK_RE = re.compile(r"`([^`]+)`")
VALID_STATUSES = {"pending", "confirmed", "rejected", "superseded", "needs_source_table"}
ROOT_FILE_REFS = {"_agent-runtime-flow.md"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate pending decision references.")
    parser.add_argument("--root", default=".", help="Project root")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    ledger = root / "data" / "governance" / "pending-decisions.md"
    if not ledger.exists():
        print(f"ERROR: missing decision ledger: {rel(root, ledger)}", file=sys.stderr)
        return 1

    ledger_text = ledger.read_text(encoding="utf-8")
    decisions, ledger_errors = parse_ledger(ledger_text)
    refs = collect_decision_refs(root)

    errors: list[str] = []
    errors.extend(ledger_errors)

    for decision_id, locations in sorted(refs.items()):
        if decision_id not in decisions:
            loc = ", ".join(locations[:5])
            errors.append(f"unknown Decision ID {decision_id} referenced at {loc}")

    for decision_id, meta in sorted(decisions.items()):
        for file_ref in meta["files"]:
            path = root / file_ref
            if not path.exists():
                errors.append(f"{decision_id} references missing file: {file_ref}")

    if errors:
        print("Decision validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(f"Decision validation passed: {len(decisions)} decisions, {sum(len(v) for v in refs.values())} references")
    return 0


def parse_ledger(text: str) -> tuple[dict[str, dict], list[str]]:
    decisions: dict[str, dict] = {}
    errors: list[str] = []
    in_table = False

    for line_no, line in enumerate(text.splitlines(), start=1):
        cells = markdown_cells(line)
        if cells and cells[0] == "Decision ID":
            in_table = True
            continue
        if not in_table or not cells or is_separator_row(cells):
            continue
        if len(cells) < 8:
            continue
        match = DECISION_RE.search(cells[0])
        if not match:
            errors.append(f"ledger line {line_no} missing Decision ID")
            continue
        decision_id = match.group(0)
        status = cells[2].strip("`")
        if status not in VALID_STATUSES:
            errors.append(f"{decision_id} has invalid status: {status}")
        if decision_id in decisions:
            errors.append(f"duplicate Decision ID in ledger: {decision_id}")
        files = []
        for token in BACKTICK_RE.findall(cells[6]):
            if is_file_ref(token):
                files.append(token)
        decisions[decision_id] = {"status": status, "files": files}

    return decisions, errors


def is_file_ref(token: str) -> bool:
    return (
        token.startswith("data/")
        or token.startswith("tools/")
        or token.startswith("build/")
        or token.startswith("memory-hub/")
        or token in ROOT_FILE_REFS
    )


def markdown_cells(line: str) -> list[str]:
    if not line.lstrip().startswith("|"):
        return []
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator_row(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells if cell)


def collect_decision_refs(root: Path) -> dict[str, list[str]]:
    refs: dict[str, list[str]] = {}
    targets = [root / "data", root / "tools", root / "memory-hub"]
    for target in targets:
        if not target.exists():
            continue
        for path in target.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".md", ".py", ".json", ".jsonl"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for line_no, line in enumerate(text.splitlines(), start=1):
                for match in DECISION_RE.finditer(line):
                    refs.setdefault(match.group(0), []).append(f"{rel(root, path)}:{line_no}")
    return refs


def rel(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


if __name__ == "__main__":
    raise SystemExit(main())


