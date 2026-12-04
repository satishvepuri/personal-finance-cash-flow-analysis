$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv; if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed' } }
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements-dev.txt; if ($LASTEXITCODE -ne 0) { throw 'Installation failed' }
foreach ($module in @('finance.generate_data','finance.export','finance.powerbi','finance.preview')) {
    & $py -m $module; if ($LASTEXITCODE -ne 0) { throw "$module failed" }
}
& $py -m pytest -q; if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
Start-Process (Join-Path $PSScriptRoot 'reports\dashboard.html')
