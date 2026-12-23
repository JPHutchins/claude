# Away mode

This wins over `SKILL.md`, except project rules, the stop list, denied actions and the merge gate.

## Leaving

1. Ask one round in the dialog, even if they may be gone: until when they are away, session open and computer awake, what the next three slices need, standing answers with a limit, permission rules for the state file's folder, those slices' commands and `Skill(wind-down:wind-down)`, and a yes to a final `/wind-down`. Have them stay until step 5 ends.
2. Record the answers, add the rules, and order last what needs the user.
3. Set a recurring CronCreate timer, hourly, unless CronList shows it:

   > Away mode timer, not the user. Open no dialog. Read <away.md's path>, <state file> and, after a compaction, <SKILL.md's path>. Look afresh at workers, PRs, CI, your monitors and leftover processes. Resume what stopped, and continue the loop.

4. Add to the state file: away mode on, until when, timer id, any yes.
5. Take that look now, for permission prompts.

## Away

**Park** each question for the user: on the slice's issue, and in the state file as the user's move. Tell the worker what to build without the answer, and to report `QUESTION` then. The slice merges after the answer. The next independent one may start early, even in a main checkout left clean by a stopped worker: a new worker takes the parked one up later.

Update the state file before long steps. A stopped worker may have reported unheard: ask again.

Find leftover processes (Linux), leaving MCP servers, the user's and what running work needs:

```
grep -lsz "${CLAUDE_CODE_SESSION_ID:?}" /proc/[0-9]*/environ | cut -d/ -f3 | xargs ps -o pid,ppid,etimes,args -p
```

## Out of work

When no approved slice can go on without the user:

1. Send one PushNotification: what waits for them.
2. Fix older bugs you filed that need no decision, and prepare the next slices.
3. Delete the timer. Stop leftover processes.
4. With their yes, run `/wind-down`, saving files beside the state file.

## Back

The user ends the mode by saying they are back, or with any message after the named time. Delete the timer, clear the mode from the state file, and ask the parked questions as one round. Until then, take their answers and new times, ask only in text, and go on; if work resumes without the timer, set it again.
