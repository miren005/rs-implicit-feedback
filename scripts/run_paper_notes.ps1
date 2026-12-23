# Runs the /paper-notes skill headless for today (Windows Task Scheduler entry "rsif paper notes").
# Finds the Claude Code binary from the newest VS Code extension, since its folder name changes on update.
# Log: rs-implicit-feedback/transcripts/paper-notes/run.log (git-ignored).

$Workspace = "C:\Users\miren\OneDrive\Desktop\Miren\Masters\temp\Repo"
$Log = "$Workspace\rs-implicit-feedback\transcripts\paper-notes\run.log"
New-Item -ItemType Directory -Force (Split-Path $Log) | Out-Null

$claude = (Get-Command claude -ErrorAction SilentlyContinue).Source
if (-not $claude) {
    $claude = Get-ChildItem "$env:USERPROFILE\.vscode\extensions" -Directory -Filter "anthropic.claude-code-*" |
        Sort-Object LastWriteTime -Descending |
        ForEach-Object { Join-Path $_.FullName "resources\native-binary\claude.exe" } |
        Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $claude) { "$(Get-Date -Format s) claude binary not found" | Add-Content $Log; exit 1 }

$date = Get-Date -Format "yyyy-MM-dd"
Set-Location $Workspace
"$(Get-Date -Format s) start $date ($claude)" | Add-Content $Log
& $claude -p "/paper-notes $date" --permission-mode acceptEdits --allowedTools "Read,Glob,Grep,Write,Edit" 2>&1 | Out-File -Append -Encoding utf8 $Log
"$(Get-Date -Format s) end, exit $LASTEXITCODE" | Add-Content $Log
