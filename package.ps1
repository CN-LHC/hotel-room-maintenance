param(
  [switch]$FreshData
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Frontend = Join-Path $Root "frontend"
$ReleaseRoot = Join-Path $Root "release"
$PackageName = "hotel-room-maintenance-local"
$PackageDir = Join-Path $ReleaseRoot $PackageName
$ZipPath = Join-Path $ReleaseRoot "$PackageName.zip"

function Reset-Directory($Path, $ExpectedParent) {
  $resolvedParent = [System.IO.Path]::GetFullPath($ExpectedParent)
  $resolvedPath = [System.IO.Path]::GetFullPath($Path)
  if (-not $resolvedPath.StartsWith($resolvedParent, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refuse to clean path outside release directory: $resolvedPath"
  }
  if (Test-Path $resolvedPath) {
    Remove-Item -LiteralPath $resolvedPath -Recurse -Force
  }
  New-Item -ItemType Directory -Force -Path $resolvedPath | Out-Null
}

Write-Host "1/4 Build frontend..."
Push-Location $Frontend
try {
  if (-not (Test-Path "node_modules")) {
    npm install
  }
  npm run build
} finally {
  Pop-Location
}

Write-Host "2/4 Copy runtime files..."
New-Item -ItemType Directory -Force -Path $ReleaseRoot | Out-Null
Reset-Directory -Path $PackageDir -ExpectedParent $ReleaseRoot

Copy-Item -LiteralPath (Join-Path $Root "app.py") -Destination $PackageDir
Copy-Item -LiteralPath (Join-Path $Root "start.bat") -Destination $PackageDir
Copy-Item -LiteralPath (Join-Path $Root "README.md") -Destination $PackageDir -ErrorAction SilentlyContinue

New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "frontend") | Out-Null
Copy-Item -LiteralPath (Join-Path $Frontend "dist") -Destination (Join-Path $PackageDir "frontend") -Recurse

New-Item -ItemType Directory -Force -Path (Join-Path $PackageDir "data") | Out-Null
Copy-Item -LiteralPath (Join-Path $Root "data\seed.json") -Destination (Join-Path $PackageDir "data")

if (-not $FreshData -and (Test-Path (Join-Path $Root "data\hotel_rooms.db"))) {
  Copy-Item -LiteralPath (Join-Path $Root "data\hotel_rooms.db") -Destination (Join-Path $PackageDir "data")
  Write-Host "Included current SQLite database. Use .\package.ps1 -FreshData to package without it."
} else {
  Write-Host "SQLite database not included. The app will initialize from data\seed.json on first launch."
}

Write-Host "3/4 Generate usage file..."
$UsageLines = @(
  "# Hotel Room Maintenance",
  "",
  "## Start",
  "",
  "Double-click start.bat, then open:",
  "",
  "http://127.0.0.1:8000",
  "",
  "## Requirement",
  "",
  "The target computer only needs Python 3.10 or newer.",
  "Node.js and frontend dependencies are not required.",
  "",
  "## Data",
  "",
  "data\hotel_rooms.db is the local SQLite database.",
  "If the file does not exist, app.py initializes it from data\seed.json.",
  "To move data to another computer, copy data\hotel_rooms.db.",
  "",
  "## Port",
  "",
  "If port 8000 is occupied, run in PowerShell:",
  "",
  '$env:HOTEL_ROOM_PORT = "8080"',
  ".\start.bat"
)
$UsageLines | Set-Content -LiteralPath (Join-Path $PackageDir "USAGE.md") -Encoding UTF8

Write-Host "4/4 Create zip..."
if (Test-Path $ZipPath) {
  Remove-Item -LiteralPath $ZipPath -Force
}
Compress-Archive -LiteralPath $PackageDir -DestinationPath $ZipPath -Force

Write-Host ""
Write-Host "Package created: $ZipPath"
