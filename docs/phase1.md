# Phase 1 — Sequential baseline

**Project:** Monte Carlo Security-Risk Simulation  
**Course:** Parallel and Distributed Computing Lab — BS CYS-V-B  
**Submitted to:** Muhammad Ahmad Nawaz

| Team member | Roll number | Role |
|---|---|---|
| Moeez Azhar Satti | 241542 | Team lead; baseline and integration |
| Muhammad Yaseen | 241540 | OpenMP and correctness |
| Ijaz Ahmad Khan | 241530 | MPI and experimental documentation |

## Phase 1 deliverables

| Required item | Submitted evidence |
|---|---|
| Working sequential implementation | [C++17 source](../src/sequential.cpp), [CLI tests](../tests/test_cli.py), and Figure 1 |
| Documented build and run instructions | Build and correctness checks, Run, and Reproduce laptop measurements sections below |
| Wall-clock measurements for at least three sizes | [Raw repetitions](../results/phase1_local/raw_timings.csv), [summary](../results/phase1_local/summary.csv), [environment](../results/phase1_local/environment.json), and Figures 2–3 |
| Refined parallelization plan | Refined decomposition and mapping section below |

## Status and environment

The sequential C++17 implementation was compiled and tested on the project laptop. Initial timings for three problem sizes were collected on 23 November 2026 and committed in results/phase1_local/. This report covers the Phase 1 deliverables: code, build/run instructions, wall-clock baseline measurements and refined parallelization plan.

The execution environment is **Kali GNU/Linux 2026.2 under WSL2**, replacing the proposed Ubuntu setup. The project laptop uses an Intel Core i7-8550U (4 cores / 8 logical processors), 16 GB host RAM and Windows 11 Pro. The recorded Linux VM exposes 8 logical CPUs and 7.7 GiB RAM. Compiler: G++ 16.2.0; Python: 3.14.7; flags: `-std=c++17 -O2 -Wall -Wextra -Wpedantic`. Full runtime metadata is in results/phase1_local/environment.json.

## Build and correctness checks

From the repository root:

```bash
mkdir -p build
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/sequential.cpp -o build/sequential
./build/sequential --self-test
python3 tests/test_cli.py
```

The self-test checks deterministic seeds, remainder batches, reversed batch execution order, zero frequency/loss, single-trial behavior, known summary statistics, invalid input, and analytical expected loss. The CLI test checks invalid arguments and recomputes statistics from exported samples for all three scenarios. The analytical test allows six estimated Monte Carlo standard errors; it is not a proof of model calibration.

![Compilation and correctness tests passing on the project laptop](evidence/phase1_build_tests.png)

*Figure 1. Sequential C++ compilation and successful correctness checks: 11 internal checks, 9 invalid-input cases, and exported-output checks for all three scenarios.*

## Run

```bash
./build/sequential --scenario phishing --trials 10000 --seed 42 --batch-size 1000
```

Optional loss samples:

```bash
./build/sequential --scenario phishing --trials 10000 --losses results/sample_losses.csv
```

`--csv` prints a machine-readable summary. `--help` lists options. Trials are limited to 1–10,000,000 to bound memory use; the implementation stores all losses for exact sample quantiles. Batch size must be positive. Invalid inputs return a nonzero exit status.

## Synthetic assumptions

All values are illustrative classroom inputs, not sourced incident measurements. Rate units are loss-causing incidents per year; severity units are PKR per incident.

| Scenario | Rate: low / mode / high | Loss: low / mode / high (PKR) | Threshold (PKR) |
|---|---|---|---|
| phishing | 1 / 3 / 6 | 10,000 / 30,000 / 100,000 | 200,000 |
| ransomware | 0.1 / 0.3 / 0.8 | 100,000 / 500,000 / 2,000,000 | 1,000,000 |
| dos | 1 / 4 / 8 | 5,000 / 20,000 / 80,000 | 200,000 |

Each trial samples rate lambda, then K ~ Poisson(lambda), then K independent incident severities. The loss is their sum. It represents one possible year, not a claim about the next year. Incidents and severity are independent conditional on the inputs. Bounded triangular distributions do not capture unbounded extreme losses.

