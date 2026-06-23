# research_kde-plasma-6-7-1 — 調査日: 2026-06-23

## トピック: KDE Plasma 6.7.1 リリース — GPU クラッシュ・デッドキーバグ等を修正

---

## トピック概要

KDE Plasma 6.7.1 は、2026年6月16日にリリースされた Plasma 6.7 系統の最初のメンテナンスリリースで、2026年6月23日に公開された。KWin コンポジタの GPU クラッシュ・スクリーンキャスト・Vulkan バッファ取り込み修正、デッドキーハンドラーの書き直しなど、多岐にわたるバグ修正を含む。

---

## 一次情報まとめ

### リリース概要

KDE Plasma 6.7.1 は、2026年6月23日（月）に KDE コミュニティが公式リリースしたバグフィックス版である。公式アナウンスページ（https://kde.org/announcements/plasma/6/6.7.1/）では「a week's worth of new translations and fixes」（1週間分の翻訳更新とバグ修正）と表現されており、Plasma 6.7.0 の公開（2026年6月16日）からちょうど1週間後のタイミングで提供された。次の点リリース Plasma 6.7.2 は6月30日に予定されている。

---

### KWin: GPU クラッシュ修正の詳細

本リリースで最も修正件数が多かったコンポーネントは KWin（KDE のウィンドウマネージャー兼コンポジタ）である。修正の中心となったのは GPU 周りのグラフィックスパイプラインで、特に以下の問題が対処された。

**カラーパイプライン無効化による GPU クラッシュ回避**

Nvidia および AMD GPU において、壊れた（broken）カラーパイプラインをデフォルトで無効化する修正が入った。この問題は、フルスクリーンゲームやハードウェアアクセラレーションの動画プレイヤーを起動する際に、デスクトップが画面のガンマ値を巡って競合状態に陥ることで発生していた。開発チームは数週間をかけて EGL_EXT_device_query チェックと KWin コンポーネント全体にまたがるスワップチェーンのバッファインポート処理を解きほぐした（linuxcompatible.org 報道）。

**Vulkan スワップチェーンのバッファインポート修正**

Vulkan スワップチェーンがバッファを正しくインポートできずにフレームを落とすバグ（バグ番号 #521727）が修正された。マルチ GPU 構成では外部専用テクスチャ処理が正しく動作するよう改善され、スワップチェーンのバッファインポートがフレームドロップなく行われるようになった。

**スクリーンキャスト / ダイレクトスキャンアウト**

スクリーンキャスト（画面録画・共有）の際に発生していたクラッシュも修正対象となった。あわせてダイレクトスキャンアウト動作と DRM バックエンドのハンドリングも修正された。具体的な修正内容として、スキャンアウトバッファインポート時のレンダリングデバイス確認が追加され、addFB2 フォールバック問題、virtio ドライバー名修正も含まれる。

**OpenGL ES シェーダー修正**

OpenGL ES 向けのシェーダーコード（システムベル用・色覚異常補正用）の修正が行われた。ワークスペース破棄時のコンポジティング停止処理も改善されている。

---

### Plasma Keyboard: デッドキーハンドラーの書き直し

非英語キーボードレイアウトのユーザーにとって深刻だった問題が抜本的に修正された。開発チームはデッドキーハンドラーを書き直し、以下の問題が解決された。

- ダイアクリティクス（発音区別符号）オーバーレイが入力を凍結させることがあった
- キーリピートが停止するケース
- 入力を閉じる際に2回閉じようとして誤動作するケース
- Cyrillic（キリル文字）や Greek（ギリシャ文字）など外国語レイアウトでのキーリピート停止

プラズマの仮想キーボードが有効な状態でも、アクセント付き文字の入力が壊れることがあった問題も同時に修正されている。compose キーの動作改善も含む。

---

### その他の主要な修正箇所

**Plasma Desktop（デスクトップシェル）**

- Kickoff メニュー（アプリランチャー）のサイドバーハイライト表示の不具合修正
- タスクマネージャーのバッジオーバーフロー問題を解消
- キーボード設定画面で「undefined」と表示されていた問題を排除

