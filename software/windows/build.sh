#!/bin/sh
# Builds SID-chip-compare.exe. Needs Go and Python 3; works on Windows (Git Bash), Linux and macOS.
set -e
cd "$(dirname "$0")"
"${PYTHON:-python3}" ../src/build.py
cp ../sid-chip-compare.html app.html
GOFLAGS=-mod=mod go run github.com/tc-hib/go-winres@v0.3.3 make --in winres.json --arch amd64
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-s -w -H windowsgui" -o SID-chip-compare.exe .
