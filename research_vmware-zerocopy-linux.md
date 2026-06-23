# research_vmware-zerocopy-linux — 調査日: 2026-06-23

## トピック: Broadcom が VMware の VM-ハイパーバイザー間ゼロコピー共有ドライバ（vmw_zerocopy_driver）をLinuxカーネルに提案

---

### 概要

2026年6月20日、Broadcom のエンジニア Rishi Chhibber が Linux カーネルメーリングリスト（LKML）に「vmw_zerocopy_driver」と呼ばれる新しい misc ドライバのパッチセットを投稿した。このドライバは、VMware ゲスト内のユーザー空間アプリケーションが VMCI（Virtual Machine Communication Interface）データグラムインターフェース経由で、ホストハイパーバイザーとメモリバッファをゼロコピーで共有できるようにする。ゲスト VM とハイパーバイザー間で発生していた中間コピーをなくすことで、データ転送効率と性能を向上させることを目的とする。

---

### 技術的詳細

#### vmw_zerocopy_driver の仕組み

vmw_zerocopy_driver は、Linux カーネルの `drivers/misc/` 配下に新設される予定のドライバである。Kconfig オプション `VMW_ZC` で有効化する。

動作の核心は「ピン留めされたメモリバッファの共有」にある。通常、ゲスト VM がハイパーバイザーへデータを渡す場合、ゲストのバッファからハイパーバイザー側のバッファへ内容を memcpy する中間コピーが発生する。vmw_zerocopy_driver はこの中間コピーを回避する。具体的には以下の手順で動作する。

1. ゲストのユーザー空間アプリケーションがドライバに対して共有したいバッファを登録する。
2. ドライバはそのバッファに対応するゲスト物理ページを OS の標準インターフェース経由でピン留め（pin）し、ページをスワップアウトされないようにする。
3. ピン留めされた物理ページ番号（PPN: Physical Page Numbers）のリストが生成される。
4. このリストを指すハンドルが VMCI データグラムインターフェースを通じてハイパーバイザー側のピアに渡される。
5. ハイパーバイザーはハンドルを使って当該物理ページに直接アクセスし、コピーなしにデータを読み書きする。

これにより、アプリケーションが大きなバッファを扱う場合でも CPU を使ったコピー処理が不要となり、レイテンシーの短縮とスループットの向上が期待される。

#### VMCI（Virtual Machine Communication Interface）の背景

VMCI は VMware が開発した高速 VM 間通信インターフェースで、ESX/ESXi 4.0 から搭載されている。ゲストネットワークスタックを経由せず、仮想マシン同士またはゲストとハイパーバイザー間で通信できる。PCI デバイスとしてゲスト内に見え、既存の TCP/IP スタックとは独立した通信経路を提供する。

Linux カーネルへの統合は比較的早期から進められており、VMCI ドライバ（vmw_vmci.ko）および vsock の VMCI トランスポート（vmw_vsock_vmci_transport.ko）が Linux 3.9（2013年3月）でアップストリームに取り込まれた。VMware のドキュメントによれば、4KB サイズのソケットで最大 29 Gbps のスループットを達成した計測結果があり、同条件の TCP/IP ソケットと比較して 3 倍以上の速度となっている。VMCI ソケットの性能スイートスポットはメッセージサイズ 4KB〜64KB の範囲とされる。

#### 既存の VMCI 関連ドライバとの関係

Broadcom の Linux inbox ドライバは以下のように段階的にアップストリームへ取り込まれてきた。

| ドライバ名 | 採用カーネルバージョン | 採用時期 |
|-----------|----------------------|---------|
| vmxnet3 | 2.6.32 | 2009年10月 |
| vmw_pvscsi | 2.6.33 | 2009年12月 |
| vmw_balloon | 2.6.34 | 2010年4月 |
| vmwgfx | 3.2 | 2011年9月 |
| vmw_vmci | 3.9 | 2013年3月 |
| vmw_vsock | 3.9 | 2013年3月 |

vmw_zerocopy_driver は、この系譜の延長線上にある新ドライバとなる。既存の vmw_vmci および vmw_vsock ドライバが通信プロトコルレイヤーを担うのに対して、vmw_zerocopy_driver はゼロコピーのバッファ共有メカニズムに特化する。

既存の vsock ドライバには Linux 6.7 で MSG_ZEROCOPY フラグのサポートが追加されているが（virtio トランスポート対応）、これは vsock の送信パスのゼロコピー最適化である。今回提案の vmw_zerocopy_driver は VMCI データグラムを使ったバッファ共有という異なるアプローチを採る。

---

### 背景・経緯

#### Broadcom による VMware 買収後のカーネル活動

Broadcom は 2023 年 11 月に VMware を約 690 億ドルで買収完了した。買収後も VMware の Linux カーネルへの貢献は継続されており、vmw_zerocopy_driver の提案はその一例である。Broadcom は VMware Workstation や vSphere などの製品を引き継ぎ、Linux ゲストのパフォーマンス改善に向けたカーネルコントリビューションを続けている。

#### ゼロコピー技術の潮流

