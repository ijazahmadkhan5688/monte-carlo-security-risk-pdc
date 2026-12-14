# Phase 3 — Full parallel suite and draft report

**Project:** Monte Carlo Security-Risk Simulation  
**Course:** Parallel and Distributed Computing Lab — BS CYS-V-B  
**Submitted to:** Muhammad Ahmad Nawaz

| Team member | Roll number | Responsibility |
|---|---|---|
| Moeez Azhar Satti | 241542 | Team lead, baseline and integration |
| Muhammad Yaseen | 241540 | OpenMP and correctness |
| Ijaz Ahmad Khan | 241530 | MPI, hybrid experiments and documentation |

## Draft status

The suite contains sequential C++17, OpenMP, MPI and hybrid MPI + OpenMP implementations. All builds, correctness checks (11 CLI checks, 48 OpenMP comparisons, 96 MPI/hybrid comparisons), and the full strong/weak scaling campaign have been completed on the project laptop (Kali GNU/Linux under WSL2, Intel Core i7-8550U). Raw measurements, logs, environment metadata, and `measured_results.md` are stored in `results/phase3_local/`, with original terminal screenshots in `docs/evidence/`.

## Problem, scope and assumptions

The project estimates annual monetary losses under synthetic cybersecurity scenarios. For each trial, it samples a triangular incident rate, a Poisson incident count conditional on that rate, and independent triangular incident losses. Summing incident losses gives one simulated annual loss in PKR. The program reports mean, median, p95 and the proportion exceeding a scenario threshold. Inputs are illustrative classroom assumptions, not measured incident data or calibrated forecasts.

The three scenario parameter sets and model limitations are recorded in [the Phase 1 report](phase1.md). Monte Carlo trials provide a parallel workload because their loss calculations are independent given their generators. The project evaluates computational performance; it does not conduct penetration tests or attacks.

## Architecture and common algorithm

All implementations use `src/model.hpp` for validation, random generation, the batch kernel and statistics. The phase-specific executables select the execution strategy. The master seed and global batch ID determine each batch's generator state, independent of its thread/rank assignment. Trial indices and batch size are held fixed for comparisons. Using the same toolchain is required for exact sample comparisons; C++ library distribution implementations may differ across toolchains.

```mermaid
flowchart TD
    A[Validated scenario and trial count] --> B[Global batch IDs and seeds]
    B --> C[Sequential or parallel batch execution]
    C --> D[Losses in global trial order]
    D --> E[Serial statistics and exported evidence]
```

With N trials and batch size B, M = ceil(N/B). Batch b owns [bB, min((b+1)B, N)). Simulation work is approximately O(N) for fixed expected incident count. Exact sample quantiles use O(N log N) sorting; the loss array and sorted copy use O(N) memory. Seeds derived by mixing are reproducible but do not by themselves prove statistically independent streams. Triangular severities do not represent unbounded tail losses.

## Parallel implementations

| Version | Work assignment | Memory and communication | Synchronization |
|---|---|---|---|
| Sequential | Batches in increasing order | One indexed loss array | None between workers |
| OpenMP | Static parallel loop over batch IDs | Batch-local RNG; disjoint slices of shared loss array | Team completes before statistics |
| MPI | Rank r owns batch IDs [floor(rM/P), floor((r+1)M/P)) | Private local losses; `MPI_Gatherv` assembles global order at rank 0 | Initial barrier, collective gather and timing reduction |
| Hybrid | MPI partition first; static OpenMP batch loop within each rank | One local array per rank; disjoint thread slices; rank-0 gather | OpenMP completion precedes MPI gather |

Rank 0 parses and validates configuration, then broadcasts numerical parameters. Invalid input is broadcast as an error status so every rank exits coherently. All ranks call MPI initialization with `MPI_THREAD_FUNNELED`; only the main thread makes MPI calls. Counts and displacements account for partial final batches and ranks with no work. The 10-million-trial input cap keeps all gather counts within the supported MPI `int` count range. Unexpected rank errors call `MPI_Abort` to avoid leaving other ranks waiting indefinitely.

MPI rank 0 also computes its own batch allocation and is included in worker counts. Hybrid worker count is ranks × actual threads per rank. Actual team sizes are checked across ranks. The full loss array and quantile sorting remain on rank 0, creating memory and serial-work bottlenecks.

## Build and execution

On the project laptop's Kali/WSL2 environment, install the Open MPI compiler and headers once:

