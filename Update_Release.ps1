<#
.SYNOPSIS
Validate and deploy the latest merged origin/main, then restart Zet and its harvester.
.DESCRIPTION
Uses the configured active production runtime and this checkout's deployment
controller. Normally requires a running managed Zet release.
.PARAMETER RuntimeRoot
Override Runtime.Root from the project's config.toml.
.PARAMETER Offline
Stage and start a compatible release with the dashboard and harvester stopped.
.PARAMETER StageOnly
Run release validation without stopping or promoting production.
.PARAMETER SkipTests
Skip the E2E suite and stop every process listening on TCP port 8765.
.PARAMETER AuthorizedDeployment
Use only after Joe authorizes this deployment. Run the deployment manager in a
child process without ZET_WORKER_MODE; keep the calling shell protected.
.EXAMPLE
.\Update_Release.ps1
.EXAMPLE
.\Update_Release.ps1 -StageOnly
#>
[CmdletBinding()]
param(
    [string]$RuntimeRoot,
    [switch]$StageOnly,
    [switch]$Offline,
    [switch]$SkipTests,
    [switch]$AuthorizedDeployment
)

$ErrorActionPreference = "Stop"
if ($env:ZET_WORKER_MODE -eq '1' -and -not $AuthorizedDeployment) {
    throw 'This coding shell is protected. After Joe authorizes this production update, rerun Update_Release.ps1 with -AuthorizedDeployment. Keep ZET_WORKER_MODE set in the calling shell.'
}
$pythonPath = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    throw "Zet Python environment not found at '$pythonPath'. Run setup_venv.bat first."
}
& $pythonPath -c "import sys; assert sys.version_info.major == 3"
if ($LASTEXITCODE -ne 0) {
    throw "The Zet environment must use Python 3."
}

$updateArguments = @("-B", "-u", "-m", "zet.scripts.update_release")
if ($AuthorizedDeployment) {
    $updateArguments = @("-B", "-u", "-m", "zet.scripts.authorized_deployment", "production")
}
if ($RuntimeRoot) { $updateArguments += @("--runtime-root", $RuntimeRoot) }
if ($Offline) { $updateArguments += "--offline" }
if ($StageOnly) { $updateArguments += "--stage-only" }
if ($SkipTests) { $updateArguments += "--skip-tests" }

Push-Location $PSScriptRoot
try {
    & $pythonPath @updateArguments
    $updateExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $updateExitCode
