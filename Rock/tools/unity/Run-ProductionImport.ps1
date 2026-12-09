param(
    [string]$EditorPath = 'C:\Program Files\Unity\Hub\Editor\2022.3.62f3\Editor\Unity.exe',
    [string]$ReportPath = 'output\reports\unity-import.json'
)

$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.FullName
$reportOutput = [IO.Path]::GetFullPath($ReportPath, $root)
if (Test-Path -LiteralPath $reportOutput) {
    throw [IO.IOException]::new("Report already exists: $reportOutput")
}
New-Item -ItemType Directory -Path (Split-Path -Parent $reportOutput) -Force | Out-Null
$scratch = New-Item -ItemType Directory -Path (Join-Path $root 'output\work\export\unity-probe') -Force
$project = New-Item -ItemType Directory -Path (Join-Path $scratch.FullName ('production-' + [guid]::NewGuid().ToString('N')))
$assets = New-Item -ItemType Directory -Path (Join-Path $project.FullName 'Assets\Geometry')
$scripts = New-Item -ItemType Directory -Path (Join-Path $project.FullName 'Assets\Editor')
$settings = New-Item -ItemType Directory -Path (Join-Path $project.FullName 'ProjectSettings')
$packages = New-Item -ItemType Directory -Path (Join-Path $project.FullName 'Packages')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'KttImportCheck.cs') -Destination $scripts.FullName
Set-Content -LiteralPath (Join-Path $settings.FullName 'ProjectVersion.txt') -Value 'm_EditorVersion: 2022.3.62f3' -Encoding utf8NoBOM
Set-Content -LiteralPath (Join-Path $packages.FullName 'manifest.json') -Value '{"dependencies":{}}' -Encoding utf8NoBOM

$cases = [System.Collections.Generic.List[object]]::new()
$hashes = [ordered]@{}
$hipHashes = [ordered]@{}
foreach ($name in 'fbx-cliff.json', 'fbx-rock.json') {
    $reportPath = Join-Path $root "output\reports\$name"
    $report = Get-Content -Raw -LiteralPath $reportPath | ConvertFrom-Json
    if ($report.status -ne 'PASS' -or $report.assets.Count -ne 1) {
        throw "Expected a successful, single-seed Houdini release report: $reportPath"
    }
    $inputHip = Join-Path $root $report.input
    if ((Get-FileHash -LiteralPath $inputHip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $report.input_sha256) {
        throw "Houdini report is tied to a different HIP: $reportPath"
    }
    $hipHashes[$inputHip] = $report.input_sha256
    foreach ($kind in 'LOD0', 'LOD1', 'Collision') {
        $proof = $report.assets[0].fbx.$kind
        $hash = (Get-FileHash -LiteralPath $proof.file -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -ne $proof.sha256) {
            throw "Unexpected FBX SHA-256 for $($proof.file)"
        }
        $hashes[$proof.file] = $hash
        $file = Get-Item -LiteralPath $proof.file
        $copy = Join-Path $assets.FullName $file.Name
        Copy-Item -LiteralPath $file.FullName -Destination $copy
        if ((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash) {
            throw "Staged FBX copy changed: $copy"
        }
        $low, $high = $proof.bounds
        # Unity converts the right-handed FBX by reflecting its Z axis.
        $cases.Add([ordered]@{
            name = $file.BaseName
            min = [ordered]@{ x = $low[0]; y = $low[1]; z = -$high[2] }
            max = [ordered]@{ x = $high[0]; y = $high[1]; z = -$low[2] }
            requireUV = $kind -ne 'Collision'
            requireColors = 'Cd' -in $proof.point_attributes
            requireMaterialSlots = 'shop_materialpath' -in $proof.primitive_attributes
        })
    }
}
if ($hipHashes.Count -ne 1) {
    throw 'Rock and cliff exports must come from the same release HIP'
}

$expectations = Join-Path $project.FullName 'unity-expected.json'
@{ cases = @($cases.ToArray()) } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $expectations -Encoding utf8NoBOM
$log = Join-Path $project.FullName 'unity-production.log'
$result = Join-Path $project.FullName 'unity-production-result.json'
$launcher = Join-Path $project.FullName 'runner.json'
$info = [System.Diagnostics.ProcessStartInfo]::new()
$info.FileName = (Resolve-Path -LiteralPath $EditorPath).Path
$info.WorkingDirectory = $project.FullName
$info.UseShellExecute = $false
$info.CreateNoWindow = $true
foreach ($argument in '-batchmode', '-nographics', '-quit', '-projectPath', $project.FullName, '-logFile', $log,
                      '-executeMethod', 'KttImportCheck.RunProduction', '-job-worker-count', '2') {
    $info.ArgumentList.Add($argument)
}

$evidence = [ordered]@{
    editor = $info.FileName
    arguments = @($info.ArgumentList)
    log = $log
    result = $result
    status = 'NOT RUN'
    exit_code = $null
    mapping = 'Unity = (FBX.X, FBX.Y, -FBX.Z)'
    source_hip_sha256 = $hipHashes
    release_sha256 = $hashes
}
$exitCode = 1
try {
    $process = [System.Diagnostics.Process]::Start($info)
    $evidence.pid = $process.Id
    if ($process.WaitForExit(50000)) {
        $evidence.exit_code = $process.ExitCode
        if ($process.ExitCode -eq 0 -and (Test-Path -LiteralPath $result) -and
                (Get-Content -Raw -LiteralPath $result | ConvertFrom-Json).status -eq 'passed') {
            $evidence.status = 'PASSED'
            $exitCode = 0
        } else {
            $evidence.status = 'FAILED'
        }
    } else {
        $evidence.reason = 'Unity batchmode did not finish in 50 seconds'
        $process.Kill()
    }
    foreach ($file in $hashes.Keys) {
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hashes[$file]) {
            throw "Release FBX changed during import: $file"
        }
    }
} catch {
    $evidence.status = 'FAILED'
    $evidence.diagnostics = $_.Exception.ToString()
    $exitCode = 1
} finally {
    if ($null -ne $process) { $process.Dispose() }
    $evidence | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $launcher -Encoding utf8NoBOM
}

$imported = if (Test-Path -LiteralPath $result) { Get-Content -Raw -LiteralPath $result | ConvertFrom-Json }
$summary = [ordered]@{
    status = if ($exitCode -eq 0) { 'PASS' } elseif ($evidence.status -eq 'NOT RUN') { 'NOT RUN' } else { 'FAIL' }
    unity_version = $imported.unityVersion
    axis_mapping = $evidence.mapping
    cases = $imported.cases
    exit_code = $evidence.exit_code
    source_hip_sha256 = $hipHashes
    release_sha256 = $hashes
    unity_log = [IO.Path]::GetRelativePath($root, $log)
    launcher_json = [IO.Path]::GetRelativePath($root, $launcher)
    expectations_json = [IO.Path]::GetRelativePath($root, $expectations)
    diagnostics = $evidence.diagnostics
}
$temporaryReport = Join-Path (Split-Path -Parent $reportOutput) ('.unity-import-' + [guid]::NewGuid().ToString('N') + '.json')
$summary | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $temporaryReport -Encoding utf8NoBOM
[IO.File]::Move($temporaryReport, $reportOutput)
Get-Content -LiteralPath $reportOutput
if ($exitCode -ne 0 -and (Test-Path -LiteralPath $log)) { Get-Content -LiteralPath $log -Tail 80 }
exit $exitCode
