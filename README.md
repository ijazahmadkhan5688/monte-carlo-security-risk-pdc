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

## Phase 0 status

This milestone defines our project scope, sequential algorithm, parallelization strategies and experiment plan. Implementation and performance measurements are planned for the following phases.

## Objective

Our project will estimate annual financial losses for synthetic cybersecurity scenarios using Monte Carlo simulation. We will implement a sequential C++17 version, an OpenMP shared-memory version and an MPI message-passing version, then compare correctness, execution time, speedup and efficiency.

## Model and sequential algorithm

For each simulated year, we will sample an incident rate from a triangular distribution, an incident count from a Poisson distribution with that rate, and a triangular monetary loss for each incident. The sum gives the annual loss. A year with no incidents has zero loss. Inputs will use incidents per year and PKR.

We will repeat this process for N years, then calculate the mean, median, 95th percentile and probability of exceeding a selected loss threshold. Scenario inputs will be synthetic assumptions, not measured incident data.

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

We plan to use Ubuntu under WSL2, GCC with C++17/OpenMP support and Open MPI. Installation and exact tool versions will be documented during implementation. Both primary parallel versions will be tested on this computer. Multi-node experiments depend on lab access.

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

Correctness checks will compare indexed simulation outputs for the same seed and batch plan in the same software environment, with documented tolerances for aggregate floating-point differences. We will also test invalid inputs, zero rate/loss, remainder batches and analytical expected loss.

## Repository layout

- `docs/`: scope pack, hardware record and experiment plan.
- `src/`: implementation planned for Phases 1–3.
- `tests/`: planned correctness checks.
- `results/`: experimental measurements to be collected in later phases.

## Build and run

Phase 0 contains planning documents only. Phase 1 will introduce the sequential source code and tested build/run instructions.

## Planned branches and tags

`main` will hold reviewed milestones; `dev` will support integration. Feature branches will include `feature/sequential`, `feature/openmp` and `feature/mpi`.

Milestone tags will be `phase0-scope`, `phase1-baseline`, `phase2-openmp` and `phase3-suite`. Tags will be created when their corresponding milestone is complete.

## Originality, ethics and AI assistance

We will use synthetic data, avoid conducting attacks or exposing private information, cite adapted code and ideas, and report experimental results honestly.

We used ChatGPT to help draft and organize the project scope, explore implementation approaches and prepare the initial documentation. Our team is responsible for reviewing the design, implementing the code, testing correctness and reporting the experimental results.

## References

- OpenMP specifications: https://www.openmp.org/specifications/
- MPI documents: https://www.mpi-forum.org/docs/
- ChatGPT: https://chatgpt.com/
