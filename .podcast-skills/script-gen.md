---
name: podcast-script-gen
description: source_report.md からポッドキャスト台本一式（script.txt・meta.txt・thumb.txt・opening-plan.json）を生成し、pd-YYYYMMDD リポジトリに保存・push するスキル。podcast-daily の Step 5。generator.md の手順書をインラインで実行する（claude -p 不使用）。
---

# podcast-script-gen — 台本生成スキル

## 概要
`/tmp/pd-YYYYMMDD/source_report.md` を入力として、`generator.md` 手順書に従って
ポッドキャスト台本一式を生成し、GitHub の `densuke/pd-YYYYMMDD` に push する。

## 前提
- `podcast-report-write` が完了し `/tmp/pd-YYYYMMDD/source_report.md` が存在する
- `.podcast-skills/generator.md` が pd リポジトリに配置済み（`podcast-repo-init` 済み）
- `.podcast-skills/scripts/static_check.py` が配置済み
- `gh` / `git` / `~/.local/bin/uv` が使える

## ステップ

### Step 1: 前提確認
```bash
DATE_COMPACT=$(date +%Y%m%d)
REPO_DIR="/tmp/pd-${DATE_COMPACT}"
UV="$HOME/.local/bin/uv"
[ -s "${REPO_DIR}/source_report.md" ]       || { echo "ERROR: source_report.md が無い"; exit 1; }
[ -f "${REPO_DIR}/.podcast-skills/generator.md" ] || { echo "ERROR: generator.md が無い"; exit 1; }
[ -f "${REPO_DIR}/.podcast-skills/scripts/static_check.py" ] || { echo "ERROR: static_check.py が無い"; exit 1; }
# script.txt を空にリセット（テンプレートの雛形を除去する）
: > "${REPO_DIR}/script.txt"
git -C "${REPO_DIR}" add script.txt
git -C "${REPO_DIR}" commit --allow-empty -m "chore: script.txt 初期化（台本生成フロー開始）"
```

### Step 2: 配信日付の取得
```bash
LC_TIME=ja_JP.UTF-8 date +"%Y年%m月%d日(%a)"
```
この日付を meta.txt のタイトル案に使用する（例: `2026年06月23日(月)`）。

### Step 3: generator.md 手順書の実行
`${REPO_DIR}/.podcast-skills/generator.md` を手順書として **Read して内容を把握し、手順に従って実行する**。
元資料は `${REPO_DIR}/source_report.md`、ノウハウは `${REPO_DIR}/podcast-knowhow/howto.md`。

以下の制約を守ること:
- 書き込み可能なファイルは `${REPO_DIR}` 以下のみ
- justfile・Snakefile・AGENTS.md 等のスキルファイルは Read 専用（変更禁止）
- uv のフルパス: `~/.local/bin/uv`
- static_check.py の実行:
  `~/.local/bin/uv run --no-project python ${REPO_DIR}/.podcast-skills/scripts/static_check.py ${REPO_DIR}`
- replace.csv の sync:
  `~/.local/bin/uv run --no-project python ${REPO_DIR}/scripts/sync_replace_csv.py --project-dir ${REPO_DIR}`
- Voicevox・ffmpeg・just・音声/動画生成は使わない（台本生成フローのみ）

#### meta.txt タイトル書式（必須）
```
案1: タイトル本文\nYYYY年MM月DD日(曜日)
案2: タイトル本文\nYYYY年MM月DD日(曜日)
案3: タイトル本文\nYYYY年MM月DD日(曜日)
```
- タイトル本文と日付の間はリテラル `\n`（バックスラッシュ+n の2文字）
- 曜日は日本語（Step 2 で取得した値を使う）
- タイトル本文は2〜3行のキャッチーなコピー（フック→トピック→問い/示唆）

#### 初稿の品質基準（生成時から守ること）
- 各 MAIN セクション（MAIN1〜MAIN5）は発話行を 30行以上
- 台本内に `Word(説明)` 形式の括弧説明を書かない（会話的な表現に変える）
- 英語・アルファベット・記号は replace.local.csv に随時登録する
- 【1ファクト1回の原則】: 同じ数値・固有名詞・結論は1度だけ述べる
- 【黒板と発話の順序】: `@panel+` は対応する発話の直後に置く

#### 必須コミット順序
1. 元資料取り込み確認 → `git commit --allow-empty -m "元資料の取得"`
2. 初稿生成後（品質基準を満たしてから） → `git commit -m "初稿の作成"`
3. 手入れ完了後 → `git commit -m "(AI)手入れ完了"`
4. Low監査不合格 → `git commit -m "Low監査(N回目)"` + body に指摘内容
5. Low監査合格 → `git commit --allow-empty -m "Low監査(N回目、通過)"`
6. Low通過確認: `git log -E --grep="Low監査\(.*、通過\)" --oneline`（空なら Low やり直し）
7. Medium監査（同様）
8. Medium通過確認: `git log -E --grep="Medium監査\(.*、通過\)" --oneline`
9. 黒板配置ゲート: `static_check.py --strict-panels` が exit 0 になるまで修正
10. 文章分割: 全発話行を全角60字以内に分割
11. 監査後生成 → `git commit -m "(AI)監査後生成: 画像prompt・thumb.txt・OP断片・話者整理"`

### Step 4: 最終確認
```bash
# static_check.py 最終実行
"${UV}" run --no-project python "${REPO_DIR}/.podcast-skills/scripts/static_check.py" "${REPO_DIR}"
# replace.csv sync チェック
"${UV}" run --no-project python "${REPO_DIR}/scripts/sync_replace_csv.py" \
    --project-dir "${REPO_DIR}" --check
# 必須ファイルの存在確認
ls "${REPO_DIR}/script.txt" "${REPO_DIR}/meta.txt" "${REPO_DIR}/thumb.txt" \
   "${REPO_DIR}/opening-plan.json"
```

### Step 5: 完了コミットと push
```bash
git -C "${REPO_DIR}" add -A
git -C "${REPO_DIR}" commit -m "フロー完了（static_check 通過確認済み）"
git -C "${REPO_DIR}" push origin main
echo "podcast-script-gen 完了: https://github.com/densuke/pd-${DATE_COMPACT}"
```

## 完了条件
- `script.txt` が非空かつ全 MAIN セクション 30発話行以上
- `Low監査(N回目、通過)` のコミットが存在する
- `Medium監査(N回目、通過)` のコミットが存在する
- `meta.txt`・`thumb.txt`・`opening-plan.json` が生成済み
- `static_check.py` が exit 0
- `static_check.py --strict-panels` が exit 0
- 全発話行が全角60字以内
- GitHub の `densuke/pd-YYYYMMDD` にプッシュ済み

## フォールバック
- 監査が何度やっても通過しない: 手動確認が必要なコミットメッセージをつけて push して完了とする
- static_check.py が見つからない: 手動確認フラグをつけて push
