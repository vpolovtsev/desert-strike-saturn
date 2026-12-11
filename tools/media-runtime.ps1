$ErrorActionPreference = 'Stop'
$cacheRoot = 'M:\SaturnDev\cache'
$venv = 'M:\SaturnDev\media-venv'
New-Item -ItemType Directory -Force -Path $cacheRoot, (Join-Path $cacheRoot 'pip'), (Join-Path $cacheRoot 'huggingface'), (Join-Path $cacheRoot 'tmp') | Out-Null
$env:PIP_CACHE_DIR = Join-Path $cacheRoot 'pip'
$env:HF_HOME = Join-Path $cacheRoot 'huggingface'
$env:TEMP = Join-Path $cacheRoot 'tmp'
$env:TMP = $env:TEMP
$python = Get-Command python -ErrorAction Stop | Select-Object -First 1 -ExpandProperty Source
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
    & $python -m venv --system-site-packages $venv
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed with exit code $LASTEXITCODE" }
}
$repo = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$requirements = Join-Path $repo 'tools\requirements-media.txt'
& (Join-Path $venv 'Scripts\python.exe') -m pip install --only-binary=:all: --cache-dir $env:PIP_CACHE_DIR -r $requirements
if ($LASTEXITCODE -ne 0) { throw "media dependency installation failed with exit code $LASTEXITCODE" }
Write-Output "Media environment: $venv"
Write-Output "Run: $venv\Scripts\python.exe $repo\tools\media.py"
