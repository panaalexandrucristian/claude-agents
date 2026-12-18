# claude-agents

Personal agent definitions for OpenCode, synced across laptops via Git.

## About

This repo holds custom [OpenCode](https://opencode.ai) agent definitions. Each `.md` file in `agents/` is a specialized agent that can be dispatched for a focused task (e.g. writing Android code). Keeping them in Git means every machine I work on uses the same, up-to-date agents — edit once, `git pull` everywhere.

## Contents

- `agents/android-kotlin-dev.md` — Android + Kotlin specialist (Jetpack Compose, Material 3, coroutines, Gradle). OpenCode agent (usable as main agent or subagent). It carries the official Android and Kotlin conventions inline, in the "Conventions and documentation" section (architecture, Compose, Kotlin and coroutines, Gradle and AGP), with the developer.android.com and kotlinlang.org source of each rule. It loads no skills. Non-trivial implementation tasks start with an inline code-map procedure (Step 1): the agent maps the branches of the code it will change and of the project code that code calls, and above 15 branches in total it returns a split into smaller pieces instead of editing (or, when one edit target, a function or a code region such as an `init` block, has more than 15 branches by itself, or when no piece made only of edit targets fits in 15, asks for a narrower task); the split names the callees to read first when some are still unread. These are in-house rules, not official conventions.

## Setup on a new laptop

```bash
git clone https://github.com/panaalexandrucristian/claude-agents.git ~/claude-agents
cd ~/claude-agents
```

Run these OpenCode setup commands from the root of your claude-agents checkout.

```bash
mkdir -p "$HOME/.config/opencode/agents"
ln -sf "$PWD/agents/android-kotlin-dev.md" "$HOME/.config/opencode/agents/android-kotlin-dev.md"
```

Symlinks make every `git pull` propagate changes to OpenCode automatically.

## Start the OpenCode agent

- **Interactive:** run `opencode` in your project, type `/agents`, select `android-kotlin-dev` and enter your request.
- **CLI:** `opencode run --agent android-kotlin-dev "<request>"`.
- **Subagent:** in a primary session, type `Use the subagent tool to launch android-kotlin-dev for this task: <request>`.

## Workflow

Edit the file under `~/claude-agents/agents/…`, commit and push, then `git pull` on the other laptop.
