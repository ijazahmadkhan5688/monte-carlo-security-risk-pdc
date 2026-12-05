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

The first parallel implementation uses OpenMP shared memory. Implementation and development tests are complete. Project-laptop measurements and execution screenshots are still pending; this report is not yet the final submission. MPI is planned for Phase 3.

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

The benchmark saves `correctness.csv` with sequential and OpenMP statistics side by side and `correctness.txt` with the checks. A passing laptop screenshot will be embedded here after the run. Cross-toolchain bitwise equivalence is not assumed because standard-library distributions can differ.

## Timing protocol

```bash
python3 scripts/benchmark_openmp.py
```

This rebuilds both programs, runs correctness checks, and measures 10,000, 100,000, 1,000,000 and 10,000,000 trials. The larger fourth size helps assess overhead on longer workloads. Each size has a sequential run and OpenMP runs at 1, 2, 4 and 8 actual threads. Each setting receives one warm-up process and five measured repetitions. Setting order is shuffled reproducibly for each repetition to reduce order bias. Inputs remain phishing, seed 42 and batch size 1,000. A failed run leaves status marked incomplete.

The benchmark sets `OMP_DYNAMIC=FALSE`, `OMP_PROC_BIND=close` and `OMP_PLACES=cores`, and records OpenMP environment settings, CPU affinity, compiler, runtime libraries, source/binary hashes and Git state. Keep the laptop connected to power and avoid unrelated heavy workloads. The project computer has 4 physical cores and 8 logical processors; the 8-thread case is a logical-processor experiment.

Core wall-clock time includes validation inside simulation, output allocation, generator initialization, computation and indexed output storage. OpenMP team creation and synchronization are included. The programs use the same timer boundaries and share the simulation kernel. Statistics, including sorting, are timed separately. Full-process wall time includes launch, simulation, statistics and captured output. Each repetition is a fresh process, so warm-up does not keep an OpenMP team alive across repetitions.

Speedup S(p) = median sequential simulation time / median OpenMP simulation time at p threads. Efficiency (%) = 100*S(p)/p. Full-process speedup is reported separately. Use the sequential measurements from this new session for these ratios, not the older Phase 1 timing values.

## Results and discussion

Laptop results are pending. The benchmark creates `results/phase2_local/raw_timings.csv`, `summary.csv`, `environment.json`, correctness evidence and `measured_results.md`. It prints the timing, speedup and efficiency table for screenshots. The generated discussion compares actual results with ideal scaling; it must be reviewed alongside the captured measurements before submission.

Ideal speedup is p with 100% efficiency, assuming equal independent workers and no overhead. Team startup, scheduling, serial allocation, variable incident counts and hardware sharing can limit core scaling. Serial sorting further limits whole-program scaling. These are possible explanations to assess against the data, not claimed causes before measurement. A slowdown is a valid result and must be reported.

## Screenshot evidence to include before submission

1. Successful build and correctness PASS output.
2. Sequential and 4-thread OpenMP output using the same input, showing identical risk statistics and the actual thread count.
3. The measured timing/speedup/efficiency table. Use two images if necessary to keep every row readable.

Screenshots will be saved under `docs/evidence/` and embedded with captions after the laptop run. Phase 1 screenshots do not establish Phase 2 correctness or performance. Raw CSV data and logs remain part of the submission alongside screenshots.

## AI assistance

ChatGPT assisted with the OpenMP implementation, test cases, benchmark script and documentation. The team is responsible for running and reviewing the code, recording actual results, and explaining the implementation and measurements.
