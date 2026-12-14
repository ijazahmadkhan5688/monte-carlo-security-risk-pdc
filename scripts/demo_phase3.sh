#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE OMP_PLACES=cores
echo "Sequential:"
./build/sequential --trials 10000 --scenario phishing --seed 42 --batch-size 1000
echo "OpenMP: 4 threads"
./build/openmp --trials 10000 --scenario phishing --seed 42 --batch-size 1000 --threads 4
echo "MPI: 4 ranks"
mpirun --oversubscribe --bind-to none -np 4 ./build/mpi --trials 10000 --scenario phishing --seed 42 --batch-size 1000
echo "Hybrid: 2 ranks x 2 threads"
mpirun --oversubscribe --bind-to none -np 2 ./build/hybrid --trials 10000 --scenario phishing --seed 42 --batch-size 1000 --threads 2
echo "Compare risk statistics above; these single demo runs are not benchmark medians."
