# 2026年6月23日 Linux/オープンソース動向分析：ゼロコピーから自作ゲーム機まで、「コピーをやめる」最適化と「自分で作る」自由が交差した一日

## 今朝までのハイライト

昨日から今朝にかけて、Linux とオープンソースの世界は珍しく「ハードウェアの祭り」と「足元の地味な土台づくり」が同時に走った一日だった。口火を切ったのは Valve が正式価格を公表した新型 Steam Machine。512GB モデルで $1,049、最上位構成で $1,428 という値付けと、同時に解禁された SteamOS 3.8 のデスクトップ PC 対応が、ゲーマーと Linux コミュニティの双方を揺さぶった。続いて Broadcom が VMware ゲストとハイパーバイザー間の「中間コピーを消す」ゼロコピードライバをカーネルに提案し、KDE Plasma 6.7.1 が GPU クラッシュとデッドキーの積年のバグを潰した。さらに DisplayLink ドックを AI 支援で逆アセンブルしたクリーンルーム Rust ドライバ「Vino」が登場し、最後は GCC 17 が早くも C++29 の実験的フラグを取り込んだ。本稿はこの5本を、谷構造の打順——掴みの強トピックから、土台の話を挟み、最後にコンパイラの「未来への布石」で締める——で読み解く。通底するのは、「コピーをやめる」性能最適化と、「自分で作る」自由をめぐる二つの軸である。

---

## 1. Valve、新型 Steam Machine を正式発売（$1,049〜$1,428）— SteamOS 3.8 がデスクトップを解放した日

2026年6月22日（月）、Valve は新型 Steam Machine の正式価格と発売日を発表した。512GB モデルが $1,049、Steam Controller を同梱した 2TB の最上位構成が $1,428、発売日は6月30日。2013年に名前だけが先行し、2015年に各社モデルが出ては7ヶ月で50万台を切り、2018年にストアフロントからリンクが消えて事実上撤退した——あの「Steam Machine」が、Steam Deck の成功を土台に約8年ぶりに本気で帰ってきた格好だ。お姉さん的に言えば「一度コケた企画が、今度は地力をつけて出戻ってきた」という、なかなか胸熱な復活劇である。

### ハードウェア仕様と「Steam Deck 比6倍」の中身

新型 Steam Machine は AMD のセミカスタム APU を搭載する。CPU は Zen 4 アーキテクチャの6コア/12スレッドで最大4.8GHz、TDP 30W。GPU は RDNA 3 で28コンピュートユニット、2.45GHz、TDP 110W。メモリは 16GB DDR5 に加え、8GB の GDDR6 VRAM を独立して積んでいる点が Steam Deck との決定的な違いだ。Steam Deck は統合メモリ構成だったが、新型は専用 VRAM を持つことで、ディスクリート GPU 寄りのメモリ管理ができる。ストレージは NVMe SSD の 512GB または 2TB、ネットワークは Wi-Fi 6E と Bluetooth 5.3 に対応する。Valve はこの構成で Steam Deck 比約6倍の処理性能をうたい、FSR（FidelityFX Super Resolution）併用で 4K 60fps のゲームプレイが可能だとしている。ただしこの「6倍」は Valve の自己申告値であり、独立した第三者ベンチマークは調査時点では未取得である点は正直に書いておきたい。

価格構成を整理すると次のようになる。

| 構成 | 価格（USD） |
|------|------------|
| 512GB（本体のみ） | $1,049 |
| 512GB + Steam Controller | $1,128 |
| 2TB（本体のみ） | $1,349 |
| 2TB + Steam Controller | $1,428 |

### なぜ価格が上がったのか — 当初目標 $750 からの乖離

この価格を語るうえで外せないのが、当初の目標価格である。Valve のエンジニア Pierre-Loup Griffais と Yazan Aldehayyat は、当初目指していたのが約 $750 だったことを認めたうえで、AI 産業による DRAM・NAND フラッシュ需要の急騰が部品コストを押し上げたと説明した。$750 から $1,049 は40%超の上昇で、しかもこれは Steam Deck 発売時にも経験した構造的問題の再来だという。つまり「Valve が強欲になった」のではなく、メモリ・ストレージ市場全体が AI バブルの煽りを受けてゲーム機の原価を直撃した、という業界横断の事情がここにある。価格差を表にすると、目標との乖離の大きさがよくわかる。

| 項目 | 金額（USD） | 目標比 |
|------|------------|--------|
| 当初目標価格 | 約 $750 | 基準 |
| 実際の最安構成（512GB） | $1,049 | +約40% |
| 最上位構成（2TB + Controller） | $1,428 | +約90% |

Reddit では「$1,000 を超えるなら買わない」という声が多数を占め、関連スレッドは10,000アップボート・2,000コメントを超えた。Screen Rant は「Steam Machine の価格リークがゲーマーを震え上がらせた」と報じ、SlashGear は「価格だけが問題ではない」と指摘している。供給面でも懸念は大きい。Valve は予約受付を6月25日10:00 AM PT に締め切り、ランダム抽選で購入権を付与する方式を採る。Steam Controller で2027年まで配送遅延が生じた前例があるため、「また同じことが起きる」という不安がコミュニティに広がっている。なお抽選対象は、2026年4月27日以前に少なくとも1件の購入履歴があるアカウントに限られ、新規アカウントによるリセラー対策が講じられている。販売地域も北米・英国・EU・オーストラリア・日本・台湾・香港に限定され、韓国を含む多くの地域では未発売だ。

### SteamOS 3.8 — 本当の主役はこちらかもしれない

ハードウェアの値段に注目が集まったが、技術的にはむしろ同時リリースの SteamOS 3.8（安定版バージョン3.8.10）の方が射程が長い。Linux カーネルを6.16へ引き上げ、Arch Linux ベースを更新。デスクトップ環境の KDE Plasma を 6.2.5 から 6.4.3 へ一気に上げ、Wayland をデフォルトセッションに採用した（X11 も選択可能）。Wayland 移行によって、外部ディスプレイへの HDR、モニターごとの可変リフレッシュレート（VRR）、モニターごとに独立したスケールファクター、回転ディスプレイの改善描画が有効になった。

そして玄人受けする目玉が LAVD（Latency-Aware Virtual Deadline）CPU スケジューラの統合だ。これによりハンドヘルドコントローラーの入力遅延が、従来の5〜8msから100〜500マイクロ秒へと、実に10倍以上短縮された。`steamosctl set-cpu-scheduler lavd` コマンドで手動有効化できる。ミリ秒からマイクロ秒へという桁の違いを表で見ると、その劇的さがわかる。

