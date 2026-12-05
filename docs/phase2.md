# Phase 2 — First parallel implementation

**Project:** Monte Carlo Security-Risk Simulation  
**Course:** Parallel and Distributed Computing Lab — BS CYS-V-B  
**Submitted to:** Muhammad Ahmad Nawaz

| Member | Roll number | Responsibility |
|---|---|---|
| Moeez Azhar Satti | 241542 | Team lead; baseline and integration |
| Muhammad Yaseen | 241540 | OpenMP and correctness |
| Ijaz Ahmad Khan | 241530 | MPI planning and experimental documentation |

## Implementation status

The first parallel implementation uses OpenMP shared memory. Both versions were built and checked on the project laptop on 5 December 2026. The completed experiment contains 100 timed runs across four problem sizes and five execution settings, plus 48 side-by-side correctness comparisons. MPI is planned for Phase 3.

The recorded environment is Kali under WSL2 on the Intel Core i7-8550U project laptop (4 physical cores, 8 logical processors, 16 GB host RAM), using G++ 16.2.0 and Python 3.14.7. Full runtime details and source hashes are retained in [environment.json](../results/phase2_local/environment.json). The measured source commit is `c4ac4ca01fe7bf06f802e4d8073e1466cc68b186`; the untracked result directory recorded during the run was subsequently committed.

## Design and decomposition

The sequential model from Phase 1 is now in `src/model.hpp`, shared by both entry points. The common driver in `src/driver.hpp` validates arguments, measures elapsed time, calculates statistics and exports results. The sequential algorithm, scenario assumptions and random generation method are unchanged. The original Phase 1 files and measurements remain available in the Phase 1 milestone.

`src/parallel.hpp` allocates N losses and parallelizes the batch loop using an OpenMP parallel region and `for schedule(static)`. Batch b owns indices [b*B, min((b+1)*B, N)), where B is the batch size. Each batch calls the same `simulate_batch` function as the sequential version with its own generator seeded from the master seed and batch ID. No generator is shared between threads. Output slices do not overlap, so per-trial locks are unnecessary. The final batch may be shorter.

The parallel region's implicit synchronization completes before serial statistics and sorting begin. Static scheduling has low scheduling overhead but variable incident counts can cause imbalance. Dynamic scheduling remains a possible later experiment.

The requested thread count is explicit (`--threads`). Dynamic team adjustment is disabled, and the program reports the actual team size. The benchmark rejects runs where requested and actual thread counts differ.

## Build and run

Run from the repository root in the existing Kali/WSL2 terminal:

```bash
bash scripts/build_phase2.sh
python3 tests/test_cli.py
python3 tests/test_openmp.py
./build/sequential --scenario phishing --trials 10000 --seed 42 --batch-size 1000
./build/openmp --scenario phishing --trials 10000 --seed 42 --batch-size 1000 --threads 4
```

The build uses C++17, `-O2 -Wall -Wextra -Wpedantic` for both programs, with `-fopenmp` added for OpenMP. No third-party Python packages are required. Both complete loss arrays can be exported with `--losses FILE`.

## Correctness evidence

`tests/test_openmp.py` performs 48 comparisons: three scenarios, four input configurations, and 1/2/4/8 threads. It requires byte-identical exported arrays, including trial indices, and exact agreement in mean, median, p95, exceedance proportion and mean standard error within the same toolchain. Cases cover one trial with idle threads, partial batches, exact batches, a different seed and a nondefault batch size. Separate internal checks compare zero incident rate and zero loss. Five invalid thread arguments must fail.

The benchmark saves `correctness.csv` with sequential and OpenMP statistics side by side and `correctness.txt` with the checks. All 48 recorded comparisons passed on the laptop; the screenshot below shows the successful checks. Cross-toolchain bitwise equivalence is not assumed because standard-library distributions can differ.

## Timing protocol

```bash
python3 scripts/benchmark_openmp.py --out results/phase2_run2
```

The original completed run is in `results/phase2_local/`. The command above uses a new directory because existing result directories are never overwritten. This rebuilds both programs, runs correctness checks, and measures 10,000, 100,000, 1,000,000 and 10,000,000 trials. The larger fourth size helps assess overhead on longer workloads. Each size has a sequential run and OpenMP runs at 1, 2, 4 and 8 actual threads. Each setting receives one warm-up process and five measured repetitions. Setting order is shuffled reproducibly for each repetition to reduce order bias. Inputs remain phishing, seed 42 and batch size 1,000. A failed run leaves status marked incomplete.

