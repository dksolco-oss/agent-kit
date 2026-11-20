"""SharePoint / OneDrive write guard - PreToolUse hook for Claude Code and Codex.

Rule: protected cloud-synced folders (SharePoint / OneDrive for Business, listed in protected_roots.json next
to this file) are read and copy-out only. Agents never write, save, edit, move, rename, replace or delete
anything there. An update happens only on the owner's explicit order, for that file, at that time.

  --mode claude  protected write -> permissionDecision "ask" (the owner's approval click is the order)
  --mode codex   protected write -> deny (Codex hooks have no "ask"; the owner updates it himself or
                 orders it in a Claude session)

  SP-ORDER       "SP-ORDER: <full path of a SharePoint file or folder>" as the first line(s) of the owner's latest
                 message pre-approves, for that turn, Claude's Write/Edit inside that path and one plain copy
                 (Copy-Item/copy/cp, literal source and destination) into it: no prompt; logged allow-order.
                 Anything else (scripts, interpreters, variables, other commands) still asks. Codex never.

Reads, opening, hydrating and copying OUT stay allowed. Tampering with this guard or its wiring is
treated as a protected write. On any internal error the guard fails closed when the input mentions a
protected root. Deterministic; no model involved.

Also covered: protected paths held in variables ($x = '...'; X=...; X = Path(r'...')) and used in a
later statement; local scripts a command runs (.py/.ps1/.js/.sh/.bat/.cmd): the guard reads the
script and checks it the same way; path literals and the cwd that resolve into a protected root
through a junction, symlink or subst drive; HTTP writes (curl/Invoke-*, Python requests/httpx/urllib,
JS fetch/axios; curl --json/--form/-F) to *.sharepoint.com or graph.microsoft.com; downloads saved into
a protected folder (-OutFile, -o, -Destination, or curl -O / wget with a protected cwd).
Not covered: helper modules a script imports, scripts started by other programs, paths assembled at
run time from pieces that never appear together in the text, Office AutoSave in a human session.

Every hook call appends one line to sharepoint_guard.log next to this file (time, mode, tool name,
input keys, decision; no command text) - proof the hook loaded and ran in a given session. A failed
log write is reported on stderr. --no-log (test runner only) skips the log.
"""
import datetime
import json
import os
import re
import shlex
import sys

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sharepoint_guard.log")
SCRIPT_EXT = re.compile(r"\.(?:py|ps1|psm1|js|mjs|cjs|sh|bat|cmd)$", re.I)
SCRIPT_RUN = re.compile(
    r"(?:^|[\s;&|(])(?:py(?:thon)?3?(?:\.exe)?|node(?:\.exe)?|powershell(?:\.exe)?|pwsh(?:\.exe)?|bash|sh|cmd(?:\.exe)?)\b"
    r"|(?:^|[;&|]\s*)&\s|(?:^|[\s;&|])\.[\\/]"
    r"|(?:^|[;&|]\s*)[\"']?[A-Za-z]:[\\/][^\"';&|\r\n]*\.(?:ps1|py|cmd|bat)\b", re.I)
JS_WRITE = re.compile(
    r"\.(?:writeFile|appendFile|copyFile|createWriteStream|unlink|rmdir|rename|mkdir)\w*\(|\bfs\w*(?:\.promises)?\.(?:rm|cp)\w*\(")
# Assignment forms: PowerShell $x = ..., bash X=..., Python X = ...
ASSIGN = re.compile(r"(?:\$\{?(\w+)\}?\s*=(?!=)\s*|(?<![\w$.\[])([A-Za-z_]\w*)\s*=(?![=~])\s*)([^\r\n;]+)")
# The first atom of a path-like right-hand side: optional wrapper, then a string literal or a variable.
RHS_ATOM = re.compile(
    r"^\s*(?:(?:pathlib\.)?Path\(\s*|os\.path\.join\(\s*|\(?\s*Join-Path\s+(?:-Path\s+)?)?"
    r"(?:[rRbBuUfF]{0,2}(['\"])(.*?)(?:\1|$)|\$\{?(\w+)\}?|([A-Za-z_]\w*)\s*(?:[/+,)]|\.parent\b|\.joinpath\b))")

# Protected roots come from protected_roots.json (same folder). Missing/broken file -> generic defaults.
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "protected_roots.json")
DEFAULT_ROOTS = [
    r"OneDrive(?:\\?[ ]|%20)-(?:\\?[ ]|%20)[\w.]+",  # OneDrive for Business: "OneDrive - <Org>"
    r"\$env:OneDrive\w*|%OneDrive\w*%|\$\{?OneDrive\w*\}?",
    r"[\w.-]+\.sharepoint\.com",
]


