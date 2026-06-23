#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path


HEADER_ALIASES = {
    ("置き換え元", "よみがな"),
    ("置き換え元", "読みがな"),
    ("用語", "よみがな"),
}
SPEAKER_PREFIXES = ("ほのか: ", "たくみ: ", "中の人: ")


@dataclass(frozen=True)
class Entry:
    key: str
    reading: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="script.txt に replace.csv の読み替えを <よみがな> 形式で注釈した音声確認用プレビューを生成します。"
    )
    parser.add_argument("--project-dir", default=".", help="pd プロジェクトのルートディレクトリ")
    parser.add_argument("--script", default="script.txt", help="入力 script.txt のプロジェクト相対パス")
    parser.add_argument("--replace", default="replace.csv", help="入力 replace.csv のプロジェクト相対パス")
    parser.add_argument(
        "--output",
        default=".tmp/script-audio-preview.txt",
        help="出力する読み替え注釈版のプロジェクト相対パス",
    )
    return parser.parse_args()


def read_entries(path: Path) -> list[Entry]:
    entries: list[Entry] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for line_no, row in enumerate(reader, start=1):
            if not row:
                continue
            cells = [cell.strip() for cell in row]
            if not any(cells):
                continue
            if cells[0].startswith("#"):
                continue
            if len(cells) != 2:
                raise ValueError(f"{path.name}:{line_no} は 2 列CSVである必要があります")
            if line_no == 1 and tuple(cells) in HEADER_ALIASES:
                continue
            key, reading = cells
            if not key:
                raise ValueError(f"{path.name}:{line_no} の置き換え元が空です")
            if not reading:
                continue
            entries.append(Entry(key=key, reading=reading))

    # Longest match wins. Stable secondary order keeps replace.csv ordering deterministic.
    return sorted(entries, key=lambda entry: len(entry.key), reverse=True)


def annotate_text(text: str, entries: list[Entry]) -> str:
    output: list[str] = []
    index = 0
    while index < len(text):
        match = next((entry for entry in entries if text.startswith(entry.key, index)), None)
        if match is None:
            output.append(text[index])
            index += 1
            continue
        output.append(f"{match.key}<{match.reading}>")
        index += len(match.key)
    return "".join(output)


def annotate_line(line: str, entries: list[Entry]) -> str:
    for prefix in SPEAKER_PREFIXES:
        if line.startswith(prefix):
            return prefix + annotate_text(line[len(prefix) :], entries)
    return line


def main() -> int:
    args = parse_args()
    root = Path(args.project_dir).resolve()
    script_path = root / args.script
    replace_path = root / args.replace
    output_path = root / args.output

    if not script_path.exists():
        raise FileNotFoundError(f"script not found: {script_path}")
    if not replace_path.exists():
        raise FileNotFoundError(f"replace not found: {replace_path}")

    entries = read_entries(replace_path)
    lines = script_path.read_text(encoding="utf-8").splitlines()
    annotated = [annotate_line(line, entries) for line in lines]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(annotated) + "\n", encoding="utf-8")
    print(f"[audio-preview] wrote {output_path}")
    print(f"[audio-preview] entries={len(entries)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
