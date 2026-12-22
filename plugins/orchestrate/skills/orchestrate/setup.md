# First run in a repository

Read what the repository already answers, and work out which worker checkout to recommend. Then ask the user for the rest together: the settings with no default, the worker checkout when you recommend against the default, the project rules, the permission rule, and what to do with work already under way. Done when the settings file has every row and the project rules, and the permission rule is in place, declined, or waiting for the merge gate.

## Settings

Write `~/.config/orchestrate/<owner>/<repo>.md`, one row for each setting. It is private: it is never committed, and never quoted in a record.

| Setting                                                          | Default                                                    |
| ---------------------------------------------------------------- | ---------------------------------------------------------- |
| Records: GitHub, Linear, or a short description of another place | ask                                                        |
| Epic and decision log in that place                              | ask, and offer to open one when there is none              |
| Check command to run before each report                          | ask                                                        |
| First review of a slice                                          | `/code-review xhigh --include-nits --include-pre-existing` |
| Review of a fix round                                            | `/code-review medium --include-nits`                       |
| Send-backs before the slice goes to the user                     | 2                                                          |
| Worker checkout: its own worktree, or the main checkout          | its own worktree                                           |
| Branch prefix                                                    | `slice-`                                                   |
| Merge method                                                     | merge commit                                               |
| Merge gate                                                       | ask                                                        |
| Extra stops for the user, budgets included                       | none                                                       |
| Reading list for workers                                         | none                                                       |

The file's table has a third column, `From`: who set the value, the date, and where it was decided. A value that nobody chose says `default`. Update the row whenever the user changes one.

The merge gate's row is `on`, `declined`, `unavailable`, or `approved, waiting for <what>`, with `strict` added when the user chose that option.

## Project rules

The table can't foresee how every project is run. Below it, the file has a `Project rules` section for the rest: one bullet for each standing rule, with whom it binds (you, the workers, the checker) and where it is from. A rule that already has a home, such as the decision log, is a link and a few words. Show the user the ones you find in the repository, ask what else is particular to this project, and write down what they confirm. Examples of what belongs there:

- a review bot: who answers it, when it is satisfied, and what becomes of a finding after that
- hours in which nothing may be pushed or merged
- a check that is too slow for a worker, and is left to CI
- small leftovers that go on one shared issue

## Work already under way

The project may have been orchestrated before, without this skill.

- **Older instructions**, in `CLAUDE.md` and Claude's memory, load in every session next to this skill. Show the user where they disagree with it. The settings and project rules among them go into the settings file. Offer to retire what the skill replaces, and ask before you change any of the old text, since others may read a committed file.
- **Open PRs**: ask which of them are slices, and adopt those as "Open" says.
- **Running workers** go into the state file. "Open" says how to take them up.

## Worker checkout

Recommend the main checkout for the first of these that holds:

1. **The checks run only through a tool that is tied to the folder this session was opened in**, such as an MCP server.
2. **The build output doesn't fit on the disk** once for each worker that may run at the same time, and once more for your scratch worktree. The main checkout's output is the most that a fresh one should take.
3. **The check command fails in a worktree.** Try it in a scratch one of the default branch under `.claude/worktrees/`, where the workers get theirs, after the project's install step. Compare its output with CI's: a tool that skips hidden or ignored directories finds no files there, and fails, or passes without having checked anything. The user may rather have that fixed first, as a chore. Before you remove the worktree, measure its build output and check that against 2 again.

The reason goes in the row's `From` column, so that the choice is looked at again once it no longer holds.

Before you offer the main checkout, look for `Stop` hooks that change files. They run there at the end of each of your replies, on the worker's half-finished work, so name them to the user.

## Merge gate

GitHub refuses a merge until the project's own checks and `orchestrate/verified` have passed on the head commit. Tell the user what it costs before asking:

- Every PR into the default branch needs the status, their own and a bot's included.
- Direct pushes to that branch are refused, and admins get no bypass. Name to the user what pushes there now. `gh api 'repos/<owner>/<repo>/activity?ref=refs/heads/<default branch>&activity_type=push&time_period=quarter'` lists the pushes that weren't PR merges, and a release command may make one too.
- Squash and rebase merges are turned off for the whole repository, PRs into other branches included.
- A private repository needs a paid GitHub plan. Without one GitHub answers 403: say that nothing enforces the gate there, write `unavailable` in its row, and keep setting the status anyway.

Offer one option, off by default: `strict_required_status_checks_policy`, which refuses a PR that is behind the default branch. Every merge then costs each other open PR a rebase, a CI run and a verification.

Name only checks that report on every PR under a fixed name. A project whose job names change needs one last job that stands for all the others, and fails when any of them failed or was cancelled:

```yaml
passed:
  needs: [<every other job in this file>]
  if: always()
  runs-on: <the image your other jobs use>
  steps:
    - if: contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')
      run: exit 1
```

Without `always()`, a failure in another job skips this one, and GitHub counts a skipped check as passed. List every job, the ones that some PRs skip included, since one left out can fail unseen. A job that is skipped by mistake passes too, so add `|| contains(needs.*.result, 'skipped')` where no listed job is ever skipped on purpose. `needs` reaches no other workflow file: each file that runs on every PR gets such a job, under a name of its own, and the ruleset requires all of those.

Until the project has that job, a missing name would block every PR. So record the gate as waiting for it, and make the job the first chore. Plant a fault in another job and see `passed` fail, then merge the chore. An open PR whose last CI run is older than the job doesn't report it, not even after a re-run. Merge the verified ones, and rebase the others or close and reopen them. Then turn the gate on.

The commands are for merge commits without the strict option. Another merge method in the settings changes the three flags and `allowed_merge_methods` to match, and `strict` sets the policy to `true`.

```
gh api -X PATCH repos/<owner>/<repo> -F allow_merge_commit=true -F allow_squash_merge=false -F allow_rebase_merge=false
gh api -X POST repos/<owner>/<repo>/rulesets --input <file>
```

```json
{
  "name": "orchestrate",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [],
  "conditions": {
    "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] }
  },
  "rules": [
    {
      "type": "pull_request",
      "parameters": {
        "allowed_merge_methods": ["merge"],
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_approving_review_count": 0,
        "required_review_thread_resolution": false
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": false,
        "required_status_checks": [
          { "context": "orchestrate/verified" },
          { "context": "<check>", "integration_id": 15368 }
        ]
      }
    }
  ]
}
```

15368 is GitHub Actions. Without an id, anyone who can write to the repository can set a passing status under the check's name. For a check from another app, `gh api repos/<owner>/<repo>/commits/<sha>/check-runs --jq '.check_runs[]|[.name,.app.id]|@tsv'` shows the id. `orchestrate/verified` stays without one, since you set it with the user's login.

Read the ruleset back, set the row to `on`, and tell the user which checks it requires. See it work on the next PR that is ready, has no conflict and has passed CI: until it has the status, `gh pr view <number> --json mergeStateStatus` answers `BLOCKED`.

## Permission rule

A fix round ends in a force push to the worker's own branch. Unless the user's permission rules already allow that, offer to add `Bash(git push --force-with-lease origin <prefix>*)` to the repository's `.claude/settings.local.json`, once git ignores that file. A rule there reaches the workers in their worktrees. Tell the user that its `*` also matches a push to another branch, such as `<prefix>x:release`, and that the merge gate refuses that for the default branch only. Recommend the rule only when the gate is on and no other branch needs protecting. While the gate waits, the rule waits with it: offer it when you turn the gate on. The branch of an adopted PR seldom has the prefix, and needs a rule of its own.
