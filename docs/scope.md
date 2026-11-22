AIR UNIVERSITY, ISLAMABAD

Department of Cyber Security | BS CYS-V-B

Monte Carlo
Security-Risk Simulation

Phase 0 - Scope & Strategy

Parallel and Distributed Computing Lab | Week 10 | Weight: 5%

Submitted to: Muhammad Ahmad Nawaz

Team lead: Moeez Azhar Satti (241542)

| Member | Roll number | Responsibility |
|---|---|---|
| Moeez Azhar Satti | 241542 | Team lead, baseline and integration |
| Muhammad Yaseen | 241540 | OpenMP and correctness |
| Ijaz Ahmad Khan | 241530 | MPI, experiments and documentation |

All members will review the design, understand both parallel versions, and contribute to the final report and demonstration.

1. Problem and computational intensity

The project will estimate annual financial loss under synthetic cybersecurity scenarios, such as phishing, ransomware and denial-of-service. Rather than report a single guessed outcome, Monte Carlo simulation will generate many possible years and summarize their loss distribution. Cybersecurity supplies the application context; the assessed computing work is the sequential algorithm, two parallel implementations and measured scalability.

For N simulated years, each trial samples an incident rate, an incident count and the loss of every incident. Expected simulation work grows approximately as O(N x (1 + expected incident count)). Repeating this for large N, several scenarios, seeds and resource counts creates a scalable computational workload. Trials are independent, so they can be divided among threads or processes with little communication during computation. Small workloads may be dominated by parallel overhead; speedup will be measured, not assumed.

Private repository URL: https://github.com/ijazahmadkhan5688/monte-carlo-security-risk-pdc
Status: Phase 0 project scope. Sequential and parallel implementation will follow in later phases.

2. High-level sequential algorithm

Inputs. Scenario name; nonnegative triangular ranges (minimum, mode, maximum) for annual incident rate and incident loss in PKR; trial count N; master random seed; fixed batch size. Validate ordered bounds, finite numbers and positive N. Equal bounds represent a constant.

1. Create fixed batch IDs and trial ranges, including a smaller final batch when necessary.

2. For each batch, initialize its own pseudorandom generator using a documented seed derivation from the master seed and batch ID.

3. For each year, sample rate lambda from the frequency range and then K from Poisson(lambda).

4. Sample K incident losses from the loss distribution and sum them into annual loss L. If K is zero, L is zero.

5. Store L at its global trial index. Repeat until exactly N years have been simulated.

6. Compute mean, median, 95th percentile and the proportion exceeding a chosen loss threshold. Export the inputs, seed, results and elapsed time.

The implementation will use C++17 with one common simulation kernel across all execution modes. A documented C++ random generator and seed-mixing approach will avoid assigning identical streams to workers. Fixed batch seeds will be independent of thread/rank assignment, enabling repeatability within the same compiler and standard-library environment. Statistical independence will not be claimed merely because seeds differ.

3. Planned parallelization strategies

Shared-memory parallelism: OpenMP [1]. Parallelize the loop over batches with an OpenMP parallel-for. Each batch owns its generator and writes only to its assigned output indices in the shared loss array. Start with static scheduling and compare dynamic scheduling if variable incident counts cause imbalance. Collect statistics after the loop; avoid shared random generators and unsynchronized counters.

Message passing: MPI [2]. Broadcast configuration from rank 0; distribute fixed batch IDs across ranks. Each rank runs the same kernel locally and returns batch IDs and losses to rank 0 for ordered assembly. Use collective communication for configuration and results. Include all ranks in the reported resource count and ensure all ranks execute collectives consistently. Single-machine MPI demonstrates message passing; it does not establish multi-node scaling.

Hybrid plan. If required by the full course rubric, combine MPI across nodes with OpenMP within each rank. Limit ranks x threads to available cores, and make MPI calls from the main thread outside parallel regions. OpenMP and MPI are the two committed proposed versions; hybrid scope will follow instructor requirements.

4. Target hardware and experiment scale

