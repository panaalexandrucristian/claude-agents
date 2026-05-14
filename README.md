# claude-agents

Personal Claude Code subagents, synced across laptops via Git.

## About

This repo holds custom subagent definitions used by [Claude Code](https://claude.com/claude-code). Each `.md` file in `agents/` is a specialized agent that Claude Code can dispatch for a focused task (e.g. writing Android code, reviewing a diff). Keeping them in Git means every machine I work on uses the same, up-to-date agents — edit once, `git pull` everywhere.

## Contents

- `agents/android-kotlin-dev.md` — Android + Kotlin specialist (Jetpack Compose, Material 3, coroutines, Gradle).
- `agents/android-kotlin-reviewer.md` — Read-only Android + Kotlin code reviewer.

## Setup on a new laptop

```bash
git clone https://github.com/panaalexandrucristian/claude-agents.git ~/claude-agents
mkdir -p ~/.claude/agents
ln -sf ~/claude-agents/agents/android-kotlin-dev.md      ~/.claude/agents/android-kotlin-dev.md
ln -sf ~/claude-agents/agents/android-kotlin-reviewer.md ~/.claude/agents/android-kotlin-reviewer.md
```

Symlinks make every `git pull` propagate changes to Claude Code automatically.

## Workflow

Edit the file under `~/claude-agents/agents/…`, commit and push, then `git pull` on the other laptop.
