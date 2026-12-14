# Measured Phase 3 scaling results

Generated from the original CSV files in this directory. See environment.json for the machine and launch settings. Core MPI/hybrid timing includes collection; full-process timing includes mpirun startup and finalization.

## Strong scaling

| Trials | Mode | Ranks × threads | Workers | Median core (s) | Core speedup | Efficiency (%) | Full-process speedup | Weak efficiency (%) |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 100,000 | sequential | 1 × 1 | 1 | 0.029768 | 1.000 | 100.00 | 1.000 | - |
| 100,000 | openmp | 1 × 1 | 1 | 0.031293 | 0.951 | 95.12 | 0.850 | - |
| 100,000 | openmp | 1 × 2 | 2 | 0.016425 | 1.812 | 90.62 | 1.211 | - |
| 100,000 | openmp | 1 × 4 | 4 | 0.010366 | 2.872 | 71.79 | 1.453 | - |
| 100,000 | openmp | 1 × 8 | 8 | 0.012193 | 2.441 | 30.52 | 1.916 | - |
| 100,000 | mpi | 1 × 1 | 1 | 0.015563 | 1.913 | 191.28 | 0.062 | - |
| 100,000 | mpi | 2 × 1 | 2 | 0.016462 | 1.808 | 90.41 | 0.058 | - |
| 100,000 | mpi | 4 × 1 | 4 | 0.012821 | 2.322 | 58.04 | 0.055 | - |
| 100,000 | mpi | 8 × 1 | 8 | 0.010422 | 2.856 | 35.70 | 0.053 | - |
| 100,000 | hybrid | 1 × 2 | 2 | 0.016646 | 1.788 | 89.42 | 0.061 | - |
| 100,000 | hybrid | 2 × 2 | 4 | 0.011507 | 2.587 | 64.67 | 0.059 | - |
| 100,000 | hybrid | 4 × 2 | 8 | 0.007762 | 3.835 | 47.94 | 0.058 | - |
| 100,000 | hybrid | 2 × 4 | 8 | 0.016120 | 1.847 | 23.08 | 0.059 | - |
| 1,000,000 | sequential | 1 × 1 | 1 | 0.186316 | 1.000 | 100.00 | 1.000 | - |
| 1,000,000 | openmp | 1 × 1 | 1 | 0.172104 | 1.083 | 108.26 | 1.017 | - |
| 1,000,000 | openmp | 1 × 2 | 2 | 0.078300 | 2.380 | 118.98 | 1.706 | - |
| 1,000,000 | openmp | 1 × 4 | 4 | 0.060701 | 3.069 | 76.73 | 1.748 | - |
| 1,000,000 | openmp | 1 × 8 | 8 | 0.073137 | 2.548 | 31.84 | 1.764 | - |
| 1,000,000 | mpi | 1 × 1 | 1 | 0.187922 | 0.991 | 99.15 | 0.285 | - |
| 1,000,000 | mpi | 2 × 1 | 2 | 0.087277 | 2.135 | 106.74 | 0.332 | - |
| 1,000,000 | mpi | 4 × 1 | 4 | 0.111840 | 1.666 | 41.65 | 0.282 | - |
| 1,000,000 | mpi | 8 × 1 | 8 | 0.074831 | 2.490 | 31.12 | 0.257 | - |
| 1,000,000 | hybrid | 1 × 2 | 2 | 0.094514 | 1.971 | 98.57 | 0.309 | - |
| 1,000,000 | hybrid | 2 × 2 | 4 | 0.070640 | 2.638 | 65.94 | 0.332 | - |
| 1,000,000 | hybrid | 4 × 2 | 8 | 0.072049 | 2.586 | 32.32 | 0.272 | - |
| 1,000,000 | hybrid | 2 × 4 | 8 | 0.091442 | 2.038 | 25.47 | 0.275 | - |
| 10,000,000 | sequential | 1 × 1 | 1 | 2.289279 | 1.000 | 100.00 | 1.000 | - |
| 10,000,000 | openmp | 1 × 1 | 1 | 1.761590 | 1.300 | 129.96 | 1.061 | - |
| 10,000,000 | openmp | 1 × 2 | 2 | 1.490858 | 1.536 | 76.78 | 1.323 | - |
| 10,000,000 | openmp | 1 × 4 | 4 | 0.856800 | 2.672 | 66.80 | 1.836 | - |
| 10,000,000 | openmp | 1 × 8 | 8 | 0.514657 | 4.448 | 55.60 | 1.821 | - |
| 10,000,000 | mpi | 1 × 1 | 1 | 2.358636 | 0.971 | 97.06 | 0.818 | - |
| 10,000,000 | mpi | 2 × 1 | 2 | 1.478459 | 1.548 | 77.42 | 1.043 | - |
| 10,000,000 | mpi | 4 × 1 | 4 | 0.761535 | 3.006 | 75.15 | 1.200 | - |
| 10,000,000 | mpi | 8 × 1 | 8 | 0.843528 | 2.714 | 33.92 | 1.177 | - |
| 10,000,000 | hybrid | 1 × 2 | 2 | 1.138961 | 2.010 | 100.50 | 1.059 | - |
| 10,000,000 | hybrid | 2 × 2 | 4 | 1.008519 | 2.270 | 56.75 | 1.159 | - |
| 10,000,000 | hybrid | 4 × 2 | 8 | 0.535248 | 4.277 | 53.46 | 1.253 | - |
| 10,000,000 | hybrid | 2 × 4 | 8 | 0.509768 | 4.491 | 56.14 | 1.326 | - |
## Weak scaling

