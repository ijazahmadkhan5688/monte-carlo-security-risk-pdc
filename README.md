# Monte Carlo Security-Risk Simulation

Parallel and Distributed Computing Lab — BS CYS-V-B

Submitted to: Muhammad Ahmad Nawaz

Private repository: https://github.com/ijazahmadkhan5688/monte-carlo-security-risk-pdc

## Team

| Member | Roll number | Responsibility |
|---|---|---|
| Moeez Azhar Satti | 241542 | Team lead, sequential baseline and integration |
| Muhammad Yaseen | 241540 | OpenMP implementation and correctness checks |
| Ijaz Ahmad Khan | 241530 | MPI implementation, experiments and documentation |

All members will review the design and understand both parallel implementations.

## Phase 3 development status

The full suite adds MPI and hybrid MPI + OpenMP while preserving the sequential and OpenMP versions. See [the Phase 3 draft report](docs/phase3.md) for build instructions, decomposition, timing boundaries, strong/weak scaling and the provisional CP mapping.

Development checks passed 96 exact MPI/hybrid comparisons, distributed edge cases and error handling. A 54-configuration smoke test checked the benchmark workflow; these are development checks, not project-laptop performance measurements. Phase 3 laptop results and screenshots are still pending.

```bash
sudo apt install openmpi-bin libopenmpi-dev
bash scripts/build_phase3.sh
python3 tests/test_distributed.py
python3 scripts/benchmark_suite.py
```

The full campaign creates a new `results/phase3_local/` directory, checks all implementations, and collects 270 timed runs. Use a new `--out` directory for a repeat. Existing Phase 1/2 measurements remain unchanged. The demo command is `bash scripts/demo_phase3.sh`.

## Phase 2 status

The OpenMP implementation, laptop correctness evidence and preliminary performance results are complete. See [the Phase 2 report](docs/phase2.md) for side-by-side results, all thread counts, timing ranges, limitations and three original screenshots.

The laptop run on 5 December 2026 contains 100 timings and 48 exact sequential/OpenMP comparisons. At 1,000,000 trials, 8 threads achieved 3.247× core speedup (40.59% efficiency); at 10,000 trials, 8 threads were slower than sequential. Raw results are in [results/phase2_local](results/phase2_local/). Phase 1 files remain historical evidence.

```bash
bash scripts/build_phase2.sh
python3 tests/test_openmp.py
python3 scripts/benchmark_openmp.py --out results/phase2_run2
```

Use a new output directory for any repeat experiment. The benchmark measures a fresh sequential baseline alongside 1/2/4/8-thread OpenMP timings.

## Phase 1 status

The sequential C++17 simulator, correctness tests and initial laptop timing results are available. See [Phase 1 implementation and report](docs/phase1.md) for the algorithm, build/run instructions, timing protocol and refined OpenMP/MPI mapping plan. Phase 0 scope documents remain historical planning records.

