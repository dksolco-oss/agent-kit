# agent-kit

Personal Claude Code / Codex setup carried from one job to the next. No company or client data.

| Path | What |
|---|---|
| `LESSONS.md` | What worked and failed with multi-agent work. Read first. |
| `claude-home/hooks/sharepoint_guard.py` | PreToolUse hook: protected cloud folders read/copy-out only. Roots in `protected_roots.json`. |
| `claude-home/hooks/spguard_selftest.py` + `spguard_cases.json` | Self-test, runs every case in both modes. |
| `claude-home/hooks/block-grep.ps1` | PreToolUse hook: force ripgrep. |
| `claude-home/output-styles/terse.md` | Execution-first output style. |
| `claude-home/settings.example.json` | Hook wiring. Replace `<PYTHON_EXE>` and `<HOME>`, merge into `~/.claude/settings.json`. |
| `claude-home/agent/` | Model roster, roles, cost tiers, lessons (headless parts are history). |
| `engines/blueprint-cv/` | Symbol-counting on vector PDF drawings: design + feasibility notes and spike scripts. Spike data left behind. |

## Install on a new PC
1. Copy `claude-home/hooks/*` to `~/.claude/hooks/` and `claude-home/output-styles/terse.md` to `~/.claude/output-styles/`.
2. Edit `~/.claude/hooks/protected_roots.json` for the new company's SharePoint / OneDrive folder names.
3. Merge `settings.example.json` into `~/.claude/settings.json`.
4. Run `python -I ~/.claude/hooks/spguard_selftest.py`. The bundled cases use the example roots; keep them in the
   config while testing, or update the cases.

Related repos: `model-routing-terminal` (visible Claude ↔ Codex handoffs), `DrawingDesk`, `intel-pro`.
