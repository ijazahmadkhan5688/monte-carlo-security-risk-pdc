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

## Planned development environment

Ubuntu under WSL2, GCC with C++17 and OpenMP support, and Open MPI. Installation and version information will be recorded when the development environment is configured. These packages are planned rather than claimed as already installed.

## Benchmark conditions

Primary measurements will use 1, 2 and 4 threads/ranks. An additional 8-worker experiment will evaluate logical processors. We will record the CPU/memory resources visible inside WSL2, compiler optimization flags, tool versions and binding settings. Benchmarks will use consistent power settings and avoid unrelated heavy background tasks. Multi-node MPI measurements will be reported only if additional machines are available.
