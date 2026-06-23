# research_steam-machine-steamos-3-8 — 調査日: 2026-06-23

## トピック: Valveが Steam Machine を正式発売（$1,049〜）+ SteamOS 3.8 でデスクトップ対応を解放

---

### 概要

Valve が2026年6月22日（月）に Steam Machine の正式価格と発売日を発表。512GB モデルが $1,049、Steam Controller 同梱の 2TB 最上位構成は $1,428。6月30日に発売される。同時リリースされた SteamOS 3.8 はデスクトップ PC への一般インストールを解禁し、「自作 Steam Machine」の実現を可能にした。

---

### 技術的詳細

#### Steam Machine ハードウェア仕様

Steam Machine は AMD のセミカスタム APU を搭載し、CPU は Zen 4 アーキテクチャの 6 コア/12 スレッド（最大 4.8 GHz、TDP 30W）、GPU は RDNA 3 アーキテクチャで 28 コンピュートユニット（2.45 GHz、TDP 110W）。メモリは 16GB DDR5 に加え、8GB GDDR6 VRAM を独立搭載する点が Steam Deck との大きな差異となっている。ストレージは NVMe SSD で 512GB または 2TB から選択可能。ネットワークは Wi-Fi 6E と Bluetooth 5.3 に対応する。

Valve によれば、Steam Machine の性能は Steam Deck 比で約 6 倍に達し、FSR（FidelityFX Super Resolution）を用いれば 4K 60fps のゲームプレイが可能とされる。

**価格ラインナップ（発表時点）:**

| 構成 | 価格（USD） |
|------|------------|
| 512GB（本体のみ） | $1,049 |
| 512GB + Steam Controller | $1,128 |
| 2TB（本体のみ） | $1,349 |
| 2TB + Steam Controller | $1,428 |

価格上昇の理由について、Valve エンジニアの Pierre-Loup Griffais および Yazan Aldehayyat は、当初の目標価格が約 $750 であったことを認めたうえで、AI 産業による DRAM・NAND フラッシュ需要の急騰が部品コストを押し上げたと説明した。これは Steam Deck 発売時に直面したのと類似の構造的問題だという。

#### SteamOS 3.8 の技術的変更点

SteamOS 3.8（安定版バージョン 3.8.10）は 2026 年 6 月中旬に安定リリースされた。主な変更点は以下の通り。

**カーネル・システム基盤:**
- Linux カーネルを 6.16 へアップグレード
- Arch Linux システムベースの更新

**デスクトップ環境（Desktop Mode）:**
- KDE Plasma を 6.2.5 から 6.4.3 へアップグレード
- Wayland をデフォルトセッションとして採用（X11 は引き続き選択可能）
- Wayland 移行により以下が有効化:
  - 外部ディスプレイへの HDR サポート
  - モニターへの可変リフレッシュレート（VRR）対応
  - モニターごとに独立したスケールファクター設定
  - 回転ディスプレイの改善された描画

**CPU スケジューラ:**
- LAVD（Latency-Aware Virtual Deadline）CPU スケジューラを統合。ハンドヘルドコントローラーの入力遅延を従来の 5〜8ms から 100〜500μs（マイクロ秒）へと劇的に削減。10 倍以上の改善。`steamosctl set-cpu-scheduler lavd` コマンドで手動有効化が可能。

**GPU・グラフィックス:**
- AMD Radeon 向けグラフィックスドライバーを更新
- ディスクリート GPU プラットフォームにおけるビデオメモリ管理を大幅改善
- 新型 AMD ハードウェアのシームレスブート修正

**デスクトップ PC 対応（新機能）:**
SteamOS 3.8 の目玉の一つが、デスクトップ PC への一般インストールの解禁。Valve の Pierre-Loup Griffais は「AMD GPU を搭載したデスクトップへのインストールについて、自信を持って推奨できる水準に達した」と述べ、正式サポートの開始を宣言した。

- AMD GPU 搭載のデスクトップ PC: 正式対応（ベータ扱いを継続）
- Intel GPU: 互換性改善が進行中
- NVIDIA GPU: 未対応（2026 年中の対応は不確実と明言）
- デュアルブート: 現時点では未対応（開発中）

「Powered by SteamOS」の正式認定デバイスは現在、Steam Deck、Steam Machine、Lenovo Legion Go S の 3 機種のみ。ASUS ROG Ally シリーズや初代 Legion Go などはベータサポート扱い。

**サードパーティハンドヘルドサポートの拡充:**
- OneXPlayer X1 シリーズ: コントローラーサポート追加
- Lenovo Legion Go 2: コントローラー・システムファームウェア更新サポート追加
- ASUS ROG Xbox Ally シリーズ: コントローラー・TDP 制御・スピーカーオーディオサポート追加

