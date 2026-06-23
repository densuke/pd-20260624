# research_gcc-17-cpp29 — 調査日: 2026-06-23

## トピック: GCC 17 が C++29 の実験的インフラを取り込み — `-std=c++29` フラグが使えるようになった

---

### 概要

2026年6月16日、Red HatのコンパイラエンジニアであるJakub Jelinekによるコミット（SHA: `0c5c6249a2e9a75d2e7d1c6c434487c8dc077130`）が、GCCのGit開発ブランチ（GCC 17系）に取り込まれた。このコミットにより、2029年頃にリリースが見込まれるC++29規格を対象とするコンパイルフラグ `-std=c++29`、`-std=gnu++29`、およびエイリアスの `-std=c++2d`、`-std=gnu++2d` が利用可能となった。今回の変更はC++29機能そのものの実装ではなく、GCCがその規格をサポートするための基盤（インフラ）の整備である。

---

### 技術的詳細

コミット `0c5c6249a2e9a75d2e7d1c6c434487c8dc077130` の変更は13ファイルにわたり、合計784行の追加・25行の削除というスケールだった。レビュアーはJason Merrillが担当した。変更の主要コンポーネントは以下のとおり。

**コンパイラ本体（gcc/c-family/）**

- `c-common.h` に `cxx29` を `cxx_dialect` 列挙型に追加。
- `c-opts.cc` に `set_std_cxx29()` 関数を新規実装（23行追加）。
- `c.opt` にオプションエントリを追加し、`-std=c++29` と `-std=gnu++29` が公式に受理されるようにした。

**ドキュメント**

- `gcc/doc/invoke.texi` に `-std=c++29`・`-std=gnu++29` の説明を追記。
- `gcc/doc/cpp.texi` の `__cplusplus` マクロの説明を更新。

**DWARF出力**

- `gcc/dwarf2out.cc` にC++29言語識別子の処理を追加。デバッグ情報生成側もC++29を認識するようになった。

**プリプロセッサライブラリ（libcpp/）**

- `libcpp/include/cpplib.h` に `CLK_GNUCXX29` と `CLK_CXX29` の言語列挙値を追加。
- `libcpp/init.cc` でデフォルト値と `__cplusplus` マクロの値を更新。

**`__cplusplus` マクロ値の変更（重要）**

本コミットにはC++26の `__cplusplus` 値の修正も含まれている。

| 規格 | 旧値（変更前） | 新値（変更後） |
|------|--------------|--------------|
| C++26 | `202400L` | `202603L` |
| C++29 | （未定義）| `202700L`（仮設定） |

C++26の値が `202400L` から `202603L` に変わったのは、2026年3月のロンドン・クロイドン会議でWG21がC++26の技術作業を完了（投票結果：賛成114・反対12・棄権3）し、公式な年月が確定したためである。なお、C++29の `202700L` という値は、最終的な規格の確定に伴い将来変更される可能性がある。

**テストスイート**

- `gcc/testsuite/g++.dg/cpp29/` ディレクトリが新設され、`cplusplus.C`（`__cplusplus` の値を検証するテスト）と `feat-cxx29.C`（C++29機能テスト）が追加された。
- `gcc/testsuite/lib/target-supports.exp` と `gcc/testsuite/lib/g++-dg.exp` にC++29対応手続きを追加。

**後方互換性の警告**

GCCの公式サイト（gcc.gnu.org）は「ISO C++29標準はまだ進化中であり、最終標準を反映しない実装との後方互換性は保証しない」と明記している。今後の `c++29` 実装は、最終規格確定まで互換性なしに変更される可能性がある。

**エイリアス命名規則について**

GCCはC++規格が正式リリースされる以前の開発段階において、年号ではなくアルファベット末尾を付けた仮称フラグを慣例的に使用する。

