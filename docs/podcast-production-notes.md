# Podcast Production Notes

## Reading Corrections

- Prefer phrase-level replacements when a short replacement can collide with a longer word.
  Example: `要です,かなめです` can corrupt `重要です`, so keep `重要です,じゅうようです` and related longer forms in the shared dictionary.
- Words beginning with `誤` are prone to TTS readings like `あやま...`.
  Add concrete compound words such as `誤停止,ごていし`, `誤隔離,ごかくり`, `誤検知,ごけんち`, and `誤判定,ごはんてい`.
- `重め` is prone to being read as `じゅうめ`; keep `重め,おもめ` in the shared dictionary.
- `その上の` and `その上で` are prone to being read as `そのかみ...`; keep phrase-level entries `その上の,そのうえの` and `その上で,そのうえで`. Do not add broad `上` or `上で` entries because IT phrases such as `ノード上で` usually need `じょう`.
- This template reads Linux FUSE as `ヒューズ`.
- This template reads Zram as `ゼットラム`.
- Avoid old-JIS-style dropped long vowels in modern technical product names when they sound clipped.
  For example, prefer `Clarity,クラリティー` over `クラリティ`, especially before particles such as `は`.

## First-Mention Pronunciation Notes

- If a topic needs an in-show reading note, put the `中の人` note immediately after the first spoken mention whenever possible.
- Avoid placing a reading note many turns later; listeners may already have parsed the earlier term incorrectly.
- Good pattern:

```text
ほのか: 最後はIncus 7.0 LTSです。
中の人: Incusの読みは、この番組ではインカスで統一します。
たくみ: コンテナとVMを扱う管理基盤の大きな節目です。
```

## Other Watch Points

- Slash forms such as `fs/配下` can sound like `fsは、いかに`.
  Prefer clearer spoken text such as `fsディレクトリの配下に`.
- Do not over-optimize the first draft to 60 Japanese characters per utterance.
  Keep technical background, mechanisms, impact, and examples in the draft, then split long utterances after validator approval without deleting content.
- Date readings should be checked in AudioQuery output.
  For example, `5月7日` should be `ごがつなのか` or, when appropriate, `ごがつしちにち`, not `ななにち`.
- PODCAST_INTRO should be a foreground opening movie block (`<media file="op.mp4" mode="foreground">`) and should not contain spoken lines.
- Before rendering, pick one adopted title in `meta.txt` and run `--generate-opening` with `opening-plan.json` to produce `op.mp4`.
- SELF_INTRO starts directly in normal tone; compress the five topic previews into SELF_INTRO instead of keeping a bulky separate TOPICS flow. Do not use the legacy `【】` reset marker workflow.