---

### 背景・経緯

#### Steam Machine の歴史

「Steam Machine」という名称が初めて登場したのは 2013 年 9 月 25 日。当時 Valve は Linux ベースの SteamOS を搭載した居間向け PC ゲーム機というコンセプトを掲げ、Alienware、Falcon Northwest、CyberPowerPC、Origin PC、Gigabyte、Zotac など複数のサードパーティメーカーによるモデルが 2015 年 11 月に発売された。しかし SteamOS の完成度が低く、Linux ネイティブタイトル数も限られたため普及せず、わずか 7 ヶ月で販売台数は 50 万台を下回った。2018 年 4 月には Steam ストアフロントから Steam Machine のリンクが削除され、事実上の撤退となった。

#### 復活の文脈: Steam Deck の成功

2022 年に発売した Steam Deck が予想以上の成功を収めたことで、Valve は Linux ゲーミングエコシステムへの投資を本格化。Proton（Wine ベースの互換レイヤー）の大幅な改善によって Windows タイトルの動作率が劇的に向上し、Steam Deck での「ゲームが動く」という実績が積み上げられた。この基盤の上に、居間向け据え置き機として Steam Machine を再び投入するという路線が生まれた。

#### SteamOS のデスクトップ解禁の意義

2026 年 6 月以前、SteamOS は Steam Deck や一部認定デバイス以外への公式インストールを推奨していなかった。SteamOS 3.8 でデスクトップ PC へのインストールが解禁されたことで、理論上は既存の AMD GPU 搭載 PC を「Steam Machine」として再活用できるようになった。これは単なる技術的解禁以上の意味を持ち、Valve のビジネスモデル（ゲームプラットフォームとしての Steam の収益を最大化する）における「エコシステムの拡張」と位置付けられる。

---

### リスナーへの意義

#### 賛否・論点

**肯定的評価:**
- Steam Deck 比 6 倍という処理性能向上は居間ゲーミングとして十分な水準
- SteamOS 3.8 によるデスクトップ解禁で、既存の AMD PC ユーザーがコストゼロで「Steam Machine 体験」を試せる
- LAVD スケジューラによる入力遅延改善（5〜8ms → 100〜500μs）はゲームプレイの体感品質に直結
- KDE Plasma 6.4 + Wayland デフォルト化により Desktop Mode の実用性が向上

**批判・懸念点:**
- 価格: 当初目標 $750 から $1,049 への大幅引き上げ（40%超の増加）。Reddit では「$1,000 を超えるなら買わない」という意見が多数を占め、関連スレッドは 10,000 アップボート・2,000 コメントを超えた
- 供給: 予約受付を 6 月 25 日 10:00 AM PT に締め切り、ランダム抽選で購入権を付与するという方式を採用。Steam Controller で 2027 年まで配送遅延が生じた前例を踏まえ、「また同じことが起きる」という懸念がコミュニティで広がっている
- 地域制限: 販売対象は北米・英国・EU・オーストラリア・日本・台湾・香港に限定。韓国を含む多くの地域では未発売
- NVIDIA 未対応: SteamOS 3.8 のデスクトップ対応は AMD GPU のみ。NVIDIA ユーザーの「自作 Steam Machine」は当面不可能
- デュアルブート不可: Windows との共存環境が未整備のため、SteamOS 専用機としての用途に限られる

**未決着の論点:**
- $1,049 という価格が「高すぎる」か「妥当」かは議論の余地あり。同等の自作 PC（AMD Zen 4 6 コア + RDNA 3 28CU + 16GB DDR5 + 8GB GDDR6）を組む場合の実コストとの比較が一部で行われているが、セミカスタム APU のため直接比較は困難
- NVIDIA サポートが「今年中は難しい」とされているが、具体的な時期については未発表
- 2015 年の Steam Machine 失敗の教訓が今回に活かされているか（特に SteamOS の完成度と Proton 互換性）については評価が分かれている

---

## コミュニティ反応

**価格発表後のネガティブ反応:**
価格がリークされた時点から「お断り」の声が広まっており、Screen Rant は「Steam Machine の価格リークがゲーマーを震え上がらせた」と報道。SlashGear は「価格だけが問題ではない」と指摘し、ランダム抽選方式・地域制限・供給の不透明感を複合的な懸念として取り上げた。

**SteamOS デスクトップ解禁への反応:**
こちらは概ね好評。The Sixth Axis は「AMD GPU があれば今すぐ試せる」と前向きに報道。Steam Deck HQ も「Valve がデスクトップへのインストールにゴーサインを出した」と好意的に伝えた。Linux コミュニティでは「ついに Valve が本気でデスクトップ Linux に向き合い始めた」という評価も見られる。