| 項目 | 従来 | SteamOS 3.8（LAVD） | 改善率 |
|------|------|---------------------|--------|
| コントローラー入力遅延 | 5〜8ms | 100〜500μs | 約10倍以上 |
| KDE Plasma | 6.2.5 | 6.4.3 | — |
| Linux カーネル | （旧） | 6.16 | — |

ただしこの入力遅延の数値は主にハンドヘルドでの計測値であり、デスクトップでの効果は未確認である点に注意したい。GPU 周りでは AMD Radeon ドライバを更新し、ディスクリート GPU プラットフォームのビデオメモリ管理を大幅改善、新型 AMD ハードウェアのシームレスブートも修正された。

最大のニュースは、SteamOS 3.8 がデスクトップ PC への一般インストールを解禁したことだ。Griffais は「AMD GPU を搭載したデスクトップへのインストールについて、自信を持って推奨できる水準に達した」と述べた。とはいえ正式サポートではなく「ベータ」扱いの継続である。AMD GPU は正式対応（ベータ）、Intel GPU は互換性改善が進行中、NVIDIA GPU は未対応で2026年中の対応も不確実、デュアルブートも現時点では未対応——という条件付きだ。「Powered by SteamOS」の正式認定デバイスは Steam Deck、Steam Machine、Lenovo Legion Go S の3機種のみ。サードパーティ機では OneXPlayer X1 にコントローラーサポート、Lenovo Legion Go 2 にコントローラー・ファームウェア更新、ASUS ROG Xbox Ally に TDP 制御・スピーカーオーディオが追加された。

### 分析：二つの賭けが同じ筐体に同居している

この一件は、実は性格の異なる二つの賭けが一つの発表に同居している。ひとつは「$1,049 のゲーム機が売れるか」というハードウェアの賭け。これはメモリ高騰という逆風と抽選供給という不透明さを抱え、コミュニティの反応も辛い。もうひとつは「SteamOS がデスクトップ Linux のゲーム基盤として一般家庭に降りていけるか」というソフトウェアの賭けで、こちらは概ね好評だ。AMD GPU を持つ既存 PC ユーザーは、コストゼロで「自作 Steam Machine」を試せる。Valve のビジネスモデルは結局 Steam ストアの売上最大化にあるから、ハードが多少苦戦しても、SteamOS が広く回ればプラットフォームとしては勝ち筋が残る。2015年の失敗が SteamOS の完成度と Proton 互換性で繰り返されないか——その評価はまだ分かれているが、少なくとも「OS を解放してエコシステムを広げる」という今回の打ち手は、8年前にはなかった成熟の証だと言える。

**参考文献**

* 一次情報:
  * Phoronix「Steam Machine Launches, Priced $1049 To $1428 USD」: https://www.phoronix.com/news/Steam-Machine-1049
  * Steam Community / Steam Deck Official Announcement「Steam :: Steam Deck :: SteamOS 3.8」: https://steamcommunity.com/games/1675200/announcements/detail/697641379212298073
* 参考情報:
  * GamingOnLinux「SteamOS 3.8 is out with initial Steam Machine support, Desktop Mode upgrades, new Graphics Drivers」: https://www.gamingonlinux.com/2026/06/steamos-3-8-is-out-with-initial-steam-machine-support-desktop-mode-upgrades-new-graphics-drivers/
  * Steam Deck HQ「SteamOS 3.8 Has Been Released With New Kernel, Graphics Driver and Initial Steam Machine Support」: https://steamdeckhq.com/news/steamoss-3-8-has-been-released-with-new-kernel-graphics-driver-and-initial-steam-machine-support/
  * Lunar Computer「SteamOS 3.8 Reaches Stable With Linux 6.16, KDE Plasma 6.4 and Wayland by Default」: https://lunar.computer/steamos-3-8-reaches-stable-with-linux-6-16-kde-20260618
  * VideoCardz「Steam Machine with SteamOS announced, features six-core Zen4 CPU, RDNA3 GPU with 28CUs」: https://videocardz.com/newz/steam-machine-with-steamos-announced-features-six-core-zen4-cpu-rdna3-gpu-with-28cus
  * Notebookcheck「The Steam Machine was originally planned at around $750」: https://www.notebookcheck.net/The-Steam-Machine-was-originally-planned-at-around-750-but-Valve-says-it-saw-a-price-increase-similar-to-the-Steam-Deck.1326727.0.html
  * Tom's Hardware「Valve engineers talk Steam Machine, pricing, and the benefits of massive heatsinks」: https://www.tomshardware.com/video-games/console-gaming/valve-engineers-talk-steam-machine-pricing-and-the-benefits-of-massive-heatsinks-explain-why-valve-hardware-needs-to-be-a-self-sustained-program
  * PC Gamer「Steam Machine reservations – sign up before June 25」: https://www.pcgamer.com/hardware/gaming-pcs/steam-machine-reservations/

---

## 2. Broadcom、VMware の「中間コピーを消す」ゼロコピードライバ vmw_zerocopy_driver をカーネルに提案

2026年6月20日、Broadcom のエンジニア Rishi Chhibber が Linux カーネルメーリングリスト（LKML）に、新しい misc ドライバ「vmw_zerocopy_driver」のパッチセットを投稿した。テーマは仮想化環境における「ゼロコピー」——つまり、ゲスト VM とハイパーバイザーの間でデータを渡すときに発生していた「中間コピー」を消し去る話だ。地味に聞こえるかもしれないが、データセンターで Linux ゲストを回している運用者にとっては、CPU 使用率とレイテンシーに直結する実利的な改善になりうる。

### 仕組み：バッファをピン留めし、物理ページ番号のハンドルを渡す

通常、ゲスト VM がハイパーバイザーへデータを渡すとき、ゲスト側バッファからハイパーバイザー側バッファへ内容を memcpy する中間コピーが発生する。データが大きいほど、このコピーが CPU 時間とレイテンシーを食う。vmw_zerocopy_driver はこの中間コピーを回避する。具体的な動作はこうだ。まず、ゲストのユーザー空間アプリケーションが共有したいバッファをドライバに登録する。次にドライバが、そのバッファに対応するゲスト物理ページを OS の標準インターフェース経由でピン留め（pin）し、スワップアウトされないように固定する。ピン留めされた物理ページ番号（PPN: Physical Page Numbers）のリストが生成され、そのリストを指すハンドルが VMCI（Virtual Machine Communication Interface）データグラムインターフェースを通じてハイパーバイザー側のピアに渡される。ハイパーバイザーはこのハンドルを使って物理ページに直接アクセスし、コピーなしでデータを読み書きする。アプリが大きなバッファを扱っても CPU コピーが不要になるため、レイテンシー短縮とスループット向上が見込まれる。

