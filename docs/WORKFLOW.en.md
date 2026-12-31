# Collaboration Workflow

## Branch Model (from 2026-12-22)

- `main` is the release branch. GitHub Pages deploys from `main` only.
  Branch protection: no direct pushes, no force pushes, no deletion;
  changes land through a pull request. No human approval is required
  (0 approving reviews), so PRs can merge once checks pass.
- `dev` is the integration branch, created from `main`. Branch
  protection: no force pushes, no deletion.
- **Every task PR targets `dev` by default** (branch from `dev`).
- At the end of a stage/milestone, merge `dev` into `main` with a
  release PR, then tag/release from `main` and confirm the Pages
  deployment.
- Never push directly to `main`; never force-push `main` or `dev`.

Starting in Week 2, each acceptance task in the project plan follows this workflow. Week 1 was pushed directly to `main`, and its Issue and commit links have been backfilled.

## Tags and Releases (proactive, fixed 2026-12-25; Chinese notes 2026-12-30)

Do not wait to be asked: when accumulated changes are roughly enough
for a milestone, cut a tag and a GitHub Release on your own
initiative. "Roughly enough" means any of:

- a stage or milestone is complete (materials, a learning stage, a
  planned batch);
- a coherent user-visible batch has landed on `main` — e.g. a docs
  restructure, new tool documents, or a rendering overhaul — rather
  than a single small fix;
- enough smaller changes have piled up since the last release that
  the release notes would read as a real changelog, not one line.

Rules:

- Not every PR gets a release; small fixes ride along into the next
  one. When in doubt and the batch is coherent, release — roughly
  enough is enough.
- Tag from `main` only, after the merge to `main` and the Pages
  deployment have succeeded. Never tag `dev`.
- Version bump: minor (`v0.14.0`) for a feature/content batch, patch
  (`v0.13.1`) for a fix-only batch, major only on a deliberate
  decision. Stage-material tags keep the `stageN-vX.Y.Z` form.
- Release notes are in Chinese, multi-line: a one-sentence Chinese
  summary, a `-` list of the real changes since the previous tag
  grouped by theme, and a final `验证：` line with the verification
  result (tests / Pages). Never invent changes or numbers; if no
  verification record was kept, write `验证：未保留`.
- Before tagging: the batch is merged to `main`, tests pass, and the
  Pages deployment from `main` has succeeded. Only then create the
  tag and Release from `main`.
- After releasing, say so in the report (tag, title, what it covers)
  so it is visible without being asked.

## Root README Sync (fixed 2026-12-25)

- Whenever a change makes the root README inaccurate — new or
  removed sections, document/test counts, latest release, structure,
  features, or workflow rules — update the root README in the same
  batch, not as a later cleanup. This repository keeps two:
  `README.md` (Chinese, the default) and `README.en.md`
  (English); sync both.
- Check the READMEs against the change before opening the PR:
  counts, links, and feature descriptions must match what actually
  shipped. Never leave stale numbers or dead links in the README;
  if a count cannot be verified, drop the number instead of
  guessing.
- Cutting a tag/release (above) includes updating the latest-release
  mention in both READMEs before tagging, so the tagged tree already
  names its own version.
- A README-only correction still goes through the normal
  Issue / PR flow.

## Five Steps per Task

1. **Create an Issue**: Title and body in Chinese (proper nouns and
   code identifiers stay in English). Include the event ID in the
   title when there is one, for example `[W02-T01] Mock 与真实模型切换`,
   and write acceptance criteria in the body. Labels, assignee, and
   milestone as before. **Every Issue must carry a milestone**
   (Chinese milestone name, by week / stage / version, e.g.
   `工作流程`, `阶段 1`, `第 2 周：…`); an Issue without a milestone
   is not ready to start. Backfill the Issue number in the workspace
   event.
2. **Create a branch**: Create a task branch from `dev` named `weekN/wxx-txx-short-english`, for example `week2/w02-t01-model-client`.
3. **Commit**: Use the fixed commit style below. Include the Issue number in the title so GitHub automatically links it.

## Commit Message Style (fixed 2026-12-30, Chinese)

Language rule (fixed 2026-12-30): commit, Issue, and PR titles and
bodies are all in Chinese. Proper nouns and code identifiers
(FastAPI, schema, file paths, function names, ...) stay in English.
Labels, assignee, and milestone are unchanged. Historical commits
are not rewritten unless explicitly requested.

Every commit message is multi-line, exactly three parts: a Chinese
title line summarising the change in one sentence, a `-` change
list, and one `验证：` (verification) line with the real test result.

```text
中文标题一句概括 (#Issue)

- 第一处改动，一行一条
- 第二处改动

验证：workbench tests 58 passed
```

- Title: Chinese, one sentence; weekly tasks keep the event ID,
  e.g. `Mock 与真实模型切换 [W02-T01] (#Issue)`.
- Change list: one `-` line per change; say what changed, not how.
- `验证：` line: the actual verification run and its result (test count,
  Pages deployment, curl check). **Never invent a result** — if no
  verification was run or the record was not kept, write
  `验证：未保留` instead of guessing.

4. **Open a PR**: Target `dev` (not `main`). Title and body in
   Chinese, same title convention as the commit. In the body,
   describe what changed, how it was verified, and the related
   Issue (`Closes #N` automatically closes the Issue). Labels,
   assignee, and milestone as before.
5. **Merge and wrap up**: Merge into `dev` and delete the task branch. After merging, confirm the Issue is closed, mark the workspace event complete and bind the commit, then pull locally to synchronize.

## Roles