---

## 編集メモ（台本での注意点）

- 「Steam Machine」は 2015 年の旧製品と 2026 年の新製品で同名。混同注意。「第一世代 Steam Machine」「2026 年版 Steam Machine」と区別する。
- 価格は発表時点（2026 年 6 月 22 日）のもの。為替レート・地域価格は別途確認が必要。
- LAVD スケジューラの入力遅延改善（5〜8ms → 100〜500μs）は主にハンドヘルドでの計測値。デスクトップでの効果は未確認。
- 「6 倍の性能」は Valve の自己申告値。独立した第三者ベンチマークは調査時点では未取得。
- SteamOS 3.8 のデスクトップ対応は「ベータ」扱いが継続。正式サポートではない点に注意。
- 予約抽選の対象期間は 2026 年 4 月 27 日以前に少なくとも 1 件の購入履歴があること（新規アカウントによるリセラー対策）。

---

## 参考文献

* 一次情報: Phoronix [Steam Machine Launches, Priced $1049 To $1428 USD]
* URL: https://www.phoronix.com/news/Steam-Machine-1049
  （注: 調査時点で HTTP 403 Forbidden により本文取得不可。タイトルおよびアンカーは検索結果スニペットから確認済み）

* 一次情報: Steam Community / Steam Deck Official Announcement [Steam :: Steam Deck :: SteamOS 3.8]
* URL: https://steamcommunity.com/games/1675200/announcements/detail/697641379212298073
  （注: ページ構造の問題で本文取得不可。リリースノートの存在は確認済み）

* 参考情報: GamingOnLinux [SteamOS 3.8 is out with initial Steam Machine support, Desktop Mode upgrades, new Graphics Drivers]
* URL: https://www.gamingonlinux.com/2026/06/steamos-3-8-is-out-with-initial-steam-machine-support-desktop-mode-upgrades-new-graphics-drivers/

* 参考情報: Steam Deck HQ [SteamOS 3.8 Has Been Released With New Kernel, Graphics Driver and Initial Steam Machine Support]
* URL: https://steamdeckhq.com/news/steamoss-3-8-has-been-released-with-new-kernel-graphics-driver-and-initial-steam-machine-support/

* 参考情報: Lunar Computer [SteamOS 3.8 Reaches Stable With Linux 6.16, KDE Plasma 6.4 and Wayland by Default]
* URL: https://lunar.computer/steamos-3-8-reaches-stable-with-linux-6-16-kde-20260618

* 参考情報: VideoCardz [Steam Machine with SteamOS announced, features six-core Zen4 CPU, RDNA3 GPU with 28CUs]
* URL: https://videocardz.com/newz/steam-machine-with-steamos-announced-features-six-core-zen4-cpu-rdna3-gpu-with-28cus

* 参考情報: Steam Deck HQ [Valve Gives The Green Light to Install SteamOS On Desktops To Create Our Own Steam Machines]
* URL: https://steamdeckhq.com/news/valve-gives-green-light-to-install-steamos-on-desktop/

* 参考情報: The Sixth Axis [You can now install SteamOS 3.8 on your standard gaming PC (with AMD GPU)]
* URL: https://www.thesixthaxis.com/2026/06/22/you-can-now-install-steamos-3-8-on-your-standard-gaming-pc-with-amd-gpu/

* 参考情報: Notebookcheck [Steam Machine: Fans warn Valve about a botched launch – and it's not about the price]
* URL: https://www.notebookcheck.net/Steam-Machine-Fans-warn-Valve-about-a-botched-launch-and-it-s-not-about-the-price.1325649.0.html

* 参考情報: PC Gamer [Steam Machine reservations – sign up before June 25]
* URL: https://www.pcgamer.com/hardware/gaming-pcs/steam-machine-reservations/

* 参考情報: Tom's Hardware [Valve engineers talk Steam Machine, pricing, and the benefits of massive heatsinks]
* URL: https://www.tomshardware.com/video-games/console-gaming/valve-engineers-talk-steam-machine-pricing-and-the-benefits-of-massive-heatsinks-explain-why-valve-hardware-needs-to-be-a-self-sustained-program

* 参考情報: Notebookcheck [The Steam Machine was originally planned at around $750]
* URL: https://www.notebookcheck.net/The-Steam-Machine-was-originally-planned-at-around-750-but-Valve-says-it-saw-a-price-increase-similar-to-the-Steam-Deck.1326727.0.html

* 参考情報: Blog DesdeLinux [SteamOS 3.8.0: Wayland, Plasma 6.4 and support for Legion Go 2 / ROG Ally]
* URL: https://blog.desdelinux.net/en/SteamOS-3.8.0-release-news-Wayland-Plasma-LAVD-third-party-consoles/
