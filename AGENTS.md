> To modify: edit `docs/ja/AGENTS.ja.md` first, then replace this file with a fresh translation.

# What is this directory?

A toolset for producing podcasts from podcast scripts.
The template is maintained under `src/podcast_tool/templates/` in the pd2 repository (GitHub: `densuke/podcast-tool`). `podcast_tool --init` expands it into a new project.

# Model check

This workflow demands intelligence and reasoning depth. Verify the current model against the criteria below. If the model is not suitable, prompt the user to switch models and stop execution. Several ways exist to check the model; the `get-model` skill should work.

- For ChatGPT (codex): do not use `-mini` family models (gpt-5.5 is OK, gpt-5.4-mini is NG).
- For Gemini: do not use the flash-lite family (Gemini 3.1 Pro is OK, Gemini 3 Flash needs caution, Gemini 3 Flash Lite is NG. However, while Gemini 3.5 Pro is unreleased, Gemini 3.5 Flash is specially permitted for low/medium/high usage).
- For Claude (Claude Code): do not use the Haiku family.

When configurable, set reasoning depth to Medium or higher. `low` or `minimum` makes reasoning shallow and degrades script quality.

# How to use

The basic flow below produces the script set and phoneme information first.

The skills used here (`podcast-generator` / `podcast-validator` / `podcast-knowhow` /
`podcast-opening-generator` / `podcast-short-generator` / `audio-query-phoneme-tuner` /
`review-script` / `gpt-image-gen` / `gemini-web-image-batch`) are managed under `skills/` in the podcast-tool
repository and are deployed to `~/.agents/skills/` as symbolic links. If a skill is missing,
restore it by running the install script in the podcast-tool repository.

```bash
scripts/install-skills.sh
```

## Task runner (just delegates to Snakemake) (#278)

`just <recipe>` is still the human-facing entry point and the commands are unchanged, but under
the hood each recipe is a thin wrapper that calls **Snakemake** (a dependency-aware runner).

Behavioral differences that matter (**it is dependency-aware**):

- If inputs are unchanged it does nothing (no-op); only the changed parts are rebuilt.
- **`just publish` will automatically pull in a `video` re-render if trend.mp4 is stale** (so a
  stale video is never published). Likewise `just timeline` pulls in `video` if trend.srt is
  missing. Be aware that a heavy video render can be triggered automatically.
- Audio synthesis (`just use-queries` / `just video`) re-synthesizes **only the changed
  utterances** via the content-hash cache (fix one reading/phoneme and only that utterance is
  regenerated).
- The Swift GPU engine is auto-built right before rendering (no manual build step needed).

