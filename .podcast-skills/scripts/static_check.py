#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import datetime
import json
import re
import tomllib
from pathlib import Path


SECTION_RE = re.compile(r"^--- ([A-Z0-9_]+) ---$")
# メディアタグは旧方式の transition="fade" に加え、新方式 OP の mode="foreground" も許容する。
MEDIA_RE = re.compile(r'^<media file="([^"]+)" (?:transition="fade"|mode="foreground")>$')
SPEAKER_RE = re.compile(r"^(ほのか|たくみ|中の人): .+")
SPEAKER_PANEL_RE = re.compile(r"^(ほのか|たくみ|中の人):\s*(@panel:|@panel\+!:|@panel\+:|@panel_close|@telop:)")
TITLE_RE = re.compile(r"^案[123]: .+\\n(<特別編>|<特別版>|\d{4}年\d{2}月\d{2}日\(.+\))$")
IMAGE_ID_RE = re.compile(r"^\((\d-\d)\) .+")
URL_RE = re.compile(r"^https?://")
PERFORMANCE_MARKER_RE = re.compile(r"【[^】]*】")
# #291: 発話内ディレクティブ `{pause:X}` などの波括弧記法。音声本文には残らず
# (パイプラインで句読点へ変換される)、TTS可読性(B-01)の対象外。トークン化前に除去する。
UTTERANCE_DIRECTIVE_RE = re.compile(r"\{[^}]*\}")
# #346: 黒板の行内強調 `**token**`。重要語の赤強調(emphasis_color)に使う。
INLINE_EMPHASIS_RE = re.compile(r"\*\*[^*]+\*\*")
PAREN_EXPLANATION_RE = re.compile(r"[a-zA-Z]+[（(]")
EN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+#.-]*")
# #217: 技術語の過剰カタカナ化検出用。読みが純カタカナかどうかの判定。
KATAKANA_ONLY_RE = re.compile(r"^[ァ-ヶー・]+$")
# 逆引き対象とする読みの最小長(短い読みは日本語語中に偶然一致しやすいため除外)。
MIN_KATAKANA_LEN = 4

# #217 検出の語彙データ(種テーブル/単位/定着CS語/homograph)はロジックと分離し、
# 同ディレクトリの katakana_terms.toml で保守する(#239)。非開発者でも語を追加できる。
_KATAKANA_TERMS_PATH = Path(__file__).resolve().parent / "katakana_terms.toml"


def _load_katakana_terms() -> tuple[dict[str, str], dict[str, str], set[str], set[str], set[str]]:
    """katakana_terms.toml から (seed, units, accepted, homograph, names) を読み込む。

    ファイルが無い・壊れている場合は空で返し、検出を no-op に縮退させる(堅牢化)。
    """
    try:
        data = tomllib.loads(_KATAKANA_TERMS_PATH.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}, {}, set(), set(), set()
    seed = {str(k): str(v) for k, v in data.get("seed", {}).items()}
    units = {str(k): str(v) for k, v in data.get("units", {}).items()}
    accepted = {str(x) for x in data.get("accepted", [])}
    homograph = {str(x) for x in data.get("homograph", [])}
    names = {str(x) for x in data.get("names", [])}
    return seed, units, accepted, homograph, names


(
    KATAKANA_TECH_SEED,
    UNIT_KATAKANA,
    ACCEPTED_KATAKANA,
    HOMOGRAPH_KATAKANA,
    NAMES_KATAKANA,
) = _load_katakana_terms()

