# claude

Claude Code plugins.

- **orchestrate** takes a project from decisions to merged PRs. It brings `wind-down` and `mattpocock-skills` along, and runs each project's checks through [camas](https://github.com/JPHutchins/camas), which it helps to set up there.
- **wind-down** ends a session without losing context.

```
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin marketplace add JPHutchins/claude
claude plugin install orchestrate@jphutchins
```

`orchestrate` doesn't load without `mattpocock-skills`, which comes from the first marketplace. If an update stops it from loading, `claude plugin list` says what is missing.