| Trials | Mode | Ranks × threads | Workers | Median core (s) | Core speedup | Efficiency (%) | Full-process speedup | Weak efficiency (%) |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 100,000 | sequential | 1 × 1 | 1 | 0.017621 | 1.000 | 100.00 | 1.000 | - |
| 200,000 | sequential | 1 × 1 | 1 | 0.031891 | 1.000 | 100.00 | 1.000 | - |
| 400,000 | sequential | 1 × 1 | 1 | 0.126634 | 1.000 | 100.00 | 1.000 | - |
| 800,000 | sequential | 1 × 1 | 1 | 0.164365 | 1.000 | 100.00 | 1.000 | - |
| 100,000 | openmp | 1 × 1 | 1 | 0.015292 | 1.152 | 115.23 | 1.107 | 100.00 |
| 200,000 | openmp | 1 × 2 | 2 | 0.018962 | 1.682 | 84.09 | 1.210 | 80.64 |
| 400,000 | openmp | 1 × 4 | 4 | 0.027213 | 4.654 | 116.34 | 2.957 | 56.19 |
| 800,000 | openmp | 1 × 8 | 8 | 0.048463 | 3.392 | 42.39 | 1.939 | 31.55 |
| 100,000 | mpi | 1 × 1 | 1 | 0.031559 | 0.558 | 55.84 | 0.039 | 100.00 |
| 200,000 | mpi | 2 × 1 | 2 | 0.018702 | 1.705 | 85.26 | 0.072 | 168.74 |
| 400,000 | mpi | 4 × 1 | 4 | 0.044328 | 2.857 | 71.42 | 0.230 | 71.19 |
| 800,000 | mpi | 8 × 1 | 8 | 0.071994 | 2.283 | 28.54 | 0.226 | 43.84 |
| 200,000 | hybrid | 1 × 2 | 2 | 0.033420 | 0.954 | 47.71 | 0.065 | 100.00 |
| 400,000 | hybrid | 2 × 2 | 4 | 0.048447 | 2.614 | 65.35 | 0.244 | 68.98 |
| 800,000 | hybrid | 4 × 2 | 8 | 0.046334 | 3.547 | 44.34 | 0.285 | 72.13 |

## Interpretation

Strong-scaling speedup compares against the sequential time at the same total N in this session. Efficiency divides by the total workers (ranks × threads), including rank 0. Weak efficiency compares fixed trials per worker against the smallest layout in the same paradigm: OpenMP 1 thread, MPI 1 rank, hybrid 1 rank × 2 threads. The hybrid weak curve therefore starts at 2 workers. Sequential weak rows are same-size correctness/speedup references, not a weak-scaling series.

- At N=100,000, the fastest measured parallel core setting was hybrid 4×2, with 3.835× speedup and 47.94% efficiency. Its full-process speedup was 0.058×.
- At N=1,000,000, the fastest measured parallel core setting was openmp 1×4, with 3.069× speedup and 76.73% efficiency. Its full-process speedup was 1.748×.
- At N=10,000,000, the fastest measured parallel core setting was hybrid 2×4, with 4.491× speedup and 56.14% efficiency. Its full-process speedup was 1.326×.

Interpret small differences alongside min/max and standard deviations in summary.csv. A ratio above 1× at one worker does not establish a parallel benefit. An efficiency above 100% can reflect variability or execution-path/cache effects. Communication, allocation, synchronization, rank startup, serial sorting and OS scheduling may influence these results, but their individual causes are not isolated here. Single-laptop MPI does not demonstrate multi-node network scalability. Do not compare these ratios against timings collected in older phases.

Add original screenshots of the completed tests and result tables to the final report.