このドライバは `drivers/misc/` 配下に新設される予定で、Kconfig オプション `VMW_ZC` で有効化する。ただしこの Kconfig 名は検索スニペット由来でパッチ本文が未確認のため、「未確認」として扱う。Phoronix の記事は403 Forbidden、lore.kernel.org のパッチ本文も Anubis Bot 制限で直接取得できず、パッチの行数やファイル構成は未取得である。この点は正直に明記しておきたい。

### VMCI の系譜と、すでにある性能データ

VMCI は VMware が開発した高速 VM 間通信インターフェースで、ESX/ESXi 4.0 から搭載されてきた。ゲストネットワークスタックを経由せず、VM 同士またはゲストとハイパーバイザー間で通信できるのが特徴で、PCI デバイスとしてゲスト内に見え、既存の TCP/IP スタックとは独立した経路を提供する。Linux への統合は早く、VMCI ドライバ（vmw_vmci.ko）と vsock の VMCI トランスポート（vmw_vsock_vmci_transport.ko）が Linux 3.9（2013年3月）でアップストリームに入っている。VMware のドキュメントによれば、4KB サイズのソケットで最大29Gbps のスループットを達成しており、同条件の TCP/IP ソケットと比べて3倍以上の速度だ。VMCI ソケットの性能スイートスポットはメッセージサイズ4KB〜64KB の範囲とされる。ただしこの数値は vSphere 4 世代由来であり、現行 ESXi 8.x / 9.x での最新数値は未取得である。

Broadcom の Linux inbox ドライバがどう段階的にアップストリーム入りしてきたかを整理すると、vmw_zerocopy_driver がこの系譜の最新の一手であることがよくわかる。

| ドライバ名 | 採用カーネルバージョン | 採用時期 |
|-----------|----------------------|---------|
| vmxnet3 | 2.6.32 | 2009年10月 |
| vmw_pvscsi | 2.6.33 | 2009年12月 |
| vmw_balloon | 2.6.34 | 2010年4月 |
| vmwgfx | 3.2 | 2011年9月 |
| vmw_vmci | 3.9 | 2013年3月 |
| vmw_vsock | 3.9 | 2013年3月 |
| vmw_zerocopy_driver | 未定（提案中） | 2026年6月提案 |

既存の vmw_vmci と vmw_vsock が通信プロトコルレイヤーを担うのに対し、vmw_zerocopy_driver はゼロコピーのバッファ共有メカニズムに特化する。なお既存の vsock には Linux 6.7 で MSG_ZEROCOPY フラグのサポート（virtio トランスポート対応）が追加されているが、これは vsock 送信パスのゼロコピー最適化であり、今回の VMCI データグラムを使ったバッファ共有とはアプローチが異なる。vmw_vmci（既存の VMCI コア）と vmw_zerocopy_driver（新提案の専用ドライバ）は別物である点は混同注意だ。

### 分析：買収後も続くアップストリーム貢献と、ゼロコピーの潮流

Broadcom は2023年11月に VMware を約690億ドルで買収した。買収後のライセンス・価格変更が業界でしばしば批判される一方、こうしたカーネルレベルの最適化提案は、Broadcom がオープンソースコミュニティへの継続的な貢献を続けていることを示す。VMware は伝統的に、ディストリビューションがカーネルを更新するたびに自動で最新ドライバを取り込めるよう、mainline へのアップストリームを基本戦略にしてきた。これにより個別コンパイルや手動インストールが不要になる。vmw_zerocopy_driver も最終的にこの方針に沿うとみられるが、2026年6月時点ではアップストリーム受け入れが決まったわけではなく、コミュニティレビュー中の段階だ。どのカーネルバージョンに入るか、そもそもマージされるかも未定である。

興味深いのは、これが Linux カーネル全体の「ゼロコピー潮流」の一部だということだ。ネットワーク層の MSG_ZEROCOPY フラグ（TCP/UDP/VSOCK 対応）、io_uring の zerocopy send、virtio/vsock への MSG_ZEROCOPY サポート（6.7マージ）——さまざまなレイヤーで「コピーをやめる」最適化が進む。vmw_zerocopy_driver は、その中でも「ゲストとハイパーバイザーの間」という仮想化固有の経路に特化した実装だ。データベース、AI 推論、高スループットメッセージングのように、ホスト側リソースと大量データをやりとりするワークロードでは効果が顕著になりうる。冒頭で触れた「コピーをやめる」という軸が、Steam Machine の VRAM 管理とはまったく別の文脈で、ここにも現れている。

**参考文献**

* 一次情報:
  * Phoronix「Broadcom Working On VMware Zero-Copy Buffer Sharing Between VMs And Hypervisor」: https://www.phoronix.com/news/VMware-Zero-Copy-Sharing-Linux
  * Broadcom Knowledge Base「Linux VMCI driver features and bug fixes」: https://knowledge.broadcom.com/external/article/313775/linux-vmci-driver-features-and-bug-fixes.html
  * Broadcom Knowledge Base「Linux vsock (for VMCI based transport) driver features and bug fixes」: https://knowledge.broadcom.com/external/article/313782/linux-vsock-for-vmci-based-transport-dri.html
  * Broadcom Knowledge Base「VMware support for Linux inbox VMware drivers」: https://knowledge.broadcom.com/external/article/306577/vmware-support-for-linux-inbox-vmware-dr.html
* 参考情報:
  * LWN.net「VMCI for Linux」: https://lwn.net/Articles/501673/
  * Phoronix「VirtIO VSOCK MSG_ZEROCOPY To Begin Landing For Linux 6.7: More Performance」: https://www.phoronix.com/news/VirtIO-Vsock-MSG-Zerocopy
  * LWN.net「vsock: MSG_ZEROCOPY flag support」: https://lwn.net/Articles/922350/
  * Linux Kernel Documentation「MSG_ZEROCOPY」: https://docs.kernel.org/networking/msg_zerocopy.html
  * lore.kernel.org「PATCH 0/8 VMCI: dma dg: Add support for DMA datagrams」: https://lore.kernel.org/lkml/YuRaCCN9MqE5OjXH@dev-arch.thelio-3990X/t/

