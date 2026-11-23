# Phase 1 — Sequential baseline

## Status and environment

The sequential C++17 implementation is available on `feature/sequential`. Measurements for submission must be collected on the project laptop; results from a different machine must not be presented as that laptop's results.

The environment selected during setup is **Kali Linux under WSL2**, replacing the proposed Ubuntu environment in Phase 0. The laptop setup screenshots show G++ 16.2.0, Git 2.53.0 and Python 3.14.7. Record runtime-visible CPU/memory and software details with the benchmark script.

## Build and correctness checks

From the repository root:

```bash
mkdir -p build
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/sequential.cpp -o build/sequential
./build/sequential --self-test
python3 tests/test_cli.py
```

The self-test checks deterministic seeds, remainder batches, reversed batch execution order, zero frequency/loss, single-trial behavior, known summary statistics, invalid input, and analytical expected loss. The CLI test checks invalid arguments and recomputes statistics from exported samples for all three scenarios. The analytical test allows six estimated Monte Carlo standard errors; it is not a proof of model calibration.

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

## Reproducibility

Batches contain 1,000 trials by default. Each batch uses `mt19937_64` initialized by SplitMix64 mixing of master seed plus batch ID. The batch ID does not depend on thread or rank assignment. The final batch can be shorter. The same seed, batch size and compiler/library environment reproduce indexed loss samples. Changing batch size changes the random sequence. C++ standard-library distribution implementations can differ across platforms; bitwise reproducibility across different toolchains is not promised. Distinct mixed seeds alone do not prove independent random streams.

The median and p95 use linear interpolation at position q*(N-1) in sorted samples. The exceedance probability uses strictly greater than the scenario threshold. P95 is a modeled percentile, not a confidence interval or maximum loss.

## Collect laptop measurements

Keep the laptop connected to power, use consistent power settings and close unrelated heavy applications. Run:

```bash
python3 scripts/benchmark_sequential.py
```

This runs one warm-up per size, followed by five measured repetitions at 10,000, 100,000 and 1,000,000 trials. Inputs, seed and batch size are fixed. Repeating the same seed isolates timing variation rather than estimating uncertainty from independent model runs.

It writes `results/phase1_local/` containing:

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

## AI assistance and project work

ChatGPT assisted with drafting the sequential code, test cases, benchmark script and documentation. The team will run and review these files, interpret the results and explain the algorithm. No project-laptop benchmark measurements are included by default. Phase 0 remains the original scope milestone.
