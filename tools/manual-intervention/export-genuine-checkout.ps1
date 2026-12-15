# Export a genuine shallow Git checkout, including its .git metadata, for agent-side validation.
# Run in an ordinary, network-enabled Windows PowerShell session.
# This script uses standard HTTPS Git access only; it does not change policy or credentials.

[CmdletBinding()]
param(
    [string]$RepositoryUrl = "https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git",
    [string]$Branch = "main",
    [string]$OutputPath = (Join-Path ([Environment]::GetFolderPath("Desktop")) "qfr-genuine-checkout.zip")
)

$ErrorActionPreference = "Stop"

function Invoke-GitText {
    param([Parameter(Mandatory = $true)][string[]]$GitArguments)
    $output = & git @GitArguments 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw ("git {0} failed with exit {1}:{2}{3}" -f ($GitArguments -join " "), $exitCode, [Environment]::NewLine, ($output -join [Environment]::NewLine))
    }
    return (($output | Out-String).Trim())
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git is not installed or is not available on PATH. Use an approved environment with Git; do not install or configure access workarounds."
}
if ([string]::IsNullOrWhiteSpace($Branch) -or $Branch -ne "main") {
    throw "This handoff is defined for the repository's main branch."
}

$resolvedOutput = [System.IO.Path]::GetFullPath($OutputPath)
$outputDirectory = Split-Path -Parent $resolvedOutput
if (-not (Test-Path $outputDirectory)) {
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
}
if (Test-Path $resolvedOutput) {
    throw "Output already exists; choose a new -OutputPath so an existing file is not overwritten."
}
$manifestPath = "$resolvedOutput.manifest.json"
if (Test-Path $manifestPath) {
    throw "Manifest already exists; choose a new -OutputPath."
}

$workRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("qfr-checkout-" + [guid]::NewGuid().ToString("N"))
$checkoutPath = Join-Path $workRoot "repository"
New-Item -ItemType Directory -Path $workRoot -Force | Out-Null
$completed = $false

try {
    Write-Host "Cloning $RepositoryUrl ($Branch) using ordinary HTTPS Git transport..."
    $cloneOutput = & git clone --depth 1 --branch $Branch --single-branch --no-tags $RepositoryUrl $checkoutPath 2>&1
    $cloneExit = $LASTEXITCODE
    if ($cloneExit -ne 0) {
        throw ("git clone failed with exit {0}:{1}{2}" -f $cloneExit, [Environment]::NewLine, ($cloneOutput -join [Environment]::NewLine))
    }

    $actualBranch = Invoke-GitText @("-C", $checkoutPath, "branch", "--show-current")
    $headSha = Invoke-GitText @("-C", $checkoutPath, "rev-parse", "--verify", "HEAD^{commit}")
    $status = Invoke-GitText @("-C", $checkoutPath, "status", "--porcelain", "--untracked-files=all")
    $remote = Invoke-GitText @("-C", $checkoutPath, "remote", "get-url", "origin")

    if ($actualBranch -ne "main") {
        throw "Expected branch main, received '$actualBranch'."
    }
    if ($status) {
        throw ("The fresh checkout is not clean. git status --porcelain:" + [Environment]::NewLine + $status)
    }
    if ($remote -match "://[^/]*@") {
        throw "The origin URL appears to contain embedded credentials. Do not package this checkout; remove credentials safely and retry."
    }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $checkoutPath,
        $resolvedOutput,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )

    $archive = [System.IO.Compression.ZipFile]::OpenRead($resolvedOutput)
    try {
        $entryNames = @($archive.Entries | ForEach-Object { $_.FullName })
        if ($entryNames -notcontains ".git/HEAD") {
            throw "Export archive does not contain .git/HEAD; it is not an acceptable checkout package."
        }
        if (-not ($entryNames | Where-Object { $_ -like ".git/objects/*" })) {
            throw "Export archive does not contain Git objects; it is not an acceptable checkout package."
        }
    }
    finally {
        $archive.Dispose()
    }

    $archiveHash = (Get-FileHash -LiteralPath $resolvedOutput -Algorithm SHA256).Hash.ToLowerInvariant()
    $manifest = [ordered]@{
        schema_version = 1
        repository_url = $RepositoryUrl
        branch = $actualBranch
        head_sha = $headSha
        worktree_status = "CLEAN"
        clone_depth = 1
        clone_transport = "ordinary_https_git"
        captured_at_utc = [DateTime]::UtcNow.ToString("o")
        archive_file = [System.IO.Path]::GetFileName($resolvedOutput)
        archive_sha256 = $archiveHash
        git_metadata_included = $true
        validator_executed = $false
        note = "A genuine shallow checkout package. The receiving agent must independently verify .git metadata, HEAD, branch, clean worktree, archive hash and exact repository acceptance checks."
    }
    $json = $manifest | ConvertTo-Json -Depth 5
    [System.IO.File]::WriteAllText($manifestPath, $json, (New-Object System.Text.UTF8Encoding($false)))

    Write-Host ""
    Write-Host "CHECKOUT EXPORT READY"
    Write-Host ("Branch:       {0}" -f $actualBranch)
    Write-Host ("HEAD:         {0}" -f $headSha)
    Write-Host "Worktree:     CLEAN"
    Write-Host ("ZIP:          {0}" -f $resolvedOutput)
    Write-Host ("ZIP SHA-256:  {0}" -f $archiveHash)
    Write-Host ("Manifest:     {0}" -f $manifestPath)
    Write-Host ""
    Write-Host "Upload both the ZIP and its .manifest.json file to the active ChatGPT conversation."
    $completed = $true
}
finally {
    if ($completed) {
        Remove-Item -LiteralPath $workRoot -Recurse -Force
    }
    else {
        Write-Warning ("Export did not complete. Temporary diagnostic directory retained at: {0}" -f $workRoot)
    }
}