---

## 3. KDE Plasma 6.7.1 リリース — GPU クラッシュとデッドキー、積年のバグを一網打尽

谷構造の底にあたる3本目は、KDE Plasma 6.7.1 のメンテナンスリリースだ。派手な新機能はない。けれども「派手な新機能がないこと」こそが、デスクトップ Linux ユーザーにとっては何よりありがたい——日々の安定こそが基盤だからだ。お姉さんとしては、こういう地道な点リリースをきちんと取り上げたい。Plasma 6.7.1 は2026年6月23日（月）に KDE コミュニティが公式リリースしたバグフィックス版で、6月16日に公開された Plasma 6.7.0 からちょうど1週間後のタイミング。公式アナウンスでも「a week's worth of new translations and fixes」と表現されている。次の点リリース 6.7.2 は6月30日に予定されている。

### KWin が修正の主役 — GPU クラッシュの解きほぐし

本リリースで最も修正件数が多かったのは KWin（KDE のウィンドウマネージャー兼コンポジタ）だ。9to5Linux や Linuxiac、Phoronix も「KWin がすべての修正を受け持った」という構図で報じている。中心はグラフィックスパイプライン周りだ。まず、Nvidia および AMD GPU において、壊れた（broken）カラーパイプラインをデフォルトで無効化する修正が入った。この問題は、フルスクリーンゲームやハードウェアアクセラレーションの動画プレイヤーを起動する際に、デスクトップが画面のガンマ値を巡って競合状態に陥ることで発生していた。開発チームは数週間をかけて、EGL_EXT_device_query チェックと KWin コンポーネント全体にまたがるスワップチェーンのバッファインポート処理を解きほぐしたという。「直す」のではなく「いったん無効化して安全側に倒す」という対処なので、カラーパイプラインの正式対応は将来のリリースへ持ち越される可能性がある。

次に Vulkan スワップチェーンのバッファインポート修正だ。Vulkan スワップチェーンがバッファを正しくインポートできずにフレームを落とすバグ（バグ番号 #521727）が直された。マルチ GPU 構成では外部専用テクスチャ処理が正しく動くよう改善され、スワップチェーンのバッファインポートがフレームドロップなく行われるようになった。さらにスクリーンキャスト（画面録画・共有）時のクラッシュも修正され、ダイレクトスキャンアウト動作と DRM バックエンドのハンドリングも見直された。具体的にはスキャンアウトバッファインポート時のレンダリングデバイス確認の追加、addFB2 フォールバック問題、virtio ドライバー名修正が含まれる。OpenGL ES 向けには、システムベル用・色覚異常補正用のシェーダーコード修正と、ワークスペース破棄時のコンポジティング停止処理の改善が入った。

### デッドキーハンドラーの書き直し — 非英語ユーザーへの福音

非英語キーボードレイアウトのユーザーにとって深刻だった問題も抜本対応された。デッドキー——アクセント付き文字（é, ü, ñ など）を入力するときに使う「先押しキー」——のハンドラーが書き直され、以下が解決した。ダイアクリティクス（発音区別符号）オーバーレイが入力を凍結させることがあった問題、キーリピートが停止するケース、入力を閉じる際に2回閉じようとして誤動作するケース、Cyrillic（キリル文字）や Greek（ギリシャ文字）など外国語レイアウトでのキーリピート停止。仮想キーボードが有効な状態でもアクセント付き文字の入力が壊れる問題も同時に直され、compose キーの動作改善も含まれた。日本語ユーザーには馴染みが薄い機能だが、欧州・キリル文字圏では日常の入力体験に直結する重要な修正だ。

### その他の修正と、親バージョン 6.7 の文脈

そのほかの修正も幅広い。Plasma Desktop では Kickoff メニューのサイドバーハイライト不具合、タスクマネージャーのバッジオーバーフロー、キーボード設定画面の「undefined」表示が直った。Plasma Workspace ではクリップボードマネージャー（Klipper）の検索フィールド初期化バグ、カレンダーで UTC+X タイムゾーンの日付ハイライトが崩れる問題、通知アプレットの回転状態表示、ワークスペースシーンのクラッシュ候補箇所の事前修正。Discover（パッケージマネージャー）では RPM-ostree 対応を強化し、バックグラウンドアップデート中の過剰なディスクスラッシングを防ぐため60秒の遅延を追加、Flatpak URL 生成も直した。NetworkManager は仮想有線デバイスのトレイアイコン、System Monitor はテーブルインデックスとカラムソート、さらにゲームパッドエミュレーションのファントム入力をデフォルト無効化、テーマ変更後のパネルずれ修正などが入った。

ベースとなった Plasma 6.7.0 は2026年6月16日リリースで、21年越しに実装された「スクリーン別仮想デスクトップ」（各モニターが独自の仮想デスクトップを持てる）、Intel i915/Xe ドライバでのハードウェアオーバーレイプレーンのデフォルト有効化、Plasma/QtQuick/QtWidgets を単一 CSS でスタイリングする「Union テーマシステム」の技術プレビューなどを導入した。そして重要なのが、Plasma 6.7 が X11 をサポートする最後のメジャーリリースに位置づけられていることだ。次の 6.8 は Wayland 専用となる予定で、これを受けて X11 固有の側面を維持・改善する「SonicDE」というフォークプロジェクトも立ち上がった（The Register 報道、2026-06-18）。なおこの 6.7 リリースは、5月に逝去した長年の KDE サポーター Eric Laffoon 氏に捧げられている。

### 分析：地味さの価値と、X11 終焉という分岐点

6.7.1 そのものはバグフィックスだが、背後には大きな分岐点がある。Plasma 6.8 での Wayland 専用化だ。SteamOS 3.8 が Wayland をデフォルト化したのと軌を一にして、KDE も X11 時代を閉じにかかっている。1本目の SteamOS、3本目の Plasma が、どちらも「Wayland への全面移行」という同じ大潮流に乗っているのは偶然ではない。一方で SonicDE フォークが生まれたことは、X11 継続の需要が一定数存在することも示す。GPU カラーパイプラインを「無効化」で対処したように、新しいグラフィックスパスへの移行は今なお摩擦を伴う。Plasma 6.7.1 の地味な修正リストは、その移行期のデスクトップ Linux が、派手さより安定を一歩ずつ積み上げている実情を映している。