Available hardware: Intel Core i7-8550U laptop with 4 physical cores, 8 logical processors and 16 GB RAM. The host runs 64-bit Windows 11 Pro, version 26H2, OS build 26300.9974. These details were recorded from the project computer. No GPU is required. Planned software: Ubuntu under WSL2, GCC with C++17 and OpenMP support, and Open MPI. This software environment will be installed and its versions recorded during implementation.

Run both parallel versions on the same machine for the primary comparison. A two-machine MPI experiment is planned only if compatible lab machines and network access are available. Record machine placement and network details for any such run. Availability is not assumed.

Workloads: initially N = 10,000, 100,000 and 1,000,000 trials; extend to 10,000,000 if runtime and memory permit. Use fixed scenario inputs and batch size (initially 1,000 trials) across versions. An array of one million 64-bit losses requires about 8 MB, excluding other buffers and runtime overhead. Exact percentile calculation and root-side gathering may become bottlenecks at larger scales.

Strong scaling: hold N fixed and test 1, 2 and 4 threads/ranks. An additional 8-worker run will study the use of logical processors; it will not be described as an 8-physical-core experiment. Weak scaling: hold trials per worker constant and increase total N with worker count. Use one warm-up and at least five measured repetitions; report median and spread. Keep optimization flags consistent and record affinity settings. Measure an equivalent simulation-and-collection region, excluding plots and file output; separately report launcher/startup overhead where measured. MPI elapsed time will use the maximum rank time after coordinated timing.

Metrics: speedup S(p) = T_seq / T_p; efficiency E(p) = S(p) / p. For weak scaling, compare T(1, n) with T(p, p x n). Keep sequential and parallel input generation and timing boundaries comparable. Explain scheduling, communication, serial aggregation and load imbalance rather than promising ideal speedup.

5. Correctness, risks and phase milestones

Compare indexed loss arrays from the same batch plan and seed in the same software environment; use documented tolerances for floating-point aggregate differences. Test zero incident rate, zero loss, invalid bounds, remainder batches and more workers than batches. Check the mean against E[L] = lambda x E[X] for a fixed rate. For triangular loss parameters a, m, b, E[X] = (a + m + b)/3. We will preserve raw outputs and test logs for reproducibility.

Phase 0: scope pack, private repository, README and version strategy. Phase 1: working sequential code, build/run instructions, timings for three sizes and refined decomposition. Phase 2: OpenMP version, correctness evidence and speedup/efficiency. Phase 3: MPI and any required hybrid, full experiments, draft report, trade-offs and CP mapping using the instructor's definitions. Prepare the final demonstration and slides as separately required.

6. Repository and version strategy

Repository: monte-carlo-security-risk-pdc (private). The project documentation is stored in docs/, planned implementation in src/, correctness checks in tests/ and experimental outputs in results/. We will provide access to the instructor and team through GitHub collaborator invitations.

Planned branches: main will hold reviewed milestone versions, dev will support integration, and feature/sequential, feature/openmp and feature/mpi will separate implementation tasks. Changes will be reviewed before merging into main.

Planned tags: phase0-scope, phase1-baseline, phase2-openmp and phase3-suite will identify milestone submissions. We will tag the corresponding completed commits and preserve the submitted versions. Later corrections will receive a separate tag.

7. Originality, ethics and AI-use declaration

Our team proposes to implement and explain this project, cite external sources and identify any adapted code. We will use synthetic security scenarios and will not collect private incident data or conduct attacks. Financial outputs are model-based educational estimates, not validated forecasts. We will report actual measurements, limitations and unsuccessful performance results honestly.

We used ChatGPT [3] to help draft and organize the project scope, explore parallelization approaches, and prepare the initial documentation and PDF formatting. Our team is responsible for reviewing the design, implementing the code, testing correctness and reporting the experimental results. Phase 0 describes planned work; no completed simulator or measured performance results are claimed.

8. References

[1] OpenMP Architecture Review Board, "OpenMP API Specifications." https://www.openmp.org/specifications/

[2] MPI Forum, "MPI Documents." https://www.mpi-forum.org/docs/

[3] OpenAI, "ChatGPT." https://chatgpt.com/