def _load_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


_CFG = _load_config()
MARK = "PROTECTED-ROOT:"  # substitute() marker for variables holding a protected path
ROOT = re.compile("|".join(["(?:%s)" % r for r in (_CFG.get("roots") or DEFAULT_ROOTS)] + [re.escape(MARK)]), re.I)
# The guard itself, its wiring, and session transcripts (SP-ORDER is read from them, so writing one could fake an order).
TAMPER = re.compile(
    r"sharepoint_guard|spguard_|protected_roots\.json|[\\/]\.codex[\\/]hooks\.json"
    r"|[\\/]\.claude[\\/]projects[\\/][^\\/\r\n\"']+[\\/][^\\/\r\n\"']+\.jsonl", re.I)
TAMPER_CMD = re.compile(
    r"features\.hooks\s*=\s*false|\bhooks\s*=\s*false|--dangerously-bypass-hook-trust|disableAllHooks", re.I)
# Retired scripts known to write straight into SharePoint (config "blocked_scripts"). Running them is a write.
WRITER = re.compile(_CFG.get("blocked_scripts") or r"(?!x)x", re.I)
INVOKE = re.compile(
    r"(?:powershell|pwsh|py(?:thon)?3?|node)(?:\.exe)?\b|(?:^|[;&|]\s*)&\s|(?:^|\s)\.[\\/]"
    r"|(?:^|[;&|]\s*)[\"']?[A-Za-z]:[\\/][^\"';&|\r\n]*\.(?:ps1|py|cmd|bat)\b", re.I)

WRITE_VERBS = re.compile(
    r"(?:^|[\s(;&|`])(?:rm|del|erase|rmdir|rd|Remove-Item|ri|mv|move|Move-Item|mi|Rename-Item|rni|ren|rename"
    r"|touch|mkdir|md|New-Item|ni|attrib|icacls|takeown|Set-ItemProperty|Clear-Content|clc|Clear-Item"
    r"|truncate|unlink|ln|mklink|tee|Tee-Object|Set-Acl)(?=\s|$)",
    re.I,
)
COPY_VERBS = {"cp", "copy", "copy-item", "cpi", "xcopy", "robocopy", "rsync", "scp",
              "expand-archive", "unzip", "tar", "7z"}
PS_WRITE_CMDLETS = re.compile(
    r"\b(?:Set-Content|Add-Content|Out-File|Export-Csv|Export-Clixml|Export-Excel)\b|(?:^|\s)(?:sc|ac)\s", re.I)
REDIRECT = re.compile(r"(?<![<>])\d?>>?\s*(\"[^\"]*\"|'[^']*'|[^\s|;&]+)")
NULL_TARGETS = {"/dev/null", "$null", "nul", "&1", "&2"}
COM_WRITE = re.compile(
    r"\.(?:Save|SaveAs2?|SaveCopyAs|ExportAsFixedFormat|Delete|DeleteFile|DeleteFolder|MoveFile|MoveFolder"
    r"|CopyFile|CopyFolder|CopyHere|MoveHere)\s*\(", re.I)
PY_WRITE = re.compile(
    r"open\([^)]*['\"](?:w|a|x|r\+|w\+|a\+|wb|ab|xb|rb\+|wb\+)['\"]|\.write_text\(|\.write_bytes\("
    r"|shutil\.(?:move|rmtree|copytree)\(|os\.(?:remove|unlink|rename|renames|replace|makedirs|mkdir|rmdir|removedirs"
    r"|open|truncate|link|symlink|chmod|utime)\s*\(|\bFileIO\("  # os.open: any flags (fails closed)
    r"|\.unlink\(|\.rename\(|\.mkdir\(|\.touch\(|\.rmdir\(|\.save\(|\.to_excel\(|\.to_csv\(|\.to_json\("
    r"|\.to_parquet\(|sqlite3\.connect\((?![^)]*mode=ro)",
    re.I,
)
DOTNET_WRITE = re.compile(
    r"\[(?:System\.)?IO\.(?:File|Directory|FileInfo|DirectoryInfo)\]::(?:Write\w*|Append\w*|Create\w*|Delete|Move|Copy|Replace"
    r"|Open(?!Read\b|Text\b)\w*|SetAttributes)\b|New-Object\s+(?:System\.)?IO\.(?:StreamWriter|FileStream)\b", re.I)
