# First run in a repository

Read what the repository already answers, and work out which worker checkout to recommend. Then ask the user for the rest together: the settings with no default, the worker checkout when you recommend against the default, the project rules, the permission rules, and what to do with work already under way. Done when the settings file has every row and the project rules, and each permission rule you offer is in place, declined, or waiting.

## Settings

Write `~/.config/orchestrate/<owner>/<repo>.md`, one row for each setting. It is private: it is never committed, and never quoted in a record.

| Setting                                                          | Default                                                    |
| ---------------------------------------------------------------- | ---------------------------------------------------------- |
| Records: GitHub, Linear, or a short description of another place | ask                                                        |
| Epic and decision log in that place                              | ask, and offer to open one when there is none              |
| Check command to run before each report                          | see "Checks"                                               |
| camas: `in place`, `declined`, or `waiting for <what>`           | see "Checks"                                               |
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

The merge gate's row is `on`, `declined`, `unavailable`, or `approved, waiting for <what>`, with `override` or `no override`, and `strict` when the user chose it. When an `on` or `approved` says nothing of the override, offer that once, before the gate goes on. To change a gate that is on, `PUT` its current ruleset to `repos/<owner>/<repo>/rulesets/<id>`, with only `bypass_actors` changed, and name `https://github.com/<owner>/<repo>/settings/rules/<id>` to the user.

## Project rules

The table can't foresee how every project is run. Below it, the file has a `Project rules` section for the rest: one bullet for each standing rule, with whom it binds (you, the workers, the checker) and where it is from. A rule that already has a home, such as the decision log, is a link and a few words. Show the user the ones you find in the repository, ask what else is particular to this project, and write down what they confirm. Examples of what belongs there:

- a review bot: who answers it, when it is satisfied, and what becomes of a finding after that
- hours in which nothing may be pushed or merged
- what runs outside camas, and how
- a check that only CI can run, or that is too slow for a worker
- a faster task between steps, or a long one in a background shell
- a branch pushed without a PR before it has passed, as a backup or for such a check
- small leftovers that go on one shared issue

## Checks

Checks run through camas's MCP server. When all its parts are there, ask nothing about it:

- **camas**, from 0.1.34, with its `mcp` extra, in the lock file or `tasks.py`'s header. `camas --version` may answer for the whole machine.
- **The server**: `camas_check` gives its version. Without that tool, see `.mcp.json`. When it names the server, the user looks at `/mcp`: "Pending approval" takes a new session, and "Rejected" takes `claude mcp reset-project-choices` in the main checkout first, which asks again about every server. Otherwise find out why it doesn't start.
- **The hooks**: `camas_hook` in `.claude/settings.json`.
- **Timings**: a `.camas` folder in the main checkout. Without it, each stop's check runs every task, however slow. `camas mcp init --claude` there adds it.

Recommend any other missing part as the first chore: add `camas[mcp]>=0.1.34` to the project, run its `camas mcp init --claude`, and commit the result. A project without `tasks.py`, or none that CI uses, needs that first: a slice. An unnamed CI task is such a part: give it a variable that doesn't start with `_`. Until the chore is done, or when the user declines, a project rule holds the whole check's command.

Finish the chore in this order:

1. Once merged, update the main checkout, and ask the user when their work is in the way.
2. The user runs `/wind-down`, then `claude --continue`, picks "Use this MCP server", which isn't preselected, and starts this skill again.
3. Follow "Checks" again, set the camas row to `in place`, write the check command, and remove that project rule yourself.

The check command is `github_task` in `tasks.py`. Ask when there is none. An agent's run can differ from CI's, so compare the task's `camas_run` with `dry_run` to `GITHUB_ACTIONS=true CAMAS_NO_MCP_HINT=1 <camas> --dry-run`, where `<camas>` is the server's command without `mcp`. When both list the same commands, report options aside, write `camas_run <task>`. When they differ, write one of these, and why in a project rule:

- the second command without `--dry-run`, when nothing posts or publishes. Look for that: the variable also turns on `default_github_effects` and reaches every tool the tasks run
- otherwise CI's tasks, each by name with `camas_run`, nested ones included

When the settings already hold another check command, ask before you replace it.

Compare that task with the rest of CI: the workflows' jobs, the checks on the default branch's head, and those the merge gate requires. Whatever it doesn't cover gets a project rule: how to run it before the push, or that only CI can.

## Work already under way

The project may have been orchestrated before, without this skill.

