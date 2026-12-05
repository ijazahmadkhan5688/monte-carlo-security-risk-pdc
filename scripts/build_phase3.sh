#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/build_phase2.sh
MPICXX="${MPICXX:-mpic++}"
"$MPICXX" -std=c++17 -O2 -Wall -Wextra -Wpedantic src/mpi.cpp -o build/mpi
"$MPICXX" -std=c++17 -O2 -Wall -Wextra -Wpedantic -fopenmp src/hybrid.cpp -o build/hybrid
echo "PASS: sequential, OpenMP, MPI and hybrid builds completed."
