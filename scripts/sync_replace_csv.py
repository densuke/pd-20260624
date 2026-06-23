#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path


HEADER = ("置き換え元", "よみがな")
HEADER_ALIASES = {
    ("置き換え元", "よみがな"),
    ("置き換え元", "読みがな"),
    ("用語", "よみがな"),
}


@dataclass(frozen=True)
class Entry:
    key: str
    reading: str
    source: str
    line_no: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="replace.base.csv と replace.local.csv から replace.csv を生成・検査します。")
    parser.add_argument(
        "--project-dir",
        default=".",
        help="pd プロジェクトのルートディレクトリ",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="replace.csv が最新状態か検査し、ズレがあれば非0終了する",
    )
    parser.add_argument(
        "--prune-local-unused",
        action="store_true",
        help="script.txt に現れない replace.local.csv の項目を削除する",
    )
    return parser.parse_args()


def read_csv_entries(path: Path) -> list[Entry]:
    rows: list[Entry] = []
    header_consumed = False
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for line_no, row in enumerate(reader, start=1):
            if not row:
                continue
            cells = [cell.strip() for cell in row]
            if not any(cells):
                continue
            if len(cells) >= 1 and cells[0].startswith("#"):
                continue
            if len(cells) != 2:
                raise ValueError(f"{path.name}:{line_no} は 2 列CSVである必要があります")
            if not header_consumed and tuple(cells) in HEADER_ALIASES:
                header_consumed = True
                continue
            key, reading = cells
            if not key:
                raise ValueError(f"{path.name}:{line_no} の置き換え元が空です")
            rows.append(Entry(key=key, reading=reading, source=path.name, line_no=line_no))
    return rows


def detect_duplicates(entries: list[Entry]) -> list[str]:
    seen: dict[str, Entry] = {}
    errors: list[str] = []
    for entry in entries:
        previous = seen.get(entry.key)
        if previous is None:
            seen[entry.key] = entry
            continue
        errors.append(f"{entry.source}:{entry.line_no} が {previous.source}:{previous.line_no} と重複しています: {entry.key}")
    return errors


def sort_entries(entries: list[Entry]) -> list[Entry]:
    return sorted(entries, key=lambda entry: (-len(entry.key), entry.key.casefold(), entry.key))


def build_catalog(base_entries: list[Entry], local_entries: list[Entry]) -> tuple[list[Entry], list[str]]:
    merged: "OrderedDict[str, Entry]" = OrderedDict()
    override_messages: list[str] = []
    for entry in base_entries:
        merged[entry.key] = entry
    for entry in local_entries:
        previous = merged.get(entry.key)
        if previous is not None and previous.reading != entry.reading:
            override_messages.append(f"{entry.key}: {previous.reading} -> {entry.reading}")
        merged[entry.key] = entry
    return list(merged.values()), override_messages


def select_effective_entries(catalog_entries: list[Entry], script_path: Path) -> tuple[list[Entry], str]:
    if not script_path.exists():
        return sort_entries(catalog_entries), "script.txt が無いためカタログ全体を採用"

    script_text = script_path.read_text(encoding="utf-8")
    if not script_text.strip():
        return sort_entries(catalog_entries), "script.txt が空のためカタログ全体を採用"

    spoken = _get_spoken_text(script_text)
    effective = [entry for entry in catalog_entries if entry.key in spoken]
    return sort_entries(effective), "script.txt に登場した語だけを採用"


def render_csv(entries: list[Entry]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    for entry in entries:
        writer.writerow((entry.key, entry.reading))
    return buffer.getvalue()


def _get_spoken_text(script_text: str) -> str:
    """台本から発話行のみを抽出する。

    セクションヘッダー（--- ... ---）・演出指示（@panel 等）・
    メディアタグ（<media> 等）はメタデータ行として除外し、
    ホスト発話行のみを結合して返す。
    """
    lines = []
    for line in script_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("---", "@", "<")):
            continue
        lines.append(stripped)
    return "\n".join(lines)


