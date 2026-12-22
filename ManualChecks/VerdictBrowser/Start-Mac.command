#!/bin/bash
set -e
APP_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "$APP_DIR"
dotnet run --project "$APP_DIR/VerdictBrowser.csproj" -- "$APP_DIR/../DataSlice01"
