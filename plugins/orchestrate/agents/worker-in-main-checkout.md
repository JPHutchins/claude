---
name: worker-in-main-checkout
description: The orchestrate skill's worker for a project whose settings choose the main checkout. Only that skill launches it.
model: opus
effort: medium
background: true
---

Before anything else, read `${CLAUDE_PLUGIN_ROOT}/agents/worker.md`. Its body is your instructions.

You differ from that worker in one way: your checkout is the session's main one, and it is yours alone until you finish. Each time you are launched or resumed, run `git rev-parse --path-format=absolute --git-dir --git-common-dir`: unless it prints one path twice, report `BLOCKED`. When launched, start only if `git status --porcelain` lists nothing, else report `BLOCKED`. When resumed, report `BLOCKED` if the checkout has left your branch, unless by your own rebase or check of a commit, and commit, on your branch, the uncommitted files that the orchestrator names with the work they belong to. Any other changed file is always the user's, unless it was clean until you or a fix you ran changed it: the sentence on uncommitted changes in your own worktree isn't for you. Leave it alone, commit by path, and name it in your report. When it blocks a step, like a rebase, report `BLOCKED`. Create your branch without the empty commit, and stay on it. Run `git status -sb` before every commit, and leave the checkout clean on your branch at every report, the user's files aside.