```bash
sudo apt update
sudo apt install openmpi-bin libopenmpi-dev
```

From the repository root:

```bash
bash scripts/build_phase3.sh
python3 tests/test_cli.py
python3 tests/test_openmp.py
python3 tests/test_distributed.py
bash scripts/demo_phase3.sh
```

All builds use C++17 and `-O2 -Wall -Wextra -Wpedantic`. OpenMP and hybrid add `-fopenmp`; distributed programs use `mpic++`. The benchmark launch options target Open MPI, so a different MPI distribution needs a documented launcher adjustment.

## Correctness method

The sequential tests verify summaries, invalid inputs and an analytical expected-loss case. OpenMP tests compare 48 complete arrays and all risk summary fields. Distributed tests add 96 exact comparisons: three scenarios × four input cases × eight MPI/hybrid layouts. Input cases include a single trial, a partial batch, exact batches, and a different seed/batch size. Internal distributed tests also cover zero rate, zero loss and idle ranks.

The test suite checks 14 invalid distributed CLI cases and a rank-0 output failure with a timeout to detect hangs. Actual rank/thread counts are verified. CSV evidence records both sequential and parallel values side by side. The full campaign checks every timed run's risk summaries against same-size sequential results as an additional safeguard.

## Systematic experimental campaign

The project laptop has an Intel Core i7-8550U with four physical cores and eight logical processors, and 16 GB host RAM. Actual Phase 3 WSL-visible memory, CPU affinity, compiler/runtime versions and code hashes will be recorded by the benchmark; the Windows host specification is not a substitute for measured runtime metadata.

```bash
python3 scripts/benchmark_suite.py
```

This creates a new `results/phase3_local/` directory and refuses to overwrite it. Repetitions require a different `--out` directory. The development-only `--smoke` option must not be used for submission results.

| Experiment | Workloads | Layouts |
|---|---|---|
| Strong scaling | N = 100,000; 1,000,000; 10,000,000 | Sequential; OpenMP 1/2/4/8 threads; MPI 1/2/4/8 ranks; hybrid 1×2, 2×2, 4×2 and 2×4 |
| Weak scaling | 100,000 trials per worker; global N increases with workers | OpenMP 1/2/4/8; MPI 1/2/4/8; hybrid 1×2, 2×2 and 4×2 |

Five measured repetitions follow a warm-up for every setting. The benchmark shuffles configuration order reproducibly on each repetition and retains all timings. Separate sequential references are measured at every weak-scaling workload for correctness and same-size speedup; they are not a sequential weak-scaling curve. The default campaign has 54 configurations and 270 timed runs, including these reference rows.

All modes use unpinned OS scheduling for this campaign (`OMP_PROC_BIND=FALSE`, MPI `--bind-to none`); OpenMP dynamic adjustment is disabled. The `--oversubscribe` launcher flag accommodates Open MPI slot reporting in WSL, but requested compute workers never exceed eight. Eight workers share four physical cores and must not be described as eight physical cores. These launch choices differ from Phase 2's OpenMP binding, so fresh sequential/OpenMP timings are collected rather than reusing earlier results.

Keep the laptop plugged in and avoid heavy background applications. A run on one laptop measures MPI process/communication overhead and hybrid behavior within that machine; it does not establish multi-node or network scalability.

### Timer boundaries and metrics

Sequential/OpenMP core time includes validation inside simulation, allocation, generator setup, computation and indexed storage. MPI/hybrid core time starts after an initial barrier and includes validation, allocation, computation and `MPI_Gatherv`. The maximum rank duration is reported. MPI initialization, initial configuration broadcast, the initial barrier and the subsequent timing-reduction operation are excluded from core time. Thus the core comparison evaluates production of the ordered global loss array, including MPI collection, rather than MPI job startup.

Statistics (including sorting) have their own timer. Full-process time includes launcher/process startup, configuration, core simulation, statistics, output capture and MPI finalization. Startup costs are not individually isolated. Each repetition starts fresh processes; warm-up does not preserve a process pool between repetitions.

- Strong speedup = median sequential core time at N / median parallel core time at the same N.
- Strong efficiency (%) = 100 × speedup / total workers.
- Full-process speedup uses full-process medians at matching N.
- Weak efficiency (%) = 100 × median core time at the smallest layout in the same paradigm / median core time at the larger layout, with fixed work per worker.

