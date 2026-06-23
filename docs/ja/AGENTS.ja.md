> このファイルが正本です。リポジトリルートの `AGENTS.md`（英語版）はこのファイルから生成された翻訳です。
> 編集は必ずこのファイルから行い、その後 `AGENTS.md` を英訳で置き換えてください。

# このディレクトリは?

ポッドキャスト原稿からポッドキャストを作成するツールです。
テンプレートは pd2 リポジトリ(GitHub: `densuke/podcast-tool`)の `src/podcast_tool/templates/` で保守されています。`podcast_tool --init` で新規プロジェクトへ展開されます。

# モデルのチェック

この作業では、知能と思考力が求められます。以下の基準で現在のモデルを確認し、適合できなそうな場合はモデルの変更を促して実行を停止してください。モデルの確認は色々方法があると思いますが、get-modelスキルで取得できると思います。

- ChatGPT(codex)においては、 `-mini`系モデルは使わないようにしましょう(gpt-5.5はOK、gpt-5.4-miniはNG)
- Geminiにおいてはflash-lite系は使わないようにしてください(Gemini 3.1 ProはOK、Gemini 3 Flashは要注意、Gemini 3 Flash LiteはNG。ただし、当面の間はGemini 3.5 Proが未リリースのため、Gemini 3.5 Flashを用いたlow/medium/highでの利用を特別に許可します)
- Claude(Claude Code)では、Haikuモデルは使わないようにしてください

設定可能であれば、思考の深度もMedium以上にしてください。lowやminimumは、思考の深度が浅くなり、台本の質が落ちる可能性があります。

# 使い方

基本の流れとして、以下の手順でまずは台本一式と音素情報を作っていきます。

ここで使うスキル(`podcast-generator` / `podcast-validator` / `podcast-knowhow` /
`podcast-opening-generator` / `podcast-short-generator` / `audio-query-phoneme-tuner` /
`review-script` / `gpt-image-gen` / `gemini-web-image-batch`)は podcast-tool リポジトリの `skills/` 配下で
管理されており、`~/.agents/skills/` へはシンボリックリンクで配置されます。
スキルが見当たらない場合は、podcast-tool リポジトリで配置スクリプトを実行して復元してください。

```bash
scripts/install-skills.sh
```

## タスクランナー(just は Snakemake へ委譲する) (#278)

`just <recipe>` は人間向けの入口として従来どおり使えますが、実体は裏で **Snakemake**
(依存ベースランナー)を呼ぶラッパーになっています。コマンドの打ち方は変わりません。

挙動上の重要な違い(**依存を意識する**):

- 入力が変わっていなければ再生成せず即終了(no-op)。変わった分だけ作り直します。
- **`just publish` は trend.mp4 が古ければ `video` の再レンダを自動で巻き込みます**(stale な動画を
  公開しないため)。同様に `just timeline` も trend.srt が無ければ `video` を巻き込みます。重い
  動画レンダが自動で走り得る点に注意してください。
- 音声合成(`just use-queries` / `just video`)は内容ハッシュキャッシュにより**変更した発話だけ**
  再合成されます(読み・音素を1つ直しても、その発話だけ作り直し)。
- Swift GPU エンジンは描画直前に自動ビルドされます(事前の手動ビルドは不要)。