# Opening a SharePoint Office file in an Office app: AutoSave can write it back. Copy it out first.
OFFICE_LAUNCH = re.compile(
    r"\b(?:Start-Process|saps|start|Invoke-Item|ii|explorer(?:\.exe)?|excel(?:\.exe)?|winword(?:\.exe)?|powerpnt(?:\.exe)?)\b"
    r"|os\.startfile\(|\.Workbooks\.Open\(|\.Documents\.Open\(|\.Presentations\.Open\(", re.I)
OFFICE_EXT = re.compile(r"\.(?:xlsx|xlsm|xlsb|xls|docx|docm|doc|pptx|pptm|ppt)\b", re.I)
PY_COPY = re.compile(r"shutil\.copy\w*\(\s*([^,]+?)\s*,\s*([^)]+?)\s*[,)]", re.I)
PY_ASSIGN = re.compile(r"\b(\w+)\s*=\s*[^\n;]*")
HTTP_WRITE = re.compile(
    r"-X[\s:=]*['\"]?(?:PUT|POST|PATCH|DELETE|MERGE)|--request[\s=]+['\"]?(?:PUT|POST|PATCH|DELETE|MERGE)"
    # PowerShell -Method / -CustomMethod: space, colon or = separator, any prefix (-Meth), quoted, or a $variable (fail closed)
    r"|(?:^|\s)-(?:Me(?:t(?:h(?:o(?:d)?)?)?)?|CustomMethod)[\s:=]+['\"]?(?:Put|Post|Patch|Delete|Merge|\$)"
    r"|--upload-file|(?:^|\s)-T\s|--data\b|(?:^|\s)-d\s|-InFile\b|--json\b|--form\b"
    r"|(?-i:\bcurl(?:\.exe)?\b[^\r\n|;]*\s-F\s)", re.I)  # curl -F only; PowerShell's -f is the format operator
# Downloads that save to a file: the save target is a write.
DOWNLOADER = re.compile(r"\b(?:Invoke-WebRequest|iwr|Invoke-RestMethod|irm|curl|wget|Start-BitsTransfer|bitsadmin)(?:\.exe)?\b", re.I)
OPT_ARG = re.compile(r"(?:^|\s)(--?[A-Za-z][\w-]*)[\s:=]+(\"[^\"]*\"|'[^']*'|\S+)")
CURL_SAVE_OPTS = {"-o", "-O", "-P", "--output", "--output-document", "--output-dir", "--directory-prefix"}  # case-sensitive
PS_SAVE_PARAMS = ("outfile", "destination", "destinationpath")  # PowerShell: any case, any unambiguous prefix (-outf, -dest)
# Copy-tool options that delete or change the source: robocopy /MOV /MOVE, robocopy/xcopy /M (clears the source's
# archive bit), rsync --remove-source-files, tar --remove-files, 7z -sdel.
SOURCE_REMOVING = re.compile(r"(?:^|\s)/(?:MOVE?|M)(?=\s|$)|--remove-source-files|--remove-files|(?:^|\s)-sdel\b", re.I)
REMOTE_NAME = re.compile(r"(?:^|\s)(?:-O|--remote-name\w*|-OJ?)(?:\s|$)")
# SharePoint/OneDrive over the web: the sites themselves and Microsoft Graph (drives, sites, uploads).
SP_HOST = re.compile(r"[\w.-]+\.sharepoint\.com|graph\.microsoft\.com|[\w.-]+\.files\.1drv\.com|api\.onedrive\.com", re.I)
HTTP_CODE_WRITE = re.compile(
    r"\.(?:put|post|patch|delete|request|upload\w*)\s*\("
    r"|\bRequest\([^)]*\b(?:data|method)\s*="
    r"|\bmethod\s*[:=]\s*['\"](?:PUT|POST|PATCH|DELETE|MERGE)['\"]"
    r"|X-HTTP-Method|\bUpload(?:File|Data|String)\w*\(", re.I)
GIT_WRITE = re.compile(r"\bgit\b[^|;&]*\b(?:checkout|reset|clean|stash|rebase|merge|commit|push|pull|rm|mv|add|apply|restore|switch)\b")
SETTINGS = re.compile(r"[\\/]\.claude[\\/]settings(?:\.local)?\.json$|[\\/]\.codex[\\/]config\.toml$", re.I)

MSG = ("SharePoint/OneDrive is read and copy-only. This {what} would write, move or delete "
       "there: {detail}. Work on a local copy in the working folder instead. ")
