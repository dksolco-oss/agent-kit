# Blueprint CV — current context

Updated 2026-11-02. **Active:** feasibility done; build not approved.

## Goal

Find and classify legend symbols (doors first), callouts later, across a drawing set; show every find with its legend
definition; David approves / rejects / fixes / adds; counts per sheet and type with evidence; corrections saved as
training data. Human sign-off on every find. Local, low cost. Idea: David's voice session 2026-11-02.

## Status

- Spikes (read-only, scratch venv): Job H A-100 door swings by vector geometry 27 of 28 expected, 0 false, 14 s, no
  training; Job S doors from the `A-Door` CAD layer in < 1 s; template matching 15–22 of 28 by threshold; Job H tag
  bubbles unsolved (outlined text). `spike-2026-11-02/SPIKE_RESULTS.md`.
- Research run (32 agents): pros do exemplar-then-audit in Revu; no vendor publishes door precision / recall; LLM
  counting fails; legend-first is a differentiator, unproven. Summary in `DESIGN.md` §2–4.
- Design: `DESIGN.md` — three input tiers, three approaches, hybrid recommended (vector rules → template second opinion
  → detector later), Phase 1 plan, three questions with defaults.

- Jev (TypeSafe AI) checked 2026-11-02 as the classification step: implementable, but not for Phase 1 (images not
  production-ready, hosted only, no learning from corrections). Phase 2 three-way test vs local CNN and Haiku 5.5. `DESIGN.md` §11.

## Decisions

None yet. David's answers to `DESIGN.md` §10 are the gate.

## Next

1. David answers §10 (sheet, count basis, approvals bundle).
2. Phase 1 build by Codex (`gpt-6-astra` medium) from `DESIGN.md` §9; Fable reviews once.
3. David's blind hand count of Job H A-100 before any machine run.