**Plasma Workspace**

- クリップボードマネージャー（Klipper）の検索フィールド初期化バグ修正
- カレンダーコンポーネントで UTC+X タイムゾーンの日付ハイライトが崩れる問題の修正
- 通知アプレットの回転状態表示修正
- ワークスペースシーンのクラッシュ候補箇所を事前修正（「potential workspace scene crash」防止）

**Discover（パッケージマネージャー）**

- RPM-ostree 対応を強化。バックグラウンドアップデート中に過剰なディスクスラッシングを防ぐため、60秒の遅延を追加
- Flatpak URL 生成の修正

**Plasma NetworkManager**

- 仮想有線デバイスのシステムトレイアイコン表示の不具合修正

**Plasma System Monitor**

- テーブルインデックスとカラムのソート不具合修正

**その他**

- ゲームパッドエミュレーション: ファントム（偽）入力をデフォルト無効化
- パネル整列: テーマ変更後にパネルがずれる問題の設定ファイル参照修正
- Info Center、Bigscreen、KDE のデスクトータルポータル実装にも修正

---

### 親バージョン Plasma 6.7 の背景

6.7.1 が修正を担うベースとなった Plasma 6.7.0 は、2026年6月16日にリリースされた。以下の主要な機能が導入された。

**スクリーン別仮想デスクトップ**
21年越しに実装された機能として注目された。各モニターが独自の仮想デスクトップを持ち、片方の画面で参考資料や動画通話を表示したまま、もう一方でタスクを切り替えられる。

**Intel 統合 GPU のハードウェアオーバーレイプレーン**
Intel i915 および Xe ドライバーを使用した統合グラフィックスで、KWin がハードウェアオーバーレイプレーンをデフォルト有効化。対応ゲーム・アプリにおいてパフォーマンス向上と消費電力削減が見込まれる。

**Union テーマシステム（テクニカルプレビュー）**
Plasma、QtQuick、QtWidgets アプリを単一の CSS でスタイリングできる新システムの技術プレビューが導入された。

**X11 の最終世代**
Plasma 6.7 は X11 をサポートする最後のメジャーリリースとして位置づけられており、次の Plasma 6.8 は Wayland 専用となる予定。このことを受け、X11 固有の側面を維持・改善することを目的とした「SonicDE」というフォークプロジェクトも起ち上げられている（The Register 報道, 2026-06-18）。

**Plasma 6.7 の献呈**
本リリースは、5月に逝去した長年の KDE サポーターである Eric Laffoon 氏に捧げられた（LWN.net 記事）。

---

## コミュニティ反応

**Hacker News**
Plasma 6.7.0 のリリース時（2026年6月16日）のスレッド（https://news.ycombinator.com/item?id=48552535）が確認された。6.7.1 単独のスレッドについてはアクセス不可（429 Too Many Requests）のため本文内容は未取得。

**LWN.net**
LWN.net には「KDE Plasma 6.7 released」の記事（https://lwn.net/Articles/1078160/）が掲載されていることを確認。詳細なコメント内容はサブスクリプション壁のため取得できなかった（未取得）。

**KDE Discuss**
KDE 公式ディスカッションフォーラムの 6.7.1 スレッドは2件の「いいね」のみで、具体的な技術議論は確認できなかった（2026年6月23日時点）。

**技術メディアの評価**
9to5Linux、Linuxiac、Phoronix、GamingOnLinux など各メディアが報道。「KWin がすべての修正を受け持った」という構図に一致して評価しており、特に GPU クラッシュ修正とデッドキー問題への抜本対応が評価されている。

**賛否・未決着の論点**
- Wayland 専用化（Plasma 6.8 の方針）に対して、SonicDE フォークが生まれており、X11 継続の需要は一定数存在することが示されている。
- GPU のカラーパイプラインについては、壊れていたため「無効化」で対処しており、機能の正式対応は将来のリリースへ持ち越される可能性がある。

---

## 編集メモ（台本での注意点）

