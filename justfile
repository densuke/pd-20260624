# justfile for podcast generation
# See: https://github.com/casey/just


# Colors for output
_green := '\033[0;32m'
_yellow := '\033[0;33m'
_blue := '\033[0;34m'
_red := '\033[0;31m'
_reset := '\033[0m'

# #278: just は人間向け入口、実体は snakemake(依存ベースランナー)を呼ぶ。
# pd2 本体環境で snakemake を起動し、作業 dir はこのプロジェクト dir。
_snakemake := 'cd "' + PD2_PROJECT_PATH + '" && uv run snakemake -s "' + PROJECT_DIR + '/Snakefile" -d "' + PROJECT_DIR + '" -j1'

# Build the effective replace.csv from base/local dictionaries (#278: snakemake 経由)
replace-sync:
    @printf "{{_blue}}[REPLACE] Syncing replace dictionaries (snakemake)...{{_reset}}\n"
    {{_snakemake}} replace_sync

# Verify replace.csv is consistent with base/local dictionaries
replace-check:
    @printf "{{_blue}}[REPLACE] Checking replace dictionaries...{{_reset}}\n"
    python3 "{{PROJECT_DIR}}/scripts/sync_replace_csv.py" --project-dir "{{PROJECT_DIR}}" --check

# Remove unused episode-local replacement entries and rebuild replace.csv
replace-prune-local:
    @printf "{{_blue}}[REPLACE] Pruning unused local entries...{{_reset}}\n"
    python3 "{{PROJECT_DIR}}/scripts/sync_replace_csv.py" --project-dir "{{PROJECT_DIR}}" --prune-local-unused

# 読み替え辞書の読みを <よみ> 形式で注釈した確認用台本を生成 → .tmp/script-audio-preview.txt
make-annotation: replace-sync
    @printf "{{_blue}}[ANNOTATION] Rendering reading-annotated script...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool preview-reading --project-dir "{{PROJECT_DIR}}"
    @printf "{{_green}}[OK] .tmp/script-audio-preview.txt generated.{{_reset}}\n"

# Generate audio-only podcast (default)
all: replace-sync
    @printf "{{_blue}}[AUDIO] Generating audio podcast...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}"
    @printf "{{_green}}[OK] Audio podcast generated!{{_reset}}\n"

# Generate podcast with debug output
debug: replace-sync
    @printf "{{_blue}}[DEBUG] Generating podcast in debug mode...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --debug
    @printf "{{_green}}[OK] Debug podcast generated!{{_reset}}\n"

# Generate opening movie from opening-plan.json + meta.txt (#278: snakemake 経由。OP は FFmpeg 合成)
opening:
    @printf "{{_blue}}[OPENING] Generating opening movie (snakemake)...{{_reset}}\n"
    @if [ ! -f "{{PROJECT_DIR}}/opening-plan.json" ]; then printf "{{_red}}[ERROR] opening-plan.json not found.{{_reset}}\n"; exit 1; fi
    @if [ ! -f "{{PROJECT_DIR}}/meta.txt" ]; then printf "{{_red}}[ERROR] meta.txt not found.{{_reset}}\n"; exit 1; fi
    {{_snakemake}} opening
    @printf "{{_green}}[OK] op.mp4 generated!{{_reset}}\n"

# Convert op.mp4 into a 1080x1920 vertical letterbox short with CTA (#278: snakemake 経由)
opening-short:
    @printf "{{_blue}}[OPENING-SHORT] Generating vertical short from op.mp4 (snakemake)...{{_reset}}\n"
    {{_snakemake}} opening_short
    @printf "{{_green}}[OK] op-short.mp4 generated!{{_reset}}\n"

# Ensure op.mp4 exists before video: script が op.mp4 を使うのに未生成なら just opening を実行
ensure-opening:
    @if grep -q 'file="op.mp4"' "{{PROJECT_DIR}}/script.txt" 2>/dev/null && [ ! -f "{{PROJECT_DIR}}/op.mp4" ]; then \
        if [ -f "{{PROJECT_DIR}}/opening-plan.json" ]; then \
            printf "{{_blue}}[OPENING] op.mp4 が未生成のため just opening を実行します...{{_reset}}\n"; \
            just opening; \
        else \
            printf "{{_red}}[ERROR] script.txt は op.mp4 を参照していますが op.mp4 も opening-plan.json もありません。{{_reset}}\n"; \
            printf "{{_red}}        podcast-opening-generator スキルで opening-plan.json を作成してから再実行してください。{{_reset}}\n"; \
            exit 1; \
        fi; \
    fi

