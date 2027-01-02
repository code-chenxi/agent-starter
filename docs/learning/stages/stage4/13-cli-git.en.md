# 13 Command Line and Git Basics

> Reference sources: the official Git documentation and the conceptual framework of *Pro Git*; companion code: `companion-lab/13-cli-git/main.py` (prints a cheat sheet). This text is originally worded, borrowing only the conceptual framework and copying no original text.

## Lesson goals

- Be familiar with basic terminal operations: directories, paths, pipes, redirection;
- Understand Git's three-area model and independently complete the daily commit flow;
- Use .gitignore to keep files that should not enter the repository out;
- When state looks wrong, know to run status first, and how to inspect and undo.

## Command line basics

The terminal is the type-to-operate interface to the computer. Most common: `pwd` shows the current directory (Windows cmd uses `cd` with no arguments), `ls`/`dir` lists files, `cd path` changes directory, `cd ..` goes up one level, `mkdir` creates a directory. Paths are absolute (`D:\Dev\agent-starter`, starting from the drive letter) or relative (`docs/learning`, from the current directory); wrap paths containing spaces in quotes.

The pipe `|` feeds one command's output into the next, e.g. `git log --oneline | head`; redirection `>` writes output into a file, overwriting, and `>>` appends. Environment variables are system-level key-value config; `echo $PATH` (Windows: `echo %PATH%`) shows the command search path. Project secrets go in a .env file that never enters Git and is read at program startup.

## Git's three-area model

```text
working tree (edit files) --git add--> staging area (select) --git commit--> repository (archive)
```

`git status` shows the state of all three areas anytime; it is the command you should run first. `git add file` puts changes into the staging area, `git add .` puts everything in; `git commit -m "message"` archives the staging area as a version. Commit messages state what was done; the project convention is Chinese multi-line messages with the Issue number in the title.

## Daily flow: add / commit / push / pull

The fixed daily routine is one chain:

```bash
git pull                 # pull the latest from remote first, avoid editing on stale code
# ... edit code, run tests ...
git status               # see which files changed
git diff                 # confirm the changes line by line
git add <file>           # select changes to commit into the staging area
git commit -m "message"  # archive as a version
git push                 # push to remote
```

Key points: pull before starting; status+diff to confirm before committing; add by selecting files rather than blindly `git add .` (which easily sweeps in temp files and secrets); write commit messages that say what was done; and only push syncs to remote — commit without push leaves changes only on your own machine.

## .gitignore

Not every file belongs in the repository: virtual environments, caches, secrets, and system files must stay out, via `.gitignore` at the repository root:

```text
.venv/
__pycache__/
*.pyc
.env
.DS_Store
```

One pattern per line; a trailing `/` means a directory, and `*` is a wildcard. Two pitfalls: first, once a file is already tracked by Git, adding it to .gitignore has no effect — first untrack it with `git rm --cached file`; second, if a secret like .env is ever committed into history, deleting the file is not enough — it remains in history and the secret must be rotated. So write .gitignore before the first add.

## Syncing and branches

`git pull` fetches new remote commits and merges them locally; `git push` pushes local commits to remote. A branch is a parallel version line: `git switch -c feature` creates and switches to a new branch, `git switch main` switches back, `git branch` lists branches. The project flow is one branch per task, merged via PR, then the branch deleted, leaving only main and dev on the remote.

## Inspecting and undoing

`git log --oneline` shows commit history one per line; `git diff` shows unstaged changes, `git diff --staged` staged ones; `git restore file` discards uncommitted changes (unrecoverable — use with care); `git restore --staged file` moves a file out of the staging area. In a merge conflict, <<<<<<< markers appear in the file; manually choose which side to keep, then add+commit.

## Hands-on exercises

1. Run `companion-lab/13-cli-git/main.py` and type through pwd, cd, and ls in the terminal against the cheat sheet;
2. In any practice repository, change a file and walk the full status → diff → add → commit flow;
3. Write a .gitignore for the practice repository blocking .env, create a .env file, and confirm status does not show it.

## Common pitfalls

- Blindly `git add .`, committing .env and temp files along with everything;
- Committing without checking status/diff, including changes that should not be committed;
- Pulling with uncommitted local changes, causing conflicts or rejection — commit or stash first, then pull;
- `git restore` discards uncommitted changes irrecoverably; think before pressing Enter;
- Writing .gitignore too late: rules have no effect on already-tracked files, and a secret that entered history must be rotated.

## Project cross-reference

Locally you click Pull in openidea to sync the commits Chenxi pushes, then write code and run tests; pushing, Issues, PRs, and branch deletion are done by Chenxi. Understanding the three areas and status is for making sense of the IDE's Git panel and error messages, without being confused by state.

## Summary

The command line is the typing interface for operating the computer; paths, pipes, and redirection are the basics. Git's three-area model plus the daily flow (pull → edit → status/diff → add → commit → push) covers ninety percent of scenarios, and writing .gitignore early keeps environments, caches, and secrets out.

## Chapter self-check

1. You changed a file but did not add it; what state is it in status? Will commit include it?
2. What happens when you pull with uncommitted local changes?
3. Can changes undone by restore be recovered?
4. What is the daily flow order? Why pull first?
5. Why does adding an already-tracked file to .gitignore not work? What do you do?

<details><summary>Answers</summary>

1. Unstaged modification; commit only commits the staging area and does not include it.
2. Possible conflicts or rejection; commit or stash first, then pull.
3. No — discarded uncommitted changes are unrecoverable.
4. pull → edit → status/diff → add → commit → push; pulling first avoids editing on stale code and reduces conflicts.
5. .gitignore only applies to untracked files; first untrack with git rm --cached, and rotate any secret that entered history.

</details>