## 導入部（PODCAST_INTRO）の共通基本方針
- **基本方針**: PODCAST_INTRO はセリフを書かず、`<media file="op.mp4" mode="foreground">` でオープニング動画を挿入すること。
- **生成手順**: `meta.txt` の採用タイトルを1つに絞り、`podcast-opening-generator` スキルで本編 MAIN1-5 から断片を選定して `opening-plan.json` を組み、`just opening`(= `uv run podcast_tool --project-dir <dir> --generate-opening`)で `op.mp4` を生成する。断片選定は本文確定後の準備工程で、**承認は音素生成前の人間査読ゲートで script と一緒に行う**(#256。別承認ステップは設けない)。`op.mp4` 生成はゲート通過後。
- **SELF_INTRO への接続**: 導入部が動画化されるため、SELF_INTRO 冒頭は通常トーンの発話をそのまま書く。5本のトピック予告は SELF_INTRO 側に圧縮して入れ、`TOPICS` を独立させすぎない。`【】` リセット運用は不要。

1. ポッドキャスト原稿の生成スキルを呼び出して、ポッドキャスト原稿を生成します。
  - 使用スキル: `podcast-generator`
  - サブエージェントを用いてコンテクスト長を伸ばさない、トークン消費を抑えるのはいいですが、下手なMCPは使わないようにして対応してください
    - codex MCPとか呼び出さずに、自身で行いましょう(geminiならgeminiのサブエージェントのみ、という具合)
  - 最終的な生成ファイルは特に指定がなければ以下のものです。
    `script.txt`: 台本
    `replace.csv`: 台本の読みを指定したCSVファイル
    `meta.txt`: メタデータ(タイトル案、情報源URL。画像プロンプトは監査後に最終台本へ合わせて追加・更新)
2. ポッドキャストの監査スキルを呼び出して、作製した原稿をチェックします
  - 使用スキル: `podcast-validator`
  - このスキルは使用可能な環境であれば必ず**MCPを使用しない**サブエージェントを用い、チェックを行わせます
  - チェックはレベルが存在し、各レベルで最大試行回数を決めています。特に指定がなければ以下のレベルでのチェックを行わせてください
    `low`: 通るまでの簡易チェック
    `medium`: 最大4回
  - より上位となる`high`レベルのチェックもありますが、非常に厳しくなるため通常は使いません。指示がなければ使用しないでください
  - 監査に通すためでも、説明量を削りすぎて会話が薄くならないようにしてください。各発話にはできるだけ「理由」「影響」「具体例」のどれかを1つ以上含めてください。
3. チェックが通った後、監査後の `script.txt` を読み直して、`meta.txt` の画像生成プロンプト(`(1-1)`〜`(5-2)`)を作成または更新します。初稿時点の仮プロンプトがある場合も、最終寄りの台本に合わせて見せ場や説明図解を更新してください。
4. 同じく監査後の `script.txt` を読み、YouTubeサムネイル用の推し文・ワードを選んで、`thumb.txt.template` から `thumb.txt` を作成します。`thumb.txt` には「いつもの女の子」が登場するインフォグラフィック風サムネ、サムネで大きく表示する文字、背景、配色、人体構造の注意を具体的に書きます。
5. その後、1行の長さをチェックして、必要に応じて会話を分割していきます。手順はpodcast-generatorスキルに記載しています。
6. 台本の原稿に演出(感情)を加えます、こちらも手順はpodcast-generatorスキルに記載しています。
7. 音素の生成を行い、以下の調整を加えていきます。詳しい手順はpodcast-generatorスキルに記載しています。
  - 音素の生成
  - 音素と現実の読みでの差異がないかをチェックして、必要に応じてreplace.csvを更新して再生成を繰り返してください
  - 読みの問題がないところまできたら、 イントネーション、アクセント位置を確認して、必要に応じて修正してください
  - 音素に感情を加える処置をします

# 査読完了後の生成プロトコル(標準)

人間査読ゲート(音素生成前)を通過した後の下流工程は、毎回同じ内容を口頭で再指定せず、この標準プロトコルに沿って既定ポリシーで自律実行します。

## 1. トリガーと意味
- トリガー例:「査読OK」「査読終わりました、生成を始めて」等。
- 意味: 人間査読ゲートを通過し、**下流工程を既定ポリシーで自律実行してよい**合図。ゲートが要求する明示承認の役割を、この一言が兼ねます。

## 2. 標準シーケンス(音声と画像は並列)
**音声トラック(直列):**
1. `just prepare-queries`(AudioQuery 生成)
2. 音素誤読監査 → **haiku サブエージェント**へ委譲(`inspect_queries.py` のダンプを読ませる)。多義漢字チェック(値/方/行 等)を含む(`audio-query-phoneme-tuner` 参照)。
3. 誤読があれば `replace.local.csv`/`replace.base.csv` を修正 → `just replace-sync` → 再 `prepare-queries`
4. 演出マーカーを `just apply-tuning` で適用(マーカーは正準ラベルで付与済み前提)
5. `just use-queries`(合成)を**バックグラウンド・サブエージェント(haiku)**へ移譲(長時間。`.cache/voice/` で再開可能)

**画像トラック(並列):**
0. `gemini-web-image-batch`(画像生成)も**バックグラウンド・サブエージェント(sonnet)**へ移譲する。`SAFETY_BLOCK` 時のプロンプト・マイルド化など中程度推論が要るため haiku ではなく sonnet。
   - **1セッション1インスタンス厳守(#248)**: 同一 `assets/` に対して `batch_gen.py` を**2つ以上同時に走らせない**。複数インスタンスは同一 Gemini セッションを奪い合い、生成不能や Google のレート制限(`/sorry/`)を招く(`SingleInstanceLock` が2つ目を exit 2 で弾く)。
   - **detach 完了報告の禁止(#248)**: 委譲先は `batch_gen.py` を**detach(バックグラウンド切り離し)したまま「完了」と報告しない**。プロセスが生き残ったまま次のサブエージェントを起動すると多重起動になる。**完了まで待ってから**報告する。失敗IDの再試行も1インスタンスで(既存ファイルは自動スキップ)。
1. `gemini-web-image-batch` を既定 `BATCH_SIZE=2 / BATCH_DELAY_SECONDS=60`(2枚ずつ60秒)で1周
2. 失敗ID(とくに `TIMEOUT`)は `BATCH_SIZE=1`(必要なら `IMAGE_WAIT_TIMEOUT` 延長)で1枚ずつ再試行。`TIMEOUT` は一時的なことが多く、プロンプト変更前にまず1枚ずつ再試行が有効。
3. `SAFETY_BLOCK` はプロンプトをマイルド表現へ見直してから再試行
4. なお残るものは**手動生成(ユーザー)**に委ねる

## 3. 既定の停止条件・後段
- **画像が全 `assets/1-1`〜`5-2` 揃わない場合は、動画生成の手前で停止して報告**(部品不足では進めない)。
- **OP 断片(`opening-plan.json`)・CTA・top_text は人間査読ゲートで確定済み**(§4/#256)。後段では選定をやり直さず、確定済みの素材でそのまま生成する。
- 全画像が揃ったら: `topics.png` 合成 → `op.mp4`(`just opening`) → `just video` → `just opening-short`(OPショート)。縦型ダイジェストショートは本編レンダ後の別工程(`trend.mp4`/`trend.srt` 依存)。

## 4. OP 断片選定・ショート選定の承認方針(#256)
- **OP 断片選定は人間査読ゲートで確定する(統合)**: OP 断片(`opening-plan.json`)・OPショートの CTA(`opening_short.bottom_text`)・導出 `top_text` は、監査後に生成して**音素生成前の人間査読ゲートで script と一緒に提示し、この段で採否を確定**する(別承認ステップは設けない)。ゲート通過(「査読OK」)後は、OP 素材は確定済みとして扱い、画像取得以外を自動バッチ化する(音声+画像→全画像揃ったら `op.mp4`→`just video`→`just opening-short`)。
- **縦型ダイジェストショート選定は本編レンダ後の別工程**: `podcast-short-generator` は `trend.mp4`/`trend.srt`(本編動画)を必要とするためゲートでは確定できない。本編レンダ後に選定案を提示し、承認後に生成する。ユーザーが「ショートもお任せ」と明示した場合のみ既定ヒューリスティックで自動選定→**事後提示(やり直し可)**とする。
- 何も添えられていなければ、OP はゲート確定・自動、ダイジェストショートは本編後の承認制。

## 5. モデル振り分け(既定)
- 音素判定ループ/文章分割 = **haiku**、validator 監査 = **sonnet**、合成/動画/lint = **bash(0トークン・背景化)**。
- 委譲する長時間ジョブのサブエージェント: 音声合成(`just use-queries`) = **haiku**(起動+監視+報告のみ)、画像生成(`gemini-web-image-batch`) = **sonnet**(プロンプト・マイルド化や失敗切り分けの推論が要る)。
- メインセッションは両サブエージェントの進捗を**ポーリングで可視化**する(音声: `.cache/voice/*.wav` 件数/総発話数、画像: `assets/N-N.png` 生成済み/全10枚)。完了通知で次段へ。

# 次の処理(ユーザーとの協業)

この時点で `just lint` を実行し、画像ファイルが無いこと以外のエラーがないことを確認しておいてください。
出る場合は原因を確認し、適宜対応してください。
- `speakers.json` で未使用の話者が存在する場合も警告ができます、台本で使用していない話者のエントリを削除しておいてください。

その後、ユーザー側で、番組内で使用する画像の生成を行います。本文画像は監査後に更新した `meta.txt` の画像プロンプトを使い、サムネイル画像は `thumb.txt` のプロンプトを使います。本文画像の一括生成は `gemini-web-image-batch` スキルを使います。(PODCAST_INTRO は op.mp4 のオープニング動画に置き換わったため、別途 `assets/title.png` を用意する必要はありません。)

**動画生成に入る前に、OP 予告(`op.mp4`)を生成します。** `meta.txt` のタイトルを1案に絞ったうえで `podcast-opening-generator` スキルを使い、本編から断片を選定して `opening-plan.json` を組み、`just opening` で `op.mp4` を生成して `PODCAST_INTRO` の前景に置きます(詳細は後述「オープニング動画(OP 予告)の作成」節)。この工程を飛ばすと PODCAST_INTRO の前景動画が無いまま動画が作られるため、ワークフローの必須ステップとして扱ってください。なおこのとき、`opening-plan.json` の `fragments`(テンプレのプレースホルダー)と `config.json` の `opening_short.top_text`(テンプレ既定は空)も**実値で埋め忘れない**こと。両者はテンプレートのまま残りやすい。

一通り必要な要素が確認でき、`op.mp4` も用意できた後、ユーザーは動画生成を行うという流れで終了します。

# YouTube概要欄(description.txt)の生成

動画公開時の概要欄は `just description` で生成します。鑑文、タイムライン、定型文、関連URLを合成して `description.txt` を作ります。

```bash
just description
```

このレシピは内部で次を順に実行します。

1. `extract-source-links` - `source_report.md` のトピック別参考文献を `links.source.json` に抽出
2. `fix-link-titles` - プレースホルダ・空・URL同一のタイトルを実ページタイトルで補完(ベストエフォート、失敗時はスキップ)
3. `shorten-links` - URLを is.gd で短縮(失敗時は TinyURL にフォールバック、結果を `links.source.json` に保存)
4. `build-links-text` - `links.source.json` から `links.txt` を生成(`<` `>` を全角に置換)
5. `timeline` - `timeline.txt` を生成(`trend.srt` が必要)
6. `description-generate` - 上記を `description_template.txt` に流し込み `description.txt` を生成

必要なファイル:

- `source_report.md` - トピック収集の元レポート(無い場合はエラーで停止)
- `description_template.txt` - 定型文テンプレート(`{{INTRO}}` `{{TIMELINE}}` `{{LINKS}}` `{{HASHTAGS}}` を含む)。テンプレートに同梱済み
- `description_intro.txt` - その日の鑑文。**人間が書く領域で、自動生成では上書きしません**。無い場合は空欄として扱います
- `meta.txt` の `# hashtags` セクション - 概要欄ハッシュタグの供給源。`{{HASHTAGS}}` へ差し込まれます。無い場合はハッシュタグ無しで生成します

注意:

- ネットワーク前提です。短縮に失敗したURLは元の長いURLのまま `links.txt` に出力されます
- `links.source.json` は中間成果物として残ります。`short_url` を手編集して再実行すると、変更分だけ短縮し直せます
- タイトル取得に失敗したURL(403 / レート制限等)は警告ログを出して元の値を保持します
- タイトル中の `<` `>` は全角 `＜` `＞` に置換して `links.txt` / `description.txt` に出力します(YouTube制約対応)

# タイトル名での書き出し(`just publish`)

動画生成後、`just publish` を実行すると、`meta.txt` の採用タイトルをファイル名にした成果物を複製します。アップロード時にファイル名をそのままタイトルとして使えて楽になります。

```bash
just publish
```

- 本編 `trend.mp4` → `<採用タイトル>.mp4`、字幕 `trend.srt`(あれば)→ `<採用タイトル>.srt`
- ショート `trend-clip.mp4` / `trend-short.mp4`(あれば)→ `【ダイジェスト】<採用タイトル>.mp4`
- **複製であって改名ではない**ため、元の `trend.*` は残ります(ショート生成等が `trend.mp4` を参照し続けられる)
- ファイル名に使えない文字・改行は安全な形へ変換し、長すぎる場合は切り詰めます
- `meta.txt` の採用タイトルが必要です。タイトルが無い/絞れていない場合はエラーで停止します

# 黒板(@panel オーバーレイパネル)

画像の上に半透明パネルを重ね、説明の進行に合わせてコード例や要点テキストを段階的に表示する動画機能です。俗称「黒板」。コードのインデントを保持して提示できるため、技術解説の視覚補助に向きます。**音声・字幕には出ず、動画視聴者だけが見る情報**です。

台本の `<media>` ブロック内に、セリフと混在で書きます。

```
<media file="assets/2-1.png" transition="fade">
たくみ: まず最も歴史あるK&Rスタイルです。
@panel: /* K&Rスタイル */
@panel+: if (x > 0) {
ほのか: 括弧がすぐ来るんですね。
@panel+:     printf("positive\n");
@panel+: }
たくみ: では次のスタイルへ。
@panel_close
</media>
```

- `@panel:` = 新規パネル(リセットして表示開始)
- `@panel+:` = 既存パネルに1ステップ累積追加
- `@panel+!:` = 1ステップ累積追加し、その行を `highlight_color` で強調(要点を目立たせる)
- `@panel_close` = パネルを閉じる
- 各タグの直後の1スペースのみ区切り。以降のインデントは保持される

**数字・キーワードの強調(`**token**`)**: パネル本文の語を `**...**` で囲むと、その語だけ
`emphasis_color`(既定 赤)・`emphasis_font_scale`(既定 160 = 1.6 倍)で大きく描画される。
被害者数や金額などドキッとさせたい数字に使う。

```
@panel: 被害は **250万通** のスパムに拡大
@panel+: **1クリック** で口座を全自動で抜く
```

**独立テロップ(`@telop:`, #326)**: パネル枠とは独立に、画面中央へ特大テキストを
数秒フラッシュ表示する。`<media>` ブロック内に `@telop: 1900億ドル` と書くと、直前
セリフにアンカーして `telop.duration` 秒(既定 2.5)だけ大きく表示して消える。パネルの
無いスライドで数字を一瞬主役にしたいときに使う。既定は無効(`telop.enabled`)。
`@telop:` 行はパネル行と同様に音声/字幕から除外される。

設定は `config.json` の `overlay_panel`。テンプレートに同梱済みで `enabled: true`。`@panel` タグが無い回では何も表示されないため、そのまま使って問題ありません。色・フォント・位置・固定枠サイズを調整できます。

**経路について**: オーバーレイパネルは ASS 字幕（`panel` / `panelbox` スタイル + ベクター描画）として焼き込まれ、**FFmpeg 経路・Swift GPU エンジン経路のどちらでも**描画されます。Swift エンジンは libass で ASS を全レイヤー描画するため、字幕と同じ経路でパネルも焼き込まれます（2026-06-01 に実エピソードで両経路の出力一致を確認済み）。したがってパネルを使う回でも Swift GPU エンジンを利用できます。

台本生成時の黒板の活用方針・推奨と禁止事項は `podcast-generator` / `podcast-validator` スキルに記載しています。仕様の詳細は pd2 リポジトリの次を参照してください。

- 使い方: https://github.com/densuke/podcast-tool/blob/main/docs/reference/05-overlay-panel.md
- 仕様書: https://github.com/densuke/podcast-tool/blob/main/docs/specs/overlay-panel.md
- ビューア: pd2 リポジトリの `docs/index.html` をブラウザで開く(リポジトリのクローンが必要)

# オープニング動画(OP 予告)の作成

PODCAST_INTRO に流す OP(フリーレン風予告)を作る場合は、`podcast-opening-generator`
スキルを使ってください。これは本文(script.txt の MAIN1-5)が確定したあとの工程です。

着手前に、以下を確認してください。

- `script.txt` の本編 MAIN1-5 が確定していること(断片の抽出元になる)。
- `meta.txt` の採用タイトルが1案に絞れること(着地文 `landing` の源)。

選定の基本ルール:

- 各 MAIN セクションから「最も伝えたい一言」を**2箇所ずつ**括り出す(計~10候補)。
- 候補を短いアオリ断片へ凝縮する(本編のネタバレ過多は避ける)。
- 最後に**最も強くアピールしたい1つ**を選び、`emphasis: true`・大 `font_size` の山場として末尾付近へ置く。
- `opening-plan.json` の `fragments`(プレースホルダー `(MAIN1 の最も伝えたい一言)` 等)を実際の断片で埋める。テンプレートのプレースホルダーのままだと、ダミー文字を焼き込んだ `op.mp4` が生成されてしまうので注意。
- 実値で埋めた `opening-plan.json` を**人間査読ゲートで script と一緒に提示**して採否を確定する(#256)。別承認ステップは設けず、ゲート却下時はやり直す。`op.mp4` 生成はゲート通過後。
- あわせて `config.json` の `opening_short.top_text` を `meta.txt` の採用タイトル(主見出し)で埋める。テンプレ既定は空文字なので、未設定だと予告ショートの上部テキストが空になる。
- `just opening` で `op.mp4` を生成し、PODCAST_INTRO を `<media file="op.mp4" mode="foreground">` にする。

詳細手順とスキーマは `podcast-opening-generator` スキルを参照してください。

> **埋め忘れ注意(過去に発生)**: `opening-plan.json`(断片)と `config.json` の `opening_short.top_text` はどちらもテンプレートでは空/プレースホルダーのため、本文・`meta.txt` 確定後に**必ず実値で埋める**こと。番号付き手順の外にあるため飛ばしやすい。

OP の予告ショート(縦型)が欲しい場合は、`op.mp4` 生成後に `just opening-short` を実行すると、`op.mp4` を 1080x1920 のレターボックス(全画面保持・上下余白)に収め、CTA テキストを焼き込んだ `op-short.mp4` を生成します。CTA や色・フォントは `config.json` の `opening_short` セクションで調整します(上部テキスト `top_text` は上記のとおり採用タイトルで埋めておくこと)。

> **CTA は具体メリットで(#233)**: 下部 CTA `bottom_text` は「続きは本編で」のような汎用句のままにせず、**本編を見る具体的なメリット**を添えるとクリック率が上がる。例: `20年前のGPUがどうクラウドを救う? 詳細は本編へ` のように、その回の最も引きの強い問い・利得を1行で書く。採用タイトル(`meta.txt`)や本編の山場から、視聴者の「知りたい」を突く1文を作って `opening_short.bottom_text` に入れる。

# ショート動画の作成(YouTube ショート)

ショート動画(縦型ダイジェスト)の作成を指示された場合は、`podcast-short-generator`
スキル(現在 `~/.agents/skills/` 配下の**テスト版**スキル)を使ってください。

着手前に、以下の**両方**を必ず確認してください。

- エピソードディレクトリに `trend.mp4` と `trend.srt` の両方が存在すること。
- この2ファイルが**同時期に生成**されていること(タイムスタンプが近いこと)。
  これにより `.srt` が古いビルドの残りではなく、現在の `.mp4` に対応していることを保証します。
  タイムスタンプがずれている場合は、先に動画・字幕を再生成して揃えてください。

両方を確認できてから `podcast-short-generator` に進んでください。

# 辞書の更新(replace.csv)について

使いまわしされそうな言葉については、このディレクトリのreplace.csvにエントリを追加しても構いませんが、可能な限り今後のためにもテンプレート側に含めておくことを推奨します。

ポッドキャストのテンプレートは pd2 リポジトリ内にあります。
- パス: `src/podcast_tool/templates/`(densuke/podcast-tool 内)
- GitHubリポジトリ: `densuke/podcast-tool`

そのため、使い回せる用語である場合は、テンプレートの replace.base.csv
(`src/podcast_tool/templates/replace.base.csv`、densuke/podcast-tool 内)にもエントリを追加し、コミットしてpushしておくようにしてください。