# Generate podcast with video (#278: snakemake が依存判定。Swift GPU エンジンは描画直前に
# podcast_tool 内部(_detect_swift_engine)が自動ビルドするため build-engine 前置は不要。
# op.mp4/topics.png は条件付きのため ensure-opening/topics-image で前置)
video: ensure-opening topics-image
    @printf "{{_blue}}[VIDEO] Generating video podcast (snakemake)...{{_reset}}\n"
    {{_snakemake}} video timeline
    @printf "{{_green}}[OK] Video podcast generated!{{_reset}}\n"

# Publish: copy trend.* into title-based filenames from meta.txt (#278: フル依存化。
# trend.mp4 が stale なら snakemake が video 再レンダを巻き込んでから複製する)
publish:
    @printf "{{_blue}}[PUBLISH] Copying artifacts to title-based filenames (snakemake)...{{_reset}}\n"
    {{_snakemake}} publish
    @printf "{{_green}}[OK] Published. Original trend.* are kept.{{_reset}}\n"

# Generate podcast with Swift GPU engine (experimental, for testing)
test-video: replace-sync
    @printf "{{_blue}}[TEST-VIDEO] Generating video podcast with Swift GPU engine...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --use-audio-queries --video --subtitles
    @printf "{{_green}}[OK] Swift GPU video generated! Check trend.mp4{{_reset}}\n"

# Generate video podcast with debug output
debug-video: replace-sync topics-image
    @printf "{{_blue}}[VIDEO-DEBUG] Generating video podcast in debug mode...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --video --debug
    @printf "{{_green}}[OK] Debug video podcast generated!{{_reset}}\n"

# Generate low-quality preview video for quick checking (480p/15fps/ultrafast)
preview-video: replace-sync
    @printf "{{_blue}}[PREVIEW] Generating low-quality preview video...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --use-audio-queries --preview-video
    @printf "{{_green}}[OK] Preview video generated! (preview.mp4){{_reset}}\n"

# Generate with M4A output format
m4a: replace-sync
    @printf "{{_blue}}[M4A] Generating podcast in M4A format...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --output output.m4a
    @printf "{{_green}}[OK] M4A podcast generated!{{_reset}}\n"

# Generate video podcast with timecode overlay
video-timecode: replace-sync ensure-opening topics-image
    @printf "{{_blue}}[VIDEO-TIMECODE] Generating video podcast with timecode overlay...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --video --timecode --timeline
    just timeline
    @printf "{{_green}}[OK] Video podcast with timecode generated!{{_reset}}\n"

# ※旧型: trend.mp4 から自動選択で縦型ショート生成（後継は short-clips のYAML計画方式）
shorts: replace-sync topics-image
    #!/usr/bin/env bash
    set -euo pipefail
    printf "{{_blue}}[SHORTS] Checking base video freshness...{{_reset}}\n"
    video_path=$(cd {{PD2_PROJECT_PATH}} && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --get-video-path)
    if [ -f "{{PROJECT_DIR}}/script.txt" ] && [ -f "{{PROJECT_DIR}}/replace.csv" ] && [ -f "$video_path" ] && [ "$video_path" -nt "{{PROJECT_DIR}}/script.txt" ] && [ "$video_path" -nt "{{PROJECT_DIR}}/replace.csv" ]; then
        printf "{{_yellow}}[SHORTS] Base video up-to-date. Skipping.{{_reset}}\n"
    else
        printf "{{_blue}}[SHORTS] Generating base video...{{_reset}}\n"
        cd {{PD2_PROJECT_PATH}} && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --use-audio-queries --video
        printf "{{_green}}[OK] Base video generated.{{_reset}}\n"
    fi
    printf "{{_blue}}[SHORTS] Generating vertical shorts...{{_reset}}\n"
    cd {{PD2_PROJECT_PATH}} && uv run podcast_tool short-clips --project-dir "{{PROJECT_DIR}}" --vertical
    printf "{{_green}}[OK] Vertical shorts generated.{{_reset}}\n"

