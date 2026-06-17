@echo off
setlocal
set "REDIS_CLI=C:\Program Files\Redis\redis-cli.exe"
set "REDIS_SERVER=C:\Program Files\Redis\redis-server.exe"
set "REDIS_CONF=C:\Program Files\Redis\redis.windows.conf"

if not exist "%REDIS_CLI%" (
    echo [ERROR] Redis not found. Install: winget install Redis.Redis
    pause
    exit /b 1
)

echo Checking Redis...
"%REDIS_CLI%" ping >nul 2>&1
if not errorlevel 1 (
    echo [OK] Redis is already running
    "%REDIS_CLI%" ping
    pause
    exit /b 0
)

echo Starting Redis...

sc query Redis >nul 2>&1
if not errorlevel 1 (
    net start Redis >nul 2>&1
    if not errorlevel 1 (
        echo [OK] Redis started via Windows service
        "%REDIS_CLI%" ping
        pause
        exit /b 0
    )
)

echo Starting redis-server process...
start "Redis Server" /MIN "%REDIS_SERVER%" "%REDIS_CONF%"
ping 127.0.0.1 -n 3 >nul
"%REDIS_CLI%" ping
if errorlevel 1 (
    echo [FAIL] Cannot connect to Redis on port 6379
) else (
    echo [OK] Redis started
)
pause
