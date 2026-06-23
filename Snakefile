# Snakefile — #278: just の依存ベースランナー化エンジン。
#
# just <recipe> は人間向けの入口として残し、その実体がこの Snakefile の rule を呼ぶ
# (ラッパー構成)。Snakemake は「入力が変わった時だけ再生成・不変なら no-op」を担う。
#
# 役割分担:
#   - Snakemake        : ステージ間の粗い依存スケジューラ + エンジン排他(resources)
#   - podcast_tool 内部 : 発話単位の TTS 並列(ThreadPoolExecutor) + 内容ハッシュ音声キャッシュ
#   発話単位の .wav は Snakemake で追跡しない(内容ハッシュ出力名の再実装/プロセス起動多発を避ける)。
#
# 上半分(テーマ〜台本〜監査〜人間査読ゲート〜読み/音素調整)は LLM/人駆動で DAG に載らない。
# その成果物ファイルが確定した地点から、この Snakefile が引き継ぐ。
#
# OS 依存を避けるため、各 rule は `shell:` (シェル文字列) ではなく `run:` で
# subprocess.run(リスト引数) を使う。シェルを介さないのでパスのクォート/エスケープや
# python3 vs uv run python 等のクロスプラットフォーム差異が原理的に発生しない。
#
# 実行は justfile のラッパー経由が基本:
#   uv run snakemake -s <PROJECT>/Snakefile -d <PROJECT> -j1 <rule>

import subprocess
from pathlib import Path

# pd2 本体の絶対パス。--init 時に template_installer がプレースホルダを実パスへ置換する
# (Windows の場合はバックスラッシュを / へ正規化済み)。
PD2 = Path("/Users/densuke/Documents/projects/pd2")
# このエピソードのプロジェクト dir(snakemake の作業 dir = Snakefile の所在)。
PROJECT = Path(workflow.basedir).resolve()

# Swift GPU 動画エンジンのビルドは DAG では扱わない。video の描画は podcast_tool 内部の
# _detect_swift_engine() が「使用直前にソースが新しければ swift build を自動実行」するため
# (#278/#295)、ここで build_engine rule を持たなくてもエンジンは常に最新化される。
# swift 不在(CI/非macOS)は同経路が FFmpeg へ自動フォールバックする。opening は FFmpeg 合成で
# エンジンを使わない。

# queries は「ファイル集合」で宣言する(dir mtime は中身変更で動かないため、1発話の
# query 変更を検出するにはファイル単位で input に渡す必要がある=増分の鍵)。
QUERY_FILES = sorted(str(p) for p in (PROJECT / "queries").glob("*.query.json"))

# replace.local.csv はエピソードにより不在のことがある。不在なら入力から外す
# (MissingInputException で異常終了させない)。base/script は必須。
_REPLACE_LOCAL = (
    [str(PROJECT / "replace.local.csv")]
    if (PROJECT / "replace.local.csv").exists()
    else []
)

_PROJECT_ARG = str(PROJECT)
_PD2_ARG = str(PD2)


def _tool(*args: str) -> None:
    """pd2 本体の podcast_tool をリスト引数で呼ぶ(シェル非経由=クォート問題なし)。

    cwd を pd2 本体にして uv の仮想環境を解決する。--project-dir は呼び出し側で渡す。
    失敗時は CalledProcessError を送出し Snakemake がジョブ失敗として扱う。
    """
    subprocess.run(["uv", "run", "podcast_tool", *args], cwd=_PD2_ARG, check=True)


# replace-sync: replace.base/local.csv + script.txt → replace.csv
# script.txt も真の入力(使用語だけ抽出するため)。local は不在なら入力から外す。
rule replace_sync:
    input:
        base=str(PROJECT / "replace.base.csv"),
        local=_REPLACE_LOCAL,
        script=str(PROJECT / "script.txt"),
    output:
        str(PROJECT / "replace.csv"),
    run:
        subprocess.run(
            ["uv", "run", "python", str(PROJECT / "scripts" / "sync_replace_csv.py"), "--project-dir", _PROJECT_ARG],
            cwd=_PD2_ARG,
            check=True,
        )


# timeline: trend.srt + sections.json + config.json → timeline.txt
rule timeline:
    input:
        srt=str(PROJECT / "trend.srt"),
        sections=str(PROJECT / "sections.json"),
        config=str(PROJECT / "config.json"),
    output:
        str(PROJECT / "timeline.txt"),
    run:
        _tool("timeline-generate", "--project-dir", _PROJECT_ARG)


# ---------------------------------------------------------------------------
# スパイン(音声/動画/公開)。engine 重ステージは resources: engine=1 で多重起動を禁止
# (§4.3: use-queries 合成・op render・動画 render の同時実行禁止)。-jNN でも直列化される。
# 発話単位の TTS 並列は podcast_tool 内部(ThreadPoolExecutor)に委ねる。
# ---------------------------------------------------------------------------