MSG_CLAUDE = "Approve ONLY if the owner ordered this exact SharePoint update in chat just now."
MSG_CODEX = "Blocked. Codex never writes SharePoint; the owner updates it himself or orders it in a Claude session."


def norm(p):
    p = str(p or "").strip().strip("\"'")
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    if m:
        p = m.group(1).upper() + ":\\" + m.group(2)
    return p.replace("/", "\\")


def protected_path(p, cwd=""):
    p = norm(p)
    if not p:
        return False
    if not re.match(r"^[a-zA-Z]:\\|^\\\\", p) and cwd:
        p = os.path.join(norm(cwd), p)
    candidates = {p}
    try:
        candidates.add(os.path.realpath(p))
    except (OSError, ValueError):
        pass
    return any(ROOT.search(c) or TAMPER.search(c) for c in candidates)


QUOTED_PATH = re.compile(r"""(['"])((?:[A-Za-z]:|~|/[a-zA-Z](?=/))[\\/][^'"\r\n]*)\1""")
BARE_PATH = re.compile(r"""(?<![\w'"/])((?:[A-Za-z]:|~|/[a-zA-Z](?=/))[\\/][^\s'"<>|;,)]*)""")


def resolve_aliases(text):
    """Rewrite path literals that reach a protected root through a junction/symlink/subst drive to the real path."""
    seen = {}
    for m in list(QUOTED_PATH.finditer(text)) + list(BARE_PATH.finditer(text)):
        lit = m.group(2) if m.re is QUOTED_PATH else m.group(1)
        if lit in seen or len(seen) > 200 or ROOT.search(lit):
            continue
        try:
            real = os.path.realpath(os.path.expanduser(norm(lit)))
        except (OSError, ValueError):
            real = ""
        seen[lit] = real if ROOT.search(real) else None
    for lit, real in seen.items():
        if real:
            text = text.replace(lit, real)
    return text


def real_protected(p):
    try:
        return bool(p) and bool(ROOT.search(os.path.realpath(norm(p))))
    except (OSError, ValueError):
        return False


def http_write(text):
    """A write-method HTTP call aimed at SharePoint/OneDrive web endpoints."""
    return bool(SP_HOST.search(text) and (HTTP_WRITE.search(text) or HTTP_CODE_WRITE.search(text)))


def tokens(seg):
    try:
        return [t.strip("\"'") for t in shlex.split(seg, posix=False)]
    except ValueError:
        return [t.strip("\"'") for t in seg.split()]


def copy_dest_protected(seg, cwd, cwd_prot):
    toks = tokens(seg)
    idx = next((i for i, t in enumerate(toks) if t.lower().rsplit("\\", 1)[-1].removesuffix(".exe") in COPY_VERBS), None)
    if idx is None:
        return False
    verb = toks[idx].lower().rsplit("\\", 1)[-1].removesuffix(".exe")
    args = toks[idx + 1:]
    dest = None
    for i, a in enumerate(args):
        al = a.lower()
        if al in ("-destination", "-dest", "-destinationpath", "-d", "-c", "-t", "--target-directory") and i + 1 < len(args):
            dest = args[i + 1]
        elif verb == "7z" and al.startswith("-o") and len(a) > 2:
            dest = a[2:]
        elif verb == "tar" and al.startswith("-") and "f" in al and "x" not in al and i + 1 < len(args):
            dest = args[i + 1]
    if dest is None:
        if verb in ("expand-archive", "unzip", "tar", "7z"):
            return cwd_prot
        pos = [a for a in args if a and not a.startswith("-") and not re.match(r"^/[A-Za-z]+(?::\S*)?$", a)]
        if verb == "robocopy":
            dest = pos[1] if len(pos) > 1 else None
        else:
            dest = pos[-1] if len(pos) > 1 else None
    if dest is None:
        return cwd_prot
    return protected_path(dest, cwd)


def tainted_names(text):
    """Variables whose value is a protected path (directly, or built from another protected variable)."""
    pairs = [(m.group(1) or m.group(2), m.group(3)) for m in ASSIGN.finditer(text)]
    names = set()
    for _ in range(6):
        before = len(names)
        for name, rhs in pairs:
            if name in names:
                continue
            a = RHS_ATOM.match(rhs)
            if not a:
                continue
            lit, var, bare = a.group(2), a.group(3), a.group(4)
            if lit is not None:
                head = re.match(r"\s*(?:\$\{?(\w+)\}?|\{(\w+)\})", lit)
                if ROOT.search(lit) or TAMPER.search(lit) or (head and (head.group(1) or head.group(2)) in names):
                    names.add(name)
            elif (var or bare) in names:
                names.add(name)
        if len(names) == before:
            break
    return names


