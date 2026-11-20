# Blueprint CV — design and feasibility breakdown

Written 2026-11-02 by Claude Fable 5.1 from: 4 local spikes (`spike-2026-11-02/SPIKE_RESULTS.md`), a 32-agent research run
(7 workspace scouts, 6 web research topics, 18 fact-checks, 1 critic; transcript in the Claude session), and David's parked
idea email (voice session, 2026-11-02). Status: **design only, nothing built, nothing approved.** Stops at §10.

Labels: Fact (measured or cited) / Estimate / Inferred / Decision (David).

## 1. Design summary

**Problem.** Counting doors (later: any legend symbol, callouts) across a drawing set is manual. Pros box one symbol in
Bluebeam, find look-alikes, audit by hand. Nobody publishes a door-count accuracy number. A miss costs money; a false hit
costs trust. Legend, schedule and detail sheets contaminate counts. Rotated and mirrored symbols get missed.

**Desired outcome.** A local tool that finds every instance of a chosen symbol across a set, shows each find in context
with its legend definition, lets David approve / reject / fix / add-missed, and produces a count per sheet and per type
with evidence (sheet, location, crop, confidence, decision). Every correction is saved and becomes training data.

**Success conditions (Phase 1).**
- Job H A-100 doors: machine list vs David's blind hand count. Report recall and precision separately, plus the FN / FP
  lists. Count-only parity hides offsetting errors (Fact: two public repos, Fresco). Pass bar = David sets it before
  the run (proposed default: raw recall >= 95 %, zero misses after review).
- David reviews one sheet in under 30 min with no engineering help, from a double-click launcher.
- Every count row traces to a crop + decision + source file hash.

