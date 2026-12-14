# Final Project Report — Monte Carlo Security-Risk Simulation

## 1. Cover Page

- **Course:** CS426 – Parallel and Distributed Computing (Fall 2026)
- **Institution:** National Cyber Security Academy (NCSA) / Air University, Islamabad — BS Cyber Security (BS CYS-V-B)
- **Submitted to:** Muhammad Ahmad Nawaz
- **Project Title:** Monte Carlo Security-Risk Simulation (Sequential, OpenMP, MPI, and Hybrid MPI + OpenMP)
- **Repository:** https://github.com/ijazahmadkhan5688/monte-carlo-security-risk-pdc
- **Team Members:**
  - **Moeez Azhar Satti (241542)** — Team Lead, Sequential Baseline & Integration
  - **Muhammad Yaseen (241540)** — OpenMP Implementation & Correctness Verification
  - **Ijaz Ahmad Khan (241530)** — MPI & Hybrid Implementations, Scaling Experiments & Documentation

---

## 2. Executive Summary

This project implements and evaluates a computationally intensive Monte Carlo financial-risk simulator for synthetic cybersecurity scenarios (`phishing`, `ransomware`, and `dos`). Starting from a deterministic C++17 sequential baseline, we parallelised the workload across three paradigms: **OpenMP** (shared memory), **MPI** (distributed message passing), and **Hybrid MPI + OpenMP** (`MPI_THREAD_FUNNELED`). All four executables share a single simulation kernel and a deterministic global-batch-ID SplitMix64 seed derivation, achieving byte-identical annual loss outputs across 11 CLI checks, 48 OpenMP comparisons, and 96 MPI/hybrid comparisons.

On our 4-core / 8-logical-processor Intel Core i7-8550U laptop (Kali GNU/Linux under WSL2, G++ 16.2.0, Open MPI), a 270-run strong- and weak-scaling campaign (up to 10,000,000 trials) showed that **Hybrid (`2×4`)** achieved the highest core speedup at 10,000,000 trials (**4.491×**, 56.14% efficiency), closely followed by **OpenMP (`1×8`)** (**4.448×** core speedup, **1.821×** full-process speedup) and **MPI (`4×1`)** (**3.006×** core speedup, 75.15% efficiency). End-to-end speedup is bounded by `mpirun` launcher overhead on small workloads and serial `O(N log N)` quantile sorting on rank 0 at large workloads.

---

## 3. Problem Statement & Computational Characteristics

Cybersecurity risk is inherently stochastic: both the annual frequency of loss-causing incidents and the financial severity of each incident vary widely. Single-point estimates obscure tail risk, whereas Monte Carlo simulation samples `N` independent synthetic years to estimate the full annual loss distribution: **mean**, **median**, **95th percentile (`p95`)**, and **exceedance probability** `P(loss > threshold)`.

For each simulated year `i ∈ [0, N)`:
1. Sample annual incident rate `λ ~ Triangular(rate_low, rate_mode, rate_high)`.
2. Sample incident count `K ~ Poisson(λ)`.
3. Sample `K` independent incident losses `X_j ~ Triangular(loss_low, loss_mode, loss_high)` in PKR and sum them into annual loss `L_i` (`L_i = 0` if `K = 0`).

With fixed expected incident rate, simulation work scales as `O(N × (1 + E[K]))`, while exact sample quantiles (`median`, `p95`) require `O(N log N)` sorting and `O(N)` memory (~80 MB for 10,000,000 `double` losses plus sorted copy). Because simulated years are mutually independent given their random streams, the workload is well-suited to batch-level parallelisation—while remaining sensitive to `mpirun` startup, `MPI_Gatherv` communication, variable incident counts, and serial quantile aggregation.

---

## 4. Sequential Algorithm & Baseline Performance

The sequential baseline (`src/sequential.cpp`, refactored into shared `src/model.hpp` and `src/driver.hpp`) divides `N` trials into fixed batches of size `B` (default `1,000`, with a smaller final batch when `N` is not divisible by `B`), yielding `M = ceil(N / B)` batches. Each batch `b` initializes its own `std::mt19937_64` generator using SplitMix64 mixing of `(master_seed + b)` and writes to disjoint global indices `[bB, min((b+1)B, N))`.