def substitute(text):
    """Replace uses of protected-path variables with a marker the root pattern matches."""
    for name in sorted(tainted_names(text), key=len, reverse=True):
        mark = f"{MARK}{name}"
        text = re.sub(r"\$\{" + re.escape(name) + r"\}|\$" + re.escape(name) + r"\b|%" + re.escape(name) + "%", mark, text)
        text = re.sub(r"(?<![\w$.:])" + re.escape(name) + r"\b(?!\s*=(?!=))", mark, text)
    return text


def scan_script(path, cwd):
    """Read a local script the command runs and look for writes into protected paths."""
    p = norm(path)
    if not re.match(r"^[a-zA-Z]:\\|^\\\\", p):
        p = os.path.join(norm(cwd), p)
    try:
        if not os.path.isfile(p) or os.path.getsize(p) > 2_000_000:
            return None
        with open(p, encoding="utf-8", errors="replace") as f:
            src = f.read()
    except OSError:
        return None
    name = os.path.basename(p)
    if http_write(src):
        return f"script {name} makes an HTTP write call to a SharePoint/OneDrive web endpoint"
    src = resolve_aliases(src)
    if not (ROOT.search(src) or TAMPER.search(src)):
        return None
    text = substitute(src)
    # Office file opened from a protected path (COM Open, or launched in Excel/Word and attached later),
    # then saved in place with .Save().
    opens = any(ROOT.search(l) and re.search(r"\.Open\s*\(|\b(?:excel|winword|powerpnt)(?:\.exe)?\b|Invoke-Item|\bii\s|GetObject|BindToMoniker", l, re.I)
                for l in text.splitlines())
    if opens and re.search(r"\.Save\s*\(\s*\)", text):
        return f"script {name} opens a protected Office file and saves it in place"
    is_py = p.lower().endswith(".py")
    for line in text.splitlines():
        if not (ROOT.search(line) or TAMPER.search(line)):
            continue
        if is_py and (python_write(line) or office_open(line)):
            return f"script {name}: {line.strip()[:120]}"
        if JS_WRITE.search(line) or COM_WRITE.search(line):
            return f"script {name}: {line.strip()[:120]}"
        if not is_py and shell_write(line, cwd, False):
            return f"script {name}: {line.strip()[:120]}"
    return None


def python_write(cmd):
    """Inline Python (python -c / heredoc) that mentions a protected root and writes."""
    if PY_WRITE.search(cmd):
        return True
    prot_names = {m.group(1) for m in PY_ASSIGN.finditer(cmd) if ROOT.search(m.group(0)) or TAMPER.search(m.group(0))}
    for m in PY_COPY.finditer(cmd):
        dst = m.group(2).strip()
        if ROOT.search(dst) or TAMPER.search(dst) or re.sub(r"\W.*$", "", dst) in prot_names:
            return True
    return False


def command_write(cmd, cwd):
    if isinstance(cmd, list):
        cmd = " ".join(map(str, cmd))
    cmd = str(cmd or "")
    cwd_prot = bool(ROOT.search(norm(cwd))) or real_protected(cwd)
    if TAMPER_CMD.search(cmd):
        return "hook-disable flag"
    if WRITER.search(cmd) and INVOKE.search(cmd):
        return "archived SharePoint writer script"
    if SCRIPT_RUN.search(cmd):
        for t in tokens(cmd):
            if SCRIPT_EXT.search(t):
                hit = scan_script(t, cwd)
                if hit:
                    return hit
    if http_write(cmd):
        return "HTTP write to a SharePoint/OneDrive web endpoint"
    cmd = substitute(resolve_aliases(cmd))
    mentions = ROOT.search(cmd) or TAMPER.search(cmd)
    if not mentions and not cwd_prot:
        return None
    if re.search(r"\bpy(?:thon)?(?:3|\.exe)?\b", cmd, re.I) and python_write(cmd):
        return "Python write call"
    if COM_WRITE.search(cmd):
        return "Office/COM save/move/delete"
    if JS_WRITE.search(cmd):
        return "JavaScript file write"
    return shell_write(cmd, cwd, cwd_prot)


def office_open(seg):
    """A protected Office file launched in an Office app or opened through COM."""
    return bool(ROOT.search(seg) and OFFICE_EXT.search(seg) and OFFICE_LAUNCH.search(seg))