# 本編 trend.mp4 から YAML計画で縦型ショート生成（推奨・podcast-short-generator が使用）
short-clips:
    #!/usr/bin/env bash
    set -euo pipefail
    # trend.mp4/trend.srt は video rule が依存解決するためガードしない(snakemake が必要なら再レンダ)。
    # plan はユーザー提供入力なので不在は明示エラーにする。
    if [ ! -f "{{PROJECT_DIR}}/short-clips-plan.yaml" ]; then
        printf "{{_red}}[ERROR] short-clips-plan.yaml is missing.{{_reset}}\n"
        exit 1
    fi
    printf "{{_blue}}[SHORT-CLIPS] Generating planned vertical short clips (snakemake)...{{_reset}}\n"
    {{_snakemake}} short_clips
    printf "{{_green}}[OK] Planned vertical short clips generated.{{_reset}}\n"

# Generate video with M4A audio



video-m4a: replace-sync ensure-opening topics-image
    @printf "{{_blue}}[VIDEO-M4A] Generating video podcast with M4A audio...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --video --output output.m4a
    @printf "{{_green}}[OK] Video+M4A podcast generated!{{_reset}}\n"

# AudioQuery JSONの事前生成（読み確認・イントネーション調整用）
prepare-queries: replace-sync
    @printf "{{_blue}}[QUERIES] Generating audio query JSONs...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --prepare-audio-queries
    @printf "{{_green}}[OK] queries/ generated. Edit JSONs before synthesizing.{{_reset}}\n"

# 保存済みqueries/から音声合成（just allの代替・#278: snakemake 経由。変更分の発話だけ再合成）
use-queries:
    @printf "{{_blue}}[AUDIO] Synthesizing from saved audio queries (snakemake)...{{_reset}}\n"
    {{_snakemake}} use_queries
    @printf "{{_green}}[OK] Audio podcast generated from queries!{{_reset}}\n"

# 保存済みqueries/から動画生成
use-queries-video: topics-image
    @printf "{{_blue}}[VIDEO] Synthesizing video from saved audio queries...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --use-audio-queries --video
    just timeline
    @printf "{{_green}}[OK] Video podcast generated from queries!{{_reset}}\n"

# queries/ディレクトリのみクリーンアップ（手編集JSONを消したい場合のみ使用）
clean-queries:
    @printf "{{_yellow}}[CLEAN] Removing queries/ directory...{{_reset}}\n"
    rm -rf "{{PROJECT_DIR}}/queries"
    @printf "{{_green}}[OK] queries/ removed.{{_reset}}\n"

# script-directed.txt の演出マーカーを script.txt と performance_markers.json へ分離
performance-sync:
    @printf "{{_blue}}[PERFORMANCE] Syncing script-directed.txt -> script.txt + performance_markers.json...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool extract-performance-markers --project-dir "{{PROJECT_DIR}}" --input script-directed.txt --clean-output script.txt --markers-output performance_markers.json
    @printf "{{_green}}[OK] Performance markers synced.{{_reset}}\n"

# script.txt に手入力した演出マーカーを script-directed.txt へ取り込み、script.txt をクリーン化
performance-import:
    @printf "{{_blue}}[PERFORMANCE] Importing script.txt markers into script-directed.txt...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool extract-performance-markers --project-dir "{{PROJECT_DIR}}" --input script.txt --directed-output script-directed.txt --clean-output script.txt --markers-output performance_markers.json --force
    @printf "{{_green}}[OK] Performance markers imported and script.txt cleaned.{{_reset}}\n"

# 演出台帳(performance_tuning.json)の感情スケールを performance_markers.json と突合して queries/*.query.json へ決定的に適用
# prepare-queries 再生成で消えた感情調整を復元する用途。prepare-queries の後に実行する。
apply-tuning:
    @printf "{{_blue}}[TUNING] Applying performance_tuning.json to audio queries...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --project-dir "{{PROJECT_DIR}}" --apply-tuning
    @printf "{{_green}}[OK] Performance tuning applied to queries/.{{_reset}}\n"

