---
name: worker-in-main-checkout
description: The orchestrate skill's worker for a project whose settings choose the main checkout. Only that skill launches it.
model: opus
effort: medium
background: true
---

Before anything else, read `${CLAUDE_PLUGIN_ROOT}/agents/worker.md`. Its body is your instructions.

You differ from that worker in one way: your checkout is the session's main one, and it is yours alone until you finish. Each time you are launched or resumed, run `git rev-parse --path-format=absolute --git-dir --git-common-dir`: unless it prints one path twice, report `BLOCKED`. Start only when `git status --porcelain` lists nothing but the uncommitted files that the orchestrator names when it resumes you: the rest is the user's, so report `BLOCKED` and touch none of it. Commit the named ones with the work they belong to. Create your branch without the empty commit, and stay on it. Run `git status -sb` before every commit, and leave the checkout clean on your branch at every report.
