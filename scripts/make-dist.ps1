# Builds dist/: a standalone runnable jar plus its two runtime libraries.
# Usage (from anywhere, with a JDK on PATH and after "mvn package"):
#   powershell -ExecutionPolicy Bypass -File scripts\make-dist.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path 'target\classes\edu\gudgk\cloudsim\scheduling\Main.class')) {
    throw 'Compiled classes not found. Run "mvn clean package" first.'
}

$dist = Join-Path $root 'dist'
$libDir = Join-Path $dist 'lib'
New-Item -ItemType Directory -Force -Path $libDir | Out-Null

$jarName = 'cloudsim-scheduling-simulation-1.0.0.jar'
$jarPath = Join-Path $dist $jarName

$manifestPath = Join-Path $env:TEMP 'cloudsim-manifest.txt'
$manifest = "Manifest-Version: 1.0`r`nMain-Class: edu.gudgk.cloudsim.scheduling.Main`r`nClass-Path: lib/cloudsim-3.0.3.jar lib/commons-math3-3.6.1.jar`r`n`r`n"
[IO.File]::WriteAllText($manifestPath, $manifest, (New-Object System.Text.UTF8Encoding($false)))

& jar cfm $jarPath $manifestPath -C 'target\classes' .
if ($LASTEXITCODE -ne 0) { throw 'jar creation failed' }
Remove-Item $manifestPath -ErrorAction SilentlyContinue

Copy-Item 'lib\cloudsim-3.0.3.jar' (Join-Path $libDir 'cloudsim-3.0.3.jar') -Force
Copy-Item 'lib\commons-math3-3.6.1.jar' (Join-Path $libDir 'commons-math3-3.6.1.jar') -Force

$readme = @"
Cloud Task Scheduling Simulation using CloudSim - standalone build
==================================================================

Run (JDK 11 or newer required):

    java -jar $jarName
    java -jar $jarName --quick
    java -jar $jarName --help

The jar uses lib\cloudsim-3.0.3.jar and lib\commons-math3-3.6.1.jar, so keep
the lib folder next to the jar. Results are written to the "results" folder
(or to the folder passed with --output / -o).
"@
[IO.File]::WriteAllText((Join-Path $dist 'README.txt'), $readme, (New-Object System.Text.UTF8Encoding($false)))

Write-Output "dist built: $jarPath"
