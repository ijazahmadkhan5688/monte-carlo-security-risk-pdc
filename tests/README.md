# Correctness checks

After compiling build/sequential, run `python3 tests/test_cli.py` from the repository root. It runs 11 internal checks, 9 invalid CLI cases, and exported-output checks for all three scenarios.

The project laptop passed these checks. The benchmark's internal test log is stored in ../results/phase1_local/self_test.txt. Sequential/parallel comparisons will be added when parallel implementations exist.