Historical Phase 1 baseline measurements on the laptop (5 repetitions per size) established linear simulation growth:
- **10,000 trials:** `0.001638 s` core (`0.003887 s` full process)
- **100,000 trials:** `0.015307 s` core (`0.024631 s` full process)
- **1,000,000 trials:** `0.145593 s` core (`0.226185 s` full process; `0.078030 s` in serial statistics)

---

## 5. Parallelisation Strategy

| Paradigm | Decomposition & Mapping | Communication & Memory | Synchronisation |
|---|---|---|---|
| **OpenMP** (`src/parallel.hpp`) | `#pragma omp parallel for schedule(static)` over global batch IDs `0..M-1`. | Shared `std::vector<double> losses(N)`; batch-local RNGs; disjoint output slices (zero locks). | Implicit barrier at end of `parallel for` before serial statistics. |
| **MPI** (`src/distributed.hpp`) | Contiguous block partition: rank `r` owns batches `[floor(rM/P), floor((r+1)M/P))`. | Rank 0 validates & `MPI_Bcast`s config; private local loss buffers; `MPI_Gatherv` assembles global order at rank 0. | `MPI_Barrier` before timer start; `MPI_Gatherv` + `MPI_Reduce(MPI_MAX)` for core time. |
| **Hybrid** (`src/hybrid.cpp`) | Two-level: MPI partitions batches across `P` ranks; static OpenMP loop distributes local batches across `T` threads/rank. | One local buffer per rank; disjoint thread slices; `MPI_Gatherv` to rank 0. | `MPI_THREAD_FUNNELED` (only main thread calls MPI after OpenMP region joins). |

Because batch `b`'s RNG seed depends strictly on `(master_seed, b)` and never on thread ID or MPI rank, all four versions produce **identical** indexed loss arrays and risk statistics for the same seed and batch size within the same C++ standard-library toolchain.

---

## 6. Implementation Notes

- **Shared Kernel (`src/model.hpp`):** Guarantees identical triangular/Poisson sampling, validation, and statistics across all executables.
- **Explicit Worker Control:** OpenMP disables dynamic teams (`omp_set_dynamic(0)`) and verifies actual vs. requested thread counts (`--threads`). Hybrid verifies `MPI_THREAD_FUNNELED` support and checks thread counts across all ranks.
- **Edge-Case & Error Handling:** Handles `N = 1` with idle ranks/threads (zero-count `MPI_Gatherv` entries), partial final batches (`N = 2,501`, `N = 2,053`, `B = 127`), and broadcasts input validation errors so all MPI ranks exit cleanly without deadlocks (`MPI_Abort` on unexpected rank failures).
- **Consistent Timing Boundaries:** Core time measures buffer allocation, RNG setup, batch simulation, and `MPI_Gatherv` collection (using max rank duration after `MPI_Barrier`). Statistics (`std::sort` + quantiles) and full-process wall time (including `mpirun` startup) are reported separately.

---

## 7. Experimental Methodology & Results

All Phase 3 experiments were executed on the project laptop (Intel Core i7-8550U, 4 physical cores / 8 logical processors, 16 GB host RAM; Kali GNU/Linux WSL2, G++ 16.2.0 `-std=c++17 -O2`, Open MPI) with `OMP_DYNAMIC=FALSE`, `OMP_PROC_BIND=close`, and `OMP_PLACES=cores`. Each configuration used 1 warm-up process followed by 5 measured repetitions in reproducibly shuffled order (`scripts/benchmark_suite.py`, 270 total timed runs).

### Strong scaling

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

### Weak scaling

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

### Scaling Plots & Verification Evidence

![Strong Scaling Core Speedup at N=10,000,000](evidence/phase4_strong_scaling.svg)

![Weak Scaling Efficiency at 100,000 trials/worker](evidence/phase4_weak_scaling.svg)

![CLI and OpenMP Correctness Evidence](evidence/phase3_tests_openmp.jpg)

![MPI and Hybrid Distributed Correctness Evidence](evidence/phase3_tests_distributed.png)

![Side-by-Side Live Demo Output](evidence/phase3_demo.png)

---

## 8. Analysis of Results & Trade-off Discussion

