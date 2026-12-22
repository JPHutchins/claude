# First run in a repository

Read what the repository already answers, then ask the user for the rest in one message: the settings with no default, the merge gate and the permission rule. Done when the settings file is written, and the gate and the rule are each in place or declined.

## Settings

Write `~/.config/orchestrate/<owner>/<repo>.md`, one row for each setting. It is private: it is never committed, and never quoted in a record.

| Setting                                                          | Default                                                    |
| ---------------------------------------------------------------- | ---------------------------------------------------------- |
| Records: GitHub, Linear, or a short description of another place | ask                                                        |
| Epic and decision log in that place                              | ask                                                        |
| Check command to run before each report                          | ask                                                        |
| First review of a slice                                          | `/code-review xhigh --include-nits --include-pre-existing` |
| Review of a fix round                                            | `/code-review medium --include-nits`                       |
| Send-backs before the slice goes to the user                     | 2                                                          |
| Worker checkout: its own worktree, or the main checkout          | its own worktree                                           |
| Branch prefix                                                    | `slice-`                                                   |
| Merge method                                                     | merge commit                                               |
| Extra stops for the user, budgets included                       | none                                                       |
| Reading list for workers                                         | none                                                       |

The file's table has a third column, `From`: who set the value, the date, and where it was decided. A value that nobody chose says `default`. Update the row whenever the user changes one.

Before you offer the main checkout, look for `Stop` hooks that change files. They run there at the end of each of your replies, on the worker's half-finished work, so name them to the user.

## Merge gate

GitHub refuses a merge until the project's own checks and `orchestrate/verified` have passed on the head commit. Tell the user what it costs before asking:

- Every PR into the default branch needs the status, their own and a bot's included.
- Direct pushes to that branch are refused, and admins get no bypass.
- Squash and rebase merges are turned off for the whole repository, PRs into other branches included.
- A private repository needs a paid GitHub plan. Without one GitHub answers 403: say that nothing enforces the gate there, and keep setting the status anyway.

Offer one option, off by default: `strict_required_status_checks_policy`, which refuses a PR that is behind the default branch. Every merge then costs each other open PR a rebase, a CI run and a verification.

Name only checks that report on every PR under a fixed name. A project whose job names change needs one last job that stands for all the others and fails unless each one succeeded. Until it has one, a missing name would block every PR.

The commands are for merge commits. Another merge method in the settings changes the three flags and `allowed_merge_methods` to match.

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
          { "context": "<check>" }
        ]
      }
    }
  ]
}
```

Read the ruleset back, and tell the user which checks it requires.

## Permission rule

A fix round ends in a force push to the worker's own branch. Unless the user's permission rules already allow that, offer to add `Bash(git push --force-with-lease origin <prefix>*)` to the repository's `.claude/settings.local.json`, once git ignores that file. A rule there reaches the workers in their worktrees. Tell the user that its `*` also matches a push to another branch, such as `<prefix>x:release`, and that the merge gate refuses that for the default branch only. Recommend the rule only when the gate is on and no other branch needs protecting.
