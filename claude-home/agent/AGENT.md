# AGENT.md — every AI subscription on this machine: CLIs, models, cost tier, when to use

> **History, 2026-11.** Headless launches (`claude -p`, `codex exec`, `agy -p`), controllers, councils and the fanout
> engine below were retired 2026-11-13/19: they burned budget and were hard to watch. Current rule: visible interactive
> sessions only, one at a time, handoff file in, result file out (see `LESSONS.md`). Keep this for model ids, roles and lessons.


Vendor-neutral. Pointed to by ~/.claude/AGENTS.md and ~/.claude/CLAUDE.md. Not auto-loaded — read on demand, so no startup cost.

Read this BEFORE launching any CLI agent, subagent, or council seat. Verified 2026-09-22 on David's work PC.
**Full list (every model id, roles, lessons, exact script launch forms): `AGENT_MASTER.md` in this folder — updated
2026-09-24.** For any multi-agent job, use a controller: `council.ps1` or the fanout engine (`Desktop\code engines\fanout engine`).
Rule: every launch names its model explicitly. Never let a child inherit the session default (that is how
Fable got used for scouting and burned 90% of a plan in one hour).

## Installed CLIs

| Provider | Binary (full path) | Headless form | Model flag | Auto-approve flag | Notes |
|---|---|---|---|---|---|
| Claude Code | `C:\Users\user\AppData\Roaming\npm\claude.cmd` (shim → node) | `claude -p "<prompt>"` | `--model haiku\|sonnet\|opus\|fable` | `--permission-mode acceptEdits --allowedTools Read Glob Grep Write Edit` (variadic, separate args) | Bills David's Claude plan. Prints nothing until done. If launched from inside a Claude session, strip `CLAUDE*` env vars first or the child hangs. `--bare` skips hooks/plugins. |
| Codex | `C:\Users\user\AppData\Roaming\npm\codex.cmd` (v0.156.1) | `codex exec "<prompt>"` | `-m gpt-6-sol -c model_reasoning_effort="medium"` | `--approve-for-me` (implies workspace-write; **cannot** combine with `--sandbox`) | `--skip-git-repo-check` outside a repo. `--full-auto` no longer exists. Sandbox error `helper_unknown_error` → see AGENT_MASTER §7 #13. |
| Gemini (agy) | `C:\Users\user\AppData\Local\agy\bin\agy.exe` | `agy -p "<prompt>"` | `--model gemini-3.8-flash-high\|medium\|low`, `gemini-3.1-pro-high` | `--mode accept-edits`; headless auto-denies every non-allow-listed command and **aborts the turn** → use `--dangerously-skip-permissions` in a disposable work folder | `--print-timeout 25m`, `--sandbox` (terminal restrictions), `--effort low\|medium\|high` **must match the model id suffix** (flash-high + effort low = instant error). `agy models` lists ids. Project-level settings.json is NOT read. v1.2.10. |

## Subscriptions and cost tiers (relative; verify $ on each vendor's pricing page before quoting)

| Subscription | Models available | Cost tier | Bills to |
|---|---|---|---|
| Anthropic Claude (Max plan, shared with Claude Code + desktop) | haiku < sonnet < opus < fable | haiku $ · sonnet $$ · opus $$$ · fable $$$$ | David's Claude plan — the one that hit 93% in 1 hr |
| OpenAI Codex | gpt-6-luna < gpt-6-sol < gpt-6-astra (+ effort low/medium/high); gpt-5.6-* = older; gpt-5.4-mini NOT available on this account | $ · $$ · $$$ | OpenAI account (separate) |
| Google Gemini via agy (Antigravity) | gemini-3.8-flash-low/medium/high, gemini-3.1-pro-low/high | flash $ · pro $$ | Google account (separate) — cheapest seat; use first |

## Which model for which task (David's rules)

| Task | Use | Never |
|---|---|---|
| Inventory / scouting / reading a codebase / listing files / smoke-testing scripts | `agy gemini-3.8-flash-high` (cheapest) or `codex gpt-6-luna low` (verified 09-24) | Claude of any tier |
| Cross-vendor review seats | agy (all seats is fine — it spawns its own subs) | Fable, Opus |
| Judge / final synthesis of disputed findings | agy `gemini-3.1-pro-high` or codex; Claude Sonnet only if David says so | Fable |
| Babysitting a long run (monitors, polling, status) | a plain PowerShell window, one wake at the end | any Claude session |
| Design, rubric, one-shot hard judgment | Fable — state the cost first | — |
| Build code from a written spec (David, 2026-10-29) | codex `gpt-6-astra` medium, or `gpt-6.1-sol` high (id not yet verified here) | codex `gpt-6-sol` medium |

## Launch checklist (every time)
1. Model named explicitly. 2. Full binary path resolves (`Get-Command <x> -CommandType Application`). 3. Work dir is a disposable copy; stdin redirected from an empty file. 4. Timeout + process-tree kill by PID. 5. One wake on completion — no monitors. 6. Say the expected cost before launching anything > 5 min.

## Project agent files
Projects that launch agents keep their own `AGENTS.md`/`AGENT.md` (roles, seats, prompts) and must state the model per role there. Known:
- `C:\Users\user\Desktop\AI Chat test v1\v4\council.ps1` (params `-ClaudeModel -AgyModel -CodexModel -CodexEffort`).
- `C:\Users\user\Desktop\code engines\fanout engine\watcher.ps1` — general fan-out controller: message board + `-Post` task lists, parallel launch, script checks, auto-retry, usage ledger, `-Status`. Self-contained: read its `CONTEXT.md` (map, agents, scenarios, rules).

Update this file whenever a CLI, flag, or model id changes (re-run `codex exec --help`, `agy --help`, `agy models`, `claude --help`).