**Constraints.** Laptop only (Ryzen 5 4500U, 15 GB, no NVIDIA GPU). Source PDFs read-only; SharePoint / OneDrive read
and copy-out only; signed originals untouched. No cloud upload of drawings without David's OK (owner / NDA unknown).
Human sign-off on every find (David's rule; D-61 M-46). Unreviewed output is never a quantity (RAW DNA claim-tiers).
No Ultralytics (AGPL + vendor Enterprise stance); PyMuPDF is AGPL / Artifex, fine for internal use. Build only after
approval; cheap models for scouting, Fable for design, Codex for builds (AGENT.md).

**Out of scope (Phase 1).** Tag / callout text reading, schedule reconciliation, spider view, trained detector, raster or
scanned sets, D-61 database writes, pricing takeoff (David's rule: takeoffs are for understanding and keeping subs honest),
Mac launcher, multi-user.

## 2. Viability verdict

**Yes** as a human-in-the-loop symbol counter on vector PDFs. **No** as unattended takeoff. Real accuracy = unknown until
David's blind hand count.

| Evidence | Result | Source |
|---|---|---|
| Job H A-100 door swings by pure vector geometry, zero training (my spike) | 27 found of 28 expected, 0 false, 1 missed (2nd leaf of pair 100A), 14 s. My count from schedule A-030, not David's | Fact, `spikeA_arcs_A100.json` |
| Same method, independent agent, looser rule (quads count as leaves) | 33 swings on A-010, A-100, A-170 each; 16 on A-400; 116 set-wide, 97 with leaf | Fact, research `vector_pdf_text` |
| Job S doors from the preserved CAD layer `A-Door`, no CV | 63 clusters on p10 in < 1 s (doubles merge; a few leaf rectangles are not plan doors) | Fact, spike C |
| Legend / exemplar template match (what Revu does) | 15–22 of 28 depending on threshold; F1 ~0.5 in public tests | Fact, spike B; PlanSpot / FloorPlanCAD |
| LLM vision as the counter | door exact-match 0.09–0.39 (10 VLMs); Grounding DINO zero-shot door AP 0.0 | Fact, AECV-Bench Jan 2026 |
| Commercial AI (Togal) raw door counts | −3 % to +26 % by set, one type +67 %; 0–5 % after human correction; ~71 % time saved | Fact, 2 independent studies |
| Tag bubbles on Job H (outlined text) | 172 candidates vs 29 real: letters are small arcs too. Unsolved; needs closed-shape rule + OCR | Fact, spike D |

Two different implementations of the swing rule agree on the method and disagree on the count by tuning. That is the
point of the hand count.

## 3. Three kinds of input (found on this PC)

| Tier | Sets | What the PDF keeps | Door route | Tag route |
|---|---|---|---|---|
| A. Layered vector | Job S arch (67–80 layers/sheet), Job D 03 Drawings_F (1,267 layers, `A-Door`, 21 AutoCAD SHX text annotations), cpt structural | layer names, Bezier arcs, native text | filter paths by layer, cluster | native words / SHX annotations |
| B. Flattened vector | Job H 03_Architectural (Bluebeam PDF Library 21; no layers, no annotations, text outlined as small filled polygons, arcs as 16-chord chains, /Rotate 270, one e-signature per sheet) | geometry only | chord chain → circle fit → quarter arc + leaf | OCR of crops, or one-time glyph-shape labelling (81 distinct shapes inside 68 tags) |
| C. Raster / scanned | Job J layout, Job W permit set image pages, Job Y image-heavy sheets | pixels | template match, later learned detector | OCR |

Job H is the hard case and the live job. Job D / Job S are the easy case. Do not assume one pipeline.

## 4. What pros and engineers do (research, Nov 2026)

- **Estimators:** exemplar-then-audit, everywhere. Revu Visual Search + Count (Core $330/yr; rotations in 45° steps, no 315°,
  no mirror documented; manual says audit by hand, Resume Count for misses). Togal $299/user/mo, Kreo Pro $175/user/mo,
  PlanSwift $2–3k/yr, STACK ~$3k/yr. All say verify. Many still count manually (Bluebeam forum, Oct 2026).
- **Legend as answer key:** mainstream tools say the opposite. STACK: do not use the legend symbol as the template. Togal:
  exclude the legend from hits. Legend-first exists only in 2025–26 newcomers (BuildVision, SimplyCount, Symdex), MEP-heavy,
  vendor claims only. One paper (Hain 2025, HVAC diagrams) gets 80.9 % legend-conditioned; code unreleased.
  Honest reframe: legend = **definition** (name, meaning, tag format); in-plan exemplar = **template**; David's blind
  hand count = **answer key**.
- **Door practice:** count by tag, reconcile against the door schedule (on plan not in schedule / in schedule not on plan /
  count differs). Failure mode is class confusion (door vs window vs cabinet door, single vs pair), not just misses.
- **Engineers:** vector rules on PDF paths (arc + leaf) self-report 29/29 and 39/46; template NCC F1 ~0.5; tile-trained
  detectors reach door AP50 0.86–0.90 from ~90 plans; vector panoptic nets (SymPoint, VecFormer) need 8×A100 and
  non-commercial data — research only. LLM agents through Bluebeam MCP: zero hits in one case, no vector access.
- **Spider view:** no commercial precedent. Nearest = callout hyperlinking. On Job H, repeated base plans (A-010 / A-100 /
  A-170) align by pure translation (33/33 within 1 pt) — geometry, not vision. Linking a different drawing (A-400) needs
  tag reading first.
- **Review UX everyone trusts:** hit list with thumbnails + context, per-hit check / uncheck, two tiers (Matches /
  Possible), lowest confidence first, add-missed, commit, total by subject across pages, export to CSV / Excel.

## 5. Approaches compared

| | A. Legend / exemplar template matching | B. Trained detector (RF-DETR / YOLOX class) | C. Hybrid: vector rules first, template as second opinion, detector later |
|---|---|---|---|
| First count | hours | weeks (needs labels first) | days |
| Labels needed | 1 crop per symbol | hundreds per class (one set = prototype tier; 1,500 images / 10k instances for robust) | 0 now; corrections accrue for B |
| Accuracy evidence | spike 15–22 / 28; F1 ~0.5 public | door AP50 0.86–0.90 from ~90 plans | spike 27 / 28 on Job H, 0 false; expect 80–90 % raw across conventions (Estimate) |
| Rotation / mirror / scale | 8 poses fixed; scale per sheet | learned | geometry is invariant; template inherits A's limits |
| Raster sets | yes | yes | no until B is added |
| Compute | CPU, < 2 s/sheet coarse-to-fine | CPU inference ~6 s/sheet; training on rented GPU $0–1/run | CPU |
| Licence | OpenCV Apache | avoid Ultralytics; Apache: RF-DETR N–L, RT-DETRv2, D-FINE, YOLOX | PyMuPDF AGPL/Artifex (internal OK) |
| Maintenance | threshold per set, exemplar library | retrain + revalidate per change (D-61 M-45) | one rule variant per CAD convention (Job S leaf = thin rectangle, Job H = line) |
| Cost | $0 | < $5 Phase-1 training; NDA question for cloud GPU | $0 |

**Recommendation: C.** It gives a measured number on Job H now with zero labels, keeps A as the cheap independent check
(rule-vs-template disagreement = the review queue and the confidence signal), and turns every approve / reject / fix /
add into COCO-style labels so B becomes possible without a labelling project. Switch to B when a class has a few
hundred reviewed instances or the set is raster. LLM vision only to adjudicate the low-confidence band (Haiku 5.5,
effort low: ~$0.18 per 3,000 crops), never as the counter.

Rejected: VLM counting (fails), legend-only matching (F1 ~0.5), SymPoint-family nets (GPU, licences), Bluebeam-only
(no legend classes, no evidence trail, no corrections saved; still the right $330 baseline to run alongside).

## 6. Fit with the existing workflow

**New standalone engine** `Workspace/engines/blueprint-cv/`. Borrow patterns; do not bolt onto live systems. All four
related systems are idle or paused (blueprint_core: no git history, broken import chain; Job S crop pipeline idle since
09-04; RAW DNA cannot run here (no pdftoppm, no Projects/); D-61 paused). Workspace rule: infrastructure only for
demonstrated need.

| Existing asset | Reuse | Do not reuse |
|---|---|---|
| blueprint_core (`cpt civil structure`) | output envelope (P###_S### ids, `bbox_pdf` in points, candidate → review → verified), review packets (local crop + context crop), CHEAP_AGENT_PROMPT verifier contract, sha-idempotent apply loop + audit log | its region step (import chain), S###-only callout regex, two diverged cores |
| Job S crop automation | rotation-normalised crops, sha-bound manifests, 3× renders, schema-3 acceptance gate (extractor never self-approves), fail-closed receipts; A501 door schedule + legend = test case | its Gemini call layer, hard-coded expected counts |
| brain-canvas (`Raw Job S DB v1`) | stdlib server on 127.0.0.1, root-contained file serving, single-file SVG pan/zoom, `Start Windows.cmd` | `py -3` launcher (resolves to broken 3.14) |
| RAW DNA | `storage.py` (content-addressed objects), `validation.py`, evals harness shape (later) | intake / classify(); cannot run on this PC |
| D-61 knowledge-db | eventual home: `drawing_items` (item_type symbol / door_tag), `legend_entries`, `review_queue`, `analysis_snapshots.count_basis`; M-05 blind benchmark, M-10 count basis, M-46 sign-off | any DB write now (Drawings module unauthorised, open decision #58) |
| Email intel DB | PyMuPDF pin + provenance pattern; "dashboard reads exports" | touching Job H SQLite |
| Submittal verify / investigate skills | downstream consumers of counts (location decks, sub quantity checks) | — |

Inputs: hash-recorded local copies in the job folder. Outputs: `detections.jsonl` + `decisions.jsonl` + `.md` mirror +
`counts.csv` (sheet × type × count + evidence rows) in the job's local folder. Use: check sub quantities, not bid pricing.

Settle before build (defaults in §10): coordinate frame = PDF points, unrotated, + page rotation + render dpi (blueprint_core
and D-61 agree; Job S manifests differ); review vocabulary = approve / reject / fix / add + per-sheet `fully_reviewed`
(maps to blueprint_core CONFIRMED / REJECTED / NEEDS_REVIEW for packets); canonical geometry code = the spike scripts,
not blueprint_core's cores.

Deviation from the idea email: dashboard in plain HTML/JS served by Python, not TypeScript. Reason: no Node project
exists, David does not run npm, one runtime to restart. Node 26 is installed; move to Vite + TS only if the UI passes
~1,000 lines.

## 7. Team build: yes

Field precedent = one domain expert + one builder (Frontier Door, Fortified Doorworks, cunstruct). Compute is not the
constraint.

| Role | Who | Model (AGENT.md) |
|---|---|---|
| Truth owner: blind hand count, legend / schedule rules, count basis, pass bar, approvals, review | David | — |
| Design, spec, judgment calls, one review per phase | Claude | Fable (state cost first) |
| Build from this spec, tests | Codex | `gpt-6-astra` medium or `gpt-6.1-sol` high |
| Scouting, smoke tests, inventories | agy / Codex | `gemini-3.8-flash-high` / `gpt-6-luna` low |
| Fact-checks, bounded verifier on crops (Phase 2+) | Claude | Sonnet / Haiku 5.5 |
| Optional second reviewer, ~1 sheet in 5 | staff | — |

Limits: single operator in v1 (D-61); no shared writable DB across Mac / Windows (OneDrive is read-only by rule); one repo
with a remote needed (Workspace has one; this engine folder is untracked today).

## 8. What it takes

**Decisions (David).** Phase 1 set and sheet; what counts; output home; per-find sign-off; installs; cloud = none; pass bar.
Defaults in §10.

**Data.** Clean local copy with sha256 (Job H `03_Architectural.pdf` is local already). David's blind list of every door on
the test sheet (tag + location), made before looking at any machine output. Legend crop (A-030 door types) + 1–3 in-plan
exemplars. Door schedule A-030 (29 rows) for cross-check.

**Software (all $0).** New uv venv on Python 3.12.10 at `engines/blueprint-cv/.venv`: pymupdf, opencv-python, numpy,
pytest. Later: rapidocr-onnxruntime + onnxruntime (tags), torch + rfdetr on a rented GPU (Phase 3), vendored
OpenSeadragon 353 KB (only if the single-image SVG viewer is too slow). Do not touch the global Python (duplicate OpenCV
wheels; `py` launcher points at a broken 3.14).

**Hardware.** None. Measured: render 0.15–0.45 s/sheet at 200 dpi; `get_drawings` 0.7–2.3 s; template 8 poses 2.8 s
threaded; nano detector ~6 s/sheet; OCR 2–3 min/sheet (the one heavy step, Phase 2).

**Cost.** Software $0. Optional baseline: Revu Core $330/yr or 14-day Max trial. LLM crop adjudication cents to a few
dollars per set. Training < $5 on Colab / Kaggle / RunPod (crops only, after NDA check). Codex builds bill the OpenAI
account.

**Time (Estimate).** Build: 4 Codex runs of 1–2 h each (geometry + results; template; review server + UI; scorer +
tests) plus one Fable review. David: ~1 h hand count + decisions, 30–45 min review of ~35 finds. Calendar: one week.
Not estimated: minutes David spends per set today, sets per year (business case; David's statement wanted).

## 9. Phase 1 execution plan (in order)

Target: Job H `03_Architectural.pdf`, sheet A-100 (PDF p4, 1-based). A-010 (p1) and A-170 (p7) repeat the same plan →
de-dup test. A-400 (p9) enlarged plans → scale test. A-030 (p3) = legend + schedule, excluded from counts.

| # | Step | Files (`engines/blueprint-cv/`) | Test |
|---|---|---|---|
| 0 | David: answers §10, blind hand count of A-100 → `hand_count_A100.csv` (tag, x, y in inches, leaves) | job folder `blueprint-cv/` | file exists before any run |
| 1 | Env + rules: uv venv, `AGENTS.md` (read-only sources, 127.0.0.1, outputs in job folder, never OneDrive), `run.bat` with named interpreter | `pyproject.toml`, `AGENTS.md`, `run.bat` | `python -c "import pymupdf, cv2"` |
| 2 | Page triage → `sheets.jsonl` (words, annotations, layers, curve vs line items, small-fill share, class native / layered / outlined / raster, sha256) | `bpcv/probe.py` | Job H = outlined ×17; Job S = layered |
| 3 | Vector door rule from spike `arcs.py` + `overlay_fix.py`: chord chain → circle fit → 70–110° sweep → radius band from sheet scale → leaf line **or** thin quad → hinge de-dup → pair detection. Layer route from `layer_doors.py` for Tier A | `bpcv/geom.py`, `bpcv/vector_doors.py` | synthetic-PDF unit tests (arc chain, rotation matrix, de-dup); golden run A-100 |
| 4 | Exemplar matcher from `tmatch.py`: 8 poses, coarse-to-fine, thread pool, legend + schedule regions excluded | `bpcv/template.py` | runtime < 5 s/sheet; agreement rate vs step 3 |
| 5 | Results contract: `detection_id`, set sha, page, sheet, `bbox_pdf` (points, unrotated) + rotation + dpi, source (rule / layer / template), confidence, reason, crop path; `.md` mirror; `counts.csv` | `bpcv/results.py`, `bpcv/render.py` | jsonschema validation; crops land on the door (rotation-correct) |
| 6 | Review: `serve.py` (stdlib, 127.0.0.1, append-only `decisions.jsonl`, id validated) + `index.html` (overview 150 dpi + crop + legend crop side by side; approve / reject / fix / add-missed; keys Y / N; lowest confidence first; per-sheet `fully_reviewed`) | `review/serve.py`, `review/index.html` | route tests; refuses OneDrive paths; David runs it from `run.bat` |
| 7 | Scorer: IoU / point-in-box match vs hand count → precision, recall, count delta per sheet and type, FN / FP lists linked to crops → `ACCURACY_Job H_A100_<date>.md` | `bpcv/score.py` | pass bar from §1 |
| 8 | De-dup + scale: same rule on A-010 / A-170 (translation alignment) and A-400 (radius scales with sheet scale) | same | 33/33 alignment; A-400 count vs hand count |
| 9 | Wrap: `CONTEXT.md` status, Workspace row, local commit (no push) | — | `make_index.py engines --check` |

Phase 2 (after Phase 1 passes): tag bubbles + RapidOCR / glyph decode on Job H, schedule reconciliation (3 mismatch
types), Job S A-1xx and Job D as the held-out sets, spider view for repeated plans. Phase 3: export reviewed labels
(COCO / YOLO, split by building), Apache-2.0 detector on a rented GPU, raster sets. Phase 4: D-61 `drawing_items` writer
once Drawings is authorised.

Also worth one hour, not in the build: Revu Visual Search on the same A-100 as the commercial baseline (does the company own Core
or higher?).

## 10. Three questions (defaults apply if no answer)

1. **Phase 1 sheet?** Default: Job H A-100 as above (live job, hard case, spike already works), Job S one plan sheet as
   the Tier-A control in Phase 2. Alternative: Job D REV#1 first (easy case; its layers are unprobed).
2. **What counts?** Default: unique openings on designated plan sheets; a pair = 1 opening with `leaves = 2`; overhead
   doors and gates listed from the schedule as "no swing"; schedule rows are a cross-check, never the count.
3. **Approve this bundle?** New uv venv under the engine folder; outputs in `<job folder>\blueprint-cv\`; no cloud; no Ultralytics; plain HTML/JS dashboard; per-find sign-off; pass bar = raw
   recall >= 95 % and zero misses after review. Yes / no / change.

## 11. Jev (TypeSafe AI) as the classification step — assessed 2026-11-02

Context: David's Sept 18 Codex research (`Documents\codex\2026-09-18\investigate-everything-about-typesafe-ai-create\outputs\TypeSafe_AI_Research_and_Learnings.md`) and the 2026-09-27 ideas.md decision (Jev grader harness dropped: new vendor, account, data sharing, upkeep). Re-checked 2026-11-02 with 2 researchers + 8 fact-checks (Sonnet).

**What Jev is now (Fact, read 2026-11-02).** Hosted decision model, not a generative LLM. One request = `state` + typed questions:
Choice (1–255 options, per-option probabilities + confidence), Score (2–10 levels), Noul (yes/no probability), Box (image location, 1.14 only, always returns a box).
jev-1.14.0 current since 2026-10-14; `jev-latest` points at it. $0.042 per million input tokens, output free. Python SDK `typesafe-sdk`,
also via Cloudflare / Vercel / OpenRouter gateways. No fine-tuning, no on-prem, US-hosted; input not used for training; zero data retention = enterprise only.
Images: PNG/JPEG, each side 280–1568 px, off by default, header `TypeSafe-Danger-Zone-Images: true`; vendor calls it "Dreamer-ready",
"not ready for production", "all models (Jev included) perform worse on multimodality over pure text", "way too much jaggedness". Own
limitations page: unreliable counting and numerics, literal reading, option-order bias. No vendor or independent evidence on line-art
or drawing symbols. Cost per 1,000 crops ~$0.02 (Estimate; tokens per image unpublished, one example = 486 tokens).

**Can it be implemented into the workflow?** Yes, technically, in a day: a pluggable `classifier` interface (`local-cnn | haiku | jev`)
called on the per-find crop or on text rows, returning class + probabilities; confidence bands order the review queue. Nothing in the
pipeline design blocks it.

**Where it fits, by classification step**

| Step | Input | Jev fit | Better option today |
|---|---|---|---|
| Crop class: door / pair / window / not-door | image crop (upscaled to >= 280 px) | experimental images, crops leave the PC, cannot learn from David's corrections, weak at counting (pairs) | Phase 1: none needed (one class, geometry decides). Later: tiny local CNN on reviewed crops (offline, learns), Haiku 5.5 vision with structured output (~$0.03–0.17 per 1,000, production-grade images) |
| Legend entry / schedule row / tag string / sheet title → class | text | natural fit: cheap, probabilities, confidence routing | rules + regex already do most; Jev adds calibrated uncertainty. Only sets with native text (Job S, Job D), not Job H |
| Low-confidence triage ("is this a door?") | crop | Noul + bands; same caveats as row 1 | Haiku 5.5 at equal cost, or rule-vs-template disagreement (free) |
| Cheap verifier of agent output (David's original Sept idea) | text packets (blueprint_core CHEAP_AGENT_PROMPT role) | good fit | Haiku 5.5 structured output, already in the roster |

**Verdict.** Not in Phase 1: no classifier is needed there, images are not production-ready, drawings would leave the machine, and it
cannot use David's corrections (the whole point of the review loop). Earns a slot in Phase 2 as one of three candidates for the
classification step, chosen by a measured test on the reviewed crops Phase 1 produces: local CNN vs Haiku 5.5 vs Jev, same crops,
same classes, precision / recall / calibration / cost / offline. Jev's one real edge is calibrated per-option probabilities on text;
use it first on schedule and legend text, where no image caveat applies. David's 2026-09-27 drop decision stands until that test
says otherwise. Pin `jev-1.14.0`, never `jev-latest`; MCA forbids publishing benchmarks, so results stay internal.

**To run the Phase 2 test (Estimate):** TypeSafe account + API key (David), ~300 reviewed crops with labels, one script (`bpcv/classify.py`
with the three backends), half a day of Codex, under $1 of API spend.

STOP. Nothing is built until David answers.
