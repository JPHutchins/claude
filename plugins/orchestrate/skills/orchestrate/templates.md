# Templates

Write each body to a file in the scratchpad and post it from there, since a shell runs the backticks in an inline one. Where `gh issue` or `gh pr` fails with a Projects (classic) error, `gh api` still works. Any disclosure that the user's instructions ask of a post goes above the template.

A reader has a minute. What they must know comes first, and the evidence goes in `<details>`.

## Decision record

On the issue the round was about.

```
**Decisions, round <n>.**

1. <decision>. <reason>
2. …

Deferred: <what>, in <issue link>. Or: none.

<details><summary>Questions and options</summary>

<each question, the options, the recommendation and the answer>
</details>
```

## Handoff

On the slice's issue. It holds links, not copies, so that the spec has one home.

```
**Handoff: <slice>**

Spec: <links to the decision records and rulings>
Goal: <one sentence, and what "done" looks like>
Out of scope: <items, each with its issue>

1. Measure: <the premises to test, and the baseline numbers to take>
2. Build, in this order: <items>
3. Report: <the numbers and proofs wanted>
```

## Launch prompt

The Agent call's prompt, private to the worker. Wind-down tells a worker apart by its first eight words, so they name the slice.

```
<Slice, topic and repository in eight distinct words>

Handoff: <link>
Rulings: <links to every one since, or none yet>
Branch: <prefix><slice>, new | already pushed: continue it
Start at: Measure | Plan | Build | Review | a fix round
Check: <command from the settings>
First review: <command from the settings> | already done, its findings are in the PR body
Fix-round review: <command from the settings>
Read first: <the settings' reading list>
Private values: <any, or none>
You may, without asking: commit to your branch, push it, force-push it with --force-with-lease, open its PR, edit that PR's body, mark it ready, and comment on it and on <the slice's issue>. Nothing else leaves this machine.
```

## Verification

A comment on the PR.

```
**<PASS | PASS+NOTES | FAIL>** at <full commit sha>. <The gaps or notes in one line>

<details><summary>What was checked</summary>

Checks: <the run, and that every one passed on this commit>
Spec: <the checker's table>
Numbers: <each claim, and how it was reproduced>
Gaps: <numbered, each with file and line, and what would close it>
</details>
```

## Merge record

On the epic.

```
**Merged <PR>: <slice>**, as <merge commit>.

Changed: <what is different now>
Verified: <link>
Found on the way: <what, and its issue>. Or: none.
Next: <slice>
```
