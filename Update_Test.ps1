[CmdletBinding()]
param(
    [string]$Action = 'Deploy',
    [string]$SourcePath = $PSScriptRoot,
    [string]$Revision,
    [switch]$AuthorizedDeployment
)

$ErrorActionPreference = 'Stop'
if ($env:ZET_WORKER_MODE -eq '1' -and -not $AuthorizedDeployment) {
    throw 'This coding shell is protected. After Joe authorizes this Test operation, rerun Update_Test.ps1 with -AuthorizedDeployment. Keep ZET_WORKER_MODE set in the calling shell.'
}
$Action = $Action -replace '\\+$', ''
if ($Action -notin @('Deploy', 'Start', 'Stop')) {
    throw "Unknown Test action '$Action'. Use Deploy, Start, or Stop."
}
$root = $PSScriptRoot
$pythonPath = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    throw "Zet Python environment not found at '$pythonPath'. Run setup_venv.bat first."
}
& $pythonPath -c "import sys; assert sys.version_info.major == 3"
if ($LASTEXITCODE -ne 0) { throw 'Zet Test requires Python 3.' }

Push-Location $root
try {
    Write-Host "Update_Test action: $Action"
    $arguments = @('-B', '-u', '-m', 'zet.scripts.manage_test_release', $Action, '--source', $SourcePath)
    if ($AuthorizedDeployment) {
        $arguments = @('-B', '-u', '-m', 'zet.scripts.authorized_deployment', 'test', $Action, '--source', $SourcePath)
    }
    if ($Revision) { $arguments += @('--revision', $Revision) }
    & $pythonPath @arguments
    exit $LASTEXITCODE
}
finally { Pop-Location }