def shell_write(cmd, cwd, cwd_prot):
    for seg in re.split(r"&&|\|\||[|;&\n]", cmd):
        seg_prot = ROOT.search(seg) or TAMPER.search(seg)
        if not seg_prot and not cwd_prot:
            continue
        if DOTNET_WRITE.search(seg):
            return ".NET file write"
        if office_open(seg):
            return "opening a SharePoint Office file in an Office app (AutoSave can write back; copy it out first)"
        if DOWNLOADER.search(seg):
            for o in OPT_ARG.finditer(seg):
                opt, target = o.group(1), o.group(2).strip("\"'")
                ps_name = opt[1:].lower() if not opt.startswith("--") else ""
                saves = opt in CURL_SAVE_OPTS or (len(ps_name) >= 2 and any(p.startswith(ps_name) for p in PS_SAVE_PARAMS))
                if saves and not re.match(r"^https?://", target, re.I) and protected_path(target, cwd):
                    return "download saved into a protected folder"
            if cwd_prot and (REMOTE_NAME.search(seg) or re.search(r"\bwget\b", seg, re.I)):
                return "download saved into a protected folder"
        toks = [t.lower().rsplit("\\", 1)[-1].removesuffix(".exe") for t in tokens(seg)]
        if any(t in COPY_VERBS for t in toks):
            if SOURCE_REMOVING.search(seg):
                return "copy that deletes its source (move out of a protected folder)"
            if copy_dest_protected(seg, cwd, cwd_prot):
                return "copy/extract INTO a protected folder"
            continue
        if WRITE_VERBS.search(seg):
            return "write/move/delete command"
        if GIT_WRITE.search(seg):
            return "git write"
        if re.search(r"\bsed\s+-i", seg):
            return "in-place edit"
        m = PS_WRITE_CMDLETS.search(seg)
        if m and (ROOT.search(seg[m.end():]) or TAMPER.search(seg[m.end():]) or cwd_prot):
            return "PowerShell write cmdlet"
        for r in REDIRECT.finditer(seg):
            target = r.group(1).strip("\"'")
            if target.lower() in NULL_TARGETS:
                continue
            if protected_path(target, cwd):
                return "output redirect"
    return None


def apply_patch_write(patch, cwd):
    for m in re.finditer(r"^\*\*\* (?:Add|Update|Delete) File:\s*(.+)$|^\*\*\* Move to:\s*(.+)$", str(patch or ""), re.M):
        p = (m.group(1) or m.group(2)).strip()
        if protected_path(p, cwd):
            return f"patch on {p}"
        full = norm(p) if re.match(r"^[a-zA-Z]:|^/", p) else os.path.join(norm(cwd), p)
        if SETTINGS.search(full) and re.search(r"hooks", str(patch), re.I):
            return f"hook settings in {p}"
    return None


def settings_tamper(path, ti):
    if not SETTINGS.search(norm(path)):
        return None
    new = str(ti.get("content") or ti.get("new_string") or "")
    edits = ti.get("edits") or []
    new += " ".join(str(e.get("new_string", "")) for e in edits if isinstance(e, dict))
    old = str(ti.get("old_string") or "") + " ".join(str(e.get("old_string", "")) for e in edits if isinstance(e, dict))
    if re.search(r"\"disableAllHooks\"\s*:\s*true", new):
        return "disableAllHooks in settings"
    if "sharepoint_guard" in old and "sharepoint_guard" not in new:
        return "removing the SharePoint guard from settings"
    if "content" in ti and "sharepoint_guard" not in new:
        try:
            with open(norm(path), encoding="utf-8", errors="replace") as f:
                if "sharepoint_guard" in f.read():
                    return "rewriting settings without the SharePoint guard"
        except OSError:
            pass
    return None


