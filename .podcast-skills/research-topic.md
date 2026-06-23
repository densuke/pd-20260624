---
name: podcast-research-topic
description: 指定された1トピックをWebSearch/WebFetchで深掘り調査し、research_MATCHKEY.md を pd リポジトリに書き出すスキル。podcast-daily から5回並列で呼ばれる。呼び出し時に match_key と調査期間を渡すこと。
---

# podcast-research-topic — 1トピック深掘り調査スキル

## 概要
`topics.md` に記載された1トピックを一次情報ベースで深掘りし、
`/tmp/pd-YYYYMMDD/research_MATCHKEY.md` に source_report 型の素材を書き出す。

## 呼び出し時に渡す情報
- `YYYYMMDD`: 日付（例: `20260623`）
- `match_key`: 調査対象のキー（例: `patch-the-planet`）
- `調査期間`: 例「2026-06-22〜23」
- `topics.md の該当エントリ`: タイトル・概要・一次ソース URL

## ステップ

### Step 1: 一次情報の収集
topics.md の「一次ソース」URL から調査を開始し、追加の一次情報を WebSearch/WebFetch で収集する:
- 公式ブログ・リリースノート・コミットログ・CVE エントリ・メーリングリスト
- 開発者・メンテナの直接の発言・コード変更
- 関連する GitHub Issue / PR / commit

**一次情報の定義**: 原著者/公式プロジェクト/標準化団体が直接発表した情報

### Step 2: 二次情報・コミュニティ反応の収集
- Hacker News のスレッド（upvote 数・コメント）
- LWN.net の記事・コメント
- Reddit (r/linux, r/programming 等)
- 技術ブログ・ポッドキャストの言及

### Step 3: 事実の整理と検証
以下を整理する:
- バージョン番号・日付・CVE番号・パフォーマンス数値は一次情報から正確に転記
- 数値は単位・文脈とセットで記録（「44%速い」ではなく「スループットが約44%向上」等）
- 相互に矛盾する情報があれば両方記録し、出典を明示

### Step 4: research_MATCHKEY.md の書き出し

以下の形式で `/tmp/pd-YYYYMMDD/research_MATCHKEY.md` に保存:

```markdown
# research_MATCHKEY — 調査日: YYYY-MM-DD

## トピック概要
（一文で）

## 一次情報まとめ
（技術的な詳細・数値・背景・影響を詳述。2,000字以上。比較がある場合は表で示す）

## コミュニティ反応
（HN/LWN/Reddit等の反応・批判・評価）

## 編集メモ（台本での注意点）
- 数値の確認が必要な箇所: ...
- 混同しやすい概念: ...

## 参考文献
* 一次情報:
  * タイトル: URL
  * タイトル: URL
* 参考情報:
  * タイトル: URL
  * タイトル: URL
```

git -C /tmp/pd-YYYYMMDD add research_MATCHKEY.md
git -C /tmp/pd-YYYYMMDD commit -m "research: MATCH_KEY 調査完了"

### Step 5: 完了報告
本体（オーケストレーター）に返す:
- 保存パス: `/tmp/pd-YYYYMMDD/research_MATCHKEY.md`
- 文字数概算
- 一次情報の質の評価（「一次ソース取得済み」/「二次情報のみ」等）

## フォールバック
- 一次情報が取得できない場合: 「一次情報なし（調査失敗）」と明記し、二次情報だけで素材を作る
- WebFetch が失敗する場合: WebSearch 結果のスニペットから構成し、URL は保持
- 停止しない（素材の質が低くても書き出して完了を返す）

## 出力
- `/tmp/pd-YYYYMMDD/research_MATCHKEY.md`（最低1,000字）