# use-queries: queries(発話JSON群) + config/speakers/bgm → trend.wav (音声のみ)
# 内部は内容ハッシュキャッシュで、変更が無い発話は再合成せずキャッシュから取る。
rule use_queries:
    input:
        queries=QUERY_FILES,
        config=str(PROJECT / "config.json"),
        speakers=str(PROJECT / "speakers.json"),
        bgm=str(PROJECT / "bgm_config.json"),
    output:
        str(PROJECT / "trend.wav"),
    resources:
        engine=1,
    run:
        _tool("--project-dir", _PROJECT_ARG, "--use-audio-queries")


# video: queries + replace.csv + engine + 設定 → trend.mp4 / trend.srt (多出力)
# op.mp4 / topics.png は episode 条件付きのため rule input に固定せず、justfile の
# ensure-opening / topics-image 前置で用意する。
rule video:
    input:
        queries=QUERY_FILES,
        replace=str(PROJECT / "replace.csv"),
        config=str(PROJECT / "config.json"),
        sections=str(PROJECT / "sections.json"),
        bgm=str(PROJECT / "bgm_config.json"),
    output:
        mp4=str(PROJECT / "trend.mp4"),
        srt=str(PROJECT / "trend.srt"),
    resources:
        engine=1,
    run:
        _tool("--project-dir", _PROJECT_ARG, "--use-audio-queries", "--video", "--subtitles")


# publish: trend.mp4 + meta.txt → 採用タイトル名へ複製。出力名が動的なので sentinel で表現。
# フル依存化(ユーザー選択): trend.mp4 が stale なら video 再レンダを巻き込んでから複製する。
rule publish:
    input:
        mp4=str(PROJECT / "trend.mp4"),
        meta=str(PROJECT / "meta.txt"),
    output:
        touch(str(PROJECT / ".publish.done")),
    run:
        _tool("publish", "--project-dir", _PROJECT_ARG)


# topics-image: sections.json + config.json → assets/topics.png (TOPICS 予告画像、既定背景解決)
# 背景/見出しを CLI 引数で上書きする場合は justfile 側が直接 CLI を叩く(rule は既定経路)。
rule topics_image:
    input:
        sections=str(PROJECT / "sections.json"),
        config=str(PROJECT / "config.json"),
    output:
        str(PROJECT / "assets" / "topics.png"),
    run:
        _tool("compose-topics-image", "--project-dir", _PROJECT_ARG)


# opening: opening-plan.json + meta.txt + replace.csv → op.mp4 (PODCAST_INTRO 前景の OP 予告)
# OP は FFmpeg 合成でありエンジン(swift)を使わないため engine 依存は持たない。
rule opening:
    input:
        plan=str(PROJECT / "opening-plan.json"),
        meta=str(PROJECT / "meta.txt"),
        replace=str(PROJECT / "replace.csv"),
    output:
        str(PROJECT / "op.mp4"),
    resources:
        engine=1,
    run:
        _tool("--project-dir", _PROJECT_ARG, "--generate-opening")


# opening-short: op.mp4 + config.json → op-short.mp4 (1080x1920 縦型レターボックス + CTA)
# ffmpeg のレターボックス変換でエンジン排他は不要(軽量・並列可)。
rule opening_short:
    input:
        op=str(PROJECT / "op.mp4"),
        config=str(PROJECT / "config.json"),
    output:
        str(PROJECT / "op-short.mp4"),
    run:
        _tool("opening-short", "--project-dir", _PROJECT_ARG)


# description: source_report.md + timeline.txt + meta.txt → description.txt
# links 抽出→タイトル補完→短縮(is.gd/TinyURL)→links生成→description生成 の決定的チェーン。
# ネットワーク前提(短縮/タイトル取得)。timeline.txt は timeline rule が依存解決する。
rule description:
    input:
        report=str(PROJECT / "source_report.md"),
        timeline=str(PROJECT / "timeline.txt"),
        meta=str(PROJECT / "meta.txt"),
    output:
        str(PROJECT / "description.txt"),
    run:
        _tool("extract-source-links", "--project-dir", _PROJECT_ARG)
        _tool("fix-link-titles", "--project-dir", _PROJECT_ARG)
        _tool("shorten-links", "--project-dir", _PROJECT_ARG)
        _tool("build-links-text", "--project-dir", _PROJECT_ARG)
        _tool("description-generate", "--project-dir", _PROJECT_ARG)


# short-clips: trend.mp4 + trend.srt + short-clips-plan.yaml → 縦型ショート(YAML計画方式)
# 出力名が plan により動的なので sentinel で表現。動画 render を伴うため engine=1。
# trend.mp4/trend.srt は video rule が依存解決(フル依存化: stale なら再レンダを巻き込む)。
rule short_clips:
    input:
        mp4=str(PROJECT / "trend.mp4"),
        srt=str(PROJECT / "trend.srt"),
        plan=str(PROJECT / "short-clips-plan.yaml"),
    output:
        touch(str(PROJECT / ".short-clips.done")),
    resources:
        engine=1,
    run:
        _tool("short-clips", "--project-dir", _PROJECT_ARG, "--plan", str(PROJECT / "short-clips-plan.yaml"))
