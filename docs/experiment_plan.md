# Experiment plan

## Workload and reproducibility

Use 10,000, 100,000 and 1,000,000 simulated years with an initial fixed batch size of 1,000. Keep scenario parameters, master seed, batch plan and simulation kernel the same across execution modes. Exact input ranges will be stored with each experiment. Use independent seeds in additional runs to assess statistical stability.

## Correctness

Verify indexed sequential/OpenMP/MPI loss samples in the same compiler and library environment. Floating-point reduction order can change aggregate results, so aggregate comparisons will use documented tolerances. Verify zero rate, zero loss, invalid bounds, incomplete final batches and workers exceeding the number of batches.

For fixed incident rate lambda, expected annual loss is lambda times expected incident loss. A triangular loss distribution with minimum a, mode m and maximum b has mean (a + m + b)/3. Compare simulated means with analytical expectations using Monte Carlo standard error.

## Timing and scaling

Use one warm-up followed by at least five measured repetitions. Record median and spread. Compare equivalent simulation-and-collection regions, excluding charts and disk export; separately report startup overhead where measured. For MPI use coordinated timing and the maximum rank duration. Include rank 0 in the process count.

Strong scaling: hold total trials fixed and vary 1, 2 and 4 workers. The optional 8-worker case uses logical processors.
Weak scaling: hold trials per worker constant and increase total trials with workers.

Speedup S(p) = T_seq / T_p.
Efficiency E(p) = S(p) / p.
Weak-scaling efficiency = T(1, n) / T(p, p*n).

## Evidence to retain

Raw timing repetitions, configuration, seed, compiler/library versions, machine details, thread/rank placement, correctness logs, and commit identifier. Discuss startup, communication, memory use, load imbalance and serial aggregation. Phase 1 sequential measurements are retained in [results/phase1_local](../results/phase1_local/), with the measured baseline and refined mapping in [the Phase 1 report](phase1.md). OpenMP/MPI measurements will be collected in later phases. Phase 0 remains the original planning milestone.