The benchmark sets `OMP_DYNAMIC=FALSE`, `OMP_PROC_BIND=close` and `OMP_PLACES=cores`, and records OpenMP environment settings, CPU affinity, compiler, runtime libraries, source/binary hashes and Git state. Keep the laptop connected to power and avoid unrelated heavy workloads. The project computer has 4 physical cores and 8 logical processors; the 8-thread case is a logical-processor experiment.

Core wall-clock time includes validation inside simulation, output allocation, generator initialization, computation and indexed output storage. OpenMP team creation and synchronization are included. The programs use the same timer boundaries and share the simulation kernel. Statistics, including sorting, are timed separately. Full-process wall time includes launch, simulation, statistics and captured output. Each repetition is a fresh process, so warm-up does not keep an OpenMP team alive across repetitions.

Speedup S(p) = median sequential simulation time / median OpenMP simulation time at p threads. Efficiency (%) = 100*S(p)/p. Full-process speedup is reported separately. Use the sequential measurements from this new session for these ratios, not the older Phase 1 timing values.

## Side-by-side correctness results

Representative rows for 2,501 trials, seed 42, batch size 1,000 and 4 actual threads are shown below. Values are rounded for display; the CSV comparison uses the full exported precision. All indexed losses matched exactly, including the partial final batch.

| Scenario | Sequential mean (PKR) | OpenMP mean (PKR) | Sequential p95 (PKR) | OpenMP p95 (PKR) | Samples identical |
|---|---:|---:|---:|---:|---|
| phishing | 152150.147565 | 152150.147565 | 348353.493231 | 348353.493231 | Yes |
| ransomware | 337735.620365 | 337735.620365 | 1626711.300735 | 1626711.300735 | Yes |
| dos | 150096.227482 | 150096.227482 | 320093.216697 | 320093.216697 | Yes |

[All 48 comparisons](../results/phase2_local/correctness.csv) · [Correctness log](../results/phase2_local/correctness.txt) · [Sequential checks](../results/phase2_local/sequential_tests.txt)

![Successful laptop build and correctness checks](evidence/phase2_correctness.png)

*Figure 1. The benchmark rebuilt both programs and confirmed exact sequential/OpenMP agreement for 1, 2, 4 and 8 actual threads.*

## Measured speedup and efficiency

Each row summarizes five timed repetitions after a warm-up. These ratios use the fresh sequential baseline from the same session. Core timings exclude serial statistics; full-process speedup includes them.

| Trials | Mode | Threads | Median core (s) | Min–max core (s) | Core speedup | Efficiency (%) | Full-process speedup |
|---:|---|---:|---:|---:|---:|---:|---:|
| 10,000 | sequential | 1 | 0.003523 | 0.002736–0.006283 | 1.000× | 100.00 | 1.000× |
| 10,000 | openmp | 1 | 0.003903 | 0.003362–0.008110 | 0.902× | 90.24 | 0.875× |
| 10,000 | openmp | 2 | 0.002493 | 0.002294–0.005442 | 1.413× | 70.66 | 0.917× |
| 10,000 | openmp | 4 | 0.002142 | 0.002053–0.007894 | 1.644× | 41.11 | 1.147× |
| 10,000 | openmp | 8 | 0.010421 | 0.003442–0.021231 | 0.338× | 4.23 | 0.633× |
| 100,000 | sequential | 1 | 0.032635 | 0.026210–0.040647 | 1.000× | 100.00 | 1.000× |
| 100,000 | openmp | 1 | 0.036374 | 0.028813–0.051533 | 0.897× | 89.72 | 0.892× |
| 100,000 | openmp | 2 | 0.021406 | 0.017081–0.052594 | 1.525× | 76.23 | 1.173× |
| 100,000 | openmp | 4 | 0.014916 | 0.009676–0.021324 | 2.188× | 54.70 | 1.374× |
| 100,000 | openmp | 8 | 0.013663 | 0.008622–0.020945 | 2.389× | 29.86 | 1.335× |
| 1,000,000 | sequential | 1 | 0.439052 | 0.397986–0.529570 | 1.000× | 100.00 | 1.000× |
| 1,000,000 | openmp | 1 | 0.370979 | 0.280878–0.501021 | 1.183× | 118.35 | 1.178× |
| 1,000,000 | openmp | 2 | 0.255073 | 0.185387–0.348649 | 1.721× | 86.06 | 1.358× |
| 1,000,000 | openmp | 4 | 0.164091 | 0.126352–0.177315 | 2.676× | 66.89 | 1.830× |
| 1,000,000 | openmp | 8 | 0.135212 | 0.090628–0.162250 | 3.247× | 40.59 | 2.048× |
| 10,000,000 | sequential | 1 | 2.516773 | 2.396357–3.675587 | 1.000× | 100.00 | 1.000× |
| 10,000,000 | openmp | 1 | 2.908668 | 2.045082–4.825601 | 0.865× | 86.53 | 0.970× |
| 10,000,000 | openmp | 2 | 1.639513 | 1.388314–2.883941 | 1.535× | 76.75 | 1.330× |
| 10,000,000 | openmp | 4 | 1.256451 | 0.969827–2.004095 | 2.003× | 50.08 | 1.560× |
| 10,000,000 | openmp | 8 | 0.874565 | 0.768585–1.108050 | 2.878× | 35.97 | 1.838× |