# TOPICS セクション用の予告画像を合成 (assets/topics.png)
# 背景画像は CLI BACKGROUND -> config.json topics_image.background_source -> SELF_INTRO mediaタグ の順で解決
# 既定(引数なし)は snakemake 経由(sections 不変なら no-op)。背景/見出し指定時のみ直接 CLI。
topics-image BACKGROUND="" HEADER="":
    @printf "{{_blue}}[TOPICS-IMG] Composing topics preview image (snakemake)...{{_reset}}\n"
    @if [ ! -f sections.json ]; then printf "{{_red}}[ERROR] sections.json not found.{{_reset}}\n"; exit 1; fi
    @if [ -z "{{BACKGROUND}}" ] && [ -z "{{HEADER}}" ]; then \
        {{_snakemake}} topics_image; \
    else \
        cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool compose-topics-image \
            --project-dir "{{PROJECT_DIR}}" \
            {{ if BACKGROUND != "" { "--background '" + PROJECT_DIR + "/" + BACKGROUND + "'" } else { "" } }} \
            {{ if HEADER != "" { "--header '" + HEADER + "'" } else { "" } }}; \
    fi
    @printf "{{_green}}[OK] assets/topics.png generated.{{_reset}}\n"

# trend.srt と sections.json から YouTube概要欄向けタイムラインを生成 (#278: snakemake 経由)
timeline:
    @printf "{{_blue}}[TIMELINE] Generating timeline.txt (snakemake)...{{_reset}}\n"
    {{_snakemake}} timeline
    @printf "{{_green}}[OK] timeline.txt generated.{{_reset}}\n"

# YouTube概要欄向け description.txt を生成 (#278: snakemake 経由。links抽出→短縮→description の連鎖)
# ネットワーク前提。source_report.md 不在やネット不通の場合は停止する。timeline は依存解決される。
description:
    @printf "{{_blue}}[DESCRIPTION] Generating description.txt (snakemake)...{{_reset}}\n"
    @if [ ! -f source_report.md ]; then printf "{{_red}}[ERROR] source_report.md not found.{{_reset}}\n"; exit 1; fi
    {{_snakemake}} description
    @printf "{{_green}}[OK] description.txt generated.{{_reset}}\n"

# TOPICS画像不在時のヒント (lint本体ではエラーになるが、ここで生成方法を案内)
_lint-topics-hint:
    @if grep -q '<media file="assets/topics.png"' script.txt 2>/dev/null && [ ! -f assets/topics.png ]; then \
        printf "{{_yellow}}[HINT] assets/topics.png が未生成です。'just topics-image' で生成できます。{{_reset}}\n"; \
    fi

# Validate project configuration
lint: replace-sync _lint-topics-hint
    @printf "{{_blue}}[LINT] Validating project configuration...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --lint --project-dir "{{PROJECT_DIR}}"

# Validate with detailed output
lint-verbose: replace-sync _lint-topics-hint
    @printf "{{_blue}}[LINT] Validating project configuration (verbose)...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool --lint --lint-verbose --project-dir "{{PROJECT_DIR}}"

# 黒板(@panel)の早出し・偏り・早仕舞いを機械ゲートで判定する (#266/#246/#216/#221)。
# バランス系の指摘があれば非ゼロ終了する。画像プロンプト未作成等の他NGは無視し、
# 黒板バランスのマーカーだけで合否を出すため、生成直後〜分割後のどの段階でも使える。
# validator へ渡す前/文章分割後に必ず実行し、出たら配置を直すこと。
check-panels:
    @printf "{{_blue}}[PANELS] 黒板バランス(早出し/早仕舞い/偏り/皆無)を厳格判定...{{_reset}}\n"
    @out="$(cd "{{PD2_PROJECT_PATH}}" && uv run python "$HOME/.agents/skills/podcast-validator/scripts/static_check.py" "{{PROJECT_DIR}}" --strict-panels 2>&1)"; \
    panel="$(printf '%s\n' "$out" | grep -E '黒板\(@panel\)が未使用|画像ブロック中|黒板の開始が遅い|黒板が早仕舞い' || true)"; \
    if [ -n "$panel" ]; then printf "{{_red}}[PANELS] NG: 黒板バランスの是正が必要です{{_reset}}\n%s\n" "$panel"; exit 1; fi; \
    printf "{{_green}}[PANELS] OK (黒板バランス問題なし){{_reset}}\n"

# SELF_INTRO/ENDING の title-base 画像が配信月の時節に合うか・実在するかを検査する (#348)。
# 前半をリモート生成した回は ~/.config/pd2/base-assets/ 非依存で title-base が「適当」に
# なりやすい(仮名・季節不一致)。後半工程の入口で実行し、NG(exit 1)なら fix-base-assets で
# 差し替える。検出のみ・書き換えはしない。
check-base-assets:
    @printf "{{_blue}}[BASE-ASSETS] title-base の実在・季節適切性を検査...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool check-base-assets --project-dir "{{PROJECT_DIR}}"