| Trials | Repeats | Median simulation (s) | Min (s) | Max (s) | Sample SD (s) | Median full process (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 10,000 | 5 | 0.001638435 | 0.001489631 | 0.001699836 | 0.000084182 | 0.003886883 |
| 100,000 | 5 | 0.015306925 | 0.014919917 | 0.015696833 | 0.000284786 | 0.024630924 |
| 1,000,000 | 5 | 0.145593296 | 0.144491973 | 0.147613039 | 0.001220151 | 0.226185110 |

## Objective

Our project will estimate annual financial losses for synthetic cybersecurity scenarios using Monte Carlo simulation. We will implement a sequential C++17 version, an OpenMP shared-memory version and an MPI message-passing version, then compare correctness, execution time, speedup and efficiency.

## Model and sequential algorithm

For each simulated year, the sequential implementation samples an incident rate from a triangular distribution, an incident count from a Poisson distribution with that rate, and a triangular monetary loss for each incident. The sum gives the annual loss. A year with no incidents has zero loss. Inputs use incidents per year and PKR.

It repeats this process for N years, then calculates the mean, median, 95th percentile and probability of exceeding a selected loss threshold. Scenario inputs are synthetic assumptions, not measured incident data.

The sequential and parallel implementations will use the same simulation kernel and fixed batch plan. Each batch will have its own generator and reproducible seed derived from the master seed and batch ID. Random streams will not be shared between threads.

## Why parallel computing applies

Independent simulated years can run concurrently. Increasing the trial count and repeating experiments across scenarios creates a scalable computational workload. We will measure whether computation outweighs scheduling and communication overhead rather than assume that every parallel run is faster.

## Parallelization plan

- **OpenMP:** distribute batches among threads, with batch-local random generators and disjoint output ranges in a shared array.
- **MPI:** distribute batches among ranks, execute locally and collect results in batch order. All ranks will be included in the resource count.
- **Hybrid:** combine MPI ranks and OpenMP threads if required by the full course rubric, keeping total active workers within the available hardware limits.

## Hardware and planned software

| Item | Project computer |
|---|---|
| Processor | Intel Core i7-8550U |
| Physical cores | 4 |
| Logical processors | 8 |
| Installed RAM | 16 GB |
| Host OS | Windows 11 Pro, 64-bit, version 26H2 |
| OS build | 26300.9974 |

The sequential baseline was measured on Kali GNU/Linux 2026.2 under WSL2, using G++ 16.2.0 and Python 3.14.7. WSL reports 8 logical CPUs and 7.7 GiB RAM available to the Linux VM; the Windows host has 16 GB installed. OpenMP and MPI implementations are planned for later phases; multi-node experiments depend on lab access.

## Experiment plan

- Trial counts: 10,000; 100,000; 1,000,000.
- Initial batch size: 1,000 trials, with a smaller final batch when necessary.
- Primary resource counts: 1, 2 and 4 threads/ranks.
- Additional experiment: 8 workers using logical processors, not eight physical cores.
- Strong scaling: fixed total trials, increasing workers.
- Weak scaling: fixed trials per worker, increasing total trials.
- One warm-up and at least five measured repetitions per configuration; report median and spread.
- Speedup = sequential time / parallel time; efficiency = speedup / worker count.
- Compare matching simulation-and-collection timing regions; exclude plotting and file export. Record startup overhead separately where measured.

Correctness checks will compare indexed simulation outputs for the same seed and batch plan in the same software environment, with documented tolerances for aggregate floating-point differences. The sequential tests already cover invalid inputs, zero rate/loss, remainder batches and analytical expected loss.

## Repository layout

- `docs/`: scope pack, hardware record, experiment plan and Phase 1 report.
- `src/sequential.cpp`: sequential model, CLI and internal self-tests.
- `tests/test_cli.py`: invalid-input and exported-result checks.
- `scripts/benchmark_sequential.py`: local timing and metadata collection.
- `results/phase1_local/`: actual laptop measurements and environment record.

## Build and run

```bash
mkdir -p build
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/sequential.cpp -o build/sequential
python3 tests/test_cli.py
./build/sequential --scenario phishing --trials 10000 --seed 42 --batch-size 1000
```

The original measurements are committed. To collect a new set without overwriting them:

```bash
python3 scripts/benchmark_sequential.py --out results/phase1_run2
```

See [docs/phase1.md](docs/phase1.md) for timing boundaries and interpretation.

## Planned branches and tags

`main` will hold reviewed milestones; `dev` will support integration. Feature branches will include `feature/sequential`, `feature/openmp` and `feature/mpi`.

Milestone tags will be `phase0-scope`, `phase1-baseline`, `phase2-openmp` and `phase3-suite`. Tags will be created when their corresponding milestone is complete.

## Originality, ethics and AI assistance

We will use synthetic data, avoid conducting attacks or exposing private information, cite adapted code and ideas, and report experimental results honestly.

ChatGPT assisted with drafting the scope, sequential code, tests, benchmark script and documentation. The baseline was compiled, tested and benchmarked on the project laptop; the measured outputs are retained in results/phase1_local/. Our team is responsible for reviewing the implementation and explaining the model, tests and measurements.

## References

- OpenMP specifications: https://www.openmp.org/specifications/
- MPI documents: https://www.mpi-forum.org/docs/
- ChatGPT: https://chatgpt.com/
