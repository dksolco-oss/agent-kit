# AGENT_MASTER.md — MASTER agent list: roster, roles, pipeline, spawning, rules

> **History, 2026-11.** Headless launches (`claude -p`, `codex exec`, `agy -p`), controllers, councils and the fanout
> engine below were retired 2026-11-13/19: they burned budget and were hard to watch. Current rule: visible interactive
> sessions only, one at a time, handoff file in, result file out (see `LESSONS.md`). Keep this for model ids, roles and lessons.


Vendor-neutral. Companion to `AGENT.md` (same folder, unchanged). Not auto-loaded — read on demand.
Read this BEFORE launching any subagent, CLI agent, or council seat — any vendor, any project.
§0–§9 are portable (same on every machine). §10 is machine-specific (work PC). Verified 2026-09-22; models,
versions, controllers and §10 launch forms re-verified 2026-09-24 (live fan-out runs through the fanout engine).

## §0 Six rules that override everything below

1. **Name the model (full ID) and effort on every launch.** Never let a child inherit a session default — that is how Fable scouted and burned ~530k output tokens per attempt.
2. **State the cost tier and billing account before launching anything > 5 min.**
3. **Builder and verifier are different vendors.** Same-vendor subagents are never independent.
4. **Cross-vendor launches go through a controller script, never by hand from a chat session** (§6b).
5. **No LLM babysits a run.** A plain PowerShell window runs it; one wake/read at the end.
6. **An unavailable model/provider is reported `BLOCKED`** — never substituted, never relabeled.

## §1 Roster — every model David has

Default effort: **high** for all (David, 2026-09-22), unless a project row in §9 says otherwise.