**参考文献**

* 一次情報:
  * KDE Community「KDE Plasma 6.7.1, Bugfix Release for June」: https://kde.org/announcements/plasma/6/6.7.1/
  * KDE Community「Plasma 6.7.1 complete changelog」: https://kde.org/announcements/changelogs/plasma/6/6.7.0-6.7.1/
  * KDE Community「KDE Plasma 6.7 リリースアナウンス」: https://kde.org/announcements/plasma/6/6.7.0/
  * KDE Planet「KDE Plasma 6.7.1, Bugfix Release for June」: https://planet.kde.org/kde-community-2026-06-23-kde-plasma-6-7-1-bugfix-release-for-june/
  * KDE Blogs「This Week in Plasma: 6.7 is Here!」: https://blogs.kde.org/2026/06/20/this-week-in-plasma-6.7-is-here/
* 参考情報:
  * LWN.net「KDE Plasma 6.7 released」: https://lwn.net/Articles/1078160/
  * Linuxiac「KDE Plasma 6.7.1 Released with KWin and Desktop Fixes」: https://linuxiac.com/kde-plasma-6-7-1-released-with-kwin-and-desktop-fixes/
  * 9to5Linux「KDE Plasma 6.7.1 Desktop Is Out with Fixes for Kickoff, Discover, and KWin」: https://9to5linux.com/kde-plasma-6-7-1-desktop-is-out-with-fixes-for-kickoff-discover-and-kwin
  * Phoronix「KDE Plasma 6.7.1 Released With Initial Batch Of Bug Fixes」: https://www.phoronix.com/news/KDE-Plasma-6.7.1
  * LinuxCompatible「KDE Plasma 6.7.1 Fixes GPU Crashes and Dead Key Bugs You Have Been Ignoring」: https://www.linuxcompatible.org/story/kde-plasma-671-fixes-gpu-crashes-and-dead-key-bugs-you-have-been-ignoring/
  * The Register「KDE Plasma 6.7 brings the X11 era to a close」: https://www.theregister.com/os-platforms/2026/06/18/kde-plasma-67-brings-the-x11-era-to-a-close/5258247

---

## 4. クリーンルーム Rust 製 DRM ドライバ「Vino」— DisplayLink DL3 を AI コーディングで逆アセンブル開発

4本目は、いかにも2026年らしい話だ。DisplayLink の DL3 シリーズ USB ドック向けに、Rust で書かれたクリーンルームの in-kernel DRM ドライバ「Vino」が、2026年6月17日に Phoronix で公開された。開発者は Mike Lothian。注目は、これが Claude Code（Opus 4.8 モデル）を使った AI 支援開発で作られた実験的ドライバだという点だ。DisplayLink の既存アウトツリードライバ（EVDI）と独自バイナリデーモン（DisplayLink Manager）に対する、完全オープンな代替を目指す。Dell Universal Dock D6000 での動作確認済みである。

### なぜ DisplayLink ユーザーは苦しんできたのか

まず前提として、DisplayLink ドックは Linux で長年「鬼門」だった。2023年の Hacker News スレッドでは「It's 2023, and the best we have for 3 monitors is DisplayLink」という投稿に共感が集まり、挙動不安定・バイナリデーモンへの不信・カーネルアップデートによる頻繁な破損が詳細に報告されていた。技術的な根っこは二重構造にある。DisplayLink が提供する EVDI（Extensible Virtual Display Interface）はカーネルモジュールだが、アウトツリー（out-of-tree）でビルドされるためカーネルを「汚染（taint）」する。これは GitHub Issue #505 でも指摘されてきた問題だ。さらに EVDI は、動作のためにクローズドソースの「DisplayLink Manager」バイナリデーモンと常に組み合わせる必要がある。DisplayLink の公式説明（2022年サポート記事）によれば、デーモンのソースが非公開な理由は「DL3 圧縮技術等の独自 IP の保護と、Windows/macOS/Android 向けコードとの大規模な共通化」にあるという。ArchWiki も、EVDI 構造の複雑さ（SecureBoot 対応の困難さ、DKMS によるモジュール再ビルドの必要性）を解説しており、コミュニティが公式ドライバの限界を認識していたことがわかる。

混同しやすいので整理しておくと、ここでの「DRM」は Direct Rendering Manager（Linux カーネルのグラフィックスサブシステム）であって、Digital Rights Management ではない。また「DL3」は DisplayLink の USB 3.0 チップ世代（DL-3100 等）と、独自の適応型グラフィックス圧縮技術「DL3」の両方に使われる紛らわしい用語だ。

### Vino のアプローチ — デーモン依存を排除し、クリーンルームで起こし直す

Vino はこのデーモン依存を排除し、ドライバそのものをカーネルツリー内で完結させることを目標とする。「クリーンルーム」設計とは、既存の独自ソースコードを参照せず、ハードウェアの動作観測・プロトコル解析からゼロで仕様を起こし直す手法だ。元コードへのアクセスを禁じるこの手続きは、ライセンス的な正当性を主張するうえで法的に重要な意味を持つ。DisplayLink デバイスのリバースエンジニアリングの歴史は古く、2009年の 26C3（Chaos Communication Congress）でも USB to DVI のプロトコル解析が発表されていた（Echtler & Hodges 論文）。Vino はこの流れを DL3 世代（USB 3.0 接続、デュアル Full HD 対応、DL3.0 圧縮アルゴリズム搭載、HDCP 2.0 対応）に拡張したものだ。DL3000 シリーズは2011年発表のチップ世代で、DL-3100/DL-3500/DL-3900/DL-3950 などの型番があり、Gigabit Ethernet・5.1ch 音声も統合した複合チップだ。Synaptics が2020年7月に DisplayLink を3億500万ドル（総評価額4億700万ドル）で買収して以降もこのアーキテクチャは継続使用され、Dell D6000 はその代表的な汎用ドックとして広く普及している。記事公開時点で Vino は実験段階（experimental）と明示されており、mainline への取り込みはまだだ。Vino の GitHub 公開先は今回の調査では直接 URL を特定できなかった。

### AI コーディングと、Rust DRM の大潮流