- The learner writes code and runs tests locally, then sends changed files to Muse.
- Muse writes files, reruns the full test suite, creates commits, pushes branches, and opens PRs. Write operations require the learner's approval.
- Keep keys only in the local `.env` file; never commit them to Git or send them in chat.

## Annotated-Image Specification (fixed 2026-12-25)

Learning documents in this repository follow this specification from
now on; the blog mirrors it in its own `docs/WORKFLOW.md`.

### Screenshots and UI images: VS Code callout style

- Convert screenshots and UI images to the VS Code official
  annotation style instead of dropping in a raw screenshot: white
  margin around the image, blue letter circles (A / B / C …), a blue
  box around each key element, and a leader line from the circle to a
  short Chinese explanation.
- Every annotated image carries a **caption below the image**
  (Markdown alt text renders as the caption), e.g.
  `Select skills: press Space to select fastapi, Enter to confirm`.
- Do **not** put numbered step text above the image
  (`1. Press Space to select…`, `2. Choose the install target…`): the callouts plus the caption
  already say it, and repeated `1.` numbering renders wrong.
- Replace long explanatory paragraphs with an annotated image where
  the content is a screen, a flow, or a terminal state. If there is
  no source screenshot, generate the annotated image instead of
  writing a wall of text. Annotated images replace screenshots
  one-for-one; do not pile up extra images.
- Theme variants (`-light` / `-dark` siblings, renderer picks by
  theme): screenshot-based annotated images are **never inverted** —
  the `-light` variant is the original image (white margin, dark
  screenshot, black side labels) so contrast and label colors stay
  intact; the `-dark` variant fills the margin with the screenshot
  window's own dominant dark color and turns side labels light, so
  the whole image is one dark card with no white frame and no
  transparent margin showing the page behind it. Only generated
  flat diagrams (black window, drawn text) get a near-white
  inverted `-light` variant.

### Code annotation diagrams

- Box the exact code fragment with a dashed border (2.5px), a
  translucent fill of the same color, and bold text in that color.
  Box only the fragment itself — e.g. only `uv add`, not the
  following `"fastapi[standard]"`.
- The legend uses the same colors as the boxes, one same-color pill
  per fragment, with the full explanation next to it.
- The diagram card stands alone; the legend sits **outside and below**
  the card inside a collapsible fold-quote (e.g. titled
  "What these commands do" or "What this code does"), never nested inside the
  card.
- Window-card style: three-color dots top-left, diagram name
  top-right, code left-aligned inside a centered box, JetBrains Mono,
  obvious high-contrast colors. The top-right name is always
  "Annotated diagram" — never the section heading (e.g. "Objectives for this section") or the
  document title.
- Multiline code blocks get an annotation diagram automatically
  at render time (`app/workbench/code_annot.py`, mirrored by the
  blog in `src/code-annot.js` — keep the two in sync). Judgement:
  only multiline Python with at least two recognisable constructs
  and at least one core construct (route, model class, dependency,
  parameter marker, ...). Terminal output, JSON responses,
  directory trees, pure import lists, trivial fragments, blocks
  inside content tabs, and blocks already followed by a
  hand-written diagram get none. Long blocks excerpt key lines
  only (⋯ between gaps), at most five legend entries, each
  explaining the actual fragment (path, method, parameters,
  constraints, status code) — never generic filler.

### Quote blocks

- Quote tint matches the left border, site-wide: a blue left border
  means a light-blue background (normal quotes and fold-quotes), a
  red left border means a light-red background (Note / Warning / Danger).
  The border itself stays solid blue/red — it is not the same color
  as the background.
- Supplementary knowledge points (added by the user or by Muse)
  always go in a fold-quote (`<details class="fold-quote">`),
  collapsed by default, titled `Supplement: …`. Never mix supplementary
  content into the official tutorial body text.
- Unordered lists go in a plain fold block
  (`<details class="fold-list">` with a `<summary>` title),
  collapsed by default — **not** a fold-quote. The two are
  separate: fold-list = lists (neutral card, no blue quote tint);
  fold-quote = supplementary knowledge points only.

### Tables

- No redundant title line above a table: the header row already names
  the columns, so do not repeat them as a caption line
  (e.g. `终端信息 · 含义 · 下一步` above the same header row).

### Learning-video notes (fixed 2026-12-30)

- One full-frame screenshot per screen / PPT change; never crop.
- Chapter headings follow the **learning route** (install -> first
  endpoint -> routes -> parameters -> models -> docs), not the
  playback timeline. No timestamp-by-timestamp headings.
- Every screenshot carries a **figure title** below the image: the
  Markdown alt text renders as that title line (e.g.
  `![Install command: fastapi and uvicorn](images/09-0049.jpg)`). Empty alt
  means no title renders — never leave video screenshots with empty
  alt. The title names the screen's topic in one short line.
- Directly under the figure title, keep the timestamp line as a
  jump link to that second of the original video:
  `<small>[Video MM:SS](https://www.youtube.com/watch?v=<id>&t=<seconds>s)</small>`.
  Do not restyle or drop it.
- Each chapter opens with a paraphrase in our own words of what
  the author means (complete, coherent, matched to the
  screenshots) — never a sentence-by-sentence translation and
  never the subtitle transcript pasted in full.
- No figure captions beyond the title + timestamp lines.
  Below them, transcribe what the screen shows: code, commands,
  terminal output, page text.
- Keep the video link at the top; the summary must be complete.
- Unordered lists in video notes (video info, learning route,
  outdated-point reminders) use the plain fold block
  (`details.fold-list`), never the fold-quote.

### Order of work

- Change the workbench (this repository) first and push `dev` so the
  local preview picks it up; Issue / PR / merge to `main` continue in
  the background. Sync the blog afterwards with the same content.