EXPECTED_SECTIONS = [
    "PODCAST_INTRO",
    "SELF_INTRO",
    "MAIN1",
    "MAIN2",
    "MAIN3",
    "MAIN4",
    "MAIN5",
    "ENDING",
]
# 任意セクション。順序検査では SELF_INTRO と MAIN1 の間に位置することだけを許容。
OPTIONAL_SECTIONS = {"TOPICS"}
EXPECTED_IMAGE_IDS = [f"{i}-{j}" for i in range(1, 6) for j in range(1, 3)]
FORBIDDEN_META = [
    "資料によると",
    "この資料では",
    "レポートによれば",
    "ベース資料",
    "今回の資料",
    "元資料",
    "source_report",
    "Markdown",
    "生成時の指示",
    "ユーザーの希望",
    "コメントフィードバック",
    "指示どおり",
    "ご希望に沿って",
    "少し聞き役に回りつつ",
    "聞き役として補足",
    "今回は聞き役に回る",
]
UNNATURAL_COLLOQUIAL = {
    "そうんです": "そうなんです",
    "そうんですね": "そうなんですね",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Podcast asset static checker")
    parser.add_argument("project_dir", help="Podcast project directory")
    parser.add_argument(
        "--check-assets",
        action="store_true",
        help="Check that media asset files exist. Disabled by default because images may not be generated yet.",
    )
    parser.add_argument(
        "--strict-panels",
        action="store_true",
        help=(
            "黒板(@panel)のバランス系助言(#47 偏り/未使用・#165 後半スタート・#221 早仕舞い)を "
            "NG(不合格・exit 1)へ昇格する。validator の medium 監査で使用し、各画像ブロックで黒板を "
            "前半〜後半まで分散させることを必須化する。既定オフ(low/static は従来どおり助言)。"
        ),
    )
    parser.add_argument(
        "--katakana-inventory",
        action="store_true",
        help=(
            "話者行・黒板のカタカナ語を出現回数付きで棚卸しして表示する(#252)。検出(合否)ではなく、"
            "音素生成前の人間査読ゲートで『英語由来をカタカナで書いた候補』を提示し、英語原表記+辞書読みへの"
            "採否を確定するための discovery モード。通常チェックは行わず exit 0。"
        ),
    )
    return parser.parse_args()


def read_text(path: Path, errors: list[str]) -> str:
    if not path.exists():
        errors.append(f"missing file: {path.name}")
        return ""
    return path.read_text(encoding="utf-8")


_BULLET_LINE_RE = re.compile(r"^(?:ほのか|たくみ): ([1-5１-５])(?:本目|つ目)[、,]\s*(.+?)。?$")
_BULLET_DIGIT_NORMALIZE = str.maketrans("１２３４５", "12345")


def _check_topics_bullets(root: Path, topics_body: list[str]) -> list[str]:
    """TOPICS 本文に「N本目、…」が 5 件揃い、sections.json の MAIN1〜5 と内容が対応するかを検査"""
    errors: list[str] = []
    found: dict[str, str] = {}
    for line in topics_body:
        m = _BULLET_LINE_RE.match(line)
        if not m:
            continue
        digit = m.group(1).translate(_BULLET_DIGIT_NORMALIZE)
        body = m.group(2).strip()
        if digit in found:
            errors.append(f"TOPICS で {digit}本目 が重複しています")
            continue
        found[digit] = body

    missing = [d for d in "12345" if d not in found]
    if missing:
        errors.append(f"TOPICS に N本目 行が不足: 欠落 {','.join(missing)}")

    sections_path = root / "sections.json"
    if not sections_path.exists():
        errors.append("sections.json が見つかりません (TOPICS と MAIN1〜5 の対応確認に必要)")
        return errors
    try:
        sections_data = json.loads(sections_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"sections.json のパースに失敗: {e}")
        return errors

    for i, digit in enumerate("12345", start=1):
        if digit not in found:
            continue
        key = f"MAIN{i}"
        title = (sections_data.get(key) or "").strip()
        if not title:
            errors.append(f"sections.json の {key} が未設定 (TOPICS と対応させるには値が必要)")
            continue
        bullet = found[digit]
        if title not in bullet and bullet not in title:
            errors.append(f"TOPICS の {digit}本目 と sections.json の {key} が一致しません: bullet=「{bullet}」 / sections=「{title}」")
    return errors


def check_naka_no_hito_sections(per_section: dict[str, list[str]]) -> list[str]:
    """SELF_INTRO と ENDING に『中の人』が登場していないか検査(#304/#305).

    中の人は天の声(テロップ)であり、ほのか・たくみ本線だけで会話が成立する
    前提で構成する。自己紹介や締めの挨拶に中の人が混ざると、本線だけを聞いた
    時に『3人での会話』という矛盾が生じる。SELF_INTRO/ENDING は原則として
    ほのか・たくみだけで構成する。
    """
    errors: list[str] = []
    for section in ("SELF_INTRO", "ENDING"):
        if any(line.startswith("中の人: ") for line in per_section.get(section, [])):
            errors.append(
                f"{section} は中の人を登場させない "
                "(天の声が自己紹介・締めの挨拶に混ざると本線だけ聞いた時に矛盾する #304/#305)"
            )
    return errors


def check_intro_hook_recovery(per_section: dict[str, list[str]]) -> list[str]:
    """PODCAST_INTRO で出した『N年』数値フックが MAIN1〜5 本編で回収されているか検査.

    年数は最も誤回収しにくい識別子のため、まず年数に限定して機械突合する.
    回収先のないフックは INTRO で出しっぱなしの状態であり、聞き手の期待を裏切る.
    """
    errors: list[str] = []
    intro = " ".join(per_section.get("PODCAST_INTRO", []))
    body = " ".join(" ".join(per_section.get(f"MAIN{i}", [])) for i in range(1, 6))
    for hook in sorted(set(re.findall(r"\d+年", intro))):
        # 部分一致を避ける (例: 本編の「19年」が「9年」を誤って回収済みにしないよう数字境界で判定)
        if not re.search(rf"(?<!\d){re.escape(hook)}", body):
            errors.append(
                f"PODCAST_INTRO のフック『{hook}』が MAIN1〜5 本編で回収されていません "
                "(INTRO で出した数値は本編で回収するか、INTRO から外す)"
            )
    return errors


def _replace_keys(replace_text: str) -> list[str]:
    if not replace_text:
        return []
    try:
        rows = list(csv.reader(replace_text.splitlines()))
    except csv.Error:
        return []
    if not rows or rows[0] != ["置き換え元", "よみがな"]:
        return []
    return [row[0] for row in rows[1:] if len(row) == 2 and row[0]]


def _is_single_variable_token(token: str) -> bool:
    return len(token) == 1 and token.isupper()


def _has_inline_reading(text: str, end: int) -> bool:
    return text[end:].startswith("<")


def _token_is_covered(text: str, token: str, keys: list[str]) -> bool:
    for key in keys:
        if token == key:
            return True
        if token in key and key in text:
            return True
    return False


def check_uncovered_english_tokens(
    speech_lines: list[tuple[int, str]],
    replace_text: str,
) -> list[str]:
    """B-01: 音声化される話者行の英字トークンが読み替えでカバーされているか検査する."""
    errors: list[str] = []
    keys = _replace_keys(replace_text)
    for line_no, line in speech_lines:
        speech_content = line.split(":", 1)[1]
        speech_content = PERFORMANCE_MARKER_RE.sub("", speech_content)
        speech_content = UTTERANCE_DIRECTIVE_RE.sub("", speech_content)
        seen: set[str] = set()
        for match in EN_TOKEN_RE.finditer(speech_content):
            token = match.group(0)
            if token in seen or _is_single_variable_token(token):
                continue
            seen.add(token)
            if _has_inline_reading(speech_content, match.end()):
                continue
            if _token_is_covered(speech_content, token, keys):
                continue
            errors.append(
                f"line {line_no}: uncovered English token '{token}' in speaker line "
                "(B-01: add it to replace.local.csv/replace.csv or add inline <よみ>; "
                "@panel-only tokens are ignored)"
            )
    return errors


def check_script(root: Path, text: str, replace_text: str, check_assets: bool) -> list[str]:
    errors: list[str] = []
    if not text:
        return ["script.txt is empty or unreadable"]

    lines = text.splitlines()
    if any(not line.strip() for line in lines):
        errors.append("script.txt contains blank lines")

    sections: list[str] = []
    current: str | None = None
    per_section: dict[str, list[str]] = {section: [] for section in EXPECTED_SECTIONS}
    for opt in OPTIONAL_SECTIONS:
        per_section.setdefault(opt, [])
    media_stack: list[tuple[int, str]] = []
    media_counts: dict[str, int] = {}
    speech_lines: list[tuple[int, str]] = []
    panel_open = False

    for line_no, line in enumerate(lines, start=1):
        section_match = SECTION_RE.match(line)
        if section_match:
            current = section_match.group(1)
            sections.append(current)
            if current not in per_section and current not in OPTIONAL_SECTIONS:
                errors.append(f"line {line_no}: unexpected section {current}")
                per_section[current] = []
            elif current not in per_section:
                per_section[current] = []
            continue

        if current is None:
            errors.append(f"line {line_no}: content before first section")
            continue

        per_section.setdefault(current, []).append(line)

        media_match = MEDIA_RE.match(line)
        if media_match:
            file_path = media_match.group(1)
            media_stack.append((line_no, file_path))
            media_counts[current] = media_counts.get(current, 0) + 1
            if check_assets and not (root / file_path).exists():
                errors.append(f"line {line_no}: missing media asset {file_path}")
            continue

        if line == "</media>":
            if not media_stack:
                errors.append(f"line {line_no}: closing media tag without opener")
            else:
                media_stack.pop()
            panel_open = False
            continue

        if line.startswith("<media") or line.startswith("</media"):
            errors.append(f"line {line_no}: invalid media tag format")
            continue

        if SPEAKER_PANEL_RE.match(line):
            errors.append(f"line {line_no}: panel tag must not have speaker prefix")
            continue

        if line.startswith("@panel:") or line.startswith("@panel+!:") or line.startswith("@panel+:") or line == "@panel_close":
            if not media_stack:
                errors.append(f"line {line_no}: panel tag outside <media> block")
                continue
            if line.startswith("@panel:"):
                panel_open = True
                continue
            # @panel+!: は @panel+: より先に判定する。
            if line.startswith("@panel+!:") or line.startswith("@panel+:"):
                if not panel_open:
                    errors.append(f"line {line_no}: @panel+: without preceding @panel:")
                continue
            if line == "@panel_close":
                if not panel_open:
                    errors.append(f"line {line_no}: @panel_close without preceding @panel:")
                else:
                    panel_open = False
            continue

        # 独立テロップ(@telop:, #326)。映像専用タグで音声/字幕には出ず、
        # 黒板と同じく <media> ブロック内に置く。セリフではないので計上しない。
        if line.startswith("@telop:"):
            if not media_stack:
                errors.append(f"line {line_no}: telop tag outside <media> block")
            continue

        if not SPEAKER_RE.match(line):
            errors.append(f"line {line_no}: invalid line format")
        else:
            speech_lines.append((line_no, line))
            if PERFORMANCE_MARKER_RE.search(line):
                errors.append(
                    f"line {line_no}: performance marker remains in script.txt; run performance-import or remove markers before validation"
                )
            # セリフ部分のカッコ補足表現の検知
            speech_content = line.split(":", 1)[1]
            if PAREN_EXPLANATION_RE.search(speech_content):
                errors.append(
                    f"line {line_no}: parenthetical explanation in dialogue. "
                    "Avoid 'Word(Description)' patterns. Use conversational words like 'つまり' or 'いわゆる' to separate them."
                )

        for forbidden in FORBIDDEN_META:
            if forbidden in line:
                errors.append(f"line {line_no}: forbidden meta expression: {forbidden}")
        for unnatural, suggestion in UNNATURAL_COLLOQUIAL.items():
            if unnatural in line:
                errors.append(f"line {line_no}: unnatural colloquial expression: {unnatural} -> {suggestion}")

    if media_stack:
        for line_no, file_path in media_stack:
            errors.append(f"line {line_no}: unclosed media tag for {file_path}")

    # 必須セクションが順番通り並び、任意セクション (TOPICS) は SELF_INTRO と MAIN1 の間にのみ許可する
    sections_without_optional = [s for s in sections if s not in OPTIONAL_SECTIONS]
    if sections_without_optional != EXPECTED_SECTIONS:
        errors.append(f"sections mismatch: {sections}")
    # TOPICS が複数回出ていないか、各出現箇所が SELF_INTRO と MAIN1 の間にあるかを全件チェック
    topics_indices = [i for i, s in enumerate(sections) if s == "TOPICS"]
    if len(topics_indices) > 1:
        errors.append(f"TOPICS appears {len(topics_indices)} times; must appear at most once")
    for idx in topics_indices:
        before = sections[idx - 1] if idx > 0 else None
        after = sections[idx + 1] if idx + 1 < len(sections) else None
        if before != "SELF_INTRO" or after != "MAIN1":
            errors.append(f"TOPICS must appear between SELF_INTRO and MAIN1, got: ...{before} TOPICS {after}...")

    # PODCAST_INTRO は新方式(op.mp4 を前景に流す)を正とする。
    # 旧方式(assets/title.png)も後方互換で当面許容する。
    intro_text = "\n".join(per_section.get("PODCAST_INTRO", []))
    intro_uses_op = 'file="op.mp4"' in intro_text and 'mode="foreground"' in intro_text
    intro_uses_title = '<media file="assets/title.png" transition="fade">' in intro_text
    if not (intro_uses_op or intro_uses_title):
        errors.append(
            'PODCAST_INTRO must use op.mp4 foreground media (<media file="op.mp4" mode="foreground">) or the legacy assets/title.png media'
        )

    if "TOPICS" in sections:
        topics_body = per_section.get("TOPICS", [])
        if not any('<media file="assets/topics.png"' in line for line in topics_body):
            errors.append("TOPICS must use assets/topics.png media (compose-topics-image で生成)")
        if any(line.startswith("中の人: ") for line in topics_body):
            errors.append("TOPICS は中の人を登場させない")
        errors.extend(_check_topics_bullets(root, topics_body))

    for section in ("SELF_INTRO", "ENDING"):
        if not any(line.startswith('<media file="base-assets/') for line in per_section.get(section, [])):
            errors.append(f"{section} must use base-assets media")

    for i in range(1, 6):
        section = f"MAIN{i}"
        body = per_section.get(section, [])
        speech = [line for line in body if SPEAKER_RE.match(line)]
        if len(speech) < 30:
            errors.append(f"{section} has fewer than 30 speech lines: {len(speech)}")
        if not any(line.startswith("中の人: ") for line in speech):
            errors.append(f"{section} has no 中の人 line")
        # C-04: 中の人の補足過多と2連続発話の検出 (分割前段階では連続=別補足の連続とみなせる)
        # Disabling these checks for post-split scripts
        # kuro_lines = [line for line in speech if line.startswith("中の人: ")]
        # if len(kuro_lines) > 4:
        #     errors.append(
        #         f"{section}: 中の人の補足が {len(kuro_lines)} 回 "
        #         "(1 MAIN あたり4回までが標準。5回以上は補足過多の疑い。本編側へ根拠を移すか要約する)"
        #     )
        # for prev, cur in zip(speech, speech[1:]):
        #     if prev.startswith("中の人: ") and cur.startswith("中の人: "):
        #         errors.append(
        #             f"{section}: 中の人の2連続発話があります "
        #             "(割り込み役のリズムが崩れる。間にメイン発話を挟むか1補足へ統合する)"
        #         )
        #         break
        expected_media = {
            f'<media file="assets/{i}-1.png" transition="fade">',
            f'<media file="assets/{i}-2.png" transition="fade">',
        }
        actual_media = {line for line in body if line.startswith("<media ")}
        missing = sorted(expected_media - actual_media)
        if missing:
            errors.append(f"{section} missing media tags: {', '.join(missing)}")

    errors.extend(check_intro_hook_recovery(per_section))
    errors.extend(check_naka_no_hito_sections(per_section))
    errors.extend(check_uncovered_english_tokens(speech_lines, replace_text))

    return errors


def check_panel_distribution(text: str) -> list[str]:
    """黒板(@panel)の偏り・未活用を検出する助言(警告)。合否(exit code)には影響しない。

    #47 対策。黒板はメディアブロック単位で完結する(#49 で確定)ため、各画像ブロックで
    小出しに使うのが望ましい。MAIN セクションが複数画像ブロックを持つのに一部ブロック
    だけにパネルが偏っている、または MAIN に黒板が皆無の場合に活用を促す。
    """
    warnings: list[str] = []
    if not text:
        return warnings

    current: str | None = None
    section_blocks: dict[str, list[int]] = {}
    for line in text.splitlines():
        section_match = SECTION_RE.match(line)
        if section_match:
            current = section_match.group(1)
            section_blocks.setdefault(current, [])
            continue
        if current is None:
            continue
        if MEDIA_RE.match(line):
            section_blocks.setdefault(current, []).append(0)
            continue
        if line.startswith("@panel:") and section_blocks.get(current):
            section_blocks[current][-1] += 1

    for i in range(1, 6):
        section = f"MAIN{i}"
        blocks = section_blocks.get(section, [])
        if not blocks:
            continue
        total = len(blocks)
        with_panel = sum(1 for opens in blocks if opens > 0)
        if with_panel == 0:
            warnings.append(
                f"{section}: 黒板(@panel)が未使用。構造化できる要点・手順・対比・影響範囲・数値があれば各画像ブロックで小出し提示を検討。"
            )
        elif total >= 2 and with_panel < total:
            warnings.append(
                f"{section}: 黒板が {total} 画像ブロック中 {with_panel} ブロックのみ。"
                "無パネルの画像ブロックに偏りの可能性(各画像で要点を小出し提示できないか検討)。"
            )
    return warnings


def check_panel_drip(text: str) -> list[str]:
    """黒板(@panel)を「ブロック冒頭から小出し」に促す助言。合否(exit code)には影響しない。

    #165 対策。黒板が (1) <media>直後にいきなり開く(最初の1往復の画像を見せない)、
    (2) @panel+ が間にセリフを挟まず連続する(一度に数行どっと出して画面が固まる)、
    (3) 初回パネルの開始が遅い(背景3発話より後ろ=ブロック前半が背景画像のみで動きが無い、
        #216/#165。固定閾値 early_start_max で判定)、
    (4) 最後のパネル活動後に背景のみの発話が長く続く(後半が背景画像のみ=早仕舞い、#221)、
    の4パターンを検出する。望ましいのは「最初の1往復は画像を見せ、3〜4発話目までに初回
    パネルを早出しし、1セリフ=最大1ステップで小出しして後半まで分散させる」。
    """
    warnings: list[str] = []
    if not text:
        return warnings

    # 早仕舞い(#221)判定の閾値: 最後のパネル活動以降、背景のみの発話が
    # この個数以上連続したら「後半が背景画像のみで動きが乏しい」と助言する。
    early_finish_threshold = 5
    # 開始遅延(#216/#165)判定の閾値: 初回パネルが背景のみ発話を「この個数より多く」
    # 見せた後でしか開かない場合に「開始が遅い」と判定する。動画視聴では冒頭の動きの
    # 乏しさが離脱に直結するため、各ブロックは概ね3〜4発話目までに初回パネルを早出しする。
    # first_panel_spoken は「初回パネル直前までの背景のみ発話数」。<=3(=4発話目まで)を許容。
    early_start_max = 3

    in_media = False
    spoken_since_media = 0
    consec_plus = 0
    first_panel_spoken = -1
    # 最後のパネル活動(@panel: / @panel+ / @panel_close)時点の発話数。
    # </media> 到達時の発話数との差が「パネル後の背景のみ末尾」の長さになる。
    last_panel_spoken = -1
    media_open_line = 0
    # フラッシュ判定用: 直近の @panel: / @panel+ ステップが、まだセリフ(=表示時間)を
    # 1つも与えられていない状態かどうか。True のまま @panel_close や次の @panel:(再初期化)
    # が来ると、そのステップは追加と同時に消去され、視聴者が読めない(フラッシュ)。
    pending_step_line = -1
    for line_no, line in enumerate(text.splitlines(), start=1):
        if MEDIA_RE.match(line):
            in_media = True
            spoken_since_media = 0
            consec_plus = 0
            first_panel_spoken = -1
            last_panel_spoken = -1
            pending_step_line = -1
            media_open_line = line_no
            continue
        if line == "</media>":
            # 開始遅延判定(#216/#165): 初回パネルが背景のみ発話を early_start_max 個より
            # 多く見せた後でしか開かない(=ブロック前半が背景画像のみで動きが乏しい)。
            # 旧来の「過半数より後ろ」(可変)から「概ね3〜4発話目まで」(固定閾値)へ厳格化した。
            # 動画では冒頭の静止が離脱に直結するため、各ブロックで早出しを徹底する。
            if in_media and first_panel_spoken > early_start_max:
                warnings.append(
                    f"line {media_open_line}: 黒板の開始が遅い(初回パネルが背景{first_panel_spoken}発話の後=約{first_panel_spoken + 1}発話目)。"
                    "動画の離脱対策として各ブロックは3〜4発話目までに初回パネルを早出しする(#216/#165)"
                )
            # 早仕舞い判定(#221): 最後のパネル活動以降、背景のみの発話が長く続く。
            # 早出し(#216)を意識するとパネルが前半に固まり、後半が背景画像のみに
            # なりやすいトレードオフを検出する。
            if in_media and last_panel_spoken >= 0:
                trailing = spoken_since_media - last_panel_spoken
                if trailing >= early_finish_threshold:
                    warnings.append(
                        f"line {media_open_line}: 黒板が早仕舞い(最後のパネル活動後に背景のみの発話が{trailing}個連続)。"
                        "後半に継続パネルやまとめパネルを追加して動きを継続することを検討(#221)"
                    )
            # ブロック末尾(</media>)はリセットなので、未表示ステップでもフラッシュにはならない
            # (ブロック終端まで表示される)。
            in_media = False
            consec_plus = 0
            pending_step_line = -1
            continue
        if not in_media:
            continue
        if SPEAKER_RE.match(line):
            spoken_since_media += 1
            consec_plus = 0
            pending_step_line = -1  # セリフが入ったので直前ステップに表示時間が付いた
            continue
        if line.startswith("@panel:"):
            if pending_step_line >= 0:
                warnings.append(
                    f"line {pending_step_line}: 直後にセリフ無しで line {line_no} の @panel: が再初期化。"
                    "このステップは表示前に消える(フラッシュ)。間にセリフを1つ挟むこと"
                )
            if first_panel_spoken < 0:
                first_panel_spoken = spoken_since_media
            last_panel_spoken = spoken_since_media
            if spoken_since_media == 0:
                warnings.append(f"line {line_no}: <media>直後に@panel:。冒頭は1往復ほど画像を見せてから開始を検討(#165)")
            consec_plus = 0
            pending_step_line = line_no
            continue
        if line.startswith("@panel+!:") or line.startswith("@panel+:"):
            # consec_plus は「@panel+ が直前のセリフ以降に何個連続したか」。
            # @panel: 直後の最初の @panel+(見出し+最初の項目=パネルが現れる瞬間)は
            # consec_plus==1 で警告しない。これは正常なパネル開始であり、ここを警告すると
            # すべてのパネル開始が誤検知になる。固まりの問題は「2項目以上が一度に出る」=
            # consec_plus>=2 で捉える。==2 でのみ発火させ、3連続以降は追加警告しない
            # (1クラスターにつき1警告でノイズを抑える)。
            consec_plus += 1
            if consec_plus == 2:
                warnings.append(f"line {line_no}: @panel+ が間にセリフ無しで連続。1セリフ=1ステップで小出しに分散を検討(#165)")
            last_panel_spoken = spoken_since_media
            pending_step_line = line_no
            continue
        if line == "@panel_close":
            if pending_step_line >= 0:
                warnings.append(
                    f"line {pending_step_line}: 直後にセリフ無しで line {line_no} の @panel_close。"
                    "このステップは表示前に消える(フラッシュ)。閉じる前にセリフを1つ挟むこと"
                )
            last_panel_spoken = spoken_since_media
            consec_plus = 0
            pending_step_line = -1
            continue
    return warnings


def check_visual_emphasis(text: str) -> list[str]:
    """黒板の視覚強調(行内強調 `**token**` / 行ハイライト `@panel+!:`)の活用を促す助言。

    #346 対策。generator SKILL.md は視聴維持率向上策として、重要語(リスク名・CVE・
    脅威語・キー概念)を `**token**`(赤強調)や `@panel+!:`(行ハイライト)で着色し視線を
    誘導することを推奨している(#136 / #140 / #167-C)。しかし他の黒板検査は「使った場合の
    書き方の妥当性」しか見ないため、両記法が一度も使われていない台本でも素通りしていた。

    ここでは保守的に「黒板(@panel)を使っているのに、`@panel+!:` と `**token**` が台本
    全体で両方ともゼロ」の場合だけ助言する(皆無=異常ケースのみを捉え、誤検知を避ける)。
    合否(exit code)には影響しない。黒板バランス系マーカーには含めないため --strict-panels
    でも NG へは昇格しない(視覚強調は品質推奨でありハードゲートにはしない)。
    """
    if not text:
        return []

    # 視覚強調(行ハイライト @panel+!: または行内強調 **token**)が1つでも見つかれば
    # 助言は出ないことが確定するので、その時点で空リストを返す(#347 レビュー対応)。
    has_panel = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("@panel:", "@panel+:", "@panel+!:")):
            has_panel = True
        # 行内強調は黒板行・セリフ・テロップのどこに現れても有効(emphasis_color で描画)。
        if stripped.startswith("@panel+!:") or INLINE_EMPHASIS_RE.search(line):
            return []

    if not has_panel:
        return []
    return [
        "視覚強調が台本全体で皆無(行内強調 **token**=0 / 行ハイライト @panel+!:=0)。"
        "重要語(リスク名・CVE・脅威語・キー概念)を着色して視線誘導することを検討(#136/#140/#167-C)"
    ]