1. **Core Speedup vs. Full-Process Speedup (Startup Overhead):**
   At `N = 100,000`, `hybrid 4×2` achieved `3.835×` core speedup (`0.007762 s`), yet its full-process speedup was only `0.058×` (`0.733 s` total vs `0.043 s` sequential) because `mpirun` process launch and teardown (~0.7 s) dwarfs a ~10 ms simulation. OpenMP avoids process launch overhead and achieved `1.916×` full-process speedup at `N = 100,000`.
2. **Physical Cores (4) vs. Logical Processors (8):**
   At `N = 10,000,000`, scaling from 4 to 8 workers improved OpenMP core speedup from `2.672×` to `4.448×` (efficiency dropping from `66.80%` to `55.60%`), while MPI peaked at 4 ranks (`3.006×`) and degraded at 8 ranks (`2.714×`) due to IPC/gather contention when oversubscribing 4 physical cores. Hybrid `2×4` achieved the best overall core speedup (`4.491×`, `0.509768 s`).
3. **Amdahl's Law & Serial Quantile Bottleneck:**
   Even at `N = 10,000,000`, rank 0's serial `std::sort` for exact `median` and `p95` took `~1.18–1.56 s` (comparable to or larger than the `0.51 s` parallel simulation), capping full-process speedup at `1.821×` (OpenMP `1×8`) and `1.326×` (Hybrid `2×4`).
4. **Weak Scaling & Timing Variability:**
   OpenMP weak efficiency declined monotonically from `100%` (`1×1`) to `80.64%` (`1×2`), `56.19%` (`1×4`), and `31.55%` (`1×8`) due to shared memory bandwidth and SMT contention. MPI `2×1` showed `168.74%` weak efficiency because its `1×1` weak baseline (`0.031559 s`) had higher OS/WSL scheduling variance than `2×1` (`0.018702 s`), underscoring why raw spreads (`min`, `max`, `SD`) must be reported honestly alongside medians.

---

## 9. Complex-Problem (CP) Attribute Mapping Table

| CP | Attribute | Where evidenced in our work | Brief justification |
|---|---|---|---|
| CP1 | Depth of knowledge | `src/model.hpp`, `src/parallel.hpp`, `src/distributed.hpp`, `src/mpi_driver.hpp` | Applies shared-memory (OpenMP), distributed message-passing (MPI `MPI_Bcast`/`MPI_Gatherv`), and hybrid (`MPI_THREAD_FUNNELED`) paradigms with reproducible SplitMix64 batch seeding. |
| CP2 | Conflicting requirements | `docs/phase3.md`, `results/phase3_local/measured_results.md` | Balances core simulation speedup against `mpirun` startup latency, `MPI_Gatherv` communication, and exact-quantile memory/sorting cost (`O(N log N)`). |
| CP3 | Depth of analysis | `scripts/benchmark_suite.py`, `results/phase3_local/summary.csv` | Evaluates strong scaling (up to 10M trials) and weak scaling (100k trials/worker), distinguishing core speedup from full-process speedup and physical cores (4) vs logical processors (8). |
| CP5 | Outside standard codes | `src/model.hpp`, `src/distributed.hpp` | Uses a custom deterministic global-batch-ID seed mapping and uneven-partition `MPI_Gatherv` count/displacement logic rather than off-the-shelf parallel libraries. |
| CP6 | Diverse stakeholders | `docs/phase3.md`, `README.md`, `docs/final_report.md` | Reports domain-level financial risk metrics (mean, median, p95, exceedance probability in PKR) alongside systems-level speedup, efficiency, and scaling metrics. |
| CP7 | Interdependence | `src/mpi_driver.hpp`, `results/phase3_local/measured_results.md` | Demonstrates how batch size, rank/thread decomposition, `MPI_Gatherv` assembly, and serial rank-0 sorting interact to govern end-to-end (Amdahl) speedup. |

---

## 10. Limitations, Lessons Learned & Possible Extensions