## Common policy for the intro section (PODCAST_INTRO)
- **Baseline policy**: Do not write spoken lines in PODCAST_INTRO. Insert the opening movie with `<media file="op.mp4" mode="foreground">`.
- **Generation flow**: Select one adopted title in `meta.txt`, then use the `podcast-opening-generator` skill to pick fragments from the body (MAIN1-5) into `opening-plan.json`, and run `just opening` (= `uv run podcast_tool --project-dir <dir> --generate-opening`) to generate `op.mp4`. Fragment selection is a post-script prep step; **approval happens at the pre-phoneme human audit gate together with the script** (#256, no separate approval step). Generate `op.mp4` after the gate passes.
- **SELF_INTRO handoff**: Since the intro becomes a movie block, start SELF_INTRO directly in normal tone. Compress the five topic previews into SELF_INTRO instead of keeping a separate TOPICS-heavy opening. The `【】` reset-marker workflow is no longer required. **Put the five-topic preview inside a `<media file="assets/topics.png">` block**: keep `op.mp4` as the OP, then in SELF_INTRO close the title-base media block and open `<media file="assets/topics.png" transition="fade">` at the "today's topics are..." line, wrap the five-topic preview, and close it just before `MAIN1`. Otherwise the composed topic-list image is never shown on screen (the linter warns about this — #377).

1. Invoke the script generation skill to produce the podcast script.
  - Skill to use: `podcast-generator`.
  - Use subagents to keep context length down and curb token use, but avoid careless MCP usage.
    - Do not invoke things like codex MCP; handle it yourself (for Gemini, use Gemini subagents only, and so on).
  - Unless otherwise specified, the final generated files are:
    `script.txt`: the script.
    `replace.csv`: a CSV that pins script pronunciations.
    `meta.txt`: metadata (title proposals and source URLs; image prompts are added or refreshed after audit against the final script).
2. Invoke the podcast audit skill to validate the produced script.
  - Skill to use: `podcast-validator`.
  - Whenever the environment allows, this skill must run inside subagents that **do not use MCP**.
  - Audit levels exist, each with a maximum retry count. Unless otherwise specified, run at the following levels:
    `low`: simple checks, repeat until passing.
    `medium`: up to 4 attempts.
  - A stricter `high` level also exists, but it is usually not used. Do not use it without explicit instruction.
  - Even when chasing audit pass, do not strip explanations so far that dialogue becomes thin. Each utterance should include at least one of "reason", "impact", or "concrete example".
3. After checks pass, re-read the audited `script.txt` and create or refresh the image prompts in `meta.txt` (`(1-1)` through `(5-2)`). Even if draft prompts were created during the first pass, update the visual hooks and explanatory diagrams to match the final-ish script.
4. Also after audit, read the audited `script.txt`, choose the strongest thumbnail phrase or word for the episode, and create `thumb.txt` from `thumb.txt.template`. `thumb.txt` should describe an infographic-style YouTube thumbnail featuring "the usual girl", the large on-thumbnail text, background, color scheme, and human-anatomy safeguards.
5. After that, verify line lengths and split utterances as needed. The procedure is documented in the `podcast-generator` skill.
6. Add performance direction (emotion) to the script. This procedure is also in the `podcast-generator` skill.
7. Generate phonemes and tune them as follows. Detailed steps live in the `podcast-generator` skill.
  - Generate phonemes.
  - Check for mismatches between phonemes and intended pronunciation, update `replace.csv` as needed, and re-generate.
  - Once pronunciation is clean, verify intonation and accent placement and adjust as needed.
  - Apply phoneme adjustments for emotion.

# Post-audit generation protocol (standard)

After passing the human audit gate (before phoneme generation), run the downstream steps with default policy under this standard protocol instead of re-specifying the same instructions verbally each time.

## 1. Trigger and meaning
- Example triggers: "audit OK", "audit done, start generating", etc.
- Meaning: a signal that the human audit gate has passed and the downstream steps **may run autonomously under the default policy**. This one phrase doubles as the explicit approval the gate requires.

## 2. Standard sequence (audio and images run in parallel)
**Audio track (serial):**
1. `just prepare-queries` (generate AudioQuery)
2. Phoneme misreading audit -> delegate to a **haiku subagent** (have it read the `inspect_queries.py` dump). Include the polysemous-kanji check (`値`/`方`/`行` etc.; see `audio-query-phoneme-tuner`).
3. If misreadings exist, fix `replace.local.csv`/`replace.base.csv` -> `just replace-sync` -> re-run `prepare-queries`
4. Apply performance markers with `just apply-tuning` (assumes markers were attached with canonical labels)
5. Delegate `just use-queries` (synthesis) to a **background subagent (haiku)** (long-running; resumable via `.cache/voice/`)

**Image track (parallel):**
0. Also delegate `gemini-web-image-batch` (image generation) to a **background subagent (sonnet)**. Use sonnet rather than haiku because milding the prompt on `SAFETY_BLOCK` etc. needs moderate reasoning.
   - **One instance per session (#248)**: never run two or more `batch_gen.py` against the same `assets/` at once. Multiple instances fight over the same Gemini session and cause stalls or Google rate limiting (`/sorry/`); `SingleInstanceLock` rejects the second with exit 2.
   - **No detach-and-report-complete (#248)**: the delegate must not **detach `batch_gen.py` and report "done"** while it is still running. A surviving process plus launching the next subagent causes multi-launch. **Wait for completion before reporting.** Retry failed IDs with a single instance too (existing files are auto-skipped).
1. Run `gemini-web-image-batch` with defaults `BATCH_SIZE=2 / BATCH_DELAY_SECONDS=60` (2 images per 60s) for one pass
2. Retry failed IDs (especially `TIMEOUT`) one at a time with `BATCH_SIZE=1` (extend `IMAGE_WAIT_TIMEOUT` if needed). `TIMEOUT` is often transient, so retry one-by-one before changing the prompt.
3. For `SAFETY_BLOCK`, revise the prompt to milder wording before retrying
4. Leave anything still remaining to **manual generation (the user)**

## 3. Default stop condition and later stages
- **If not all images `assets/1-1` through `5-2` are present, stop just before video generation and report** (do not proceed with missing parts).
- **OP fragments (`opening-plan.json`), CTA, and top_text are already finalized at the human audit gate** (§4/#256). Do not re-select in the later stages; generate with the finalized material as-is.
- Once all images are ready: run the **base-asset seasonal preflight** -> compose `topics.png` -> `op.mp4` (`just opening`) -> `just video` -> `just opening-short` (OP short). The vertical digest short is a separate post-render step (depends on `trend.mp4`/`trend.srt`).
- **Base-asset seasonal preflight (#348, required just before video generation)**: Run `just check-base-assets` to verify that the SELF_INTRO/ENDING `base-assets/title-base-*` references exist and match the publish month (taken from the date in `meta.txt`). If it reports NG (exit 1), run `just fix-base-assets` to rewrite `script.txt` to a season-appropriate existing filename, then **commit only that change** (e.g. `chore: swap to season-appropriate title-base (#348)`) before proceeding to `topics.png`/`op.mp4`/`just video`. **Episodes whose first half was generated remotely are prone to placeholder/season-mismatched title-base** because `~/.config/pd2/base-assets/` is absent there. Neutral images (`relaxing`/`myroom`) and already-matching ones are left as-is. `fix` only edits `script.txt`; it performs no git operations.

## 4. Approval policy for OP-fragment and short selection (#256)
- **OP-fragment selection is finalized at the human audit gate (consolidated)**: generate OP fragments (`opening-plan.json`), the OP-short CTA (`opening_short.bottom_text`), and the derived `top_text` after the audit, and **present them at the pre-phoneme human audit gate together with the script, finalizing acceptance there** (no separate approval step). Once the gate passes ("audit OK"), treat OP material as finalized and batch everything except image fetching (audio + images -> once all images are ready, `op.mp4` -> `just video` -> `just opening-short`).
- **Vertical digest short selection stays a post-render step**: `podcast-short-generator` needs `trend.mp4`/`trend.srt` (the main video), so it cannot be finalized at the gate. Present the selection after the main render and generate after approval. Only when the user explicitly says "shorts are up to you", auto-select with default heuristics and **present afterward (redoable)**.
- If nothing is added: OP is finalized at the gate and automated; the digest short is approval-gated after the main render.

## 5. Model assignment (default)
- Phoneme decision loop / sentence splitting = **haiku**, validator audit = **sonnet**, synthesis / video / lint = **bash (0 tokens, backgrounded)**.
- Subagents for delegated long jobs: audio synthesis (`just use-queries`) = **haiku** (launch + monitor + report only), image generation (`gemini-web-image-batch`) = **sonnet** (needs reasoning for prompt-milding and failure triage).
- The main session **visualizes progress by polling** both subagents (audio: count of `.cache/voice/*.wav` vs total utterances; images: generated `assets/N-N.png` vs all 10). Move to the next stage on the completion notice.

# Next step (collaboration with the user)

At this point, run `just lint` and confirm there are no errors other than missing image files.
If errors appear, investigate and address them.
- `speakers.json` will warn about unused speakers. Remove speaker entries not used by the script.

After that, the user generates the images used inside the program. Use the post-audit image prompts in `meta.txt` for body images and the prompt in `thumb.txt` for the thumbnail image. Batch body-image generation uses the `gemini-web-image-batch` skill. (PODCAST_INTRO is now an op.mp4 opening movie, so a separate `assets/title.png` is no longer required.)

**Before video generation, generate the OP teaser (`op.mp4`).** Once the `meta.txt` title is narrowed to one, use the `podcast-opening-generator` skill to select fragments from the body into `opening-plan.json`, run `just opening` to produce `op.mp4`, and place it as the PODCAST_INTRO foreground (see the "Opening movie (OP teaser) creation" section below). Skipping this step leaves PODCAST_INTRO without its foreground movie, so treat it as a mandatory workflow step. At this point, do not forget to fill in the real values for `fragments` in `opening-plan.json` (template placeholders) and `opening_short.top_text` in `config.json` (empty by default), as both tend to be left as template defaults.

Once the required pieces are in place, including `op.mp4`, the user proceeds to video generation as the final step.

# Generating the YouTube description (`description.txt`)

Use `just description` to build the video description. It combines the intro note, timeline, boilerplate, and related URLs into `description.txt`.

```bash
just description
```

Internally the recipe runs the following in order:

1. `extract-source-links` - extract per-topic references from `source_report.md` into `links.source.json`
2. `fix-link-titles` - fetch real page titles for placeholder/missing titles (best-effort, failures are skipped)
3. `shorten-links` - shorten URLs with is.gd (falling back to TinyURL on failure), saving results into `links.source.json`
4. `build-links-text` - generate `links.txt` from `links.source.json` (sanitizes `<` `>` to fullwidth)
5. `timeline` - generate `timeline.txt` (requires `trend.srt`)
6. `description-generate` - render the above into `description_template.txt` to produce `description.txt`

Required files:

- `source_report.md` - the topic research report (stops with an error if missing)
- `description_template.txt` - boilerplate template with `{{INTRO}}`, `{{TIMELINE}}`, `{{LINKS}}`, `{{HASHTAGS}}`. Bundled in the template
- `description_intro.txt` - the day's intro note. **This is a human-authored area and is never overwritten by generation.** Treated as empty if missing
- The `# hashtags` section in `meta.txt` - the source of description hashtags, injected into `{{HASHTAGS}}`. Generated without hashtags if missing

Notes:

- Network is assumed. URLs that fail to shorten are emitted as their original long URLs in `links.txt`
- `links.source.json` is kept as an intermediate artifact. Editing `short_url` and re-running shortens only the changed entries
- Title fetch failures (e.g. 403, rate-limited sites) are logged as warnings and the original value is preserved
- `<` and `>` in titles are replaced with fullwidth `＜` `＞` in `links.txt` / `description.txt` (YouTube disallows them)
- The YouTube description has a 4000-character limit. Trim links if you exceed it

# Publishing with title-based filenames (`just publish`)

After video generation, run `just publish` to copy the artifacts into filenames based on the adopted title in `meta.txt`. This lets the filename double as the upload title.

```bash
just publish
```

- Main video `trend.mp4` -> `<adopted title>.mp4`, subtitle `trend.srt` (if present) -> `<adopted title>.srt`
- Shorts `trend-clip.mp4` / `trend-short.mp4` (if present) -> `【ダイジェスト】<adopted title>.mp4`
- It **copies, not renames**, so the original `trend.*` files remain (short generation etc. keep referencing `trend.mp4`)
- Characters illegal in filenames and newlines are converted to a safe form; overly long names are truncated
- Requires an adopted title in `meta.txt`; stops with an error if the title is missing or not narrowed down

# Overlay panel (`@panel`, the "blackboard")

A video feature that overlays a translucent panel on the image and reveals code or key bullet points step by step as the narration progresses. Nicknamed the "blackboard". It preserves code indentation, so it suits visual aids for technical explanations. **This content appears only in the video, not in the audio or subtitles**, so it is for video viewers.

Write it inside a `<media>` block in the script, mixed with dialogue lines.

```
<media file="assets/2-1.png" transition="fade">
たくみ: まず最も歴史あるK&Rスタイルです。
@panel: /* K&R style */
@panel+: if (x > 0) {
ほのか: 括弧がすぐ来るんですね。
@panel+:     printf("positive\n");
@panel+: }
たくみ: では次のスタイルへ。
@panel_close
</media>
```

- `@panel:` = start a new panel (reset and begin display)
- `@panel+:` = append one step to the existing panel (cumulative)
- `@panel+!:` = append a step and highlight that line in `highlight_color` (emphasize a key point)
- `@panel_close` = close the panel
- Only the single space right after each tag is the separator. Indentation after that is preserved.

**Emphasizing a number or keyword (`**token**`)**: wrap a token in `**...**` inside any panel
line to render just that token in `emphasis_color` (default red) at `emphasis_font_scale`
(default 160 = 1.6x). Use it to make a shocking figure pop, e.g. a victim count or amount.

```
@panel: Spam blasted to **2.5 million** inboxes
@panel+: **One click** drains the whole account
```

**Standalone telop (`@telop:`, #326)**: independent of the panel box, flashes a large
centered text for a few seconds. Write `@telop: 1900億ドル` inside a `<media>` block; it
anchors to the preceding dialogue and shows for `telop.duration` seconds (default 2.5).
Use it to make a single number pop on a slide that has no panel. Disabled by default
(`telop.enabled`). `@telop:` lines are excluded from audio/subtitles like panel lines.

Settings live in `config.json` under `overlay_panel`. It is bundled in the template with `enabled: true`. Episodes without `@panel` tags display nothing, so it is safe to keep enabled. Color, font, position, and fixed box size are adjustable.

**About the rendering paths**: The panel is burned in as ASS subtitles (`panel` / `panelbox` styles + vector drawing), so it renders on **both** the FFmpeg path and the Swift GPU engine path. The Swift engine draws all ASS layers via libass, so the panel is burned in through the same path as subtitles (verified 2026-06-01: both paths produce matching output on a real episode). You can therefore use the Swift GPU engine even for episodes that use panels.

Authoring policy (do's and don'ts) for the blackboard is documented in the `podcast-generator` / `podcast-validator` skills. For the specification, see the following in the pd2 repository.

- Usage: https://github.com/densuke/podcast-tool/blob/main/docs/reference/05-overlay-panel.md
- Spec: https://github.com/densuke/podcast-tool/blob/main/docs/specs/overlay-panel.md
- Viewer: open `docs/index.html` from the pd2 repository in a browser (requires a clone of the repository)

# Opening movie (OP teaser) creation

To create the OP (Frieren-style teaser) shown in PODCAST_INTRO, use the
`podcast-opening-generator` skill. This is a post-script step, run after `script.txt`
(MAIN1-5 body) is finalized.

Before starting, confirm:

- The body MAIN1-5 in `script.txt` is finalized (it is the source of fragments).
- One adopted title in `meta.txt` can be settled (the source of the `landing` line).

Core selection rules:

- From each MAIN section, bracket out the **two most impactful sentences** (~10 candidates total).
- Condense candidates into short hype fragments (avoid spoiling the body).
- Finally pick the **single strongest one** and place it near the end as the climax with
  `emphasis: true` and a large `font_size`.
- Fill the `fragments` in `opening-plan.json` with real text (the bundled file ships with placeholders like `(MAIN1 の最も伝えたい一言)`). Leaving the placeholders produces an `op.mp4` with dummy text burned in.
- **Present the filled `opening-plan.json` at the human audit gate together with the script and finalize there** (#256). No separate approval step; redo if rejected at the gate. Generate `op.mp4` after the gate passes.
- Also fill `opening_short.top_text` in `config.json` with the adopted title (main headline) from `meta.txt`. The template default is an empty string, so leaving it unset makes the teaser short's top text blank.
- Run `just opening` to generate `op.mp4`, then set PODCAST_INTRO to
  `<media file="op.mp4" mode="foreground">`.

> **Easy-to-forget fills (has happened before)**: both `fragments` in `opening-plan.json` and `opening_short.top_text` in `config.json` are empty or contain placeholders in the template. After the script and `meta.txt` are finalized, **always replace them with real values**. They sit outside the numbered checklist and are easy to skip.

See the `podcast-opening-generator` skill for the detailed procedure and schema.

If you want a vertical teaser short of the OP, run `just opening-short` after `op.mp4` is generated. It fits `op.mp4` into a 1080x1920 letterbox (full frame preserved, top/bottom margins) and burns in CTA text, producing `op-short.mp4`. Adjust the CTA text, colors, and font in the `opening_short` section of `config.json` (keep `top_text` filled with the adopted title as noted above).

> **Make the CTA a concrete benefit (#233)**: do not leave the bottom CTA `bottom_text` as a generic phrase like "watch the full video". Adding a **concrete benefit of watching** raises click-through. e.g. `How does a 20-year-old GPU save the cloud? Details in the full video`, writing the episode's strongest question/payoff in one line. Craft a sentence that hits the viewer's curiosity from the adopted title (`meta.txt`) or the body's climax, and put it in `opening_short.bottom_text`.

# Short video creation (YouTube Shorts)

When asked to create a short / vertical digest video, use the `podcast-short-generator`
skill (currently a **test-version** skill under `~/.agents/skills/`).

Before proceeding, confirm **both** preconditions:

- `trend.mp4` and `trend.srt` both exist in the episode directory.
- The two files were produced in the **same generation period** (their timestamps are
  close together). This ensures the `.srt` matches the current `.mp4` rather than being
  a leftover from an older build. If the timestamps diverge, regenerate the video and
  subtitles first so they match.

Only once both are confirmed, proceed with `podcast-short-generator`.

# About dictionary updates (`replace.csv`)

For terms likely to recur, you may add entries to this directory's `replace.csv`, but adding them to the bundled template for future reuse is preferred.

The podcast template lives in the pd2 repository:
- Path: `src/podcast_tool/templates/` (in densuke/podcast-tool)
- GitHub repository: `densuke/podcast-tool`

For reusable terms, also add the entry to the template's `replace.base.csv`
(`src/podcast_tool/templates/replace.base.csv`, in densuke/podcast-tool) and commit-and-push it.