Phoronix が特筆したのは、このドライバが部分的に Claude Code の Opus 4.8 モデルを使って開発された点だ。カーネルドライバ開発のような低レイヤーでも AI を実装に活用した事例として注目を集めている。ただし「Opus 4.8」というモデル名は検索スニペット経由の情報であり、Phoronix 記事が403で直接取得できなかったため、厳密な確認は難しい(時期的には妥当な範囲)。同時期には類似の AI 支援 Rust 開発が相次いでいる。2026年6月11日には Jos Dehaes が「yserver」（MIT ライセンスの X11 サーバー Rust 実装）をリリースし、Claude Code 使用を明示（リポジトリに CLAUDE.md と AGENTS.md を同梱）、AMD/Intel/NVIDIA/Snapdragon/Apple M1・M2（Asahi Linux）で動作確認済みと報告した。さらに Anthropic 自身が Claude Opus 4.6 を用いて2万ドルの API コストをかけて C コンパイラを Rust で構築した事例（Linux 6.9 カーネルをビルド可能）も2026年前半に公開されており、AI による Rust システムソフトウェア開発が現実的フェーズに入ったことを示す。

Vino の登場は、DRM サブシステム全体の Rust 移行という大きな文脈の中にある。2025年12月の Linux Maintainers Summit（東京）で、DRM メンテナ Dave Airlie は「DRM プロジェクトは約1年以内に Rust を必須化し、新規ドライバで C 言語を禁止する」と表明した。同席した stable kernel メンテナ Greg Kroah-Hartman もこれを支持し、Rust 製ドライバが客観的に C 製より安全であるというデータが蓄積していると述べた。この方針を受け、Linux 7.1 には Rust DRM インフラの大幅拡充——DMA コヒーレント API の Rust 抽象化、GPU buddy アロケータの Rust 実装、DRM 共有メモリ GEM ヘルパーの Rust 抽象化——が含まれた。Collabora・Arm・Google による CSF ベース ARM Mali 向け Rust ドライバ「Tyr」（Panthor の Rust 版、ユーザー空間 API 互換予定）や、NVIDIA の Nova ドライバ（Rust による GSP ベースドライバ）と並んで、エコシステムが広がっている。論拠として、過去20年のカーネル脆弱性統計では15.9%が Rust の型システムで設計上対応可能なメモリ安全性問題だったことが知られている。

### 分析：「自分で作る」自由の最前線

Vino が象徴するのは、「自分で作る」自由の到達点だ。クローズドなバイナリデーモンに縛られてきたユーザーが、クリーンルーム手法と AI 支援で、カーネルに溶け込むオープンな代替を起こせるようになった。1本目の SteamOS デスクトップ解禁が「既存 PC を自作 Steam Machine にする」自由だとすれば、Vino は「動かないハードを自分でオープンに動かす」自由だ。しかも Rust という安全な言語と、Claude Code という AI 支援が、かつて専門家集団にしかできなかったドライバ開発の敷居を下げている。もちろん実験段階で、mainline 入りも不確実だ。だが Dave Airlie の「1年以内に Rust 必須化」という宣言が現実なら、Vino のような個人発のクリーンルーム Rust ドライバは、これから増えていくジャンルの先駆けになるかもしれない。

**参考文献**

* 一次情報:
  * Phoronix「Experimental, Reverse-Engineered & AI Assisted Rust Driver Targets Modern DisplayLink Hardware」: https://www.phoronix.com/news/Experimental-Vino-DRM-Driver
  * DisplayLink Support「Why has DisplayLink not released source code for the Linux DisplayLink Manager?」: https://support.displaylink.com/knowledgebase/articles/1104056-why-has-displaylink-not-released-source-code-for-t
  * GitHub「DisplayLink/evdi — Extensible Virtual Display Interface」: https://github.com/DisplayLink/evdi
  * Phoronix「A Lot Of Rust Graphics Driver Changes For Linux 7.1, NVIDIA Nova Driver Additions」: https://www.phoronix.com/news/Rust-DRM-For-Linux-7.1
  * Phoronix「YSERVER: Modern X11 Server Written In Rust With The Help Of Claude Code」: https://www.phoronix.com/news/YSERVER-Rust-X11-Server
  * GitHub「anthropics/claudes-c-compiler — Claude Opus wrote a dependency-free C compiler in Rust」: https://github.com/anthropics/claudes-c-compiler
  * Kernel Recipes 2025「A Rusty Odyssey: A Timeline of Rust in the DRM subsystem」: https://kernel-recipes.org/en/2025/schedule/a-rusty-odyssey-a-timeline-of-rust-in-the-drm-subsystem/
* 参考情報:
  * blog.desdelinux.net「Rust is here to stay: the experimental phase in the Linux Kernel has ended」: https://blog.desdelinux.net/en/linux-kernel-rust-oficial-android-16-drivers-drm-debate/
  * Collabora「Introducing Tyr, a new Rust DRM driver」: https://www.collabora.com/news-and-blog/news-and-events/introducing-tyr-a-new-rust-drm-driver.html
  * Wikipedia「DisplayLink」: https://en.wikipedia.org/wiki/DisplayLink
  * ArchWiki「DisplayLink」: https://wiki.archlinux.org/title/DisplayLink
  * GitHub Issue「kernel: evdi: loading out-of-tree module taints kernel #505」: https://github.com/DisplayLink/evdi/issues/505
  * Hacker News「Do you know what sucks? DisplayLink. 2023 discussion」: https://news.ycombinator.com/item?id=36691347
  * media.ccc.de「26C3: Reverse-Engineering DisplayLink devices (2009, Echtler & Hodges)」: https://media.ccc.de/v/26c3-3353-de-reverse-engineering_displaylink_devices

---

## 5. GCC 17 が C++29 の実験的インフラを取り込んだ — `-std=c++29` フラグが使えるようになった

締めの強トピックは、コンパイラの「未来への布石」だ。2026年6月16日、Red Hat のコンパイラエンジニア Jakub Jelinek によるコミット（SHA: `0c5c6249a2e9a75d2e7d1c6c434487c8dc077130`）が、GCC の Git 開発ブランチ（GCC 17系）に取り込まれた。これにより、2029年頃のリリースが見込まれる C++29 規格を対象とするフラグ `-std=c++29`、`-std=gnu++29`、およびエイリアスの `-std=c++2d`、`-std=gnu++2d` が使えるようになった。重要なのは、これが C++29 機能そのものの実装ではなく、GCC が C++29 をサポートするための土台（インフラ）の整備だという点だ。お姉さん的に言えば「家を建てる前に、まず地縄を張って基礎の型枠を組んだ」段階である。

