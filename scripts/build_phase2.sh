#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
CXX="${CXX:-g++}"
"$CXX" -std=c++17 -O2 -Wall -Wextra -Wpedantic src/sequential.cpp -o build/sequential
"$CXX" -std=c++17 -O2 -Wall -Wextra -Wpedantic -fopenmp src/openmp.cpp -o build/openmp
echo "PASS: sequential and OpenMP builds completed."