- **Single-Machine MPI:** All MPI/hybrid runs executed on one 4-core laptop under WSL2; multi-node network latency and bandwidth were not measured.
- **Serial Aggregation & Memory:** Gathering all `N` doubles to rank 0 and calling serial `std::sort` bounds both memory (`O(N)`) and full-process speedup.
- **Static Batch Scheduling:** Variable Poisson incident counts can cause mild load imbalance across batches; `schedule(dynamic)` is a natural next experiment.
- **Future Extensions:** Distributed histogram/t-digest quantile approximation or parallel `MPI` sample sort to eliminate the rank-0 serial bottleneck, and multi-node cluster benchmarking.

---

## 11. References, Repository Links, Build & Run Instructions

- **Repository:** https://github.com/ijazahmadkhan5688/monte-carlo-security-risk-pdc
- **Milestone Tags:** `phase1-baseline`, `phase1-submission`, `phase2-openmp`, `phase3-suite`, `phase4-final`
- **References:**
  1. OpenMP Architecture Review Board, *OpenMP API Specifications*, https://www.openmp.org/specifications/
  2. MPI Forum, *MPI Documents*, https://www.mpi-forum.org/docs/
  3. OpenAI, *ChatGPT*, https://chatgpt.com/ (assisted with drafting and boilerplate; see Appendix D)

### Build, Test & Run Commands (Kali / Linux with `g++` and `openmpi-bin libopenmpi-dev`)

```bash
bash scripts/build_phase3.sh
python3 tests/test_cli.py
python3 tests/test_openmp.py
python3 tests/test_distributed.py
bash scripts/demo_phase3.sh
python3 scripts/benchmark_suite.py --out results/phase3_run2
```

---

## 12. Appendices

### Appendix A: Selected Code Excerpts (Batch Ownership & `MPI_Gatherv`)

In `src/parallel.hpp` (OpenMP):
```cpp
#pragma omp parallel for schedule(static)
for (int batch_id = 0; batch_id < total_batches; ++batch_id) {
    // Each batch initializes its own SplitMix64-seeded mt19937_64 and writes disjointly
    simulate_batch(cfg, batch_id, losses.data());
}
```

In `src/distributed.hpp` (MPI / Hybrid):
```cpp
// Contiguous batch ownership for rank r out of P ranks across M total batches:
int b_start = (rank * total_batches) / size;
int b_end   = ((rank + 1) * total_batches) / size;
// Local simulation (OpenMP static loop inside each rank when hybrid) followed by:
MPI_Gatherv(local_losses.data(), local_count, MPI_DOUBLE,
            global_losses.data(), counts.data(), displs.data(), MPI_DOUBLE,
            0, MPI_COMM_WORLD);
```

### Appendix B: Raw Timing & Environment Artifacts

All 270 raw timing rows, per-configuration medians/SDs, correctness CSVs, and `lscpu`/compiler metadata are committed in `results/phase3_local/` (`raw_timings.csv`, `summary.csv`, `environment.json`, `openmp_correctness.csv`, `distributed_correctness.csv`).

### Appendix C: Peer Contribution Statement

| Member | Roll Number | Contribution |
|---|---|---|
| **Moeez Azhar Satti** | 241542 | Team lead; designed and implemented the C++17 sequential baseline (`src/sequential.cpp`, `src/model.hpp`), CLI validation, and repository integration. |
| **Muhammad Yaseen** | 241540 | Designed and implemented the OpenMP shared-memory version (`src/parallel.hpp`, `src/openmp.cpp`), 48-case correctness suite (`tests/test_openmp.py`), and Phase 2 experiments. |
| **Ijaz Ahmad Khan** | 241530 | Designed and implemented MPI and Hybrid MPI+OpenMP (`src/distributed.hpp`, `src/mpi.cpp`, `src/hybrid.cpp`), 96-case distributed test suite (`tests/test_distributed.py`), full scaling campaign (`scripts/benchmark_suite.py`), and project reports. |

All three team members reviewed the shared simulation kernel, verified the experimental measurements on the project laptop, and can independently explain the decomposition, communication, and scaling trade-offs.

### Appendix D: AI-Use Disclosure

ChatGPT and Antigravity AI assisted with structuring documentation, drafting test/benchmark automation scripts, and formatting reports/charts. All C++ implementations were compiled, tested, and benchmarked by the team on the project laptop (`results/phase1_local/`, `results/phase2_local/`, `results/phase3_local/`), and all reported timings and correctness logs are genuine hardware measurements.