### コミットの中身 — 13ファイル、784行追加

このコミットは13ファイルにわたり、合計784行の追加・25行の削除というスケールだった。レビュアーは Jason Merrill。主要コンポーネントを見ていこう。コンパイラ本体（gcc/c-family/）では、`c-common.h` に `cxx29` を `cxx_dialect` 列挙型に追加、`c-opts.cc` に `set_std_cxx29()` 関数を新規実装（23行追加）、`c.opt` にオプションエントリを追加して `-std=c++29` と `-std=gnu++29` を公式に受理するようにした。ドキュメントでは `gcc/doc/invoke.texi` にフラグ説明を追記し、`gcc/doc/cpp.texi` の `__cplusplus` マクロ説明を更新。DWARF 出力（`gcc/dwarf2out.cc`）に C++29 言語識別子の処理を追加し、デバッグ情報生成側も C++29 を認識するようになった。プリプロセッサライブラリ（libcpp/）では `cpplib.h` に `CLK_GNUCXX29` と `CLK_CXX29` の言語列挙値を追加、`init.cc` でデフォルト値と `__cplusplus` マクロ値を更新した。テストスイートでは `gcc/testsuite/g++.dg/cpp29/` ディレクトリが新設され、`cplusplus.C`（`__cplusplus` の値検証）と `feat-cxx29.C`（機能テスト）が追加された。

### `__cplusplus` マクロ値の変更 — C++26 完成の証

このコミットには、地味だが象徴的な変更が含まれている。`__cplusplus` マクロ値の更新だ。

| 規格 | 旧値（変更前） | 新値（変更後） |
|------|--------------|--------------|
| C++26 | `202400L` | `202603L` |
| C++29 | （未定義） | `202700L`（仮設定） |

C++26 の値が `202400L` から `202603L` に変わったのは、2026年3月のロンドン・クロイドン会議で WG21 が C++26 の技術作業を完了（投票結果：賛成114・反対12・棄権3）し、公式な年月が確定したためだ。`202603L` の「2603」は2026年3月を指す。一方、C++29 の `202700L` は仮設定値で、最終規格の確定に伴い将来変更される可能性がある。GCC 公式サイトも「ISO C++29標準はまだ進化中であり、最終標準を反映しない実装との後方互換性は保証しない」と明記している。

GCC が規格の年号ではなくアルファベット末尾の仮称フラグを慣例的に使う点も押さえておきたい。`-std=c++2d` は「シー・プラス・プラス・ツーディー」と読み、「2020年代末（2d = twenty-d）」を指す仮称だ。歴史を表で振り返ると、規格完成のはるか前からフラグだけ先行する慣例が見える。

| GCC仮称 | 正式フラグ | 対応規格 |
|---------|-----------|---------|
| `-std=c++2a` | `-std=c++20` | C++20（2020年） |
| `-std=c++2b` | `-std=c++23` | C++23（2024年刊行） |
| `-std=c++2c` | `-std=c++26` | C++26（2026年3月完成） |
| `-std=c++2d` | `-std=c++29` | C++29（2029年予定） |

### Brno 会議との連動と、GCC 17 のスケジュール

このコミットが6月16日に入ったのは、ISO C++ 委員会（WG21）がチェコ・ブルノのメンデル大学で開いた6日間の会議（2026年6月）の直後だからだ。Brno 会議は C++29 サイクル最初の実質的な機能追加会議で、約200名（オンサイト55%・オンライン45%）が28カ国から参加した。会議では C++29 に向けて、P3596R3（未定義動作カタログ、全 UB を網羅文書化する Annex）、P3097R3（仮想関数のコントラクト、C++26 のコントラクトを仮想関数に拡張）、P3668R4（後置インクリメント/デクリメントの `=default`）、P2287R6（基底クラスの指示付き初期化子、派生クラスでの `.a=1, .b=2` 構文許容）、P3091（マップの lookup メソッド、Python 的な `.lookup(key)` で `std::optional` 返却）などが採択・前進した。SG23 のメモリ安全性「Profiles」仕様の策定も進行中だ。Jelinek 自身がコミットメッセージで「this early C++29 work follows the recent C++ committee meeting in Brno」と述べており、委員会の活動開始を受けて GCC が即座にインフラ準備を進めた形だ。

GCC 17 自体の状況も確認しておこう。GCC 17 は GCC 16（2026年4月30日リリース）の後継で、現在 Stage 1（2026年4月23日開始）の開発中だ。Stage 3 は2026年11月16日、Stage 4 は2027年1月18日に移行予定で、最終リリースは2027年春ごろが見込まれる。GCC 15 が2025年4月25日リリースだったように、ほぼ1年サイクルでメジャーバージョンが刷新されてきた。C++29 規格は2029年頃完成予定なので、GCC 17〜GCC 19 程度の複数リリースにまたがって C++29 機能が段階的に実装されていくスケジュール感になる。

### 分析：「フラグが増えた」以上の意味と、未来への前借り

`-std=c++29` が使えるようになっても、C++29 の新機能が今すぐ使えるわけではない。指定してビルドすると、現時点では C++26 とほぼ同等の動作をし、ただ `__cplusplus` が `202700L` を返すだけだ。これは「準備開始宣言」に近い。だが意味は小さくない。GCC が C++29 機能を実装する際にどの言語バージョンモードで動くかを識別できるようになり、Brno 会議以降に採択される提案を順次実装していく土台が整った。先端的な C++ ユーザーは、このモードで最新提案をトライアルできる実験場を手にする。GCC と Clang（LLVM）は新規格インフラを競い合うように実装してきた歴史があり、GCC 8 が2017年に C++20 の `c++2a` フラグを追加したように、規格完成の5〜7年前からフラグが先行するのは珍しくない。今回 GCC 17 が先手を打ったことで、Clang も追随する可能性が高い。

この5本目は、レポート全体を貫くもう一つの軸——「未来への前借り」——を体現している。Steam Machine が居間ゲーミングの未来に賭け、vmw_zerocopy_driver が仮想化 I/O の未来を最適化し、Plasma が X11 から Wayland へ移行し、Vino が AI 時代のドライバ開発を先取りした。そして GCC 17 は、まだ存在しない2029年の規格に、2026年のうちに足場を組んだ。どれも「いま完成しているもの」ではなく「これから来るもの」への布石だ。オープンソースの強みは、こうして未来を少しずつ前借りしながら、コミュニティ全体で土台を共有していけるところにある。

