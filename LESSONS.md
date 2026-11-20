# Lessons — agent builds, 2026-09 to 2026-11

What worked and what failed running Claude Code + Codex (+ Gemini/agy) on real construction-office work.
Company and job details removed. Carry these into any new setup.

## Agents
- **Visible sessions only.** Headless runs (`claude -p`, `codex exec`, `agy -p`), fan-out engines, councils and
  background controllers failed: burned budget (one Claude plan hit 93% in an hour), hung silently, hard to audit.
  Retired 2026-11-13/19.
- Handoff pattern that works: one handoff file (objective, allowed edits, sources, rules, result path, acceptance
  criteria) → launch the other agent in a terminal tab you can see → it writes one result file → first agent checks
  the result against the sources before saying done. A window opening is not completion.
- Name the model and effort on every launch. A child that inherits the default can run on the priciest model.
- State the cost before heavy work. Cheapest model that can do the job: cheap tier scouts, top tier designs once,
  mid tier builds from a written spec.
- Builder and verifier from different vendors. Same-vendor review mostly repeats itself.
- No LLM babysits a run (monitors and polling re-read the whole context every wake). One read at the end.
- A missing model or provider is reported BLOCKED, never quietly swapped.
- Each agent owns its own config and hooks. For the other agent's side, write a brief and hand it over.

## Files and knowledge
- `AGENTS.md` is the real instructions file in every folder; `CLAUDE.md` is one line: `@AGENTS.md`. Any agent can pick up.
- Durable knowledge goes in project files, never only in one agent's private memory.
- A desktop map file (`AGENTS.md` at the top folder: what lives where, which file to open next) saves every
  session from re-scanning.
- Every generated workbook gets a same-name `.md` mirror from the same script. Agents read the md, not the xlsx.
- Before changing a set of files: a dated `_backup_<date>_before_<change>` copy. Finals go in a ready-to-use folder.
- Written spec + a short look at alternatives before any sizable build.

## Safety rails (enforced by hooks, not by memory)
- Cloud-synced team folders (SharePoint / OneDrive for Business) are read and copy-out only. Work on a local copy.
  `claude-home/hooks/sharepoint_guard.py` enforces it: Claude asks, Codex is blocked, the owner's own
  `SP-ORDER: <path>` line allows one turn. The guard also protects itself, its config and its wiring.
- Never open a cloud-synced Office file in Excel/Word or through COM: AutoSave writes back. Copy it out first.
- Excel COM: release every object, then confirm no hidden `EXCEL.EXE` is left (it grabs the next file you open).
  Read with openpyxl when no recalculation is needed.
- Search with ripgrep; `block-grep.ps1` blocks grep/findstr/Select-String.

## Facts and records
- Label inputs Fact (cite) / Question / Decision / Open. A question is never recorded as a "no".
- Never fabricate contacts. Email tiers: Verified (company's own site) / Directory / Pattern. Phone before relying on
  an unverified one.
- Never default a delay to "0 days". Trace the root cause; count supported days or say undetermined.
- Links in email are evidence: decode safelinks/proofpoint wrappers and open the folder; folders change after the email.

## Email
- Agents build drafts only. The human reviews and sends. Asking to send is not an order to send.
- Outlook HTML that looks hand-typed: `<p class=MsoNormal>` lines, default font, one blank `MsoNormal` paragraph
  between paragraphs and before the sign-off, list lines with no gaps. No `<ul>`, styled `<div>` or bare `<p>`.

## Headless CLI gotchas (if you ever must)
- `claude -p` launched from inside a Claude session hangs unless every `CLAUDE*` env var is stripped.
- `claude -p` prints nothing until done; silence is not a stall.
- agy: `--effort` must match the model id suffix; headless agy auto-denies commands and aborts the turn.
- Compare file checks by line text, not bytes (patch tools flip CRLF/LF).
- Every launch prompt names the role and the instruction file, or the agent picks up the folder's own rules.
