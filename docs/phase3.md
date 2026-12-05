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

The suite contains sequential C++17, OpenMP, MPI and hybrid MPI + OpenMP implementations. This draft documents the implementation and experimental method. Phase 3 laptop measurements and original screenshots must still be collected. Earlier Phase 1/2 timings remain historical evidence and are not substituted for Phase 3 results. The instructor's exact definition of the required CP mapping table has not yet been supplied.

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

Actual Phase 3 results are pending. The benchmark will write raw timings, medians, min/max, standard deviations, speedups, efficiencies, correctness logs and machine metadata. It also generates `measured_results.md` from those files. The completed report will include original laptop screenshots and plots based on those measurements.

| Approach | Expected advantage to evaluate | Cost or limitation to evaluate |
|---|---|---|
| OpenMP | Direct shared-array writes; no interprocess gather | Team overhead, scheduling, shared bandwidth and serial sorting |
| MPI | Explicit partitioning and a path to multi-node execution | Startup, local/global buffers, gather communication and root memory |
| Hybrid | Fewer MPI ranks with thread-level work inside each rank | Thread/rank placement complexity, both synchronization layers and possible load imbalance |

These are design trade-offs, not measured conclusions. Compare layouts at equal total workers and distinguish core speedup from full-process speedup. Discuss the distribution of timings before treating small differences as meaningful. Preserve slowdowns and efficiencies above 100% in the data and investigate variation rather than removing inconvenient rows.

## CP mapping table — definition to confirm

The instructor's CP categories are not present in the supplied phase instructions. The following is a **provisional computational-work mapping**, not a claim to satisfy an unknown CP rubric. If CP refers to defined course or accreditation attributes, replace this heading and map the actual categories to evidence once the definition is provided.

| Computational component | Sequential/OpenMP mapping | MPI/hybrid mapping | Evidence |
|---|---|---|---|
| Independent trial batches | Serial loop / shared-memory batch loop | Contiguous rank partition / threaded local batch loop | `model.hpp`, `parallel.hpp`, `distributed.hpp` |
| Reproducible random inputs | Global batch ID determines seed | Same global IDs regardless of rank/thread | Exact exported-sample comparisons |
| Uneven work and partial batches | Bounded final slice | Counts/displacements and empty-rank handling | Single-trial and 2,501-trial tests |
| Ordered output and statistics | Shared indexed array; serial sort | Root gather in global order; serial sort | Side-by-side correctness CSVs |
| Performance and scaling | Threads and elapsed time | Ranks × threads; maximum rank duration | Strong/weak raw timings and metadata |

## Evidence, demo and remaining work

Before final submission, include the completed result directory, the original screenshots of tests/demo/scaling tables, measured analysis, and confirmed CP mapping. The screenshots must show Phase 3 runs, not reuse Phase 2 output as new evidence. Do not submit development smoke timings as laptop results.

For the demo, run `bash scripts/demo_phase3.sh` after building. Explain the shared model, batch ownership, reproducible seeds, actual worker counts, identical risk outputs, gather cost and the difference between core and full-process timing. The demo's individual timings are not benchmark medians. Presentation slides can be prepared from the finalized findings after the laptop campaign.

## Originality and AI assistance

ChatGPT assisted with implementation, testing, benchmark automation and drafting documentation. The team is responsible for running the project, checking the measured results, explaining the code and acknowledging adapted ideas. Only synthetic cybersecurity data are used; no attacks or private incident records are involved.
