@echo off
cd /d "%~dp0"
dotnet run --project "%~dp0VerdictBrowser.csproj" -- "%~dp0..\DataSlice01"
if errorlevel 1 pause
