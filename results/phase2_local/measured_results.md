# Phase 2 measured results

Generated from raw measurements on the machine described in environment.json. Speedup uses the sequential baseline measured in this run. Efficiency is speedup divided by actual threads, expressed as a percentage.

| Trials | Mode | Threads | Median simulation (s) | Speedup | Efficiency (%) | Full-process speedup |
|---:|---|---:|---:|---:|---:|---:|
| 10,000 | sequential | 1 | 0.003522700 | 1.000 | 100.00 | 1.000 |
| 10,000 | openmp | 1 | 0.003903500 | 0.902 | 90.24 | 0.875 |
| 10,000 | openmp | 2 | 0.002492600 | 1.413 | 70.66 | 0.917 |
| 10,000 | openmp | 4 | 0.002142400 | 1.644 | 41.11 | 1.147 |
| 10,000 | openmp | 8 | 0.010420999 | 0.338 | 4.23 | 0.633 |
| 100,000 | sequential | 1 | 0.032635196 | 1.000 | 100.00 | 1.000 |
| 100,000 | openmp | 1 | 0.036374095 | 0.897 | 89.72 | 0.892 |
| 100,000 | openmp | 2 | 0.021406297 | 1.525 | 76.23 | 1.173 |
| 100,000 | openmp | 4 | 0.014915698 | 2.188 | 54.70 | 1.374 |
| 100,000 | openmp | 8 | 0.013662798 | 2.389 | 29.86 | 1.335 |
| 1,000,000 | sequential | 1 | 0.439052381 | 1.000 | 100.00 | 1.000 |
| 1,000,000 | openmp | 1 | 0.370978999 | 1.183 | 118.35 | 1.178 |
| 1,000,000 | openmp | 2 | 0.255072689 | 1.721 | 86.06 | 1.358 |
| 1,000,000 | openmp | 4 | 0.164090593 | 2.676 | 66.89 | 1.830 |
| 1,000,000 | openmp | 8 | 0.135212300 | 3.247 | 40.59 | 2.048 |
| 10,000,000 | sequential | 1 | 2.516773446 | 1.000 | 100.00 | 1.000 |
| 10,000,000 | openmp | 1 | 2.908667574 | 0.865 | 86.53 | 0.970 |
| 10,000,000 | openmp | 2 | 1.639513339 | 1.535 | 76.75 | 1.330 |
| 10,000,000 | openmp | 4 | 1.256450907 | 2.003 | 50.08 | 1.560 |
| 10,000,000 | openmp | 8 | 0.874564778 | 2.878 | 35.97 | 1.838 |

## Observed versus ideal behavior

- N=10,000: the fastest measured OpenMP setting used 4 threads (1.644x speedup). At 4 threads, speedup was 1.644x versus the ideal 4x (41.11% efficiency). At 8 threads, speedup was 0.338x. These are observed values, not assumed improvements.
- N=100,000: the fastest measured OpenMP setting used 8 threads (2.389x speedup). At 4 threads, speedup was 2.188x versus the ideal 4x (54.70% efficiency). At 8 threads, speedup was 2.389x. These are observed values, not assumed improvements.
- N=1,000,000: the fastest measured OpenMP setting used 8 threads (3.247x speedup). At 4 threads, speedup was 2.676x versus the ideal 4x (66.89% efficiency). At 8 threads, speedup was 3.247x. These are observed values, not assumed improvements.
- N=10,000,000: the fastest measured OpenMP setting used 8 threads (2.878x speedup). At 4 threads, speedup was 2.003x versus the ideal 4x (50.08% efficiency). At 8 threads, speedup was 2.878x. These are observed values, not assumed improvements.

Ideal linear speedup assumes no overhead and equal independent workers. Team creation, scheduling, allocation, load imbalance and hardware resource sharing can affect these measurements; the experiment does not isolate their individual costs. On the project laptop, 8 logical processors share 4 physical cores, so 8x is only a theoretical reference. Serial sorting is outside the core simulation timer but inside full-process timing. Short workloads are especially sensitive to overhead and noise.

All benchmark summary values matched the sequential run exactly. The separate correctness.csv records 48 comparisons of complete exported loss arrays and summary statistics. See correctness.txt and the report screenshots for execution evidence.
