$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) {
    throw "Close Power BI Desktop before running setup."
}

$model = Join-Path $root "PowerBI\SportKala.SemanticModel\definition\expressions.tmdl"
$report = Join-Path $root "PowerBI\SportKala.pbip"
$data = Join-Path $root "Demo_Data"

$tables = @(
    "CustomerGroupRoot", "CustomerGroup",
    "ProductS", "Stock",
    "ProductCategory", "ProductCategoryRoot",
    "SalesFinal", "SalesItemFinal",
    "ReturnsFinal", "ReturnsItemFinal",
    "DimCustomer", "ExchangeRate"
)

foreach ($table in $tables) {
    if (-not (Test-Path (Join-Path $data "$table.csv"))) {
        throw "Missing demo data: $table.csv"
    }
}

$content = [IO.File]::ReadAllText($model)

$pattern = '(?m)^expression ProjectRoot = "[^"]*"'

if ($content -notmatch $pattern) {
    throw "ProjectRoot parameter not found."
}

$replacement = 'expression ProjectRoot = "' + $root + '"'

$content = [regex]::Replace(
    $content,
    $pattern,
    [System.Text.RegularExpressions.MatchEvaluator]{
        param($m)
        $replacement
    }
)

[IO.File]::WriteAllText(
    $model,
    $content,
    (New-Object System.Text.UTF8Encoding($false))
)

$env:CUSTOMER_PROJECT_ROOT = $root

Write-Host "Project root: $root" -ForegroundColor Cyan
Write-Host "All 12 CSV files verified." -ForegroundColor Green
Write-Host "ProjectRoot updated." -ForegroundColor Green

Start-Process -FilePath $report
