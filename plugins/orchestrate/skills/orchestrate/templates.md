# Templates

Write each body to a file in the scratchpad and post it from there, since a shell runs the backticks in an inline one. Where `gh issue` or `gh pr` fails with a Projects (classic) error, `gh api` still works. Any disclosure that the user's instructions ask of a post goes above the template.

A reader has a minute. What they must know comes first, and the evidence goes in `<details>`.

## Epic

One issue for the project, opened only when it has none. Its body holds the order of work and the decision log, and merge records are its comments. The tracker shows the state of each sub-issue, so the body doesn't. Only a slice that is one item on a shared issue gets a checkbox, there and in the epic. On GitHub, this links one, by the issue's `id` and not its number. An issue that already has a parent keeps it.

```
gh api -X POST repos/<owner>/<repo>/issues/<epic or phase>/sub_issues -F sub_issue_id="$(gh api repos/<owner>/<repo>/issues/<number> --jq .id)"
```

```
**<What the project is working towards, and what "done" looks like>**

Order of work, <who set it, and when>:

1. <slice>: <issue link>

Not scheduled: <links>

Decision log:

- <date>, <issue>: <the decision in a few words>, <record link>
```

## Decision record

On the issue the round was about.

```
**Decisions, round <n>.**

1. <decision>. <reason>
2. …

Deferred: <what>, in <link>. Or: none.

<details><summary>Questions and options</summary>

<each question, the options, the recommendation and the answer>
</details>
```

## Handoff

On the slice's issue. It holds links, not copies, so that the spec has one home. An experiment's has no 2, and its goal is the question and what would decide it.

```
**Handoff: <slice>**

Spec: <links to the decision records and rulings>
Goal: <one sentence, and what "done" looks like>
Out of scope: <items, each with its link>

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
Branch: <prefix><slice>, new | exists: continue it
Draft folder: ~/.local/state/orchestrate/<owner>/<repo>/<slice>/
Start at: Measure | Measure, and end there: an experiment | Plan | Build | Review | a fix round
Check: <command from the settings><, with your checkout as `root`>
First review: <command from the settings> | already done, its findings are in notes.md
Fix-round review: <command from the settings>
Project rules: <every one in the settings that binds workers, and every fact noted there, or none>
Read first: <the settings' reading list>
Private values: <any, or none>
You may, without asking: commit to your branch, and write in the draft folder. <For an experiment: push the branch.> Nothing else leaves this machine.
```

## Failed rounds

One comment for each slice, edited after each round. It quotes the code, without private values, since an unpushed commit has no link.

```
**FAIL, round <n>: <slice>**, at <commit>. <The gaps in one line>

<numbered gaps, each with file and line, the code, and what would close it>

<details><summary>Earlier rounds</summary>

<each, latest first>
</details>
```

## Verification

A comment on the PR.

```
**<PASS | PASS+NOTES>** at <full commit sha>. <The notes in one line>

<details><summary>What was checked</summary>

Checks: <the run, and that every one passed on this commit. Or: each that didn't, with its log or what it means, and any that the user waived>
Project rules: <each that bears on the PR is met, without private values>
Spec: <the checker's table>
Numbers: <each claim, and how it was reproduced>
Failed rounds: <link>. Or: none.
Settled by a ruling: <the gap, and the ruling's link>. Or: none.
</details>
```

## Merge record

On the epic.

```
**Merged <PR>: <slice>**, as <merge commit>.

Changed: <what is different now>
Verified: <link>. <Past the gate: the ruling's link>
Found on the way: <what, and its link>. Or: none.
Next: <slice>
```
