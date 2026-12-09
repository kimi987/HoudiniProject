$ErrorActionPreference = 'Stop'

try {
    if ($args.Count -eq 0) { throw 'Usage: run_hython.ps1 <script.py> [arguments]' }
    $hython = $env:HOUDINI_HYTHON_EXE
    if (-not $hython) {
        $hython = Join-Path $env:ProgramFiles 'Side Effects Software\Houdini 20.5.487\bin\hython.exe'
    }
    $root = Split-Path $PSScriptRoot -Parent
    $scriptFile = $args[0]
    if (-not (Test-Path -LiteralPath $scriptFile -PathType Leaf)) {
        $scriptFile = Join-Path $PSScriptRoot $scriptFile
    }
    $info = [System.Diagnostics.ProcessStartInfo]::new((Resolve-Path -LiteralPath $hython).Path)
    $info.UseShellExecute = $false
    $info.WorkingDirectory = $root
    $preferences = Join-Path $root ('output\work\preferences-' + [guid]::NewGuid().ToString('N') + '\houdini__HVER__')
    $info.Environment['HOUDINI_USER_PREF_DIR'] = $preferences
    $info.Environment['HOUDINI_NO_ENV_FILE'] = '1'
    $info.Environment['HOUDINI_PACKAGE_SKIP'] = '1'
    $info.Environment['HOUDINI_PATH'] = '&'
    $info.Environment['PYTHONNOUSERSITE'] = '1'
    $info.Environment['PYTHONDONTWRITEBYTECODE'] = '1'
    $info.Environment['PYTHONUTF8'] = '1'
    $info.ArgumentList.Add('-u')
    $info.ArgumentList.Add((Resolve-Path -LiteralPath $scriptFile).Path)
    foreach ($argument in ($args | Select-Object -Skip 1)) {
        $info.ArgumentList.Add([string]$argument)
    }
    $process = [System.Diagnostics.Process]::Start($info)
    try {
        $process.WaitForExit()
        $toolExitCode = $process.ExitCode
    } finally {
        $process.Dispose()
    }
    exit $toolExitCode
} catch {
    [Console]::Error.WriteLine(($_ | Format-List * -Force | Out-String))
    exit 1
}
