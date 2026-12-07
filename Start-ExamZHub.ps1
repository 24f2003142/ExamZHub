[CmdletBinding()]
param(
    [switch]$SetupOnly
)

$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendRoot = Join-Path $ProjectRoot 'backend'
$InstancePath = Join-Path $BackendRoot 'instance'
$VenvPath = Join-Path $BackendRoot 'venv'
$VenvPython = Join-Path $VenvPath 'Scripts\python.exe'
$Requirements = Join-Path $BackendRoot 'requirements.txt'
$EnvironmentFile = Join-Path $BackendRoot '.env'
$EnvironmentTemplate = Join-Path $BackendRoot '.env.example'
$PublicDesktop = [Environment]::GetFolderPath('CommonDesktopDirectory')
$UserDesktop = [Environment]::GetFolderPath('Desktop')
$ScriptPath = $MyInvocation.MyCommand.Path
$AppUrl = 'http://127.0.0.1:5000/'

function Invoke-PythonSetup {
    param([string[]]$PythonArguments)

    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py @PythonArguments
        return $LASTEXITCODE
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python @PythonArguments
        return $LASTEXITCODE
    }
    throw 'Python 3 was not found. Install Python 3 and ensure the py launcher or python is on PATH.'
}

Write-Host 'ExamZHub setup' -ForegroundColor Cyan
Write-Host "Project: $ProjectRoot"

if (-not (Test-Path -LiteralPath $EnvironmentFile)) {
    if (-not (Test-Path -LiteralPath $EnvironmentTemplate)) {
        throw 'backend\.env and backend\.env.example are both missing.'
    }
    Copy-Item -LiteralPath $EnvironmentTemplate -Destination $EnvironmentFile
    Write-Warning 'Created backend\.env from the example. Review its secrets, admin password, and email settings before using the app.'
}

if (-not (Test-Path $VenvPython)) {
    Write-Host 'Creating backend virtual environment...'
    $venvExit = Invoke-PythonSetup @('-3', '-m', 'venv', $VenvPath)
    if ($venvExit -ne 0 -or -not (Test-Path $VenvPython)) {
        if (Get-Command python -ErrorAction SilentlyContinue) {
            & python -m venv $VenvPath
            if ($LASTEXITCODE -ne 0) { throw 'Could not create backend virtual environment.' }
        } else {
            throw 'Could not create backend virtual environment.'
        }
    }
}

Write-Host 'Installing/verifying Python dependencies...'
& $VenvPython -m pip install --disable-pip-version-check -r $Requirements
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

& $VenvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Installed Python dependencies have conflicts.' }

Write-Host 'Verifying Celery/Redis transport compatibility...'
& $VenvPython -c "from kombu import Connection; connection = Connection('redis://localhost:6379/0'); channel = connection.channel(); channel.close(); connection.close()"
if ($LASTEXITCODE -ne 0) {
    throw 'Celery and Redis Python packages are incompatible. Check backend\requirements.txt and rerun setup.'
}

if (-not (Test-Path $InstancePath)) {
    New-Item -ItemType Directory -Path $InstancePath -Force | Out-Null
}

Write-Host 'Initializing the database and administrator account...'
Push-Location -LiteralPath $BackendRoot
try {
    & $VenvPython -c "from app import create_app; create_app(); print('Database and administrator account are ready.')"
    $initializationExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($initializationExitCode -ne 0) {
    throw 'Database initialization failed. Check backend\.env and the Flask startup error above.'
}

# Runtime files (SQLite database, Beat state, exports, and email outbox) need
# shared write access. Keep source files and backend/.env outside this ACL.
if (Get-Command icacls.exe -ErrorAction SilentlyContinue) {
    & icacls.exe $InstancePath /grant '*S-1-5-32-545:(OI)(CI)M' /T /C | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning 'Could not grant shared write access to backend\instance. Run this script once as Administrator to configure shared runtime permissions.'
    }
}

$SharedShortcutPath = Join-Path $PublicDesktop 'ExamZHub.url'
$SharedShortcutCreated = $false
try {
    if (-not (Test-Path $PublicDesktop)) {
        New-Item -ItemType Directory -Path $PublicDesktop -Force | Out-Null
    }
    @('[InternetShortcut]', "URL=$AppUrl") | Set-Content -LiteralPath $SharedShortcutPath -Encoding ASCII
    $SharedShortcutCreated = $true
} catch {
    Write-Warning 'Could not write the shared Public Desktop shortcut. Run Start-ExamZHub.ps1 -SetupOnly once as Administrator to add it for all Windows users.'
}

