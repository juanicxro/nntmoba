[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('Windows', 'LinuxServer', 'Android')]
    [string] $Target,
    [string] $Editor = $env:UNITY_EDITOR
)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../game')).Path
$versionLine = Get-Content (Join-Path $project 'ProjectSettings/ProjectVersion.txt') -TotalCount 1
$version = ($versionLine -split ': ')[1]

if (-not $Editor) {
    $catalog = unity editors --installed --format tsv --no-banner | ConvertFrom-Csv -Delimiter "`t"
    $Editor = ($catalog | Where-Object version -eq $version | Select-Object -First 1).location
}
if (-not $Editor -or -not (Test-Path -LiteralPath $Editor -PathType Leaf)) {
    throw "Informe o caminho do Unity $version com -Editor ou UNITY_EDITOR."
}
$executable = Get-Item -LiteralPath $Editor
if ($executable.Name -ne 'Unity.exe' -or ($executable.VersionInfo.ProductVersion -split '_')[0] -ne $version) {
    throw "Este projeto exige Unity.exe da versão $version."
}

$build = switch ($Target) {
    Android { @{ Platform = 'Android'; Method = 'Android'; Output = 'Builds/Android/nntmoba.apk' } }
    Windows { @{ Platform = 'Win64'; Method = 'Windows'; Kind = 'Player'; Output = 'Builds/Windows/nntmoba.exe' } }
    LinuxServer { @{ Platform = 'Linux64'; Method = 'LinuxServer'; Kind = 'Server'; Output = 'Builds/LinuxServer/nntmoba.x86_64' } }
}
$logs = New-Item -ItemType Directory -Path (Join-Path $project 'Logs') -Force
$log = Join-Path $logs.FullName "$Target-build-$([guid]::NewGuid().ToString('N')).log"
Write-Host "Log do editor: $log"
$arguments = @(
    '-batchmode', '-nographics', '-quit',
    '-projectPath', ('"{0}"' -f $project),
    '-buildTarget', $build.Platform,
    '-executeMethod', "NntMoba.Builds.Builds.$($build.Method)",
    '-logFile', ('"{0}"' -f $log)
)
if ($build.Kind) {
    $arguments += @('-standaloneBuildSubtarget', $build.Kind)
}
$process = Start-Process -FilePath $executable.FullName -ArgumentList $arguments -WindowStyle Hidden -PassThru -Wait
if ($process.ExitCode -ne 0) {
    throw "Unity encerrou com código $($process.ExitCode). Consulte $log"
}
$binary = Join-Path $project $build.Output
if (-not (Test-Path -LiteralPath $binary -PathType Leaf) -or
    -not (Select-String -LiteralPath $log -SimpleMatch "NNTMOBA_BUILD_OK $($build.Output)" -Quiet)) {
    throw "O editor não confirmou a geração do executável nesta execução. Consulte $log"
}
Write-Output $binary