For fixed lambda, expected annual loss is lambda times mean severity. The self-test uses lambda=2 and severity 10,000/20,000/30,000 PKR, giving an analytical expectation of 40,000 PKR.

## Sequential algorithm

1. Validate the scenario, trial count and batch size; allocate an array of N annual losses.
2. Visit batches in increasing batch-ID order and initialize each batch's random generator from the master seed and batch ID.
3. For each trial in the batch, sample the incident rate, draw the Poisson incident count, and sum the sampled incident losses.
4. Store the annual loss at the trial's global index.
5. After all batches finish, calculate the mean, median, p95 and threshold-exceedance proportion.

With a fixed expected incident count, simulation cost is approximately O(N); sorting for exact quantiles is O(N log N). The loss array and sorted copy use O(N) memory.

## Reproducibility

Batches contain 1,000 trials by default. Each batch uses `mt19937_64` initialized by SplitMix64 mixing of master seed plus batch ID. The batch ID does not depend on thread or rank assignment. The final batch can be shorter. The same seed, batch size and compiler/library environment reproduce indexed loss samples. Changing batch size changes the random sequence. C++ standard-library distribution implementations can differ across platforms; bitwise reproducibility across different toolchains is not promised. Distinct mixed seeds alone do not prove independent random streams.

The median and p95 use linear interpolation at position q*(N-1) in sorted samples. The exceedance probability uses strictly greater than the scenario threshold. P95 is a modeled percentile, not a confidence interval or maximum loss.

## Measured baseline results

