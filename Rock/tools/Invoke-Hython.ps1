$ErrorActionPreference = 'Stop'

try {
    if ($args.Count -eq 0) {
        throw 'Usage: Invoke-Hython.ps1 <tool.py> [tool arguments]'
    }

    $hythonPath = $env:HOUDINI_HYTHON_EXE
    if (-not $hythonPath) {
        $hythonPath = Join-Path $env:ProgramFiles 'Side Effects Software\Houdini 20.5.487\bin\hython.exe'
    }
    if (-not (Test-Path -LiteralPath $hythonPath -PathType Leaf)) {
        throw "hython.exe was not found at '$hythonPath'. Set HOUDINI_HYTHON_EXE to the 20.5.487 executable."
    }

    $preferences = Join-Path (Split-Path $PSScriptRoot -Parent) 'artifacts\houdini-preferences'
    $preferences = Join-Path $preferences ([guid]::NewGuid().ToString())
    $processInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $processInfo.FileName = (Resolve-Path -LiteralPath $hythonPath).Path
    $processInfo.WorkingDirectory = $PWD.ProviderPath
    $processInfo.UseShellExecute = $false
    $processInfo.Environment['HOUDINI_USER_PREF_DIR'] = Join-Path $preferences 'houdini__HVER__'
    $processInfo.Environment['HOUDINI_NO_ENV_FILE'] = '1'
    $processInfo.Environment['HOUDINI_PACKAGE_SKIP'] = '1'
    $processInfo.Environment['HOUDINI_PATH'] = '&'
    $processInfo.Environment['PYTHONNOUSERSITE'] = '1'
    $processInfo.Environment['PYTHONUTF8'] = '1'
    $processInfo.Environment['PYTHONDONTWRITEBYTECODE'] = '1'

    $processInfo.ArgumentList.Add('-u')
    $processInfo.ArgumentList.Add((Join-Path $PSScriptRoot $args[0]))
    foreach ($argument in ($args | Select-Object -Skip 1)) {
        $processInfo.ArgumentList.Add([string]$argument)
    }

    $process = [System.Diagnostics.Process]::Start($processInfo)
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
