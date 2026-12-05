"""Shared launch protocol for the Open MPI laptop experiments."""
import csv
import io
import os
from pathlib import Path
import subprocess
import time

RISK_FIELDS = ['mean_pkr', 'median_pkr', 'p95_pkr', 'probability_exceeding', 'mean_standard_error_pkr']
SETTINGS = [('sequential', 1, 1)] + [('openmp', 1, t) for t in [1, 2, 4, 8]] + [('mpi', r, 1) for r in [1, 2, 4, 8]] + [('hybrid', r, 2) for r in [1, 2, 4]] + [('hybrid', 2, 4)]
WEAK_SETTINGS = [s for s in SETTINGS if s[0] != 'sequential' and s != ('hybrid', 2, 4)]

def environment():
    # Use the same unpinned OS scheduling policy across all modes. Do not
    # inherit a restrictive thread limit or affinity setting unknowingly.
    env = {k: v for k, v in os.environ.items() if not k.startswith(('OMP_', 'GOMP_'))}
    env.update(OMP_DYNAMIC='FALSE', OMP_PROC_BIND='FALSE', OMP_PLACES='cores')
    return env

def command(setting, extra):
    mode, ranks, threads = setting
    cmd = [str(Path('build', mode).resolve()), *extra]
    if mode in ['openmp', 'hybrid']:
        cmd += ['--threads', str(threads)]
    if mode in ['mpi', 'hybrid']:
        cmd = ['mpirun', '--oversubscribe', '--bind-to', 'none', '-np', str(ranks), *cmd]
    return cmd

def execute(setting, n, *, scenario='phishing', batch=1000, seed=42, losses=None):
    extra = ['--trials', str(n), '--scenario', scenario, '--seed', str(seed), '--batch-size', str(batch), '--csv']
    if losses is not None:
        extra += ['--losses', str(losses)]
    started = time.perf_counter()
    run = subprocess.run(command(setting, extra), capture_output=True, text=True, env=environment(), timeout=600)
    elapsed = time.perf_counter()-started
    if run.returncode:
        raise RuntimeError(f'{setting} failed: {run.stderr}\n{run.stdout}')
    rows = list(csv.DictReader(io.StringIO(run.stdout)))
    if len(rows) != 1:
        raise RuntimeError(f'Expected one root output row: {run.stdout}')
    row = rows[0]
    mode, ranks, threads = setting
    if mode == 'openmp' and int(row['actual_threads']) != threads:
        raise RuntimeError('Incorrect OpenMP thread count')
    if mode in ['mpi', 'hybrid'] and (int(row['ranks']), int(row['threads_per_rank']), int(row['total_workers'])) != (ranks, threads, ranks*threads):
        raise RuntimeError('Incorrect MPI/hybrid worker count')
    return dict(mode=mode, ranks=ranks, threads_per_rank=threads, workers=ranks*threads,
                trials=n, scenario=scenario, seed=seed, batch_size=batch,
                **{k: row[k] for k in RISK_FIELDS},
                simulation_seconds=float(row['simulation_seconds']),
                statistics_seconds=float(row['statistics_seconds']), process_wall_seconds=elapsed)

def write_csv(path, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