The OpenMP and MPI weak reference uses one worker. The hybrid weak reference uses one rank × two threads (two workers); its curve measures adding ranks with two threads fixed per rank. The additional 2×4 layout is a strong-scaling decomposition comparison, not part of that weak-scaling family. A serial root gather and sort grow with global N and may limit weak scaling, even when each worker's simulation work is fixed.

## Results and trade-off analysis

Full raw timings, medians, standard deviations, and environment metadata are recorded in [results/phase3_local/](../results/phase3_local/) and summarized in [measured_results.md](../results/phase3_local/measured_results.md).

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

### Key trade-off findings

| Approach | Measured advantage | Measured cost / limitation |
|---|---|---|
| OpenMP | Lowest startup overhead; direct shared-memory writes. Best full-process speedup at 1,000,000 trials (`1.748×` at 4 threads) and 10,000,000 trials (`1.821×` at 8 threads). | Shared memory bandwidth and hyperthreading contention beyond 4 physical cores (weak efficiency drops to `31.55%` at 8 threads). |
| MPI | Clean distributed memory partitioning (`MPI_Gatherv` in batch order) and path to multi-node scaling; `3.006×` core speedup at 10,000,000 trials (4 ranks). | `mpirun` launcher startup dominates small workloads (`0.055×` full-process speedup at 100,000 trials); rank-0 `MPI_Gatherv` + serial sort limits scaling. |
| Hybrid | Combines MPI across ranks with OpenMP inside each rank; highest measured core speedup at 100,000 trials (`3.835×` at `4×2`) and 10,000,000 trials (`4.491×` at `2×4`). | Two synchronization layers plus `mpirun` startup overhead (`0.059×` full-process at 100,000 trials, `1.326×` full-process at 10,000,000 trials). |

Across all modes, serial `std::sort` on rank 0 for exact `p95` and median quantiles remains an Amdahl's Law bottleneck at large `N`.

### Evidence screenshots

![CLI and OpenMP correctness tests](evidence/phase3_tests_openmp.jpg)

![MPI and Hybrid distributed correctness tests](evidence/phase3_tests_distributed.png)

![Side-by-side Phase 3 live demo](evidence/phase3_demo.png)

![Phase 3 strong and weak scaling summary](evidence/phase3_scaling.png)

## Complex-Problem (CP) Mapping Table

| CP | Attribute | Where evidenced in our work | Brief justification |
|---|---|---|---|
| CP1 | Depth of knowledge | `src/model.hpp`, `src/parallel.hpp`, `src/distributed.hpp`, `src/mpi_driver.hpp` | Applies shared-memory (OpenMP), message-passing (MPI `MPI_Bcast`/`MPI_Gatherv`), and hybrid (`MPI_THREAD_FUNNELED`) paradigms with reproducible SplitMix64 batch seeding. |
| CP2 | Conflicting requirements | `docs/phase3.md`, `results/phase3_local/measured_results.md` | Balances core simulation speedup against `mpirun` startup latency, `MPI_Gatherv` communication, and exact-quantile memory/sorting cost (`O(N log N)`). |
| CP3 | Depth of analysis | `scripts/benchmark_suite.py`, `results/phase3_local/summary.csv` | Evaluates strong scaling (up to 10M trials) and weak scaling (100k trials/worker), distinguishing core speedup from full-process speedup and physical cores (4) vs logical processors (8). |
| CP5 | Outside standard codes | `src/model.hpp`, `src/distributed.hpp` | Uses a custom deterministic global-batch-ID seed mapping and uneven-partition `MPI_Gatherv` count/displacement logic rather than off-the-shelf parallel libraries. |
| CP6 | Diverse stakeholders | `docs/phase3.md`, `README.md` | Reports domain-level financial risk metrics (mean, median, p95, exceedance probability in PKR) alongside systems-level speedup, efficiency, and scaling metrics. |
| CP7 | Interdependence | `src/mpi_driver.hpp`, `results/phase3_local/measured_results.md` | Demonstrates how batch size, rank/thread decomposition, `MPI_Gatherv` assembly, and serial rank-0 sorting interact to govern end-to-end (Amdahl) speedup. |

## Originality and AI assistance

ChatGPT assisted with implementation, testing, benchmark automation and drafting documentation. The team is responsible for running the project, checking the measured results, explaining the code and acknowledging adapted ideas. Only synthetic cybersecurity data are used; no attacks or private incident records are involved.