- 「デッドキー」は日本語圏では馴染みが薄い概念。アクセント付き文字（é, ü, ñ など）を入力する際に使用する「先押しキー」と説明するとわかりやすい。
- Vulkan スワップチェーンとダイレクトスキャンアウトは Wayland 固有のグラフィックスパスで、X11 との違いとして補足できると聴取者の理解が深まる。
- バグ番号 #521727 は Vulkan バッファインポートに関するもの（一次ソース確認済み）。
- Eric Laffoon 氏への献呈については Plasma 6.7.0 リリースアナウンスの情報であり、6.7.1 ではなく 6.7 系統全体の背景として使用のこと。
- Plasma 6.8 の Wayland 専用化は「予定」であり、確定発表ではなく現在進行中の方針として表現すること。

---

## 参考文献

* 一次情報: [KDE Community] KDE Plasma 6.7.1, Bugfix Release for June
* URL: https://kde.org/announcements/plasma/6/6.7.1/

* 一次情報: [KDE Community] Plasma 6.7.1 complete changelog
* URL: https://kde.org/announcements/changelogs/plasma/6/6.7.0-6.7.1/

* 一次情報: [KDE Community] KDE Plasma 6.7 リリースアナウンス
* URL: https://kde.org/announcements/plasma/6/6.7.0/

* 一次情報: [KDE Planet] KDE Plasma 6.7.1, Bugfix Release for June
* URL: https://planet.kde.org/kde-community-2026-06-23-kde-plasma-6-7-1-bugfix-release-for-june/

* 一次情報: [KDE Blogs] This Week in Plasma: 6.7 is Here!
* URL: https://blogs.kde.org/2026/06/20/this-week-in-plasma-6.7-is-here/

* 一次情報: [KDE Discuss] KDE Plasma 6.7.1 Announcement Thread
* URL: https://discuss.kde.org/t/kde-plasma-6-7-1-bugfix-release-for-june-kde-community/48084

* 参考情報: [LWN.net] KDE Plasma 6.7 released
* URL: https://lwn.net/Articles/1078160/

* 参考情報: [Linuxiac] KDE Plasma 6.7.1 Released with KWin and Desktop Fixes
* URL: https://linuxiac.com/kde-plasma-6-7-1-released-with-kwin-and-desktop-fixes/

* 参考情報: [9to5Linux] KDE Plasma 6.7.1 Desktop Is Out with Fixes for Kickoff, Discover, and KWin
* URL: https://9to5linux.com/kde-plasma-6-7-1-desktop-is-out-with-fixes-for-kickoff-discover-and-kwin

* 参考情報: [Phoronix] KDE Plasma 6.7.1 Released With Initial Batch Of Bug Fixes
* URL: https://www.phoronix.com/news/KDE-Plasma-6.7.1

* 参考情報: [LinuxCompatible] KDE Plasma 6.7.1 Fixes GPU Crashes and Dead Key Bugs You Have Been Ignoring
* URL: https://www.linuxcompatible.org/story/kde-plasma-671-fixes-gpu-crashes-and-dead-key-bugs-you-have-been-ignoring/

* 参考情報: [GamingOnLinux] KDE Plasma 6.7 out with per-screen virtual desktops, Wayland upgrades, better support for background apps
* URL: https://www.gamingonlinux.com/2026/06/kde-plasma-6-7-out-with-per-screen-virtual-desktops-wayland-upgrades-better-support-for-background-apps/

* 参考情報: [The Register] KDE Plasma 6.7 brings the X11 era to a close
* URL: https://www.theregister.com/os-platforms/2026/06/18/kde-plasma-67-brings-the-x11-era-to-a-close/5258247

* 参考情報: [Phoronix] KDE Plasma 6.7 Enables Overlay Planes For Intel Graphics, More Performance/Efficiency
* URL: https://www.phoronix.com/news/KDE-Plasma-6.7-Intel-Overlay

* 参考情報: [Hacker News] KDE Plasma 6.7 Released (スレッド)
* URL: https://news.ycombinator.com/item?id=48552535
