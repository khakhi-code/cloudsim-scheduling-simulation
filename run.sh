#!/usr/bin/env bash
# Compiles and runs the simulation using only a JDK (11 or newer).
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v javac >/dev/null 2>&1; then
  echo "[ERROR] JDK 11 or newer was not found on PATH."
  echo "        Install a JDK (e.g. Temurin 11/17/21) and run this script again."
  exit 1
fi

CP="lib/cloudsim-3.0.3.jar:lib/commons-math3-3.6.1.jar"
rm -rf build/classes
mkdir -p build/classes

echo "Compiling simulation sources..."
javac --release 11 -encoding UTF-8 -cp "$CP" -d build/classes src/main/java/edu/gudgk/cloudsim/scheduling/*.java

echo "Running simulation..."
java -cp "build/classes:$CP" edu.gudgk.cloudsim.scheduling.Main "$@"