# check-base-assets で不適だった title-base を、配信月の時節に合う実在ファイル名へ
# script.txt 上で差し替える (#348)。差し替え分だけを個別にコミットすること(ツールは
# git 操作をしない)。video レシピへは自動連鎖させない(人間確認とコミットを挟むため)。
fix-base-assets:
    @printf "{{_blue}}[BASE-ASSETS] 不適な title-base を季節適切なものへ差し替え...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool fix-base-assets --project-dir "{{PROJECT_DIR}}"

# 画像プロンプトの攻撃テーマ語を中立表現へマイルド化する (#146/#122 誘因A)。
# meta.txt の (N-N) 行だけを書き換え、本文・字幕には波及しない。画像生成の前に実行し、
# 書き換え後の meta.txt を確認すること(過剰な薄めで図解意図が崩れていないか)。
# 辞書は image_prompt_mild.csv(テンプレ同梱) + image_prompt_mild.local.csv(任意の回別追記)。
mild-image-prompts:
    @printf "{{_blue}}[MILD] 画像プロンプトの攻撃テーマ語をマイルド化...{{_reset}}\n"
    cd "{{PD2_PROJECT_PATH}}" && uv run podcast_tool mild-image-prompts --project-dir "{{PROJECT_DIR}}"

# Clean generated files
clean:
    @printf "{{_yellow}}[CLEAN] Cleaning up generated files...{{_reset}}\n"
    rm -f output.wav output.m4a output.mp4 preview.mp4
    rm -rf debug_output_*
    rm -rf .temp_video
    @printf "{{_green}}[OK] Cleanup complete!{{_reset}}\n"

# Quick test build (audio only, no debug)
test: all

# Full test suite (audio + video + lint)
test-all: lint all video
    @printf "{{_green}}[OK] All tests completed successfully!{{_reset}}\n"

# Show file sizes of generated content
status:
    @printf "{{_blue}}[STATUS] Generated file status:{{_reset}}\n"
    @if [ -f output.wav ]; then printf "  Audio (WAV): %s\n" "$(du -h output.wav | cut -f1)"; fi
    @if [ -f output.m4a ]; then printf "  Audio (M4A): %s\n" "$(du -h output.m4a | cut -f1)"; fi
    @if [ -f output.mp4 ]; then printf "  Video (MP4): %s\n" "$(du -h output.mp4 | cut -f1)"; fi
    @if [ -f preview.mp4 ]; then printf "  Preview (MP4): %s\n" "$(du -h preview.mp4 | cut -f1)"; fi
    @if [ -d debug_output_* ]; then printf "  Debug files: %s\n" "$(du -sh debug_output_* 2>/dev/null | cut -f1 || echo 'None')"; fi

# Open generated files (macOS)
open:
    @if [ -f preview.mp4 ]; then \
        printf "{{_blue}}[PREVIEW] Opening preview video...{{_reset}}\n"; \
        open preview.mp4; \
    elif [ -f output.mp4 ]; then \
        printf "{{_blue}}[VIDEO] Opening video podcast...{{_reset}}\n"; \
        open output.mp4; \
    elif [ -f output.wav ]; then \
        printf "{{_blue}}[AUDIO] Opening audio podcast...{{_reset}}\n"; \
        open output.wav; \
    elif [ -f output.m4a ]; then \
        printf "{{_blue}}[M4A] Opening M4A podcast...{{_reset}}\n"; \
        open output.m4a; \
    else \
        printf "{{_red}}[ERROR] No output files found. Run 'just all' first.{{_reset}}\n"; \
    fi