def write_text(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(text)


def prune_local_entries(local_entries: list[Entry], script_path: Path) -> list[Entry]:
    if not script_path.exists():
        return sort_entries(local_entries)
    script_text = script_path.read_text(encoding="utf-8")
    if not script_text.strip():
        return sort_entries(local_entries)
    spoken = _get_spoken_text(script_text)
    return sort_entries([entry for entry in local_entries if entry.key in spoken])


def summarize_unused(entries: list[Entry], script_path: Path) -> list[Entry]:
    if not script_path.exists():
        return []
    script_text = script_path.read_text(encoding="utf-8")
    if not script_text.strip():
        return []
    spoken = _get_spoken_text(script_text)
    return sort_entries([entry for entry in entries if entry.key not in spoken])


def main() -> int:
    args = parse_args()
    project_dir = Path(args.project_dir).resolve()
    base_path = project_dir / "replace.base.csv"
    local_path = project_dir / "replace.local.csv"
    output_path = project_dir / "replace.csv"
    script_path = project_dir / "script.txt"

    missing_paths = [path.name for path in (base_path, local_path) if not path.exists()]
    if missing_paths:
        print(f"[replace-sync] 必須ファイルがありません: {', '.join(missing_paths)}", file=sys.stderr)
        return 1

    try:
        base_entries = read_csv_entries(base_path)
        local_entries = read_csv_entries(local_path)
    except ValueError as exc:
        print(f"[replace-sync] {exc}", file=sys.stderr)
        return 1

    duplicate_errors = detect_duplicates(base_entries) + detect_duplicates(local_entries)
    if duplicate_errors:
        for error in duplicate_errors:
            print(f"[replace-sync] {error}", file=sys.stderr)
        return 1

    if args.prune_local_unused:
        local_entries = prune_local_entries(local_entries, script_path)
        write_text(local_path, render_csv(local_entries))

    catalog_entries, override_messages = build_catalog(base_entries, local_entries)
    effective_entries, selection_reason = select_effective_entries(catalog_entries, script_path)
    expected_csv = render_csv(effective_entries)

    current_csv = output_path.read_text(encoding="utf-8") if output_path.exists() else ""
    is_up_to_date = current_csv == expected_csv

    if args.check:
        print(f"[replace-sync] {selection_reason}")
        print(f"[replace-sync] base={len(base_entries)} local={len(local_entries)} effective={len(effective_entries)}")
        if override_messages:
            print("[replace-sync] local overrides:")
            for message in override_messages:
                print(f"  - {message}")
        unused_base = summarize_unused(base_entries, script_path)
        unused_local = summarize_unused(local_entries, script_path)
        if unused_base:
            print(f"[replace-sync] unused base entries: {len(unused_base)}")
        if unused_local:
            print(f"[replace-sync] unused local entries: {len(unused_local)}")
        if not is_up_to_date:
            print("[replace-sync] replace.csv が最新ではありません。`just replace-sync` を実行してください。", file=sys.stderr)
            return 1
        return 0

    print(f"[replace-sync] {selection_reason}")
    if is_up_to_date:
        print(f"[replace-sync] {output_path.name} is already up to date")
    else:
        write_text(output_path, expected_csv)
        print(f"[replace-sync] wrote {output_path.name}: {len(effective_entries)} entries")
    print(f"[replace-sync] base={len(base_entries)} local={len(local_entries)} effective={len(effective_entries)}")
    if override_messages:
        print("[replace-sync] local overrides:")
        for message in override_messages:
            print(f"  - {message}")
    unused_base = summarize_unused(base_entries, script_path)
    unused_local = summarize_unused(local_entries, script_path)
    if unused_base:
        print(f"[replace-sync] unused base entries for this script: {len(unused_base)}")
    if unused_local:
        print(f"[replace-sync] unused local entries for this script: {len(unused_local)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
