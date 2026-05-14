# claude-agents

Subagenți personali Claude Code, sincronizați între laptopuri.

## Conținut

- `agents/android-kotlin-dev.md` — Android + Kotlin specialist
- `agents/android-kotlin-reviewer.md` — Android + Kotlin code reviewer (read-only)

## Setup pe un laptop nou

```bash
git clone https://github.com/panaalexandrucristian/claude-agents.git ~/claude-agents
mkdir -p ~/.claude/agents
ln -sf ~/claude-agents/agents/android-kotlin-dev.md      ~/.claude/agents/android-kotlin-dev.md
ln -sf ~/claude-agents/agents/android-kotlin-reviewer.md ~/.claude/agents/android-kotlin-reviewer.md
```

Symlink-urile fac ca orice `git pull` să propage automat modificările la Claude Code.

## Workflow

Editezi fișierul în `~/claude-agents/agents/…`, faci commit + push, apoi `git pull` pe celălalt laptop.
