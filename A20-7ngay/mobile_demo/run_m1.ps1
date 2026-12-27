param(
    [int]$Port = 8000,
    [switch]$Lan,
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
$DemoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$WebDir = Join-Path $DemoDir "web"
$DistDir = Join-Path $WebDir "dist"
$A20Root = Split-Path -Parent $DemoDir

if (-not $SkipBuild -and -not (Test-Path (Join-Path $DistDir "index.html"))) {
    Write-Host "Chua thay web/dist -> dang build giao dien..." -ForegroundColor Cyan
    Push-Location $WebDir
    if (-not (Test-Path "node_modules")) {
        npm.cmd ci
        if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }
    }
    npm.cmd run build
    $buildCode = $LASTEXITCODE
    Pop-Location
    if ($buildCode -ne 0) { exit $buildCode }
}

$BindHost = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Green
Write-Host " Do Ket TP.HCM · Ban demo M1 (Tuyen mau · Mock Python)" -ForegroundColor Green
Write-Host "=====================================================" -ForegroundColor Green
Write-Host " Tren may tinh:  http://127.0.0.1:$Port"

if ($Lan) {
    $ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } |
        Select-Object -ExpandProperty IPAddress -Unique
    foreach ($ip in $ips) {
        Write-Host " Tren dien thoai (cung Wi-Fi): http://${ip}:$Port" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host " Luu y: chi mo tam tren mang rieng, xong demo nho nhan Ctrl+C" -ForegroundColor DarkYellow
    Write-Host " va go rule firewall tam (neu co tao)." -ForegroundColor DarkYellow
}

Write-Host " Nhan Ctrl+C de dung server."
Write-Host ""

Push-Location $A20Root
python mobile_demo/api/m1_server.py --host $BindHost --port $Port --dist $DistDir
$rc = $LASTEXITCODE
Pop-Location
exit $rc
