@echo off
setlocal
cd /d "%~dp0"
where docker >nul 2>nul || goto docker
docker compose version >nul 2>nul || goto docker
docker info >nul 2>nul || docker desktop start || goto docker
echo Iniciando PhishGuard / Starting PhishGuard...
docker compose up -d --build --wait || goto failed
echo http://127.0.0.1:8080/
if /i not "%~1"=="--no-browser" start "" "http://127.0.0.1:8080/"
exit /b 0
:docker
echo Instala o inicia Docker Desktop con Compose.
echo Install or start Docker Desktop with Compose.
goto finish
:failed
echo Revisa Docker, la conexion inicial y el puerto 8080.
echo Check Docker, the first build connection and port 8080.
:finish
if /i not "%~1"=="--no-browser" pause
exit /b 1