| GCC仮称 | 正式フラグ | 対応規格 |
|---------|-----------|---------|
| `-std=c++2a` | `-std=c++20` | C++20（2020年） |
| `-std=c++2b` | `-std=c++23` | C++23（2024年刊行） |
| `-std=c++2c` | `-std=c++26` | C++26（2026年3月完成） |
| `-std=c++2d` | `-std=c++29` | C++29（2029年予定） |

今回の `c++2d` は「2020年代末（2d = twenty-d = 2?年代の4番目）」を指す仮称であり、C++29の正式規格公開後は `-std=c++29` が正式フラグとして確立される見通しである。

---

### 背景・経緯

**GCC 17の開発状況**

GCC 17はGCC 16（2026年4月30日リリース）の後継にあたる次期メジャーリリースで、現在Stage 1（2026年4月23日開始）の開発中である。Stage 3は2026年11月16日、Stage 4は2027年1月18日に移行が予定されており、最終リリースは2027年春ごろが見込まれる。GCC 15は2025年4月25日にリリースされており、毎年ほぼ1年サイクルでメジャーバージョンが刷新されてきた。

**WG21 Brno会議（2026年6月）との連動**

本コミットが2026年6月16日に入ったのは、ISO C++委員会（WG21）がチェコ・ブルノのメンデル大学で開催した6日間の会議（2026年6月）の直後にあたる。このBrno会議はC++29サイクルにおける最初の実質的な機能追加会議であり、約200名（オンサイト55%・オンライン45%）が28カ国から参加した。会議ではC++29に向けて以下が採択・前進した。

- **P3596R3**（未定義動作カタログ）: C++のすべての未定義動作（UB）を網羅的に文書化するAnnexの確立。
- **P3097R3**（仮想関数のコントラクト）: C++26で導入されたコントラクト機能を仮想関数にも拡張。
- **P3668R4**（後置インクリメント/デクリメントの `=default`）: ボイラープレートの削減。
- **P2287R6**（基底クラスの指示付き初期化子）: 派生クラスでの `.a=1, .b=2` 構文の許容。
- **P3091**（マップのlookupメソッド）: Python的な `.lookup(key)` API（`std::optional` 返却）の追加。
- **SG23の安全性プロファイル**: メモリ安全性を強制する「Profiles」仕様の策定作業が進行中。

Jelinekがコミットメッセージで「this early C++29 work follows the recent C++ committee meeting in Brno」と述べているように、Brno会議でのC++29活動開始を受けて、GCCがコンパイラインフラの準備を即座に進めた形である。

**C++26完成との連続性**

C++26は2026年3月のロンドン・クロイドン会議でWG21が技術作業を完了し、DIS（Draft International Standard）として国際承認投票に向けて提出済みである。GCCではC++26の `__cplusplus` 値がこの確定をもって `202400L` から `202603L` に修正された。今回のC++29インフラ整備はC++26完成の翌月に行われており、委員会とコンパイラ実装の連携が加速している。

---

### リスナーへの意義

**「フラグが増えた」以上の意味**

`-std=c++29` が使えるようになったからといって、C++29の新機能が今すぐ使えるわけではない。むしろこれは「準備開始宣言」に近い。GCCがC++29機能を実装する際にどの言語バージョンモードで動作するかを識別できるようになり、今後Brno会議をはじめとする委員会で採択された提案が順次実装されていく際の土台が整った。

**開発者にとっての実用的意味**

`-std=c++29` または `-std=c++2d` を指定してビルドすると、現時点では（後述の機能が実装されるまで）C++26とほぼ同等の動作をする。ただし `__cplusplus` は `202700L` を返す。将来的にはこのモードで有効になる機能提案が順次追加され、先端的なC++ユーザーが最新提案をトライアルできる実験場になっていく。

**GCCとClangの競争**

C++の新規格インフラはGCCとClang（LLVM）が競い合うように実装してきた歴史がある。GCC 8がC++20の `c++2a` フラグを2017年に追加したように、規格完成の5〜7年前からフラグだけが先行して追加されることは珍しくない。今回GCC 17がC++29フラグを追加したことで、Clangも追随してflag対応する可能性が高い。

