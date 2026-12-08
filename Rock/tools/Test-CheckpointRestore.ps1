param([Parameter(Mandatory)][string]$Commit)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$repository = git -C $root rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) { throw 'Cannot locate the parent Git repository' }
$gitDirectory = git -C $repository rev-parse --path-format=absolute --git-common-dir
if ($LASTEXITCODE -ne 0) { throw 'Cannot locate the parent Git object store' }
$lfsStorage = git -C $repository config --path --get lfs.storage
if (-not $lfsStorage) { $lfsStorage = Join-Path $gitDirectory 'lfs' }
elseif (-not [IO.Path]::IsPathRooted($lfsStorage)) { $lfsStorage = Join-Path $gitDirectory $lfsStorage }
$gitExecutable = (Get-Command git -CommandType Application | Select-Object -First 1).Source
$runRoot = Join-Path $root ('artifacts\restore-' + [guid]::NewGuid().ToString('N'))
$snapshot = Join-Path $runRoot 'snapshot'
$restored = Join-Path $snapshot 'Rock\checkpoints'
New-Item -ItemType Directory -Path $restored -Force | Out-Null
foreach ($name in 'terrain.hip','geometry.json','preview.png','sha256.json') {
    $output = Join-Path $restored $name
    $errorLog = Join-Path $runRoot "$name.git.stderr.log"
    $gitInfo = [System.Diagnostics.ProcessStartInfo]::new($gitExecutable)
    $gitInfo.WorkingDirectory = $repository
    $gitInfo.UseShellExecute = $false
    $gitInfo.RedirectStandardOutput = $true
    $gitInfo.RedirectStandardError = $true
    foreach ($argument in 'cat-file','blob',"${Commit}:Rock/checkpoints/$name") {
        $gitInfo.ArgumentList.Add($argument)
    }
    $process = [System.Diagnostics.Process]::Start($gitInfo)
    try {
        $errorTask = $process.StandardError.ReadToEndAsync()
        $file = [IO.File]::OpenWrite($output)
        try {
            $process.StandardOutput.BaseStream.CopyTo($file)
        } finally {
            $file.Dispose()
        }
        $process.WaitForExit()
        [IO.File]::WriteAllText($errorLog, $errorTask.GetAwaiter().GetResult())
        if ($process.ExitCode -ne 0) { throw "Git blob recovery failed. Full log: $errorLog" }
    } finally {
        $process.Dispose()
    }
    if ((Get-Item -LiteralPath $output).Length -lt 1024) {
        $pointer = [IO.File]::ReadAllText($output)
        if ($pointer -match '\Aversion https://git-lfs\.github\.com/spec/v1\r?\noid sha256:([0-9a-f]{64})\r?\nsize (\d+)\r?\n?\z') {
            $oid = $Matches[1]
            $size = [long]$Matches[2]
            $object = Join-Path $lfsStorage ('objects\{0}\{1}\{2}' -f $oid.Substring(0,2),$oid.Substring(2,2),$oid)
            if (-not (Test-Path -LiteralPath $object -PathType Leaf)) { throw "Git LFS checkpoint object is missing: $oid" }
            if ((Get-Item -LiteralPath $object).Length -ne $size -or (Get-FileHash -LiteralPath $object).Hash.ToLowerInvariant() -ne $oid) {
                throw "Git LFS checkpoint object failed size or SHA-256 verification: $oid"
            }
            [IO.File]::Copy($object, $output, $true)
        }
    }
}
$manifest = Get-Content -Raw -LiteralPath (Join-Path $restored 'sha256.json') | ConvertFrom-Json -AsHashtable
foreach ($name in 'terrain.hip','geometry.json','preview.png') {
    $actual = (Get-FileHash -LiteralPath (Join-Path $restored $name)).Hash.ToLowerInvariant()
    if ($actual -ne $manifest[$name]) { throw "Restored hash mismatch: $name" }
}
if (Get-ChildItem -LiteralPath $snapshot -Filter '*.vex' -File -Recurse) {
    throw 'The restored snapshot unexpectedly contains external VEX files'
}

$hip = Join-Path $restored 'terrain.hip'
$geometry = Join-Path $restored 'geometry.json'
$preview = Join-Path $restored 'preview.png'
$stdout = Join-Path $runRoot 'verify.stdout.log'
$stderr = Join-Path $runRoot 'verify.stderr.log'
Push-Location -LiteralPath $restored
try {
    pwsh -NoProfile -File (Join-Path $PSScriptRoot 'Invoke-Hython.ps1') verify_test_hip.py --hip $hip --report $geometry --preview $preview --width 640 --height 480 1> $stdout 2> $stderr
    $verifyExit = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($verifyExit -ne 0) { throw "Restored HIP verification exited $verifyExit. Logs: $stdout, $stderr" }
if ((Get-FileHash -LiteralPath $hip).Hash.ToLowerInvariant() -ne $manifest['terrain.hip']) {
    throw 'Checkpoint changed after verification'
}
[ordered]@{
    status = 'passed'
    checkpoint_sha256 = $manifest['terrain.hip']
    checks = [ordered]@{ git_snapshot=$true; embedded_vex=$true; geometry_and_preview=$true; input_sha256=$true }
    commit = $Commit
    run_directory = $runRoot
    exit_code = $verifyExit
    stdout = [IO.File]::ReadAllText($stdout)
    stderr = [IO.File]::ReadAllText($stderr)
} | ConvertTo-Json -Depth 10
