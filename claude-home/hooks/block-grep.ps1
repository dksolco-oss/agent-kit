# PreToolUse hook (Bash|PowerShell): block grep/findstr/Select-String; force rg or the Grep tool.
$raw = [Console]::In.ReadToEnd()
try { $cmd = ($raw | ConvertFrom-Json).tool_input.command } catch { exit 0 }
if (-not $cmd) { exit 0 }
if ($cmd -match '(^|[|;&(]\s*|\bxargs\s+)(e|f)?grep\b' -or $cmd -match '(^|[|;&(]\s*)(findstr|Select-String|sls)\b') {
    [Console]::Error.WriteLine('Blocked: use rg (ripgrep, on PATH) or the Grep tool instead of grep/findstr/Select-String.')
    exit 2
}
exit 0
