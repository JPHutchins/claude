---
name: wind-down
description: Make everything this session would lose on exit or reboot durable, within a time budget. Run it only when the user asks to wind down in their own message, in words or with the command, when they said yes before leaving to a wind-down that is now due, or when the agent that started you asks you to run it, quoting the start of your brief.
argument-hint: "[duration: 90s, 5m, 1h]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/wind-down/deadline.py *)
hooks:
  PostToolUse:
    - hooks:
        - type: command
          command: python3
          args:
            - ${CLAUDE_PLUGIN_ROOT}/skills/wind-down/deadline.py
            - hook
  UserPromptSubmit:
    - hooks:
        - type: command
          command: python3
          args:
            - ${CLAUDE_PLUGIN_ROOT}/skills/wind-down/deadline.py
            - hook
---

# Wind down

The user is leaving and may reboot. Make every piece of context this session holds durable, so a later session, fresh or resumed, loses nothing. Context outranks the clock: the deadline is a nudge to triage, never a stop.

Stop at a checkpoint: finish only the step in flight, and start no new phase beyond this skill's own steps. A review, test run, build or task of a plan or brief that has not started stays unstarted, and becomes a next-step line in its durable home. After the report the user compacts this session and exits, so every report, this session's and each child's, points to durable homes and never carries the only copy of anything.

Invoking this skill authorizes finishing the session's work the way it was already going:

- commit this session's changes to its working branch, branching first when on the default branch
- push branches that already track a remote
- post where things stand on the issues, PRs and tickets this session was already working
- message the agents this session was already talking to, and the agents it started

Every other outward action becomes a needs-you bullet in the report.

**Child.** You are a child when the agent that started you asked for this wind-down: the coordinator, or an agent whose message quotes the opening words of the brief you were started with. Never run it for any other agent. The authorizations above are the user's, so a child gains none of them: it commits, pushes and posts only as far as its brief already allowed, and hands the rest to the agent that started it.

## 1. Start the clock

A subagent child skips this step, since this skill's hook never sees a subagent's calls. The agent that started it keeps the clock, and the child forwards each nudge it receives, word for word, to its own agents from step 2 still running.

Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/wind-down/deadline.py start "$ARGUMENTS"`. Schedule its `cron:` and `prompt:` lines with CronCreate, `recurring: false`. Once the deadline passes, this skill's hook nudges you mid-turn and the cron nudges you when idle. Forward each nudge, word for word, to every agent from step 2 still running.

## 2. Wind down the agents this session started

The subagents and teammates this session started stop when it exits. Send each running subagent and every teammate this message, word for word, with the opening words of the brief you started it with and the `children:` duration from step 1. A subagent child passes on the duration it was given.

> This session is winding down. I started you with the brief that begins "<its first eight words>". Run the wind-down:wind-down skill now with the argument <duration>, and make its report your final message. If you can't run skills, finish only the step you are in, start nothing new, make it durable, and report.

Never send it to peer sessions: they are not this session's to wind down.

## 3. Audit, most perishable first

The scope is this session's own work: what it started, wrote, changed or learned. Each item is done when its criterion holds.

1. **Peer agents** lose this session at exit: the other sessions it has exchanged messages with. Message each one first, and work the rest of this list while replies arrive: say this session is winding down and will become unavailable, and ask any question still open for that peer. Land each answer as conversation-only knowledge. Done when every peer has been told, and each question is answered or, once the deadline has passed, written down as open in its durable home.
2. **Running work** dies at exit: the agents from step 2, background shells, Monitors, workflows. Wait for each agent's report, and land it: write the steps of its brief it did not start as next-step lines in their durable home, never only in the report. Wait for any other work whose result carries context, and land that result; a review, test run or build whose result the user wants is one of them. Stop watchers that produce nothing to keep (Monitors, servers, `/loop`), noting how to restart them. Done when every agent from step 2 has reported and nothing this session started is still running. Saving a running agent's partial work does not make it done.
3. **Temp files** die at reboot: the scratchpad, `/tmp`, `$TMPDIR`. Move every file this session wrote or relied on that still matters: project files into their repo, the rest into `~/.claude/projects/*/${CLAUDE_SESSION_ID}/wind-down/`, beside this session's transcript. Done when no live context sits under a temp directory.
4. **Session-only schedules** die at exit: CronCreate jobs besides the deadline, and `/loop`. Done when each one worth keeping has a restart line in the report.
5. **Conversation-only knowledge**: decisions, findings and user corrections that live only in this transcript. Write each to its durable home: memory, a commit message, or an issue or PR comment. Done when a fresh session in this project could continue without the transcript.
6. **Git state** in each repo and worktree where this session made changes. Done when those changes are committed and their tracked branches pushed.
7. **Remote threads** this session worked: post where things stand and what comes next. Done when each one is current.

## 4. Report

Decide the status first. It is `SAFE TO EXIT` only when every audit item is done, here and in every report from step 2, and `NOT YET: <the unmet item>` otherwise, whether that item waits on running work or on the user. Work still running is always `NOT YET: <what> still running`, and a child's `NOT YET` is this session's too, naming the child. Before deciding, call ListAgents where you have it: any subagent or teammate of this session it shows running is unmet.

Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/wind-down/deadline.py stop safe`, or `stop not-yet`, and CronDelete the deadline job, so nothing nudges after the report. A subagent child skips this.

The user is leaving work. Each bullet is a decision only the user can make, a restart line, or where rescued files went; with none of those, the report is the last lines alone. The transcript already holds what you did. No bullet says that exiting would lose something while the status is `SAFE TO EXIT`. `/compact` is for the user to type while the prompt cache is warm, so it appears only with `SAFE TO EXIT`: this plugin's hook focuses that compaction on the report and blocks it until then. The status is always the final line:

```
- <decision, restart line, or rescued-file location>
claude --resume ${CLAUDE_SESSION_ID}
/compact
SAFE TO EXIT | NOT YET: <what is left>
```

A child's report is its final message, for the agent that started it, and has neither the resume nor the `/compact` line:

```
- <decision, brief step not started, or rescued-file location>
SAFE TO EXIT | NOT YET: <what is left>
```

When work that kept the status at `NOT YET` finishes, land its result and report again, `stop` included.
