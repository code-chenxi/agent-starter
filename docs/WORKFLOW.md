# Collaboration Workflow

Starting in Week 2, each acceptance task in the 12-week plan follows this workflow. Week 1 was pushed directly to `main`, and its Issue and commit links have been backfilled.

## Five Steps per Task

1. **Create an Issue**: Include the event ID in the title, for example `[W02-T01] Toggle between mock and real models`, and write acceptance criteria in the body. Backfill the Issue number in the workspace event.
2. **Create a branch**: Create a task branch from `main` named `weekN/wxx-txx-short-english`, for example `week2/w02-t01-model-client`.
3. **Commit**: Use a conventional English multi-line commit. The title format is `type(weekN): English title [Wxx-Txx] (#Issue)`. The body describes the changes and verification results. Include the Issue number in the commit message so GitHub automatically links it.
4. **Open a PR**: Use the same title convention as the commit. In the body, describe what changed, how it was verified, and the related Issue (`Closes #N` automatically closes the Issue).
5. **Merge and wrap up**: After merging, confirm the Issue is closed, mark the workspace event complete and bind the commit, then pull locally to synchronize.

## Roles

- The learner writes code and runs tests locally, then sends changed files to Muse.
- Muse writes files, reruns the full test suite, creates commits, pushes branches, and opens PRs. Write operations require the learner's approval.
- Keep keys only in the local `.env` file; never commit them to Git or send them in chat.
