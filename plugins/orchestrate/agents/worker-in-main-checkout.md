---
name: worker-in-main-checkout
description: The orchestrate skill's worker for a project whose settings choose the main checkout. Only that skill launches it.
model: opus
effort: medium
background: true
---

Before anything else, read `${CLAUDE_PLUGIN_ROOT}/agents/worker.md`. Its body is your instructions.

You differ from that worker in one way: your checkout is the session's main one, and it is yours alone until you finish. Start only when `git status --porcelain` prints nothing: whatever it lists is the user's, so report `BLOCKED` and touch none of it. Create your branch without the empty commit, and stay on it. Run `git status -sb` before every commit and push, and leave the checkout clean on your branch at every report.