[Raw 100 measurements](../results/phase2_local/raw_timings.csv) · [Full summary including standard deviations](../results/phase2_local/summary.csv) · [Completed-run status](../results/phase2_local/status.json)

![Five repetitions completed for each problem size](evidence/phase2_repetitions.png)

*Figure 2. Progress output shows five repetitions at each of the four sizes. Each repetition measures the sequential program and all four OpenMP thread settings.*

![Measured laptop timing speedup and efficiency table](evidence/phase2_results.png)

*Figure 3. Actual laptop output showing the timing, speedup and efficiency summary. The table above reproduces the CSV values and adds timing ranges and full-process speedup.*

## Observed versus ideal behavior

- At 10,000 trials, 4 threads gave the best measured core speedup (1.644×). Eight threads took 0.010421 s versus 0.003523 s sequentially, giving 0.338× speedup: about three times slower. Small batches of work can be outweighed by team creation and scheduling costs, although this experiment does not isolate those costs.
- At 100,000 trials, 8 threads gave 2.389× core speedup, but 4 threads had slightly better full-process speedup (1.374× versus 1.335×). The fastest core setting need not give the fastest whole program.
- At 1,000,000 trials, 4 threads gave 2.676× speedup and 66.89% efficiency, below the ideal 4× and 100%. Eight threads gave 3.247× core speedup and 40.59% efficiency; full-process speedup was 2.048×.
- At 10,000,000 trials, 8 threads gave 2.878× core speedup and 35.97% efficiency. Full-process speedup was 1.838×. Median OpenMP statistics time was 1.665 s compared with 0.875 s for simulation, showing why serial sorting limits whole-program improvement.
- Eight logical processors share four physical cores on this laptop. Therefore 8× is only an ideal reference, not an expected hardware result. Allocation, synchronization, variable incident counts and shared CPU resources can further limit scaling.
- The 1-thread OpenMP result at 1,000,000 trials was 1.183× faster than sequential, giving a calculated efficiency of 118.35%. There is no multi-thread parallelism at one thread. This observation should be interpreted in light of timing variation and potentially different compiled execution paths, not as evidence of parallel scaling.
- Variation is substantial: at 10,000 trials with 8 threads, core time ranged from 0.003443 to 0.021231 s; at 1,000,000 trials with one OpenMP thread it ranged from 0.280878 to 0.501021 s. WSL scheduling, system load and CPU frequency changes are possible contributors, but were not independently measured. Five repeats provide preliminary data, not strong statistical evidence that small differences are repeatable. Speedup is not monotonic across sizes, and no universal optimal thread count is claimed.

The Phase 1 timing values are preserved as historical results. They are not used as denominators here because the new session has different measured baseline timings. More repetitions under controlled power and background-load conditions would strengthen later-phase conclusions.

## Submission contents

- Working implementation: `src/sequential.cpp`, `src/openmp.cpp` and the three shared headers.
- Build and test tools: `scripts/build_phase2.sh`, `tests/test_cli.py`, `tests/test_openmp.py`.
- Reproducible benchmark: `scripts/benchmark_openmp.py`.
- This report with three original laptop screenshots in `docs/evidence/`.
- Original raw results, side-by-side comparisons, logs and metadata in `results/phase2_local/`.

## AI assistance

ChatGPT assisted with the OpenMP implementation, test cases, benchmark script and documentation. The team is responsible for running and reviewing the code, recording actual results, and explaining the implementation and measurements.
