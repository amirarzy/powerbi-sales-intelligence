$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) { throw 'Close Power BI Desktop before running setup.' }
$p = Join-Path $root 'PowerBI\SportKala.SemanticModel\definition\expressions.tmdl'
$report = Join-Path $root 'PowerBI\SportKala.pbip'
$tables = @('CustomerGroupRoot','CustomerGroup','ProductS','Stock','ProductCategory','ProductCategoryRoot','SalesFinal','ReturnsFinal','SalesItemFinal','ReturnsItemFinal','DimCustomer','ExchangeRate')
foreach ($table in $tables) { if (-not (Test-Path (Join-Path $root "Demo_Data\$table.csv"))) { throw "Missing demo CSV: $table" } }
$content = [IO.File]::ReadAllText($p)
$pattern = '(?m)^expression ProjectRoot = "[^"]*"'
if ([regex]::Matches($content,$pattern).Count -ne 1) { throw 'Expected exactly one ProjectRoot parameter.' }
$replacement = 'expression ProjectRoot = "' + $root + '"'
$content = [regex]::Replace($content,$pattern,[System.Text.RegularExpressions.MatchEvaluator]{param($m) $replacement})
[IO.File]::WriteAllText($p,$content,(New-Object System.Text.UTF8Encoding($false)))
$env:CUSTOMER_PROJECT_ROOT = $root
Write-Host "Demo root: $root"
Write-Host 'All 12 CSV files found. Open Power BI and select Home > Refresh.'
Start-Process -FilePath $report
