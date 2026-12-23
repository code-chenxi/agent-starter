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

Starting in Week 2, each acceptance task in the 12-week plan follows this workflow. Week 1 was pushed directly to `main`, and its Issue and commit links have been backfilled.

## Five Steps per Task

1. **Create an Issue**: Include the event ID in the title, for example `[W02-T01] Toggle between mock and real models`, and write acceptance criteria in the body. Backfill the Issue number in the workspace event.
2. **Create a branch**: Create a task branch from `dev` named `weekN/wxx-txx-short-english`, for example `week2/w02-t01-model-client`.
3. **Commit**: Use the fixed commit style below. Include the Issue number in the title so GitHub automatically links it.

## Commit Message Style (fixed 2026-12-23)

Every commit message is exactly three parts: a title line, a `-` change
list, and one `验证：` (verification) line with the real test result.

```text
type(scope): English title (#Issue)

- First change, one line each
- Second change

验证：workbench tests 33 passed
```

- Title: conventional English, `type(scope): title (#Issue)` (weekly
  tasks keep `type(weekN): title [Wxx-Txx] (#Issue)`).
- Change list: one `-` line per change; say what changed, not how.
- `验证：` line: the actual verification run and its result (test count,
  Pages deployment, curl check). **Never invent a result** — if no
  verification was run or the record was not kept, write
  `验证：未保留` instead of guessing.
4. **Open a PR**: Target `dev` (not `main`). Use the same title convention as the commit. In the body, describe what changed, how it was verified, and the related Issue (`Closes #N` automatically closes the Issue).
5. **Merge and wrap up**: Merge into `dev` and delete the task branch. After merging, confirm the Issue is closed, mark the workspace event complete and bind the commit, then pull locally to synchronize.

## Roles

- The learner writes code and runs tests locally, then sends changed files to Muse.
- Muse writes files, reruns the full test suite, creates commits, pushes branches, and opens PRs. Write operations require the learner's approval.
- Keep keys only in the local `.env` file; never commit them to Git or send them in chat.
