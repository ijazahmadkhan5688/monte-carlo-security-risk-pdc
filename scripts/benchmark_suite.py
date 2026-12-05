"""Run matched strong/weak scaling experiments; retain actual measurements."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
from suite_common import SETTINGS, WEAK_SETTINGS, RISK_FIELDS, environment, execute, write_csv

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=Path('results/phase3_local'))
parser.add_argument('--strong-sizes', type=int, nargs='+', default=[100000, 1000000, 10000000])
parser.add_argument('--weak-base', type=int, default=100000, help='Trials per worker for weak scaling')
parser.add_argument('--repeats', type=int, default=5)
parser.add_argument('--smoke', action='store_true', help='Development check only: tiny inputs, one repeat, no submission data')
args = parser.parse_args()
if args.smoke:
    args.strong_sizes = [101, 1001, 2001]
    args.weak_base = 10
    args.repeats = 1
elif args.repeats < 5:
    parser.error('Submission experiments need at least five repetitions.')
if len(args.strong_sizes) < 3 or len(set(args.strong_sizes)) != len(args.strong_sizes) or any(n < 1 or n > 10000000 for n in args.strong_sizes):
    parser.error('Provide at least three distinct sizes in 1..10000000.')
if args.weak_base < 1 or args.weak_base*8 > 10000000:
    parser.error('Weak base must be in 1..1250000.')
args.out.mkdir(parents=True, exist_ok=False)
out = args.out
(out/'status.json').write_text(json.dumps({'status': 'incomplete', 'smoke_only': args.smoke}))

def capture(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=environment(), timeout=120)
    return dict(command=cmd, returncode=r.returncode, stdout=r.stdout, stderr=r.stderr)

def logged(cmd, name):
    with (out/name).open('w') as f:
        run = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=environment())
        for line in run.stdout:
            f.write(line)
            print(line, end='', flush=True)
        if run.wait():
            raise RuntimeError(f'{name} failed. This result directory is incomplete.')

logged(['bash', 'scripts/build_phase3.sh'], 'build.txt')
metadata = {
    'utc_time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'platform': platform.platform(), 'python': platform.python_version(),
    'visible_logical_cpus': os.cpu_count(),
    'affinity': sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None,
    'compiler': capture([os.environ.get('CXX', 'g++'), '--version']),
    'mpi_compiler': capture([os.environ.get('MPICXX', 'mpic++'), '--showme']),
    'mpi_version': capture(['mpirun', '--version']), 'cpu': capture(['lscpu']),
    'memory': capture(['free', '-h']), 'git_commit': capture(['git', 'rev-parse', 'HEAD']),
    'git_status': capture(['git', 'status', '--short']),
    'source_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['src', 'scripts', 'tests'] for p in sorted(Path(folder).iterdir()) if p.is_file()},
    'binary_sha256': {mode: hashlib.sha256(Path('build', mode).read_bytes()).hexdigest() for mode in ['sequential', 'openmp', 'mpi', 'hybrid']},
    'openmp_environment': {k: v for k, v in environment().items() if k.startswith(('OMP_', 'GOMP_'))},
    'mpi_launch': 'mpirun --oversubscribe --bind-to none -np R; Open MPI required',
    'compiler_flags': 'C++17 -O2 -Wall -Wextra -Wpedantic; -fopenmp for OpenMP/hybrid',
    'settings': SETTINGS, 'strong_sizes': args.strong_sizes, 'weak_trials_per_worker': args.weak_base,
    'repeats': args.repeats, 'smoke_only': args.smoke,
    'protocol': 'One warm-up process per configuration. Reproducibly shuffled configurations per repetition (seed 2026). Fresh child processes. Core MPI timing is maximum rank duration from after initial barrier through allocation, computation and Gatherv; excludes MPI initialization, initial broadcast, timing reduction and root statistics. Full-process timing includes launcher and finalization. Sequential/OpenMP measure allocation, computation and indexed storage.'
}
(out/'environment.json').write_text(json.dumps(metadata, indent=2))
if not args.smoke:
    logged([sys.executable, 'tests/test_cli.py'], 'sequential_tests.txt')
    logged([sys.executable, 'tests/test_openmp.py', '--out', str(out/'openmp_correctness.csv')], 'openmp_correctness.txt')
    logged([sys.executable, 'tests/test_distributed.py', '--out', str(out/'distributed_correctness.csv')], 'distributed_correctness.txt')

tasks = [('strong', n, s) for n in args.strong_sizes for s in SETTINGS]
weak_sizes = sorted({args.weak_base*r*t for _, r, t in WEAK_SETTINGS})
tasks += [('weak', n, ('sequential', 1, 1)) for n in weak_sizes]
tasks += [('weak', args.weak_base*r*t, (m, r, t)) for m, r, t in WEAK_SETTINGS]
references = {}
# Warm sequential references first, so every timed mode is checked at every N.
for n in sorted({n for _, n, _ in tasks}):
    row = execute(('sequential', 1, 1), n)
    references[n] = [row[k] for k in RISK_FIELDS]
for campaign, n, setting in tasks:
    if setting[0] != 'sequential':
        row = execute(setting, n)
        if [row[k] for k in RISK_FIELDS] != references[n]:
            raise RuntimeError('Warm-up correctness mismatch')
print(f'Warm-ups complete; measuring {len(tasks)} configurations x {args.repeats} repeats.', flush=True)
raw = []
rng = random.Random(2026)
for rep in range(1, args.repeats+1):
    order = tasks.copy()
    rng.shuffle(order)
    for index, (campaign, n, setting) in enumerate(order, 1):
        row = execute(setting, n)
        if [row[k] for k in RISK_FIELDS] != references[n]:
            raise RuntimeError(f'Measured risk summary mismatch: {setting}, N={n}')
        raw.append(dict(campaign=campaign, repetition=rep, **row))
        write_csv(out/'raw_timings.csv', raw)
        print(f'Repeat {rep}/{args.repeats}, configuration {index}/{len(tasks)}: {campaign} {setting} N={n:,}', flush=True)

summaries = []
for campaign, n, (mode, ranks, threads) in tasks:
    group = [r for r in raw if (r['campaign'], r['trials'], r['mode'], r['ranks'], r['threads_per_rank']) == (campaign, n, mode, ranks, threads)]
    times = [r['simulation_seconds'] for r in group]
    summaries.append(dict(campaign=campaign, trials=n, mode=mode, ranks=ranks, threads_per_rank=threads, workers=ranks*threads, repeats=len(group),
        median_seconds=statistics.median(times), min_seconds=min(times), max_seconds=max(times),
        sample_sd_seconds=statistics.stdev(times) if len(times) > 1 else 0,
        median_statistics_seconds=statistics.median(r['statistics_seconds'] for r in group),
        median_process_seconds=statistics.median(r['process_wall_seconds'] for r in group)))
for row in summaries:
    sequential = next(r for r in summaries if r['campaign'] == row['campaign'] and r['trials'] == row['trials'] and r['mode'] == 'sequential')
    row['matched_sequential_seconds'] = sequential['median_seconds']
    row['speedup'] = sequential['median_seconds']/row['median_seconds']
    row['efficiency_percent'] = 100*row['speedup']/row['workers']
    row['full_process_speedup'] = sequential['median_process_seconds']/row['median_process_seconds']
    row['weak_efficiency_percent'] = ''
    row['weak_reference_workers'] = ''
    if row['campaign'] == 'weak' and row['mode'] != 'sequential':
        family = [r for r in summaries if r['campaign'] == 'weak' and r['mode'] == row['mode']]
        reference = min(family, key=lambda r: r['workers'])
        row['weak_reference_workers'] = reference['workers']
        row['weak_efficiency_percent'] = 100*reference['median_seconds']/row['median_seconds']
write_csv(out/'summary.csv', summaries)
lines = ['# Measured Phase 3 scaling results', '',
         'Generated from the original CSV files in this directory. See environment.json for the machine and launch settings. Core MPI/hybrid timing includes collection; full-process timing includes mpirun startup and finalization.', '']
if args.smoke:
    lines += ['**Development smoke run only — not submission measurements.**', '']
for campaign in ['strong', 'weak']:
    lines += [f'## {campaign.capitalize()} scaling', '', '| Trials | Mode | Ranks × threads | Workers | Median core (s) | Core speedup | Efficiency (%) | Full-process speedup | Weak efficiency (%) |', '|---:|---|---|---:|---:|---:|---:|---:|---:|']
    print(f'\n{campaign.upper()} SCALING: N / mode / ranks x threads / core seconds / speedup / efficiency / weak efficiency')
    for r in summaries:
        if r['campaign'] != campaign:
            continue
        weak = '-' if r['weak_efficiency_percent'] == '' else f"{r['weak_efficiency_percent']:.2f}"
        lines.append(f"| {r['trials']:,} | {r['mode']} | {r['ranks']} × {r['threads_per_rank']} | {r['workers']} | {r['median_seconds']:.6f} | {r['speedup']:.3f} | {r['efficiency_percent']:.2f} | {r['full_process_speedup']:.3f} | {weak} |")
        print(f"{r['trials']:>10,} {r['mode']:>10} {r['ranks']}x{r['threads_per_rank']} {r['median_seconds']:.6f}s {r['speedup']:.3f}x {r['efficiency_percent']:.2f}% weak={weak}")
lines += ['', '## Interpretation', '',
    'Strong-scaling speedup compares against the sequential time at the same total N in this session. Efficiency divides by the total workers (ranks × threads), including rank 0. Weak efficiency compares fixed trials per worker against the smallest layout in the same paradigm: OpenMP 1 thread, MPI 1 rank, hybrid 1 rank × 2 threads. The hybrid weak curve therefore starts at 2 workers. Sequential weak rows are same-size correctness/speedup references, not a weak-scaling series.', '']
for n in args.strong_sizes:
    group = [r for r in summaries if r['campaign'] == 'strong' and r['trials'] == n and r['mode'] != 'sequential']
    best = max(group, key=lambda r: r['speedup'])
    lines.append(f"- At N={n:,}, the fastest measured parallel core setting was {best['mode']} {best['ranks']}×{best['threads_per_rank']}, with {best['speedup']:.3f}× speedup and {best['efficiency_percent']:.2f}% efficiency. Its full-process speedup was {best['full_process_speedup']:.3f}×.")
lines += ['', 'Interpret small differences alongside min/max and standard deviations in summary.csv. A ratio above 1× at one worker does not establish a parallel benefit. An efficiency above 100% can reflect variability or execution-path/cache effects. Communication, allocation, synchronization, rank startup, serial sorting and OS scheduling may influence these results, but their individual causes are not isolated here. Single-laptop MPI does not demonstrate multi-node network scalability. Do not compare these ratios against timings collected in older phases.', '', 'Add original screenshots of the completed tests and result tables to the final report.']
(out/'measured_results.md').write_text('\n'.join(lines)+'\n')
(out/'status.json').write_text(json.dumps({'status': 'complete', 'smoke_only': args.smoke, 'timing_rows': len(raw), 'summary_rows': len(summaries)}))
print(f'\nSaved results to {out}. Keep all CSV files, logs, metadata and screenshots.')