def check(event):
    tool = str(event.get("tool_name") or "")
    ti = event.get("tool_input") or {}
    cwd = str(event.get("cwd") or "")
    if not isinstance(ti, dict):
        ti = {"command": ti}
    if tool in ("Bash", "PowerShell", "shell", "shell_command", "local_shell", "exec_command", "unified_exec"):
        return command_write(ti.get("command") or ti.get("cmd"), cwd)
    if tool == "apply_patch":
        return apply_patch_write(ti.get("command") or ti.get("patch") or ti.get("input"), cwd)
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
        if protected_path(path, cwd):
            return f"{tool} on {path}"
        return settings_tamper(path, ti)
    # Any other tool (MCP, code/exec wrappers, etc.).
    strings = "\n".join(v for v in _strings(ti))
    if http_write(strings):
        return f"{tool}: HTTP write to a SharePoint/OneDrive web endpoint"
    strings = resolve_aliases(strings)
    if not (ROOT.search(strings) or TAMPER.search(strings) or SP_HOST.search(strings)):
        return None
    if re.search(r"write|edit|save|move|rename|delete|remove|create|upload|put|patch|copy", tool, re.I):
        return f"{tool} naming a protected path"
    code = substitute(strings)
    if python_write(code) and (ROOT.search(code) or TAMPER.search(code)):
        if any(python_write(line) for line in code.splitlines() if ROOT.search(line) or TAMPER.search(line)):
            return f"{tool}: code writes a protected path"
    if JS_WRITE.search(code) and any(JS_WRITE.search(l) for l in code.splitlines() if ROOT.search(l)):
        return f"{tool}: code writes a protected path"
    hit = command_write(strings, cwd)
    return f"{tool}: {hit}" if hit else None


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def log(mode, event, decision, detail=""):
    if "--no-log" in sys.argv:
        return
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 2_000_000:
            os.replace(LOG, LOG + ".1")
        ti = event.get("tool_input") if isinstance(event, dict) else None
        rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "mode": mode,
               "tool": event.get("tool_name") if isinstance(event, dict) else None,
               "input_keys": sorted(ti) if isinstance(ti, dict) else type(ti).__name__,
               "command_type": type(ti.get("command")).__name__ if isinstance(ti, dict) and "command" in ti else None,
               "session": event.get("session_id") if isinstance(event, dict) else None,
               "decision": decision, "detail": detail[:200]}
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception as exc:
        print(f"sharepoint_guard: log write failed ({type(exc).__name__}); decision={decision}", file=sys.stderr)


def emit(mode, event, what, detail):
    reason = MSG.format(what=what, detail=detail) + (MSG_CODEX if mode == "codex" else MSG_CLAUDE)
    decision = "deny" if mode == "codex" else "ask"
    log(mode, event, decision, detail)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


# --- the owner's order (Claude only) -------------------------------------------------------------------------
# "SP-ORDER: <full path>" lines that open the owner's latest chat message pre-approve Claude's writes inside that SharePoint
# file or folder for that turn, so the guard does not ask. Read from the session transcript: only rows Claude Code marks
# as typed by a human (origin.kind == "human"); pasted blocks and system reminders are removed, tool results and
# compaction summaries are skipped. Only the leading lines count, at column 0: a quoted (>), fenced, indented or later
# line (an example, a quotation) is not an order. The path must be absolute and below a protected library, never the
# library itself; it is compared after resolving "..", junctions and symlinks. Covered: Write/Edit inside it, and one
# plain copy into it. His next message without the line ends the order. Codex: never.
ORDER_LINE = re.compile(r"SP-ORDER:[ \t]*(\S.*?)[ \t]*", re.I)  # fullmatch against a whole line
ORDER_COPY = {"copy-item", "cpi", "copy", "cp"}
ORDER_SWITCHES = {"-force", "-recurse", "-f", "-r", "/y"}
STRIP_BLOCKS = re.compile(r"<pasted_content id=\"([^\"]+)\">.*?</pasted_content id=\"\1\">"
                          r"|<system-reminder>.*?</system-reminder>", re.S)


def last_human_text(path, limit=96 * 2 ** 20):
    """Text of the most recent human-typed message in a Claude Code transcript (read backwards from the end)."""
    try:
        f = open(path, "rb")
    except (OSError, TypeError, ValueError):
        return None
    with f:
        f.seek(0, 2)
        pos, buf, read = f.tell(), b"", 0
        while pos > 0 and read < limit:
            step = min(2 ** 20, pos)
            pos -= step
            f.seek(pos)
            buf = f.read(step) + buf
            read += step
            lines = buf.split(b"\n")
            buf = lines[0] if pos > 0 else b""
            for line in reversed(lines[1:] if pos > 0 else lines):
                if b'"human"' not in line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if (row.get("type") != "user" or (row.get("origin") or {}).get("kind") != "human"
                        or row.get("isCompactSummary") or row.get("isMeta") or "toolUseResult" in row):
                    continue
                c = (row.get("message") or {}).get("content")
                if isinstance(c, list):
                    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                        continue
                    c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                return c if isinstance(c, str) else ""
    return None