def check_kata_hou_reading(text: str) -> list[str]:
    """「方が」を含む話者行を検出し、読み確認(ほう/かた)を促す助言。合否には影響しない。

    issue #100 対策。「方」は文脈で「ほう」「かた」のどちらにも読まれ、TTSが
    取り違えやすい(例: `直接扱う方が` を「かた」と誤読)。一律置換では正しい「かた」
    (人の敬称)を壊すため、ここでは検出のみ行い、音素チェック時の重点確認を促す。
    """
    warnings: list[str] = []
    if not text:
        return warnings

    for line_no, line in enumerate(text.splitlines(), start=1):
        if SPEAKER_RE.match(line) and "方が" in line:
            warnings.append(f"line {line_no}: 「方が」を含む発話。読み(ほう/かた)を音素チェックで確認: {line.strip()}")
    return warnings


# #276: 週/月の相対時制語。日次の「今日/昨日」は ENDING の記念日ネタ等で誤検知が
# 多いため対象外とし、機械チェックしやすい週・月相対に絞る(Issue 提案どおり)。
_RELATIVE_TIME_WORDS = ("今週", "先週", "来週", "今月", "先月", "来月")
_WEEKDAY_JP = "月火水木金土日"


def _extract_publish_date(meta_text: str) -> datetime.date | None:
    """meta.txt のタイトル日付 `YYYY年M月D日(曜)` から配信日を取り出す。最初の1件。"""
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", meta_text)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _extract_survey_period(source_text: str, default_year: int) -> tuple[datetime.date, datetime.date] | None:
    """source_report.md 冒頭から調査対象期間の日付レンジ(開始, 終了)を best-effort 抽出する。

    「2026年6月13日（土）から2026年6月15日（月）」のような表現を想定し、先頭付近の
    最初の2つの `(YYYY年)?M月D日` を拾って min/max を返す。年省略時は配信年で補完。
    取れなければ None(助言は配信曜日のみで出す)。
    """
    head = source_text[:3000]
    found: list[datetime.date] = []
    last_year = default_year  # 直近に明示された年。年省略時の補完に使う。
    for m in re.finditer(r"(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日", head):
        if m.group(1):
            last_year = int(m.group(1))
        try:
            dt = datetime.date(last_year, int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        # 年またぎ(例「2025年12月31日から1月3日」): 年省略の後半日付が前半より前なら翌年扱い。
        if len(found) == 1 and not m.group(1) and dt < found[0]:
            try:
                dt = datetime.date(last_year + 1, int(m.group(2)), int(m.group(3)))
            except ValueError:
                pass
        found.append(dt)
        if len(found) >= 2:
            break
    if len(found) >= 2:
        return min(found), max(found)
    return None


def check_relative_time(script_text: str, meta_text: str, source_text: str) -> list[str]:
    """本文・SELF_INTRO の週/月相対時制語を洗い出し、配信日・調査期間との整合確認を促す助言(#276)。

    確定判定は文脈依存で難しいため、合否には影響しない助言として「すり抜け防止の洗い出し」に
    徹する。配信曜日は meta.txt のタイトル日付、調査期間は source_report.md から取得する。
    例: 配信が週明け(月)で対象が週末なら「今週は多かった」→「この週末/ここ数日」を検討。
    """
    warnings: list[str] = []
    if not script_text:
        return warnings

    hits: list[tuple[int, list[str], str]] = []
    for line_no, line in enumerate(script_text.splitlines(), start=1):
        if not SPEAKER_RE.match(line):
            continue
        found_words = [word for word in _RELATIVE_TIME_WORDS if word in line]
        if found_words:
            hits.append((line_no, found_words, line.strip()))
    if not hits:
        return warnings

    pub = _extract_publish_date(meta_text)
    parts: list[str] = []
    if pub:
        parts.append(f"配信日 {pub.year}年{pub.month}月{pub.day}日({_WEEKDAY_JP[pub.weekday()]})")
    period = _extract_survey_period(source_text, pub.year if pub else datetime.date.today().year) if source_text else None
    if period:
        s, e = period
        parts.append(f"調査期間 {s.month}月{s.day}日({_WEEKDAY_JP[s.weekday()]})〜{e.month}月{e.day}日({_WEEKDAY_JP[e.weekday()]})")
    ctx = " / ".join(parts) if parts else "配信日・調査期間を meta.txt / source_report.md から取得できず"

    for line_no, words, line in hits:
        words_str = "/".join(words)
        warnings.append(
            f"line {line_no}: 相対時制「{words_str}」を検出。{ctx} と整合するか確認"
            f"(配信が週明けで対象が週末なら『この週末/ここ数日』を検討) [#276]: {line}"
        )
    return warnings


def _load_dict_pairs(text: str) -> list[tuple[str, str]]:
    """replace 系CSVテキストから (key, reading) の組を返す。ヘッダ行は除く。"""
    pairs: list[tuple[str, str]] = []
    if not text:
        return pairs
    for row in csv.reader(text.splitlines()):
        if len(row) != 2:
            continue
        key, reading = row[0].strip(), row[1].strip()
        if not key or not reading or key == "置き換え元":
            continue
        pairs.append((key, reading))
    return pairs


def _build_katakana_reverse(dict_texts: tuple[str, ...]) -> dict[str, str]:
    """カタカナ読み -> 英語表記の逆引き表を構築する(#217/#252 共通)。

    種テーブル(KATAKANA_TECH_SEED)を土台に、英語表記キー(ASCII英字を含む)かつ
    読みが純カタカナ・一定長以上・定着語(accepted)/一般語衝突(homograph)でない
    辞書項目を足す。
    """
    reverse: dict[str, str] = dict(KATAKANA_TECH_SEED)
    for text in dict_texts:
        for key, reading in _load_dict_pairs(text):
            if not re.search(r"[A-Za-z]", key):
                continue
            if not KATAKANA_ONLY_RE.match(reading):
                continue
            if len(reading) < MIN_KATAKANA_LEN or reading in ACCEPTED_KATAKANA:
                continue
            if reading in HOMOGRAPH_KATAKANA:
                continue
            reverse.setdefault(reading, key)
    return reverse


# カタカナ連続走の抽出(中黒で繋がる複合名も1語として拾う)。
_KATAKANA_RUN_RE = re.compile(r"[ァ-ヶー・]+")


def inventory_katakana_terms(
    script_text: str, *dict_texts: str, min_len: int = 3
) -> dict[str, list]:
    """#252: 話者行・黒板のカタカナ語を出現回数付きで棚卸しし、カテゴリ分けして返す。

    査読ゲートで「英語由来をカタカナで書いた候補」を人間に提示し、英語原表記+辞書読みへの
    採否を確定するための discovery。検出(pass/NG)ではない。

    Returns:
        {
          "judge":      [(term, count), ...],       # 要判断(未登録の英語由来候補)
          "dict_known": [(term, count, english), ...],  # 辞書/種で英語マッピング済み
          "accepted":   [(term, count), ...],       # 定着CS語(カタカナ可)
          "homograph":  [(term, count), ...],       # 一般語衝突
          "names":      [(term, count), ...],       # 人名・社名・地名
        }
        各カテゴリは出現回数の降順。
    """
    from collections import Counter

    result: dict[str, list] = {
        "judge": [],
        "dict_known": [],
        "accepted": [],
        "homograph": [],
        "names": [],
    }
    if not script_text:
        return result

    reverse = _build_katakana_reverse(dict_texts)
    counts: Counter[str] = Counter()

    for raw in script_text.splitlines():
        if SPEAKER_RE.match(raw):
            body = raw.split(": ", 1)[1] if ": " in raw else raw
        elif raw.startswith("@panel"):
            # @panel: / @panel+: / @panel+!: の区切り以降を本文とする。
            body = raw.split(": ", 1)[1] if ": " in raw else ""
        else:
            continue
        body = PERFORMANCE_MARKER_RE.sub("", body)
        for run in _KATAKANA_RUN_RE.findall(body):
            # 中黒(・)の前後だけ削る。末尾長音(ー)は語の一部なので残す
            # (アクター/サーバー/ワークフロー を壊さない)。
            term = run.strip("・")
            if len(term) >= min_len:
                counts[term] += 1

    for term, count in counts.most_common():
        # 中黒を含む語(フルネーム)・既知の人名/社名/地名は人名枠へ。
        if "・" in term or term in NAMES_KATAKANA:
            result["names"].append((term, count))
        elif term in reverse:
            result["dict_known"].append((term, count, reverse[term]))
        elif term in ACCEPTED_KATAKANA:
            result["accepted"].append((term, count))
        elif term in HOMOGRAPH_KATAKANA:
            result["homograph"].append((term, count))
        else:
            result["judge"].append((term, count))
    return result


def _is_katakana_boundary_char(ch: str) -> bool:
    """カタカナ語の連なりを構成する文字か(全角カタカナ・長音・中黒・半角カタカナ)。"""
    return bool(ch) and (("ァ" <= ch <= "ー") or ("･" <= ch <= "ﾟ"))


def _occurs_as_katakana_word_start(reading: str, body: str) -> bool:
    """reading が body 内で、より長いカタカナ語の途中ではなく語頭として現れるか(#362)。

    直前の文字がカタカナ類なら、長いカタカナ語の一部(例: 「ワークロード」中の
    「クロード」)とみなして除外する。右隣はカタカナでもよい(例: 「エムエヌ」+
    「スケジューリング」のような語頭の専門語は検出を維持する)。
    """
    start = 0
    while True:
        idx = body.find(reading, start)
        if idx == -1:
            return False
        before = body[idx - 1] if idx > 0 else ""
        if not _is_katakana_boundary_char(before):
            return True
        start = idx + 1


def check_katakana_tech_terms(script_text: str, *dict_texts: str) -> list[str]:
    """#217: コード識別子・言語名・略語などが英語原表記でなくカタカナへ
    落とされていないかを助言(WARN)として検出する。合否(exit code)には影響しない。

    replace.base.csv / replace.local.csv の「英語表記,カタカナ読み」を逆引きし、
    話者行に読み(カタカナ)が直接出ていたら、その語は英語原表記+辞書読みで
    書くべき(#217)と指摘する。違反時は script に英語表記が無く replace-sync で
    英語キーが採用されないため、逆引き元は effective replace.csv ではなく
    base/local 全量を用いる。@panel 行・mediaタグ・URL は対象外(音声/視認の扱いが
    異なるため)。定着CS語(メモリ/スレッド等)は ACCEPTED_KATAKANA で、一般語と
    衝突する読み(ヒューズ/スチーム等)は HOMOGRAPH_KATAKANA で逆引きから除外する(#239 a)。
    数値+単位の和カタカナ(メガバイト 等)は英語記号(MB 等)を促す。
    """
    warnings: list[str] = []
    if not script_text:
        return warnings

    reverse = _build_katakana_reverse(dict_texts)

    # 長い読みから先に判定し、ひとつの発話で同じ読みは一度だけ報告する。
    readings = sorted(reverse, key=len, reverse=True)

    for line_no, raw in enumerate(script_text.splitlines(), start=1):
        if not SPEAKER_RE.match(raw):
            continue
        body = raw.split(": ", 1)[1] if ": " in raw else raw
        body = PERFORMANCE_MARKER_RE.sub("", body)

        flagged: set[str] = set()
        for reading in readings:
            if reading not in flagged and _occurs_as_katakana_word_start(reading, body):
                flagged.add(reading)
                warnings.append(
                    f"line {line_no}: 「{reading}」はカタカナ表記。#217により英語原表記"
                    f"「{reverse[reading]}」＋replace.csv の読みでの記述を検討(定着CS語は除く)"
                )
        for unit, sym in UNIT_KATAKANA.items():
            if unit in body:
                warnings.append(
                    f"line {line_no}: 単位「{unit}」はカタカナ表記。#217により英語記号"
                    f"「{sym}」＋replace.csv の読みでの記述を検討"
                )
    return warnings


def check_replace(text: str) -> list[str]:
    errors: list[str] = []
    if not text:
        return ["replace.csv is empty or unreadable"]

    rows = list(csv.reader(text.splitlines()))
    if not rows or rows[0] != ["置き換え元", "よみがな"]:
        errors.append("replace.csv header must be: 置き換え元,よみがな")
        return errors

    keys: list[str] = []
    for index, row in enumerate(rows[1:], start=2):
        if len(row) != 2:
            errors.append(f"replace.csv line {index}: expected 2 columns")
            continue
        key, reading = row
        if not key or not reading:
            errors.append(f"replace.csv line {index}: empty key or reading")
        keys.append(key)

    for i in range(len(keys) - 1):
        if len(keys[i]) < len(keys[i + 1]):
            errors.append(f"replace.csv length order violation: line {i + 2} '{keys[i]}' before longer line {i + 3} '{keys[i + 1]}'")
            break

    return errors


def check_meta_image_prompt_heading(text: str) -> list[str]:
    """meta.txt の画像プロンプト見出し欠落を検出する (#373)。

    `(N-M)` 形式のプロンプト本体があるのに見出し `# 画像生成プロンプト` が
    無いと、batch_gen が見出しを起点に抽出するため 0 件扱いとなり、画像が
    全スキップされる silent-failure になる。見出し欠落を NG として返す。
    """
    if not text:
        return []
    lines = text.splitlines()
    # 見出しは「行として完全一致」で判定する。部分一致だと説明文/URL に
    # 同文字列があると検出をすり抜ける(batch_gen の見出し判定と挙動を合わせる)。
    if any(line.strip() == "# 画像生成プロンプト" for line in lines):
        return []
    ids: list[str] = []
    for line in lines:
        m = re.match(r"^-?\s*\(([0-9]+-[0-9]+)\)\s+.+$", line.strip())
        if m:
            ids.append(m.group(1))
    if ids:
        return [
            f"meta.txt に画像プロンプト行 {ids} がありますが見出し "
            "「# 画像生成プロンプト」がありません。batch_gen が全スキップする前に "
            "プロンプト先頭へ見出しを付けてください"
        ]
    return []


def check_meta(text: str) -> list[str]:
    errors: list[str] = []
    if not text:
        return ["meta.txt is empty or unreadable"]

    lines = text.splitlines()
    title_lines = [line for line in lines if line.startswith("案")]
    # meta.txt のタイトルは2状態を正とする:
    #   初稿(採用前): 案1/案2/案3 の3案が並ぶ。
    #   採用後(最終): 人が1案へ絞り、plain な採用タイトルを先頭行に1行置く(案行は0)。
    # どちらでもない(中途半端な案数)場合のみエラーにする。
    if title_lines:
        if len(title_lines) != 3:
            errors.append(f"meta.txt title proposal count must be 3 (draft) or 0 (after adoption), got {len(title_lines)}")
        for line in title_lines:
            if not TITLE_RE.match(line):
                errors.append(f"invalid title line: {line}")
    else:
        # 採用後: 先頭の非空行が plain な採用タイトルであること。
        first_content = next((ln for ln in lines if ln.strip()), "")
        if not first_content or first_content.startswith("#") or IMAGE_ID_RE.match(first_content):
            errors.append("meta.txt must have an adopted title on the first line (after narrowing the 3 proposals down to 1)")

    ids: list[str] = []
    for line in lines:
        match = IMAGE_ID_RE.match(line)
        if match:
            ids.append(match.group(1))
            if ".png" in line or "assets/" in line:
                errors.append(f"image prompt must not include path or extension: {line}")
            if "the usual girl" not in line:
                errors.append(f"image prompt missing the usual girl: {line}")

    if ids != EXPECTED_IMAGE_IDS:
        errors.append(f"image prompt IDs mismatch: {ids}")

    if "# 情報源" not in lines:
        errors.append("meta.txt missing # 情報源")
    if not any(URL_RE.match(line) for line in lines):
        errors.append("meta.txt has no source URLs")

    return errors


# 黒板バランス系助言の判別マーカー。これらは画像ブロックごとの黒板カバレッジ・分散
# (各 MAIN を前半〜後半まで黒板で動かす)に関わるため、--strict-panels で NG へ昇格する。
# @panel+連続も「1セリフ=1ステップ」の分散ルール違反であり動画の動きに直結するため昇格対象とする。
PANEL_BALANCE_MARKERS = (
    "黒板(@panel)が未使用",        # #47 未使用
    "画像ブロック中",               # #47 偏り(一部ブロックのみ)
    "黒板の開始が遅い",              # #216/#165 開始遅延(初回パネルが3〜4発話目より後ろ)
    "黒板が早仕舞い",               # #221 早仕舞い
    "@panel+ が間にセリフ無しで連続",  # #165 連続配置(1セリフ=1ステップ違反)
)


def _is_panel_balance(message: str) -> bool:
    return any(marker in message for marker in PANEL_BALANCE_MARKERS)


def print_katakana_inventory(root: Path, script_text: str) -> None:
    """#252: カタカナ語の棚卸しを人間可読なレポートで標準出力する。"""
    base_path = root / "replace.base.csv"
    local_path = root / "replace.local.csv"
    base_text = base_path.read_text(encoding="utf-8") if base_path.exists() else ""
    local_text = local_path.read_text(encoding="utf-8") if local_path.exists() else ""
    inv = inventory_katakana_terms(script_text, base_text, local_text)

    print("=== カタカナ用語の棚卸し (#252 / #217) ===")
    print("査読ゲートで『英語由来をカタカナで書いた候補』の採否を確定するための一覧(合否非影響)。\n")

    judge = inv["judge"]
    if judge:
        print("[要判断] 英語由来候補(英語原表記+辞書読みへの採否を確定):")
        for term, count in judge:
            print(f"  {term}  ×{count}")
    else:
        print("[要判断] なし(未登録のカタカナ英語候補は見つかりませんでした)")

    if inv["dict_known"]:
        print("\n[既知(辞書/種テーブル)] 英語マッピング済み(表記の確認のみ):")
        for term, count, eng in inv["dict_known"]:
            print(f"  {term} → {eng}  ×{count}")
    if inv["names"]:
        print("\n[人名・社名・地名] 別枠(英語化対象外):")
        print("  " + ", ".join(f"{t}×{c}" for t, c in inv["names"]))
    if inv["accepted"]:
        print("\n[定着CS語] カタカナのまま可:")
        print("  " + ", ".join(f"{t}×{c}" for t, c in inv["accepted"]))
    if inv["homograph"]:
        print("\n[一般語衝突(homograph)] 文脈次第でカタカナ可:")
        print("  " + ", ".join(f"{t}×{c}" for t, c in inv["homograph"]))


def main() -> int:
    args = parse_args()
    root = Path(args.project_dir).expanduser().resolve()
    errors: list[str] = []

    script_text = read_text(root / "script.txt", errors)

    # #252: 棚卸しモードは通常チェックを行わず、レポートのみ出力して終了する。
    if args.katakana_inventory:
        print_katakana_inventory(root, script_text)
        return 0

    replace_text = read_text(root / "replace.csv", errors)
    meta_text = read_text(root / "meta.txt", errors)

    errors.extend(check_script(root, script_text, replace_text, args.check_assets))
    errors.extend(check_replace(replace_text))
    errors.extend(check_meta(meta_text))
    # #373: 画像プロンプト見出し欠落(全スキップ silent-failure)を NG 化。
    errors.extend(check_meta_image_prompt_heading(meta_text))

    # 黒板(@panel)助言。バランス系(#47/#165/#221)は --strict-panels で NG へ昇格し、
    # それ以外(即パネル/@panel+連続/フラッシュ等の技法ニュアンス)は常に助言据え置き。
    warnings: list[str] = []
    panel_findings = check_panel_distribution(script_text)
    panel_findings.extend(check_panel_drip(script_text))
    panel_balance = [m for m in panel_findings if _is_panel_balance(m)]
    panel_other = [m for m in panel_findings if not _is_panel_balance(m)]
    if args.strict_panels:
        # 各画像ブロックで黒板を前半〜後半まで分散させることを必須化する(medium 監査)。
        errors.extend(panel_balance)
    else:
        warnings.extend(panel_balance)
    warnings.extend(panel_other)
    # 助言(WARN): 黒板の視覚強調(**token** / @panel+!:)が皆無なら活用を促す(#346)。
    warnings.extend(check_visual_emphasis(script_text))
    # 助言(WARN): 「方が」の読み(ほう/かた)を音素チェックで確認するよう促す(#100)。
    warnings.extend(check_kata_hou_reading(script_text))
    # 助言(WARN): 週/月の相対時制語を配信日・調査期間と突合するよう促す(#276)。
    source_report_path = root / "source_report.md"
    source_report_text = source_report_path.read_text(encoding="utf-8") if source_report_path.exists() else ""
    warnings.extend(check_relative_time(script_text, meta_text, source_report_text))
    # 助言(WARN): TOPICS セクションは廃止済み。topics.png を SELF_INTRO 末尾へ移行を促す(#359)。
    # 過去の原稿との後方互換は維持し、NG にはしない。
    if "--- TOPICS ---" in script_text:
        warnings.append(
            "TOPICS セクションは非推奨（廃止済み）。"
            "topics.png ブロックを SELF_INTRO セクションの末尾（既存の </media> の後ろ）へ移動し、"
            "--- TOPICS --- セクションを削除してください（#359）"
        )

    # 助言(WARN): 技術語の過剰カタカナ化を英語原表記+辞書読みへ促す(#217)。
    # 逆引き元は base/local 全量(違反時は英語キーが replace.csv に採用されないため)。
    base_path = root / "replace.base.csv"
    local_path = root / "replace.local.csv"
    base_text = base_path.read_text(encoding="utf-8") if base_path.exists() else ""
    local_text = local_path.read_text(encoding="utf-8") if local_path.exists() else ""
    warnings.extend(check_katakana_tech_terms(script_text, base_text, local_text))

    if errors:
        print("NG")
        for error in errors:
            print(f"- {error}")
        rc = 1
    else:
        print("OK")
        rc = 0

    for warning in warnings:
        print(f"! {warning}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