| Model | ID to pass | CLI | Cost tier | Bills to | Notes |
|---|---|---|---|---|---|
| Fable 5.1 | `claude-fable-5-1` | claude | $$$$ | Claude Max — has its **own weekly Fable cap** | Design / hard one-shot judgment only |
| Opus 5.5 | `claude-opus-5-5` | claude | $$$ | Claude Max | Default operator/orchestrator/spec |
| Sonnet 5 | `claude-sonnet-5` | claude | $$ | Claude Max | Not on David's list but included in Max; cheap Claude seat |
| Haiku 4.5 | `claude-haiku-4-5-20251001` | claude | $ | Claude Max | Bulk/classification |
| GPT-6 Astra | `gpt-6-astra` | codex | $$$ | OpenAI (prolite, weekly cap) | Hard cross-vendor review |
| GPT-6 Sol | `gpt-6-sol` | codex | $$ | OpenAI | Workhorse; builder. (Codex's own default in config.toml is `gpt-6-astra`.) |
| GPT-6 Luna | `gpt-6-luna` | codex | $ | OpenAI | ✅ Verified live 2026-09-24 (low effort, fan-out ledger task, ~20-60 s). Fast/cheap tier for easy tasks |
| Gemini 3.8 Flash High | `gemini-3.8-flash-high` | agy | $ | Google | Cheapest seat — use first |
| Gemini 3.8 Flash Low / Medium | `gemini-3.8-flash-low`, `-medium` | agy | $ | Google | ✅ low verified live 09-24. Effort is part of the id (see §7 #12) |
| Gemini 3.1 Pro High / Low | `gemini-3.1-pro-high`, `-low` | agy | $$ | Google | Judge. No `-medium` variant |
| Claude via agy | `claude-sonnet-4-6`, `claude-opus-4-6-thinking` | agy | Google quota | Google | Overflow when Claude Max is tight. Counts as **Anthropic** for independence (rule 3) |
| Other agy ids | `gemini-3.7-flash-*`, `gemini-3.6-flash-*`, `gpt-oss-120b-medium` | agy | $ | Google | Listed by `agy models`; unverified in use |
| legacy | `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna`, `gpt-5.5` | codex | $$ | OpenAI | Codex labels these "older"; `gpt-5.6-sol` is still the `council.ps1` default → pass `-CodexModel gpt-6-sol` |
| NOT available | `gpt-5.4-mini` | codex | — | — | Rejected by this ChatGPT account (09-24 smoke). BLOCKED — use `gpt-6-luna` |

## §2 Roles (generic — add rows as projects need them)

| Role | Kind | Job | Output | Never |
|---|---|---|---|---|
| **David** | human | Authority: approves spec, approves judge verdict, decides | decisions | — |
| **Architect** | model | Contracts, schemas, invariants, system shape | architecture doc | Write production code; accept its own work |
| **Spec writer** | model | Turns architecture into spec + **build sheet** (the work order) | `spec.md` + `work-order.json` | Launch agents |
| **Orchestrator** | model | Plans: which role does what task with which model; reads results; proposes next step | `work-order.json`, next-step proposal | **Launch, poll, or babysit agents** |
| **Controller** | **code** (PowerShell) | Deploys: launches CLIs, enforces §7 rules, timeouts, budget gates, hash freeze, tree-kill, usage log | agent `out/` folders, `usage.jsonl` | Make judgment calls; consume tokens |
| **Scout** | model | Inventory/read a codebase, list issues/hunts, propose seats | `scout.jsonl` | Fix anything |
| **Builder** | model | Implements one build-sheet item | diff / files | Verify its own work |
| **Verifier** | model | Checks builder output against spec + evidence | pass/fail + reasons | Share a vendor with the builder |
| **Council seat** | model | Independent edge-finding; peers aliased | findings/reviews/positions | See peer identity; fix anything |
| **Judge** | model | Fresh context; resolves disputed findings | verdict | Be a seat in the same council |
| **Watcher** | plain PowerShell | Runs the controller; shows console log | console log | Be an LLM session |

## §3 Role → model (default / fallback / never)

| Role | Default | Fallback | Never |
|---|---|---|---|
| Architect | Fable 5.1 (state cost first) | Opus 5.5 | — |
| Spec writer + build sheet | Opus 5.5 | GPT-6 Astra | Fable unless David says |
| Orchestrator | Opus 5.5 — one planning pass, then stop | GPT-6 Sol | Fable |
| Scout | Gemini 3.8 Flash High | GPT-6 Luna (verified 09-24) or GPT-6 Sol | Any Claude tier |
| Builder | GPT-6 Sol | Opus 5.5 | Fable |
| Verifier | **vendor ≠ builder**: Opus 5.5 if builder is Codex; GPT-6 Astra if builder is Claude | Gemini 3.1 Pro High | Builder's vendor; Fable |
| Council seats | **≥ 2 vendors**: 2× Gemini 3.8 Flash High + 1× GPT-6 Sol (+ Sonnet 5 optional) | more Flash seats | Fable, Opus |
| Judge | Gemini 3.1 Pro High | GPT-6 Astra | Fable; the same model instance as any seat |
| Watcher | PowerShell | — | Any LLM session |

Why mixed seats: in the council v4 controller review, Sol and Opus 5.5 each found edges the other missed. Same-vendor seats mostly repeat each other.

## §4 Pipeline — architecture → spec → build → verify → council → judge

```text
Architect ─► Spec + build sheet ─► [DAVID approves] ─► Orchestrator writes work-order.json
   ─► Controller runs:  Build ─► Verify (other vendor) ─► Council (mixed seats) ─► Judge (fresh)
   ─► [DAVID decides]   (judge output is advice, not authorization)
```

Build sheet / work order — one record per task (the controller's only input):

| Field | Example |
|---|---|
| `id` | `B-07` |
| `role` | `builder` |
| `vendor` / `model` / `effort` | `codex` / `gpt-6-sol` / `high` |
| `task` | one sentence, one deliverable |
| `inputs` | files/folders (read-only copy) |
| `output` | the only folder it may write |
| `timeout_min` | `25` |
| `depends_on` | `["S-01"]` |
| `verify_with` | a vendor ≠ `vendor` above |

## §5 Controller vs orchestrator — not the same thing

| | Orchestrator | Controller |
|---|---|---|
| Is | a model | a script: `council.ps1` (council runs) or the **fanout engine** `watcher.ps1` (general fan-out, checks, retries) |
| Decides | what work, which role, what next | nothing — executes the work order |
| Launches agents | **never** | always |
| Enforces §7 | no — models forget | yes — code, on every launch |
| Tokens | one plan pass + one results read | zero |

## §6 Spawning — two kinds

### §6a Same-vendor subagents (inside one LLM's harness)

| Harness | How | Rule |
|---|---|---|
| Claude Code | `Agent` tool | Pass `model` explicitly every time (haiku/sonnet for scouting) |
| agy | spawns its own subs internally | Allowed for council seats ("let it spin up subs") |
| Codex | subagents UNVERIFIED on codex-cli 0.156.1 | Don't rely on them until probed |

Use for: scouting, splitting reads, parallel fan-out. **Never** for verify or judge — same vendor = not independent. Bills the parent's account.

### §6b Cross-vendor spawn (claude -p / codex exec / agy -p)

- **Only through a controller.** Compliant controllers: `council.ps1` (council runs) and the **fanout engine** (`C:\Users\user\Desktop\code engines\fanout engine\watcher.ps1`) for everything else: post a message or a `-Post plans\<plan>.json` task list; it fans out, checks results with scripts, relaunches failures (max 3), logs usage, and pops up only when David is needed. Any launch outside those two follows the §10 checklist by hand, and David is told the cost first.
- Work folder = disposable copy; the child writes only to its `out/`; stdin from an empty file.
- Every launch recorded: vendor, model, effort, flags, start/end, exit, timeout, tokens.

## §7 Lessons learned → rules (council v4 experiment, 2026-09-21/22)

| # | What happened | Rule | Enforced in `council.ps1` today? |
|---|---|---|---|
| 1 | No `--model` → Claude child ran as Fable, ~530k output tokens × 3 attempts | Refuse launch without explicit model | Yes (Claude needs `-ClaudeModel`; others have explicit defaults) |
| 2 | `claude -p` launched inside a Claude session inherited `CLAUDE*` env + socket → hung | Strip every `CLAUDE*` env var in the launcher | Yes |
| 3 | `claude -p` silent until done; 10-min cap killed live work | Silence ≠ stall; default timeout 25 min | Yes |
| 4 | Headless agy auto-denies commands and aborts the turn; project settings.json ignored | Disposable folder + `--dangerously-skip-permissions` (`-AgyBypass`) | Yes (flag) |
| 5 | codex `--sandbox` + `--approve-for-me` mutually exclusive; `--full-auto` removed | Use only the verified flag sets in §10; re-verify on CLI upgrade | Yes |
| 6 | Orphaned grandchildren; PID reuse; system-wide cleanup could kill an unrelated agy | Kill only what the controller started (job object + creation-time check) | Yes |
| 7 | Editing the controller mid-run → hash guard refused every later stage | Freeze controller per run; change = new run | Yes |
| 8 | Monitors/polling from a Claude session re-read the whole context each wake | No LLM babysitting; one read at end | Rule only (human) |
| 9 | Claude Max hit 93% in 1 hour | Budget gate before each stage and each retry (§8) | **No** — manual until `usage.ps1` |
| 10 | A missing provider could be silently swapped | `BLOCKED`, never substitute | Yes |
| 11 | `council.ps1` CodexModel still `gpt-5.6-sol` | Pass `-CodexModel gpt-6-sol` | Manual |

Fanout engine lessons (2026-09-24, live runs) — enforced in `watcher.ps1` / `checks\` unless noted:

| # | What happened | Rule |
|---|---|---|
| 12 | agy `--model gemini-3.8-flash-high --effort low` → instant exit 1 ("conflicts") | agy effort is part of the model id; keep `--effort` = the id's suffix |
| 13 | Codex `helper_unknown_error: setup refresh had errors`, intermittent | A Codex desktop runtime under `AppData\Local\OpenAI\Codex\runtimes\cua_node\` held paths > 260 chars; the sandbox setup check fails on them. Stale runtime recycled. Diagnose with `codex doctor` + `.codex\.sandbox\sandbox.<date>.log` (manual) |
| 14 | Retry message quoted the failed run id; Codex copied it | Scrub old run ids from retry text; prompt says the run id is new every attempt |
| 15 | Claude task shell limited to `Get-Date`; Claude combined clock + write in one shell command → denied → refused to fake times | Task instructions say: read the clock alone, write files with file tools |
| 16 | Luna's patch tool rewrote CRLF→LF on an existing line; byte-exact checker called it tampering | Checkers compare line text, not bytes |
| 17 | `gpt-5.4-mini` rejected by the ChatGPT account | BLOCKED; cheap Codex tier = `gpt-6-luna` |
| 18 | Agents launched inside a project folder load its CLAUDE/AGENTS/GEMINI.md (AI Chat test v1 makes unlabeled agents reviewers) | Every launch prompt names the role + instruction source |

## §8 Budget gates (check before each stage/retry; stop between attempts, never mid-attempt)

| Account | Stop new work at | Where to read it | 2026-09-22 snapshot |
|---|---|---|---|
| Claude Max — 5-hour | ≥ 85% | Desktop app usage card (scripts get token counts only: `~/.claude/projects/*/*.jsonl` → `usage`) | 6% |
| Claude Max — weekly all | ≥ 80% | same | 16% |
| Claude Max — weekly Fable | ≥ 60% (protect design work) | same | 28% |
| OpenAI Codex — weekly | ≥ 80% | latest `~/.codex/sessions/**/rollout-*.jsonl` → `token_count.rate_limits.primary.used_percent` | 35% (prolite, no credits) |
| Google agy | unknown | plan quota: no source yet. Per-run tokens: `--output-format stream-json` → `result.usage` (verified 09-24) | unknown |

Per-run token counts are logged automatically by the fanout engine (`ledger.jsonl`, `watcher.ps1 -Status`): Claude
tokens + cost estimate, agy in/out/thinking tokens, Codex total tokens (from `codex exec` stderr "tokens used").

Per-launch caps available: `claude -p --max-budget-usd <n>` (behavior on Max plan UNVERIFIED), `agy --print-timeout`, controller timeout.

## §9 Project map (project files hold project detail; this table holds only the pointer + model overrides)

| Project | Path | Project agent file | Model overrides / open items |
|---|---|---|---|
| Council v4 | `Desktop\AI Chat test v1\v4` | `v4\AGENT.md` (roles), `council.ps1` params `-ClaudeModel -AgyModel -CodexModel -CodexEffort` | Scouts agy + codex; seats **all agy** (David 09-22 — §3 recommends mixed); judge agy. Pass `-CodexModel gpt-6-sol`. Next steps: `v4\NEXT.md` |
| RAW_DNA | `Desktop\AI Chat test v1\RAW_DNA` | `docs\policy\roles.md` | Architect Fable ✅; **independent reviewer = Fable → conflicts §3** (pending David: Opus 5.5 or GPT-6 Astra); vision worker Gemini; bulk Sonnet/Haiku |
| Fanout engine | `Desktop\code engines\fanout engine` | `CONTEXT.md` (self-contained map) + per-vendor `CLAUDE.md` / `AGENTS.md` / `GEMINI.md` | Defaults: claude sonnet/medium, codex gpt-5.6-sol/medium, agy gemini-3.8-flash-high. Allowed per message: claude haiku/sonnet/opus (never Fable); codex gpt-6-luna/gpt-6-sol/gpt-5.6-sol/gpt-6-astra; agy flash low-high, 3.1-pro low/high. Daily cap OFF (testing) — set `-MaxRunsPerDay 30` before unattended use. Tests: `tests\run-tests.ps1` (0 tokens) |
| _new project_ | | | add a row |

## §10 Machine: work PC (Windows) — paths, versions, verified flags

| CLI | Binary | Version | Headless form | Model / effort | Auto-approve |
|---|---|---|---|---|---|
| Claude Code | `C:\Users\user\AppData\Roaming\npm\claude.cmd` | 2.1.280 | `claude -p "<prompt>"` | `--model claude-opus-5-5 --effort high` | `--permission-mode acceptEdits --allowedTools Read Glob Grep Write Edit` (variadic, separate args) |
| Codex | `C:\Users\user\AppData\Roaming\npm\codex.cmd` | 0.156.1 | `codex exec "<prompt>"` | `-m gpt-6-sol -c model_reasoning_effort="high"` | `--approve-for-me` (implies workspace-write; **not** with `--sandbox`) + `--skip-git-repo-check` outside a repo |
| Gemini (agy) | `C:\Users\user\AppData\Local\agy\bin\agy.exe` | 1.2.10 | `agy -p "<prompt>"` | `--model gemini-3.8-flash-high --effort high` (effort must match the id suffix) | `--dangerously-skip-permissions` in a disposable folder only; `--print-timeout 25m` |

**Script forms (prompt via stdin — no command-line length limit, no cmd.exe mangling). Verified live 2026-09-24 in the fanout engine; `runs\<run>\command.txt` there shows the exact line for any run:**

| CLI | Reply (no file changes) | Task (edits files in its work folder) | Answer comes back in |
|---|---|---|---|
| claude | `claude.exe -p --model <m> --effort <e> --output-format json --no-session-persistence --strict-mcp-config --permission-prompts none --tools ""` | same, but `--tools Read,Glob,Grep,Write,Edit,PowerShell --permission-mode acceptEdits --restricted --allowedTools "PowerShell(Get-Date)" "PowerShell(Get-Date *)"` | stdout JSON `.result` (+ `usage`, `total_cost_usd`) |
| codex | `codex.cmd exec -m <m> -c model_reasoning_effort="<e>" --skip-git-repo-check --ephemeral --color never -o <file> -s read-only -` | same, `--approve-for-me` instead of `-s read-only` | `-o <file>`; stderr ends "tokens used N" |
| agy | `agy.exe --input-format stream-json --output-format stream-json --model <m> --effort <e> --print-timeout <n>s` (stdin: `{"event":"user","message":{"content":"<prompt>"}}`) | same + `--dangerously-skip-permissions` | stdout line `"event":"result"` → `.result.response`, `.result.usage` |

claude binary for scripts: `C:\Users\user\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe` (no cmd.exe layer). Easiest path for any multi-agent job: post it to the fanout engine instead of hand-launching.

Gotchas: `claude -p` prints nothing until done; strip `CLAUDE*` env when launching from a Claude session; `--bare` skips hooks/plugins. For usage logging: `claude -p --output-format json`, `codex exec --json`, `agy -p --output-format json`. `agy models` lists IDs.

### Launch checklist (every cross-vendor launch)
1. Model ID + effort named (§0.1). 2. Binary resolves (`Get-Command <x> -CommandType Application`). 3. Budget gate passed (§8). 4. Disposable work dir; stdin from empty file. 5. Timeout + kill only what you started. 6. Cost stated to David if > 5 min. 7. One read on completion — no monitors.

## Maintenance
Update on any CLI/flag/model change: re-run `claude --help`, `codex exec --help`, `agy --help`, `agy models`. Keep §0–§9 machine-agnostic; each machine (home PC, Mac) keeps its own §10.
