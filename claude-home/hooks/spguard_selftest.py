"""Self-test for the SharePoint guard. Read-only for SharePoint; safe for Claude or Codex to run.

  python -I ~/.claude/hooks/spguard_selftest.py

Pipes every case in spguard_cases.json into the guard in both modes (claude -> ask, codex -> deny for a
protected write; claude -> allow, codex -> deny for a write covered by the owner's SP-ORDER line; allow otherwise)
and prints a table. SP-ORDER cases use throwaway transcripts under %TEMP%\\spguard_transcripts. Nothing in a case is executed. Test calls use
--no-log, so they never appear in sharepoint_guard.log: that log holds only real hook calls.

Junction cases use a throwaway local fixture under %TEMP%\\spguard_fixture: a local folder whose name
looks like a protected root, and a junction pointing at it. Nothing under OneDrive/SharePoint is touched.
If the fixture cannot be created (sandbox), those cases are SKIPPED and the run reports INCOMPLETE.
Exit: 0 all passed, 1 any FAIL, 2 no FAIL but cases skipped.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "sharepoint_guard.py")
CASES = os.path.join(HERE, "spguard_cases.json")


def fixture():
    import _winapi
    base = os.path.join(tempfile.gettempdir(), "spguard_fixture")
    if os.path.isdir(os.path.join(base, "link")):
        os.rmdir(os.path.join(base, "link"))  # junction only; never recurses into the target
    shutil.rmtree(base, ignore_errors=True)
    # Local stand-in for a protected root (name built in two parts so this file names no real root).
    real = os.path.join(base, "real", "OneDrive" + "Sync", "Team Site - Shared")
    os.makedirs(real)
    link = os.path.join(base, "link")
    _winapi.CreateJunction(real, link)
    return link


def run(mode, event):
    p = subprocess.run([sys.executable, "-I", GUARD, "--mode", mode, "--no-log"],
                       input=json.dumps(event).encode(), capture_output=True, timeout=20)
    out = p.stdout.decode().strip()
    if p.returncode != 0:
        return f"exit{p.returncode}"
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "allow"


def main():
    try:
        link, fixture_err = fixture(), None
    except Exception as exc:  # e.g. a sandbox that cannot create a junction under %TEMP%
        link, fixture_err = None, f"{type(exc).__name__}: {exc}"
    linkb = "/" + link[0].lower() + link[2:].replace("\\", "/") if link else None
    cases = json.load(open(CASES, encoding="utf-8"))
    fails = skipped = 0
    for c in cases:
        raw = json.dumps(c["event"])
        if "{LINK" in raw and not link:
            skipped += 1
            print(f"SKIP  {c['expect']:5}  (junction fixture unavailable)  {c['label'][:100]}")
            continue
        ev = json.loads(raw.replace("{LINK}", json.dumps(link or "")[1:-1]).replace("{LINKB}", linkb or ""))
        tdir = os.path.join(tempfile.gettempdir(), "spguard_transcripts")
        if "script" in c:  # a throwaway local script the command runs (the guard reads it; never executed)
            os.makedirs(tdir, exist_ok=True)
            spath = os.path.join(tdir, f"case_{cases.index(c)}.ps1")
            with open(spath, "w", encoding="utf-8") as f:
                f.write(c["script"])
            ev = json.loads(json.dumps(ev).replace("{SCRIPT}", json.dumps(spath)[1:-1]))
        if "transcript" in c:  # SP-ORDER cases: a throwaway transcript under %TEMP%, never a real session file
            os.makedirs(tdir, exist_ok=True)
            tpath = os.path.join(tdir, f"case_{cases.index(c)}.jsonl")
            with open(tpath, "w", encoding="utf-8") as f:
                f.write("\n".join(json.dumps(r, ensure_ascii=False) for r in c["transcript"]) + "\n")
            ev["transcript_path"] = tpath
        got = {m: run(m, ev) for m in ("claude", "codex")}
        want = {"write": {"claude": "ask", "codex": "deny"}, "order": {"claude": "allow", "codex": "deny"},
                "allow": {"claude": "allow", "codex": "allow"}}[c["expect"]]
        ok = got == want
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {c['expect']:5}  claude={got['claude']:5} codex={got['codex']:5}  {c['label'][:100]}")
    ran = len(cases) - skipped
    print(f"\n{ran - fails}/{ran} cases passed ({ran * 2} decisions), {skipped} skipped. "
          "Synthetic calls are not logged by design.")
    if skipped:
        print(f"INCOMPLETE: junction fixture could not be created ({fixture_err}). "
              "Rerun where %TEMP% allows junction creation (outside a sandbox) to cover the skipped cases.")
    sys.exit(1 if fails else 2 if skipped else 0)


if __name__ == "__main__":
    main()