**参考文献**

* 一次情報:
  * Phoronix「GCC 17 Lands Initial Infrastructure For C++29」: https://www.phoronix.com/news/GCC-17-std-CPP29-Experimental
  * GitHub gcc-mirror「Commit 0c5c6249 — c++, libcpp: Add -std=c++2[9d] and -std=gnu++2[9d] options (Jakub Jelinek, 2026-06-16)」: https://github.com/gcc-mirror/gcc/commit/0c5c6249a2e9a75d2e7d1c6c434487c8dc077130
  * GNU Project「C++ Standards Support in GCC」: https://gcc.gnu.org/projects/cxx-status.html
  * GNU Project「GCC Development Plan (GCC 17 Stage 1〜4スケジュール)」: https://gcc.gnu.org/develop.html
  * Herb Sutter's Blog「Trip report: June 2026 ISO C++ standards meeting (Brno, Czechia)」: https://herbsutter.com/2026/06/13/brno-trip-report/
  * Herb Sutter's Blog「C++26 is done! — Trip report: March 2026 ISO C++ standards meeting (London Croydon, UK)」: https://herbsutter.com/2026/03/29/c26-is-done-trip-report-march-2026-iso-c-standards-meeting-london-croydon-uk/
* 参考情報:
  * GNU Project「GCC 17 Release Series — Changes, New Features, and Fixes (work in progress)」: https://gcc.gnu.org/gcc-17/changes.html
  * GNU Project「GCC Releases（GCC 16.1: 2026-04-30、GCC 15.1: 2025-04-25）」: https://gcc.gnu.org/releases.html
  * The Register「Contracts are in C++26 despite disagreement over their value」: https://www.theregister.com/2026/03/31/cplusplus26_approved/
  * linux.org「News — [Phoronix] GCC 17 Lands Initial Infrastructure For C++29」: https://www.linux.org/threads/phoronix-gcc-17-lands-initial-infrastructure-for-c-29.67859/
  * GNU Project「GCC Standards documentation — C dialect naming convention (c++2a/2b/2c/2d)」: https://gcc.gnu.org/onlinedocs/gcc/Standards.html

---

## 今日は何の日？（6月24日）

きょう6月24日は、音楽と宇宙と大地をつなぐ3つの記念日が重なる日です。テクノロジーの話題から少し離れて、足元の文化と歴史に目を向けてみましょう。

- **ドレミの日**: 1024年、イタリアの修道士グイード・ダレッツォが、聖ヨハネ賛歌のラテン語歌詞の各節冒頭の音を使って「ド・レ・ミ・ファ・ソ・ラ」という階名唱法（ソルミゼーション）を考案したとされる日です。「Ut-Re-Mi-Fa-Sol-La」という音階の名前が生まれ、今日の音楽教育の礎となりました。GCC が C++29 の「土台」を先に組んでいくように、何百年も前に誰かが「まず足場を作る」ことで、後世の文化が開花する——そんな普遍的な営みを感じます。

- **UFO記念日**: 1947年6月24日、アメリカの実業家ケネス・アーノルドが、ワシントン州レーニア山近くで9機の謎の飛行物体を目撃したと報告した日です。彼の証言から「空飛ぶ円盤（flying saucer）」という言葉が広まり、のちに "Unidentified Flying Object（UFO）" という表現が定着しました。未確認の存在を分類・命名しようとする人間の本能は、カーネルのパッチレビューで未知のドライバを丁寧に議論する営みとも、どこか似ているかもしれません。

- **磯部の御神田（三重県・伊雑宮の御田植祭）**: 毎年6月24日、三重県志摩市磯部町の伊雑宮（いざわのみや）で行われる御田植祭です。「磯部の御神田（いそべのおみた）」として国の重要無形民俗文化財に登録されており、京都の伏見稲荷・大阪の住吉大社と並ぶ日本三大田植祭の一つとされています。田んぼに苗を植えるという、1,000年以上変わらない営みが今日も続いている——「古いものを守りながら新しいものを育てる」Linux コミュニティの精神と、どこか響き合います。

---

## 結論：「コピーをやめる」最適化と「自分で作る」自由が交差した一日

2026年6月22日から23日にかけてのこの一日を貫いたのは、二つの軸でした。ひとつは「コピーをやめる」最適化。Steam Machine が専用 VRAM でメモリ管理を洗練させ、vmw_zerocopy_driver が中間コピーを物理ページ共有で消し、KDE Plasma 6.7.1 が Vulkan スワップチェーンのバッファインポートを直す——どれも「無駄なデータの移動をいかに減らすか」という、性能の本質に関わる話でした。もうひとつは「自分で作る」自由。SteamOS 3.8 が既存 PC を自作ゲーム機に変える道を開き、Vino がクローズドなドックを AI 支援のクリーンルーム Rust でオープンに動かし、GCC 17 がまだ存在しない C++29 の足場を先に組む——いずれも、ユーザーや開発者が未来を自分の手で前借りしていく営みです。そして両軸の底には、Wayland への移行と Rust の必須化という、デスクトップ Linux とカーネルの世代交代が静かに流れていました。派手な値段の話題の裏で、土台は着実に組み変わっている。それが今朝までの Linux/オープンソースの景色でした。

> 注記：本レポートは2026年6月22日〜23日の調査に基づく。Phoronix（複数記事）は調査時点で HTTP 403 Forbidden により本文の直接取得ができず、検索結果スニペットおよび他媒体の報道から事実を再構成した。Steam Machine の「Steam Deck 比6倍」性能は Valve の自己申告値であり、独立した第三者ベンチマークは未取得。SteamOS の LAVD 入力遅延（5〜8ms→100〜500μs）は主にハンドヘルドでの計測値で、デスクトップでの効果は未確認。vmw_zerocopy_driver の Kconfig オプション名「VMW_ZC」はスニペット由来でパッチ本文未確認のため未確認扱い。同ドライバの VMCI 性能値（29Gbps/TCP 比3倍）は vSphere 4 世代由来で、現行 ESXi 8.x/9.x の最新値は未取得。マージ可否・対象カーネルバージョンも未定。Vino を開発した AI モデル「Opus 4.8」はスニペット由来で、Vino の GitHub 公開先 URL は特定できなかった。C++29 の `__cplusplus` 値 `202700L` は仮設定値で将来変更されうる。5トピック間の重複は確認されず、それぞれ独立した一次情報に基づく。
