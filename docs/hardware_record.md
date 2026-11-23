# Hardware and software environment

Recorded from the project computer on 22 November 2026.

| Component | Specification |
|---|---|
| CPU | Intel Core i7-8550U |
| Physical cores | 4 |
| Logical processors | 8 |
| Installed memory | 16 GB RAM |
| Architecture | x64, 64-bit operating system |
| Host OS | Windows 11 Pro |
| Windows version | 26H2 |
| OS build | 26300.9974 |
| Virtualization | Enabled |

## Phase 1 execution environment — 23 November 2026

- Kali GNU/Linux 2026.2 under WSL2 (selected instead of the initially proposed Ubuntu).
- G++ 16.2.0; C++17 with `-O2 -Wall -Wextra -Wpedantic`.
- Python 3.14.7; Git 2.53.0 reported during setup.
- WSL-visible resources: 8 logical CPUs and 7.7 GiB memory; host installed RAM remains 16 GB.
- Kernel and detailed measurements: ../results/phase1_local/environment.json.
- MPI installation and parallel execution are planned for later phases.

## Benchmark conditions

Primary measurements will use 1, 2 and 4 threads/ranks. An additional 8-worker experiment will evaluate logical processors. We will record the CPU/memory resources visible inside WSL2, compiler optimization flags, tool versions and binding settings. Benchmarks will use consistent power settings and avoid unrelated heavy background tasks. Multi-node MPI measurements will be reported only if additional machines are available.