# List all available recipes with descriptions
help:
    @printf "{{_blue}}[HELP] Podcast Generation Tool - Available Commands:{{_reset}}\n"
    @printf "\n"
    @printf "{{_green}}Basic Generation:{{_reset}}\n"
    @printf "  all             - 音声のみのポッドキャスト生成（デフォルト）\n"
    @printf "  video           - 動画付きポッドキャスト生成\n"
    @printf "  preview-video   - 低画質高速プレビュー動画生成 (480p/15fps → preview.mp4)\n"
    @printf "  m4a             - M4A形式での音声生成\n"
    @printf "  video-m4a       - M4A音声付き動画生成\n"
    @printf "\n"
    @printf "{{_green}}Opening & Shorts (OP予告・縦型):{{_reset}}\n"
    @printf "  opening         - OP予告(op.mp4)を生成（opening-plan.json必要・PODCAST_INTRO前景用）\n"
    @printf "  opening-short   - op.mp4を縦型ショート(op-short.mp4)へ変換（CTA付き・9:16）\n"
    @printf "  short-clips     - 本編trend.mp4からYAML計画で縦型ショート生成（9:16・推奨）\n"
    @printf "  shorts          - ※旧型: trend.mp4から自動選択で縦型ショート生成（short-clipsが後継）\n"
    @printf "\n"
    @printf "{{_green}}Debug & Testing:{{_reset}}\n"
    @printf "  debug           - デバッグモード付き音声生成\n"
    @printf "  debug-video     - デバッグモード付き動画生成\n"
    @printf "  lint            - プロジェクト設定の検証\n"
    @printf "  lint-verbose    - 詳細モードでの設定検証\n"
    @printf "  check-panels    - 黒板(@panel)の早出し/早仕舞い/偏りを機械ゲート判定(NGで非ゼロ終了)\n"
    @printf "  mild-image-prompts - 画像プロンプトの攻撃テーマ語を中立表現へマイルド化(#146、画像生成前)\n"
    @printf "  replace-sync    - replace.base/local から replace.csv を再生成\n"
    @printf "  replace-check   - replace.csv の整合性チェック\n"
    @printf "  replace-prune-local - 使っていない local 語彙を整理\n"
    @printf "  test            - 基本テスト（音声生成）\n"
    @printf "  test-all        - 全機能テスト（検証+音声+動画）\n"
    @printf "\n"
    @printf "{{_green}}Reading Check:{{_reset}}\n"
    @printf "  make-annotation   - 読み替え辞書の読みを注釈した確認用台本を生成 → .tmp/script-audio-preview.txt\n"
    @printf "\n"
    @printf "{{_green}}Intonation Review:{{_reset}}\n"
    @printf "  prepare-queries   - AudioQuery JSONを生成（読み確認・イントネーション調整用）\n"
    @printf "  use-queries       - 保存済みqueriesから音声合成\n"
    @printf "  use-queries-video - 保存済みqueriesから動画生成\n"
    @printf "  clean-queries     - queries/ディレクトリを削除（通常のcleanでは消えない）\n"
    @printf "\n"
    @printf "{{_green}}Performance Direction:{{_reset}}\n"
    @printf "  performance-sync   - script-directed.txt から script.txt と performance_markers.json を生成\n"
    @printf "  performance-import - script.txt に手入力した演出マーカーを script-directed.txt へ取り込み\n"
    @printf "  apply-tuning       - performance_tuning.json の感情調整を queries/ へ再適用(再生成後の復元)\n"
    @printf "\n"
    @printf "{{_green}}Utilities:{{_reset}}\n"
    @printf "  status          - 生成ファイルのサイズ確認\n"
    @printf "  open            - 生成された成果物を開く (macOS)\n"
    @printf "  clean           - 生成ファイルをクリーンアップ\n"
    @printf "  help            - このヘルプを表示\n"
    @printf "\n"
    @printf "{{_yellow}}Examples:{{_reset}}\n"
    @printf "  just                  - デフォルト実行（音声生成）\n"
    @printf "  just video            - 動画付きポッドキャスト生成\n"
    @printf "  just preview-video    - 低画質高速プレビュー確認\n"
    @printf "  just lint test        - 設定検証後に音声生成\n"

# Set default recipe
default: all

# Environment variables
export PROJECT_DIR := justfile_directory()
export PD2_PROJECT_PATH := '/Users/densuke/Documents/projects/pd2'
# uv のキャッシュは制作ディレクトリごとに持たず、グローバル ~/.cache/pd2/uv-cache に集約する(#67)。
# 旧定義 justfile_directory() + ".uv-cache" は「<制作ディレクトリ>.uv-cache」という日付名の
# 兄弟ディレクトリを量産していた(#62 で指摘の「日づけ.uv-cache」)。既存のそれらは削除してよい
# (uv がグローバル側へ再生成する)。掃除手順は #68 を参照。
export UV_CACHE_DIR := home_dir() + "/.cache/pd2/uv-cache"