**GCC 17自体のリリース見通し**

GCC 17はStage 4開始予定が2027年1月18日であり、リリースは2027年春と見込まれる。C++29規格は2029年頃に完成予定であるため、GCC 17〜GCC 19程度の複数リリースにまたがってC++29機能が段階的に実装されていくスケジュール感となる。

---

## コミュニティ反応

Hacker Newsでの該当スレッドは検索時点では未確認。Phoronixの記事（2026年6月17日付け）がこのニュースを報道しており、linux.org等のメディアが転載している。GCC開発メーリングリストのコミットメールは `gcc-patches` および `gccadmin` MLで公開されている。コミュニティ全体としては「想定どおりのインフラ追加」として受け止められており、C++規格サイクルの着実な推進を肯定的に見る向きが多い。

---

## 編集メモ（台本での注意点）

- **`202700L` について**: C++29の `__cplusplus` 値は現時点では仮設定値であり、規格完成時に変更される可能性がある。
- **混同しやすい概念**: 「C++29フラグが使える」と「C++29の機能が使える」は別物。今回は後者ではなく前者のみ。
- **Brno会議との連動**: 委員会の採択とコンパイラ実装の連動を強調するとリスナーに興味深く伝わる。
- **`-std=c++2d` の読み方**: 「シー・プラス・プラス・ツーディー」と読む（2d = 20年代のd番目）。ポッドキャストでの発音に注意。
- **GCC 16リリース日（2026年4月30日）を基点に**: GCC 17がStage 1開発中（2026年6月時点）であることを補足すると文脈が伝わりやすい。

---

## 参考文献

* 一次情報: [Phoronix] GCC 17 Lands Initial Infrastructure For C++29
* URL: https://www.phoronix.com/news/GCC-17-std-CPP29-Experimental

* 一次情報: [GitHub gcc-mirror] Commit 0c5c6249 — c++, libcpp: Add -std=c++2[9d] and -std=gnu++2[9d] options (Jakub Jelinek, 2026-06-16)
* URL: https://github.com/gcc-mirror/gcc/commit/0c5c6249a2e9a75d2e7d1c6c434487c8dc077130

* 一次情報: [GNU Project] C++ Standards Support in GCC
* URL: https://gcc.gnu.org/projects/cxx-status.html

* 一次情報: [GNU Project] GCC Development Plan (GCC 17 Stage 1〜4スケジュール)
* URL: https://gcc.gnu.org/develop.html

* 一次情報: [Herb Sutter's Blog] Trip report: June 2026 ISO C++ standards meeting (Brno, Czechia)
* URL: https://herbsutter.com/2026/06/13/brno-trip-report/

* 一次情報: [Herb Sutter's Blog] C++26 is done! — Trip report: March 2026 ISO C++ standards meeting (London Croydon, UK)
* URL: https://herbsutter.com/2026/03/29/c26-is-done-trip-report-march-2026-iso-c-standards-meeting-london-croydon-uk/

* 参考情報: [GNU Project] GCC 17 Release Series — Changes, New Features, and Fixes (work in progress)
* URL: https://gcc.gnu.org/gcc-17/changes.html

* 参考情報: [GNU Project] GCC Releases（GCC 16.1リリース: 2026-04-30、GCC 15.1リリース: 2025-04-25）
* URL: https://gcc.gnu.org/releases.html

* 参考情報: [The Register] Contracts are in C++26 despite disagreement over their value
* URL: https://www.theregister.com/2026/03/31/cplusplus26_approved/

* 参考情報: [linux.org] News — [Phoronix] GCC 17 Lands Initial Infrastructure For C++29
* URL: https://www.linux.org/threads/phoronix-gcc-17-lands-initial-infrastructure-for-c-29.67859/

* 参考情報: [GNU Project] GCC Standards documentation — C dialect naming convention (c++2a/2b/2c/2d)
* URL: https://gcc.gnu.org/onlinedocs/gcc/Standards.html
