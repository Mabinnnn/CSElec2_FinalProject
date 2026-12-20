#!/usr/bin/env bash
# Builds the standalone app on macOS/Linux:  ./build.sh   ->  dist/DataAnalyticsApp/DataAnalyticsApp
set -e
cd "$(dirname "$0")"
python3 -m venv .buildenv
.buildenv/bin/python -m pip install --upgrade pip >/dev/null
.buildenv/bin/python -m pip install -r requirements-build.txt
.buildenv/bin/python -m PyInstaller --noconfirm --clean DataAnalyticsApp.spec
dist/DataAnalyticsApp/DataAnalyticsApp --self-test
echo "Done: dist/DataAnalyticsApp/DataAnalyticsApp"
