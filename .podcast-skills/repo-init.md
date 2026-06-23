---
name: podcast-repo-init
description: ポッドキャスト日次パイプラインの「置き場」を準備するスキル。pd-YYYYMMDD GitHub リポジトリを作成し、podcast-tool テンプレートで初期化してローカルクローンを /tmp に用意する。podcast-daily の最初のステップ。
---

# podcast-repo-init — pd リポジトリ生成スキル

## 概要
`densuke/pd-YYYYMMDD` を GitHub 上に作成し、podcast-tool の正典テンプレートで初期化する。
以降のスキル（topic-select / research-topic / report-write / script-gen）が使う作業ディレクトリを確保する。

## 前提
- `gh` CLI が認証済み（repo スコープ）
- `git` が使える
- `uv` が使える（`~/.local/bin/uv` または PATH 上）
- `~/work/Agy-Virtual-Office/システムインフラ部/bin/` に `create-pd-repo.sh` が存在する

## ステップ

### Step 1: 日付の確定
```bash
DATE_COMPACT=$(date +%Y%m%d)
REPO_NAME="pd-${DATE_COMPACT}"
WORKDIR="/tmp/${REPO_NAME}"
echo "対象日: ${DATE_COMPACT}, リポジトリ: ${REPO_NAME}, 作業ディレクトリ: ${WORKDIR}"
```

### Step 2: podcast-tool の clone（テンプレート取得）
```bash
rm -rf /tmp/podcast-tool-ref
git clone --depth 1 https://github.com/densuke/podcast-tool /tmp/podcast-tool-ref
```
- 失敗した場合は指数バックオフで最大3回リトライする（1s → 2s → 4s）

### Step 3: pd リポジトリの作成と初期化
`create-pd-repo.sh` を呼んでリポジトリを作成する:
```bash
REPO_DIR=$(~/work/Agy-Virtual-Office/システムインフラ部/bin/create-pd-repo.sh "${DATE_COMPACT}")
echo "リポジトリ準備完了: ${REPO_DIR}"
```

このスクリプトが行うこと（参考）:
- GitHub に `densuke/pd-YYYYMMDD` を private リポジトリとして作成（既存ならスキップ）
- `uv run podcast_tool --init --no-git` で正典テンプレートを展開
- git init → initial commit

### Step 4: スキルファイルのコピー
podcast-tool のスキルファイルを pd リポジトリにコピーして、後続の script-gen で使えるようにする:
```bash
mkdir -p "${REPO_DIR}/.podcast-skills/scripts" "${REPO_DIR}/podcast-knowhow"
cp /tmp/podcast-tool-ref/skills/podcast-generator/SKILL.md \
   "${REPO_DIR}/.podcast-skills/generator.md"
cp /tmp/podcast-tool-ref/skills/podcast-validator/SKILL.md \
   "${REPO_DIR}/.podcast-skills/validator.md"
cp /tmp/podcast-tool-ref/skills/podcast-validator/scripts/static_check.py \
   "${REPO_DIR}/.podcast-skills/scripts/static_check.py"
cp /tmp/podcast-tool-ref/skills/podcast-knowhow/howto.md \
   "${REPO_DIR}/podcast-knowhow/howto.md"
# SKILL.md があれば追加コピー
[ -f /tmp/podcast-tool-ref/skills/podcast-knowhow/SKILL.md ] && \
  cp /tmp/podcast-tool-ref/skills/podcast-knowhow/SKILL.md \
     "${REPO_DIR}/podcast-knowhow/SKILL.md" || true
git -C "${REPO_DIR}" add -A
git -C "${REPO_DIR}" commit -m "chore: スキルファイル配置"
```

### Step 5: 完了確認
```bash
ls "${REPO_DIR}/.podcast-skills/"
ls "${REPO_DIR}/podcast-knowhow/"
echo "podcast-repo-init 完了: ${REPO_DIR}"
```

## 出力
- `/tmp/pd-YYYYMMDD/` に初期化済みリポジトリが存在する
- `.podcast-skills/generator.md`, `.podcast-skills/validator.md`,
  `.podcast-skills/scripts/static_check.py`, `podcast-knowhow/howto.md` が配置済み

## 後続スキル
- `podcast-topic-select` — このリポジトリに topics.md を生成する