def orders(event):
    text = last_human_text(event.get("transcript_path"))
    if not text:
        return []
    text = STRIP_BLOCKS.sub("", text)
    text = re.split(r"<pasted_content\b|<system-reminder>", text)[0]  # unclosed block: ignore everything after it
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = ORDER_LINE.fullmatch(line.rstrip())
        if not m:
            break  # the order block ends at the first other line
        o = order_target(m.group(1).strip("`'\""))
        if o:
            out.append(o)
    return out


def canon(p, cwd=""):
    """Absolute, '..'-free, junction/symlink-resolved, case-folded path (None if it cannot be resolved)."""
    p = norm(p)
    if not re.match(r"^[a-zA-Z]:\\", p):
        if not cwd or p.startswith("\\"):
            return None
        p = os.path.join(norm(cwd), p)
    try:
        return os.path.normcase(os.path.realpath(os.path.normpath(p))).rstrip("\\")
    except (OSError, ValueError):
        return None


def order_target(raw):
    """A valid order: a full path below a protected library (not the library itself), not the guard or a transcript."""
    if re.search(r"[*?<>|\[\]]", raw) or not re.match(r"^[a-zA-Z]:[\\/]", norm(raw)):
        return None
    p = canon(raw)
    if not p or TAMPER.search(p) or TAMPER.search(norm(raw)):
        return None
    last = None
    for last in ROOT.finditer(p):
        pass
    return p if last and re.search(r"\\[^\\]+", p[last.end():]) else None


def ordered(target, ords, cwd=""):
    t = canon(target, cwd)
    return bool(t) and any(t == o or t.startswith(o + "\\") for o in ords)


def order_covers(event, cwd):
    """True when the owner's SP-ORDER covers this call. Only Write/Edit on an ordered path, or one plain copy into it."""
    ords = orders(event)
    if not ords:
        return False
    ti = event.get("tool_input") or {}
    if not isinstance(ti, dict):
        return False
    tool = str(event.get("tool_name") or "")
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        p = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
        return bool(p and not TAMPER.search(norm(p)) and ordered(p, ords, cwd))
    if tool not in ("Bash", "PowerShell"):
        return False
    cmd = str(ti.get("command") or "").strip()
    if not cmd or ROOT.search(norm(cwd)) or real_protected(cwd) or TAMPER.search(cmd):
        return False
    # Shell syntax outside single quotes (operators, variables, expansion, globs, arrays) is never covered.
    if any(re.search(r"[$`]", q) for q in re.findall(r'"([^"]*)"', cmd)):
        return False
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", " ", cmd)
    if re.search(r"[;&|<>`$(){}\[\]*?~%+,=@!#\r\n]", bare) or (tool == "Bash" and "\\" in bare):
        return False  # bash drops unquoted backslashes, so the path it uses is not the one checked
    toks = tokens(cmd)
    if not toks or toks[0].lower() not in ORDER_COPY:
        return False
    named, pos, i, args = {}, [], 0, toks[1:]
    while i < len(args):
        a = args[i].lower()
        if a in ("-path", "-literalpath", "-destination"):
            key = "dst" if a == "-destination" else "src"
            if key in named or i + 1 >= len(args):
                return False
            named[key] = args[i + 1]
            i += 2
            continue
        if a in ORDER_SWITCHES:
            i += 1
            continue
        if a.startswith("-") or re.match(r"^/[a-z]+$", a):
            return False  # any other option: ask
        pos.append(args[i])
        i += 1
    src = named.get("src") or (pos.pop(0) if pos else None)
    dst = named.get("dst") or (pos.pop(0) if pos else None)
    if pos or not src or not dst or TAMPER.search(norm(src)) or TAMPER.search(norm(dst)):
        return False
    return ordered(dst, ords, cwd)


def main():
    mode = "codex" if "--mode" in sys.argv and sys.argv[sys.argv.index("--mode") + 1:][:1] == ["codex"] else "claude"
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    event = {}
    try:
        event = json.loads(raw) if raw.strip() else {}
        detail = check(event)
        if detail and mode == "claude" and order_covers(event, str(event.get("cwd") or "")):
            log(mode, event, "allow-order", f"SP-ORDER covers: {detail}")
            sys.exit(0)
        if detail:
            emit(mode, event, f"{event.get('tool_name', 'tool')} call", detail)
    except SystemExit:
        raise
    except Exception as exc:  # fail closed only when a protected root is in play
        if ROOT.search(raw) or TAMPER.search(raw):
            emit(mode, event if isinstance(event, dict) else {}, "call",
                 f"guard error ({type(exc).__name__}) with a protected path in the input")
    log(mode, event if isinstance(event, dict) else {}, "allow")
    sys.exit(0)


if __name__ == "__main__":
    main()