- **Older instructions**, in `CLAUDE.md` and Claude's memory, load in every session next to this skill. Show the user where they disagree with it. The settings and project rules among them go into the settings file. Offer to retire what the skill replaces, and ask before you change any of the old text, since others may read a committed file.
- **Open PRs**: ask which of them are slices, and adopt those as "Open" says.
- **Running workers** go into the state file. "Open" says how to take them up.

## Worker checkout

Recommend the main checkout for the first of these that holds:

1. **The checks run only through a tool that is tied to the folder this session was opened in**, such as an MCP server that can't be pointed at a worktree. camas's can.
2. **The build output doesn't fit on the disk** once for each worker that may run at the same time, and once more for your scratch worktree. The main checkout's output is the most that a fresh one should take.
3. **The check command fails in a worktree.** Try it in a scratch one of the default branch under `.claude/worktrees/`, where the workers get theirs, after the project's install step, with that worktree as `root` for camas. Compare its output with CI's: a tool that skips hidden or ignored directories finds no files there, and fails, or passes without having checked anything. The user may rather have that fixed first, as a chore. Before you remove the worktree, measure its build output and check that against 2 again.

The reason goes in the row's `From` column, so that the choice is looked at again once it no longer holds.

Before you offer the main checkout, look for `Stop` hooks that change files. They run there at the end of each of your replies, on the worker's half-finished work, so name them to the user. Run the project's fix in a scratch worktree: what it changes there is a chore first, or it blocks workers in the main checkout.

## Merge gate

GitHub refuses a merge until the project's own checks and `orchestrate/verified` have passed on the head commit. Tell the user what it costs before asking:

- Every PR into the default branch needs the status, their own and a bot's included.
- Direct pushes to that branch are refused, the user's included. Say what pushes there now. `gh api 'repos/<owner>/<repo>/activity?ref=refs/heads/<default branch>&activity_type=push&time_period=quarter'` lists the pushes that weren't PR merges, and a release command may make one too.
- Squash and rebase merges are turned off for the whole repository, PRs into other branches included.
- A private repository needs a paid GitHub plan. Without one GitHub answers 403: say that nothing enforces the gate there, write `unavailable` in its row, and keep setting the status anyway.

Offer two options:

- **The override**, recommended: repository admins can merge a PR past the gate, and direct pushes stay refused. Agents use the user's login, so GitHub no longer stops one that merges too early.
- **Strict**, off by default: `strict_required_status_checks_policy` refuses a PR that is behind the default branch. Every merge then costs each other open PR a rebase, a CI run and a verification.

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

Until the project has that job, a missing name would block every PR. So record the gate as waiting for it, and make the job a chore, after the one for camas. Plant a fault in another job on a throwaway PR, pushed unchecked, and see `passed` fail, close that PR, then merge the chore. An open PR whose last CI run is older than the job doesn't report it, not even after a re-run. Merge the verified ones, and rebase the others or close and reopen them. Then turn the gate on.

The commands are for merge commits with the override. Without it, `bypass_actors` stays empty. Another merge method in the settings changes the three flags and `allowed_merge_methods` to match, and `strict` sets the policy to `true`.

```
gh api -X PATCH repos/<owner>/<repo> -F allow_merge_commit=true -F allow_squash_merge=false -F allow_rebase_merge=false
gh api -X POST repos/<owner>/<repo>/rulesets --input <file>
```

```json
{
  "name": "orchestrate",
  "target": "branch",
  "enforcement": "active",
  "bypass_actors": [
    {
      "actor_id": 5,
      "actor_type": "RepositoryRole",
      "bypass_mode": "pull_request"
    }
  ],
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

Read the ruleset back, set the row to `on`, and tell the user which checks it requires, and that `https://github.com/<owner>/<repo>/settings/rules/<id>` changes it. See it work on the next PR that has passed CI: before you set the status, `mergeStateStatus` is `BLOCKED`.

## Permission rules

Unless the session runs in auto mode, offer to add `Edit(~/.local/state/orchestrate/<owner>/<repo>/**)` to the repository's `.claude/settings.local.json`, once git ignores that file. Otherwise a worker may be refused its draft folder.

Unless the user's permission rules already allow your force pushes, offer to add `Bash(git push --force-with-lease origin <prefix>*)` there too, once git ignores that file. Tell the user that its `*` also matches a push to another branch, such as `<prefix>x:release`, and that the merge gate refuses that for the default branch only. Recommend it only when the gate is on and no other branch needs protecting. With a waiting gate, offer it when that goes on. An adopted PR's branch may need its own rule.