Linux カーネルにおけるゼロコピーへの注目は近年高まっている。ネットワーク層では MSG_ZEROCOPY フラグ（TCP/UDP/VSOCK 対応）、io_uring の zerocopy send、virtio/vsock への MSG_ZEROCOPY サポート（6.7 マージ）など、さまざまなレイヤーでコピー回避の施策が進んでいる。vmw_zerocopy_driver はこの流れの中で、仮想化環境固有のゲスト-ハイパーバイザー間という経路に特化したゼロコピー実装を提供するものとして位置づけられる。

#### オープンソースコミュニティへのアップストリーム戦略

VMware（現 Broadcom）は、Linux ディストリビューションがカーネルを更新するたびに自動的に最新ドライバを取り込めるよう、mainline カーネルへのアップストリームを基本戦略としてきた。この戦略により、ディストリビューション側での個別コンパイルや手動インストールが不要になるという恩恵がある。vmw_zerocopy_driver も最終的にはこの方針に則って mainline へのマージを目指すと考えられる。ただし、2026年6月時点のパッチはアップストリームへの受け入れが決定したわけではなく、コミュニティレビュー中の段階である。

---

### リスナーへの意義

#### 仮想化環境でのパフォーマンスが変わる可能性

VMware 環境（vSphere / ESXi）上で動作する Linux ゲストを使っている開発者・運用者にとって、このドライバは実用的な性能改善をもたらし得る。特に、ゲスト内のアプリケーションがホスト側のリソース（ホスト上のサービスや別 VM）と大量データをやりとりするワークロード——例えばデータベース、AI 推論、高スループットメッセージングシステム——では、中間コピーの排除による CPU 使用率削減とレイテンシー低下の効果が顕著になると期待される。

#### 企業クラウド基盤との関係

VMware vSphere は依然として多くの企業データセンターで基盤として使われている。Broadcom による買収後のライセンス・価格変更が話題になる一方、カーネルレベルでのパフォーマンス最適化の提案はオープンソースコミュニティに対する継続的な貢献を示す。Linux を活用したエンタープライズワークロードにとって、ゼロコピーによる I/O パス効率化は TCO（総保有コスト）改善にも直結しうる。

#### アップストリームへの道のり

提案されたパッチはまだカーネルメーリングリストでのレビュー段階にある。Linux カーネルの misc サブシステムのメンテナや関連する仮想化・ネットワークサブシステムの開発者からフィードバックが必要で、設計や実装の修正が加えられる可能性がある。どのカーネルバージョンで最終的にマージされるかは未定（未確認）。

---

## 参考文献

* 一次情報: [Phoronix] Broadcom Working On VMware Zero-Copy Buffer Sharing Between VMs And Hypervisor
* URL: https://www.phoronix.com/news/VMware-Zero-Copy-Sharing-Linux
  （一次情報: Phoronix 403 Forbidden により本文の直接取得は失敗。WebSearch 経由で記事スニペットを参照）

* 一次情報: [Broadcom Knowledge Base] Linux VMCI driver features and bug fixes
* URL: https://knowledge.broadcom.com/external/article/313775/linux-vmci-driver-features-and-bug-fixes.html

* 一次情報: [Broadcom Knowledge Base] Linux vsock (for VMCI based transport) driver features and bug fixes
* URL: https://knowledge.broadcom.com/external/article/313782/linux-vsock-for-vmci-based-transport-dri.html

* 一次情報: [Broadcom Knowledge Base] VMware support for Linux inbox VMware drivers
* URL: https://knowledge.broadcom.com/external/article/306577/vmware-support-for-linux-inbox-vmware-dr.html

* 参考情報: [LWN.net] VMCI for Linux
* URL: https://lwn.net/Articles/501673/

* 参考情報: [Phoronix] VirtIO VSOCK MSG_ZEROCOPY To Begin Landing For Linux 6.7: More Performance
* URL: https://www.phoronix.com/news/VirtIO-Vsock-MSG-Zerocopy

* 参考情報: [LWN.net] vsock: MSG_ZEROCOPY flag support
* URL: https://lwn.net/Articles/922350/

* 参考情報: [Linux Kernel Documentation] MSG_ZEROCOPY
* URL: https://docs.kernel.org/networking/msg_zerocopy.html

* 参考情報: [lore.kernel.org] PATCH 0/8 VMCI: dma dg: Add support for DMA datagrams
* URL: https://lore.kernel.org/lkml/YuRaCCN9MqE5OjXH@dev-arch.thelio-3990X/t/

---

## 編集メモ（台本での注意点）

- lore.kernel.org のパッチ本文は Anubis Bot 制限により直接取得不能。Phoronix 記事も 403 Forbidden。パッチの詳細な行数・ファイル構成は未取得。
- Kconfig オプション名「VMW_ZC」は WebSearch スニペットからの情報で、パッチ本文未確認のため「未確認」と扱うこと。
- VMCI の 29 Gbps / TCP 比 3 倍という数値は VMware 公式ドキュメント（vSphere 4 世代）由来。現行 ESXi 8.x / 9.x での最新数値は未取得。
- 「どのカーネルバージョンに入るか」「マージされるか」は現時点（2026-06-23）では未定。
- 混同注意: vmw_vmci（既存の VMCI コア）と vmw_zerocopy_driver（新提案の専用ゼロコピードライバ）は別物。
- Rishi Chhibber の所属（Broadcom）は Phoronix 記事スニペットに明記されている事実。
