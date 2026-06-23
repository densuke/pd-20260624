# topics.md — 2026-06-23

## 調査期間: 2026-06-22〜2026-06-23（火曜日）

## 採用トピック（谷構造: 強→中→弱→中→強）

### 1. [強] Valveが Steam Machine を正式発売（$1,049〜）+ SteamOS 3.8 でデスクトップ対応を解放
- match_key: steam-machine-steamos-3-8
- 概要: Valve が Linux ベースの Steam Machine（AMD Zen4 APU・6コア/RDNA3）を $1,049〜で発売。同時に SteamOS 3.8 でデスクトップPC向けインストールを解禁し、「自作 Steam Machine」が可能になった。
- 一次ソース: https://www.phoronix.com/news/Steam-Machine-1049
- スコア: 鮮度=9 / ローカル再現=7 / エコ影響=9 / 技術探求=7 / 実務適性=6 / SNS=9 / 合計=47

### 2. [中] Broadcom が VMware の VM-ハイパーバイザー間ゼロコピー共有ドライバ（vmw_zerocopy_driver）をLinuxカーネルに提案
- match_key: vmware-zerocopy-linux
- 概要: BroadcomエンジニアがLinuxカーネルMLに「vmw_zerocopy_driver」パッチを投稿。VMware環境でゲストのユーザー空間アプリがホストハイパーバイザーとVMCI経由でバッファをゼロコピー共有できるようにする。
- 一次ソース: https://www.phoronix.com/news/VMware-Zero-Copy-Sharing-Linux
- スコア: 鮮度=8 / ローカル再現=5 / エコ影響=7 / 技術探求=8 / 実務適性=7 / SNS=5 / 合計=40

### 3. [弱] KDE Plasma 6.7.1 リリース — GPU クラッシュ・デッドキーバグ等を修正
- match_key: kde-plasma-6-7-1
- 概要: Plasma 6.7 の初回メンテナンスリリース。KWin の GPU クラッシュ・スクリーンキャスト・Vulkanバッファ取り込み修正、デッドキーハンドラー書き直しなど多数のバグ修正。
- 一次ソース: https://kde.org/announcements/plasma/6/6.7.1/
- スコア: 鮮度=9 / ローカル再現=7 / エコ影響=5 / 技術探求=4 / 実務適性=5 / SNS=5 / 合計=35

### 4. [中] クリーンルーム Rust 製 DRM ドライバ「Vino」— DisplayLink DL3 を AI コーディングで逆アセンブル開発
- match_key: vino-rust-displaylink
- 概要: DisplayLink DL3 USB ドック向けの in-kernel Rust DRM ドライバ「Vino」が公開。アウトツリー独自ドライバの代替として、Claude Code (Opus 4.8) を活用したAI支援クリーンルーム開発で書かれており、Dell D6000での動作確認済み。
- 一次ソース: https://www.phoronix.com/news/Experimental-Vino-DRM-Driver
- スコア: 鮮度=7 / ローカル再現=6 / エコ影響=6 / 技術探求=9 / 実務適性=6 / SNS=7 / 合計=41

### 5. [強] GCC 17 が C++29 の実験的インフラを取り込み — `-std=c++29` フラグが使えるようになった
- match_key: gcc-17-cpp29
- 概要: Red HatのコンパイラエンジニアJakub JelinekによるコミットがGCC開発ブランチに取り込まれ、`-std=c++29`（または`-std=c++2d`）フラグが利用可能になった。C++29規格は2029年頃のリリースを目指しており、今回はその足場となるインフラ整備。
- 一次ソース: https://www.phoronix.com/news/GCC-17-std-CPP29-Experimental
- スコア: 鮮度=7 / ローカル再現=8 / エコ影響=7 / 技術探求=8 / 実務適性=7 / SNS=6 / 合計=43

## 除外トピック（重複 or 調査期間外）
- patch-the-planet: 直近14日以内（2026-06-23実施済み）
- deno-desktop: 直近14日以内（2026-06-23実施済み）
- go-1-26-new-expr: 直近14日以内（2026-06-23実施済み）
- cve-2026-31419: 直近14日以内（2026-06-23実施済み）
- cve-2026-25243: 直近14日以内（2026-06-23実施済み）
- linux-7-2-exfat-iomap: 直近14日以内（2026-06-22実施済み）
- rolldown-1-0: 直近14日以内（2026-06-22実施済み）
- kde-plasma-6-7: 直近14日以内（2026-06-22実施済み）※6.7.1は別リリースのため採用