$UserShortcutPath = Join-Path $UserDesktop 'ExamZHub.lnk'
try {
    if (-not (Test-Path $UserDesktop)) {
        New-Item -ItemType Directory -Path $UserDesktop -Force | Out-Null
    }
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($UserShortcutPath)
    $shortcut.TargetPath = Join-Path $PSHOME 'powershell.exe'
    $shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`""
    $shortcut.WorkingDirectory = $ProjectRoot
    $shortcut.Description = 'Launch ExamZHub (Flask, Celery worker, and Beat)'
    $shortcut.Save()
} catch {
    Write-Warning "Could not create a launcher shortcut on this user's Desktop: $($_.Exception.Message)"
}

if ($SetupOnly) {
    Write-Host 'Setup complete. Run Start-ExamZHub.ps1 without -SetupOnly to launch the services.' -ForegroundColor Green
    if ($SharedShortcutCreated) {
        Write-Host "Shared Desktop link: $SharedShortcutPath (opens the app while its server is running)."
    }
    exit 0
}

$redisService = Get-Service -Name Redis -ErrorAction SilentlyContinue
if ($redisService -and $redisService.Status -ne 'Running') {
    try {
        Start-Service -Name Redis
        $redisService.WaitForStatus('Running', [TimeSpan]::FromSeconds(15))
    } catch {
        throw 'Redis is installed but could not be started. Start the Redis Windows service, then run this launcher again.'
    }
}

try {
    $redisCli = Get-Command redis-cli.exe -ErrorAction Stop
    & $redisCli.Source ping | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Redis did not answer PING.' }
} catch {
    throw 'Redis is required but unavailable. Start/install Redis (or Memurai) and verify redis-cli ping returns PONG.'
}

function Test-ProjectProcess {
    param([string]$Pattern)

    return [bool](Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -and $_.CommandLine.Contains($ProjectRoot) -and $_.CommandLine -match $Pattern
    } | Select-Object -First 1)
}

function Start-ProjectConsole {
    param(
        [string]$Title,
        [string]$Command
    )

    $powershell = Join-Path $PSHOME 'powershell.exe'
    $launch = "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-Location -LiteralPath '$BackendRoot'; $Command"
    Start-Process -FilePath $powershell -ArgumentList @(
        '-NoExit', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $launch
    ) -WorkingDirectory $BackendRoot | Out-Null
}

if (-not (Test-ProjectProcess 'run\.py')) {
    $portListener = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($portListener) {
        Write-Warning 'Port 5000 is already in use by another process; Flask was not started. The browser will open the existing listener.'
    } else {
        Start-ProjectConsole 'ExamZHub Flask' "& '$VenvPython' run.py"
    }
}

if (-not (Test-ProjectProcess 'celery\.exe.*worker|celery.*worker')) {
    Start-ProjectConsole 'ExamZHub Celery Worker' "& '$VenvPython' -m celery -A worker.celery worker --pool=solo -l info"
}

if (-not (Test-ProjectProcess 'celery\.exe.*beat|celery.*beat')) {
    Start-ProjectConsole 'ExamZHub Celery Beat' "& '$VenvPython' -m celery -A worker.celery beat -l info"
}

Write-Host ''
Write-Host 'ExamZHub services are starting at http://127.0.0.1:5000/' -ForegroundColor Green
if (Test-Path $UserShortcutPath) { Write-Host "Launcher shortcut: $UserShortcutPath" }
if ($SharedShortcutCreated) { Write-Host "Shared Desktop link: $SharedShortcutPath" }
Write-Host 'Keep the Flask, worker, and Beat windows open while using the app.'

$health = $null
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $health = Invoke-RestMethod -Uri ($AppUrl + 'api/health') -TimeoutSec 2
        if ($health.status -eq 'ok') { break }
    } catch {
        $health = $null
    }
    Start-Sleep -Seconds 1
}
if (-not $health -or $health.status -ne 'ok') {
    Write-Warning 'The web app did not become healthy within 30 seconds. Check the ExamZHub Flask console.'
} elseif (-not $health.redis) {
    Write-Warning 'The web app is running, but Redis health check failed. Check the Redis service and REDIS_URL.'
}

Start-Process $AppUrl