| Trials | Repeats | Median simulation (s) | Min (s) | Max (s) | Sample SD (s) | Median full process (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 10,000 | 5 | 0.001638435 | 0.001489631 | 0.001699836 | 0.000084182 | 0.003886883 |
| 100,000 | 5 | 0.015306925 | 0.014919917 | 0.015696833 | 0.000284786 | 0.024630924 |
| 1,000,000 | 5 | 0.145593296 | 0.144491973 | 0.147613039 | 0.001220151 | 0.226185110 |

These medians were recomputed from the 15 raw timing rows and agree with summary.csv. A tenfold increase in trials increased median core time by approximately 9.34x and 9.51x, consistent with approximately linear simulation cost over this range. This is workload growth, not parallel speedup. The smallest case lasts only about 1.6 ms, so overhead and scheduling noise matter. Larger workloads may be useful for later scaling experiments.

Median statistics time was 0.000606013, 0.006987749 and 0.078030359 seconds respectively. Sorting for sample quantiles adds a significant serial cost and is excluded from core simulation time but included in full-process time. Full-process medians include launch, summary and captured output; they are not isolated startup costs.

At 1,000,000 trials, modeled mean annual loss was PKR 155,557.83, p95 was PKR 348,607.04, and the sample proportion exceeding PKR 200,000 was 0.296884. These are outputs under synthetic assumptions, not calibrated forecasts. The same seed was repeated for timing, so identical risk values across repetitions are expected.

The benchmark records source commit `faa1d9bea7aee70dcc8c803225e3de2bec0792ba` with a clean working tree at the initial metadata capture. The recorded source SHA-256 matches the tested sequential.cpp. The stored self_test.txt confirms 11 internal checks. The laptop terminal additionally showed all 9 CLI rejection cases and exported-output checks for three scenarios passing. No OpenMP/MPI performance result is claimed at this phase.

## Screenshots of execution and measurements

![Sequential simulation output and benchmark runs](evidence/phase1_simulation_benchmark.png)

*Figure 2. Example phishing simulation with 10,000 trials, followed by five benchmark repetitions for each of the three problem sizes. The example run at the top is separate from the benchmark repetitions; its timing is not the benchmark median.*

![CSV summary of measured baseline timings](evidence/phase1_timing_summary.png)

*Figure 3. Saved timing summary for 10,000, 100,000 and 1,000,000 trials. The table above presents these measurements in a readable format. Original CSV files are retained in results/phase1_local/.*

## Reproduce laptop measurements

Keep the laptop connected to power, use consistent power settings and close unrelated heavy applications. Run:

```bash
python3 scripts/benchmark_sequential.py --out results/phase1_run2
```

This runs one warm-up per size, followed by five measured repetitions at 10,000, 100,000 and 1,000,000 trials. Inputs, seed and batch size are fixed. Repeating the same seed isolates timing variation rather than estimating uncertainty from independent model runs.

The committed original run is in `results/phase1_local/`; the command above writes a separate `results/phase1_run2/` with:

- `raw_timings.csv`: all repetitions, assumptions and risk summaries.
- `summary.csv`: median, min, max and sample standard deviation of core time.
- `environment.json`: actual runtime environment, source/binary hashes and Git state.
- `self_test.txt`: local correctness-test result.

Existing output directories are not overwritten. For a deliberate second run use `--out results/phase1_local_run2`.

### Timing boundaries

`simulation_seconds` uses C++ `steady_clock` and includes validation within simulate, output allocation, batch RNG setup, simulation and indexed output storage. This is the future matched simulation-and-collection baseline. It excludes summary sorting, file export, terminal output and process launch.

`statistics_seconds` separately measures summary calculation including copy/sort. The Python `process_wall_seconds` measures the complete child process, including startup, simulation, statistics and captured CSV output. It does not measure startup alone. These are elapsed wall-clock times, not CPU-time measurements. Use identical core timing boundaries for future speedup comparisons; report full-process timing separately.

## Refined decomposition and mapping

- **Common unit:** a fixed batch ID with global trial range and reproducible seed. All versions call the same batch algorithm. Work is approximately linear in trials times expected incident count; batch costs can vary.
- **OpenMP:** parallel-for over batches, batch-local generator and nonoverlapping shared output slices. Start with static scheduling; compare dynamic scheduling if imbalance matters. A barrier precedes statistics. No shared RNG or per-event lock is needed.
- **MPI:** distribute batch IDs among ranks, broadcast scenario configuration and gather indexed results at rank 0. For uneven partitions use counts/displacements consistent with each batch's actual length. The batch kernel writes to a local slice; mapping must preserve global trial IDs. Count rank 0 among workers. Coordinated timers and maximum rank time will cover allocation, compute and result collection.
- **Resources:** primary 1/2/4 worker comparisons; 8-worker experiment uses logical processors. Single-laptop MPI tests message passing, not multi-node scalability.
- **Correctness:** reconstruct arrays in batch order and compare against sequential samples; allow documented tolerances for floating-point aggregates. Check no omitted/duplicate batches, including a partial final batch.
- **Bottlenecks:** RNG setup, variable event counts, MPI transfer, root memory, and serial quantile sorting. Separate compute and statistics timing makes these costs visible.

### Concrete batch mapping for the parallel versions

For N trials and batch size B, the number of batches is M = ceil(N/B). Batch b covers global trial indices from b*B to min((b+1)*B, N), excluding the upper endpoint. With B = 1,000, the measured workloads contain 10, 100 and 1,000 batches.

OpenMP will assign these batch IDs to threads and write directly into the corresponding shared-array slices. For the initial MPI version with p ranks, rank r will own the contiguous batch interval [floor(r*M/p), floor((r+1)*M/p)). Each rank will allocate only its local trial range, then rank 0 will gather these ranges in global order using counts and displacements. Ranks with no assigned batches will send zero elements. This mapping handles both uneven batch counts and a shorter final batch.

Phase 2 will implement OpenMP first and compare 1, 2 and 4 threads against the sequential baseline, with 8 threads as an additional logical-processor experiment. The comparison will retain the same inputs, batch IDs and timing boundaries. MPI remains planned for the full parallel suite.

## AI assistance and project work

ChatGPT assisted with drafting the sequential code, test cases, benchmark script and documentation. The code was compiled, checked and benchmarked on the project laptop, and the actual measured outputs are retained. The team is responsible for reviewing and explaining the implementation and results. Phase 0 remains the original scope milestone.
