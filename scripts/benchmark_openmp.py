"""Build, validate and measure both implementations on the current machine."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=Path('results/phase2_local'))
parser.add_argument('--sizes', type=int, nargs='+', default=[10000, 100000, 1000000, 10000000])
parser.add_argument('--repeats', type=int, default=5)
args = parser.parse_args()
if args.repeats < 5 or len(set(args.sizes)) < 3 or any(n < 1 or n > 10000000 for n in args.sizes):
    parser.error('Use at least five repeats and at least three distinct sizes in 1..10000000.')
args.out.mkdir(parents=True, exist_ok=False)
out = args.out
env = dict(os.environ, OMP_DYNAMIC='FALSE', OMP_PROC_BIND='close', OMP_PLACES='cores')

def capture(command):
    run = subprocess.run(command, capture_output=True, text=True, env=env)
    return dict(command=command, returncode=run.returncode, stdout=run.stdout, stderr=run.stderr)

def logged(command, name):
    r = capture(command)
    (out/name).write_text(r['stdout']+r['stderr'])
    print(r['stdout'], end='', flush=True)
    if r['returncode']:
        raise RuntimeError(f'{name} failed; inspect {out/name}. This run is incomplete.')

def write_csv(name, rows):
    with (out/name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

(out/'status.json').write_text(json.dumps({'status': 'incomplete'}))
logged(['bash', 'scripts/build_phase2.sh'], 'build.txt')
logged([sys.executable, 'tests/test_cli.py'], 'sequential_tests.txt')
logged([sys.executable, 'tests/test_openmp.py', '--out', str(out/'correctness.csv')], 'correctness.txt')
sources = sorted(Path('src').glob('*'))
sources += [Path('scripts/build_phase2.sh'), Path(__file__), Path('tests/test_cli.py'), Path('tests/test_openmp.py')]
metadata = {
    'utc_time': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'platform': platform.platform(), 'python': platform.python_version(),
    'visible_logical_cpus': os.cpu_count(),
    'cpu_affinity': sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None,
    'compiler': capture([os.environ.get('CXX', 'g++'), '--version']),
    'cpu': capture(['lscpu']), 'memory': capture(['free', '-h']),
    'openmp_runtime': capture(['ldd', 'build/openmp']),
    'git_commit': capture(['git', 'rev-parse', 'HEAD']),
    'git_status': capture(['git', 'status', '--short']),
    'source_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources if p.is_file()},
    'binary_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in map(Path, ['build/sequential', 'build/openmp'])},
    'compiler_flags': '-std=c++17 -O2 -Wall -Wextra -Wpedantic; OpenMP additionally -fopenmp',
    'openmp_environment': {k: v for k, v in env.items() if k.startswith(('OMP_', 'GOMP_'))},
    'sizes': args.sizes, 'threads': [1, 2, 4, 8], 'repeats': args.repeats,
    'protocol': 'One warm-up process per size/mode/thread setting. Each repetition randomizes setting order with seed 2026. Fresh child processes include OpenMP team creation in core timing. Fixed scenario phishing, seed 42, batch 1000. Sequential baseline measured in this session. Statistics and full-process timers are separate.'
}
(out/'environment.json').write_text(json.dumps(metadata, indent=2))
settings = [('sequential', 1), ('openmp', 1), ('openmp', 2), ('openmp', 4), ('openmp', 8)]
reference = {}
raw = []
rng = random.Random(2026)
risk_fields = ['mean_pkr', 'median_pkr', 'p95_pkr', 'probability_exceeding', 'mean_standard_error_pkr']

def run_one(mode, p, n):
    cmd = [f'./build/{mode}', '--scenario', 'phishing', '--trials', str(n), '--seed', '42', '--batch-size', '1000', '--csv']
    if mode == 'openmp':
        cmd += ['--threads', str(p)]
    started = time.perf_counter()
    run = subprocess.run(cmd, check=True, capture_output=True, text=True, env=env)
    elapsed = time.perf_counter()-started
    parsed = list(csv.DictReader(io.StringIO(run.stdout)))
    if len(parsed) != 1:
        raise RuntimeError('Unexpected simulator CSV output')
    row = parsed[0]
    actual = int(row.get('actual_threads', 1))
    if actual != p:
        raise RuntimeError(f'Requested {p} threads, got {actual}; do not report misleading speedup.')
    risk = [row[f] for f in risk_fields]
    if mode == 'sequential':
        reference[n] = risk
    elif risk != reference[n]:
        raise RuntimeError(f'Benchmark correctness mismatch at N={n}, threads={p}')
    return dict(mode=mode, requested_threads=p, actual_threads=actual,
                **{k: v for k, v in row.items() if k not in ['requested_threads', 'actual_threads']},
                process_wall_seconds=elapsed)

for n in args.sizes:
    for mode, p in settings:
        run_one(mode, p, n)
    for rep in range(1, args.repeats+1):
        order = settings.copy()
        rng.shuffle(order)
        for mode, p in order:
            row = run_one(mode, p, n)
            row['repetition'] = rep
            raw.append(row)
        write_csv('raw_timings.csv', raw)
        print(f'N={n:,}: repetition {rep}/{args.repeats} complete', flush=True)

summaries = []
for n in args.sizes:
    def values(mode, p, field):
        return [float(r[field]) for r in raw if int(r['trials']) == n and r['mode'] == mode and r['actual_threads'] == p]
    baseline = statistics.median(values('sequential', 1, 'simulation_seconds'))
    baseline_full = statistics.median(values('sequential', 1, 'process_wall_seconds'))
    for mode, p in settings:
        times = values(mode, p, 'simulation_seconds')
        median = statistics.median(times)
        full = statistics.median(values(mode, p, 'process_wall_seconds'))
        summaries.append(dict(trials=n, mode=mode, threads=p, repeats=args.repeats,
            median_simulation_seconds=median, min_simulation_seconds=min(times),
            max_simulation_seconds=max(times), sample_sd_simulation_seconds=statistics.stdev(times),
            median_statistics_seconds=statistics.median(values(mode, p, 'statistics_seconds')),
            median_process_wall_seconds=full, sequential_median_seconds=baseline,
            speedup=baseline/median, efficiency_percent=100*baseline/median/p,
            full_process_speedup=baseline_full/full))
write_csv('summary.csv', summaries)
lines = ['# Phase 2 measured results', '',
         'Generated from raw measurements on the machine described in environment.json. Speedup uses the sequential baseline measured in this run. Efficiency is speedup divided by actual threads, expressed as a percentage.', '',
         '| Trials | Mode | Threads | Median simulation (s) | Speedup | Efficiency (%) | Full-process speedup |',
         '|---:|---|---:|---:|---:|---:|---:|']
print('\nTrials       Mode        Threads  Median(s)   Speedup  Efficiency')
for r in summaries:
    lines.append(f"| {r['trials']:,} | {r['mode']} | {r['threads']} | {r['median_simulation_seconds']:.9f} | {r['speedup']:.3f} | {r['efficiency_percent']:.2f} | {r['full_process_speedup']:.3f} |")
    print(f"{r['trials']:10,d}   {r['mode']:10s}  {r['threads']:2d}     {r['median_simulation_seconds']:.6f}    {r['speedup']:.3f}x   {r['efficiency_percent']:.2f}%")
lines += ['', '## Observed versus ideal behavior', '']
for n in args.sizes:
    group = [r for r in summaries if r['trials'] == n and r['mode'] == 'openmp']
    best = max(group, key=lambda r: r['speedup'])
    four = next(r for r in group if r['threads'] == 4)
    eight = next(r for r in group if r['threads'] == 8)
    lines.append(f"- N={n:,}: the fastest measured OpenMP setting used {best['threads']} threads ({best['speedup']:.3f}x speedup). At 4 threads, speedup was {four['speedup']:.3f}x versus the ideal 4x ({four['efficiency_percent']:.2f}% efficiency). At 8 threads, speedup was {eight['speedup']:.3f}x. These are observed values, not assumed improvements.")
lines += ['', 'Ideal linear speedup assumes no overhead and equal independent workers. Team creation, scheduling, allocation, load imbalance and hardware resource sharing can affect these measurements; the experiment does not isolate their individual costs. On the project laptop, 8 logical processors share 4 physical cores, so 8x is only a theoretical reference. Serial sorting is outside the core simulation timer but inside full-process timing. Short workloads are especially sensitive to overhead and noise.', '',
          'All benchmark summary values matched the sequential run exactly. The separate correctness.csv records 48 comparisons of complete exported loss arrays and summary statistics. See correctness.txt and the report screenshots for execution evidence.']
(out/'measured_results.md').write_text('\n'.join(lines)+'\n')
(out/'status.json').write_text(json.dumps({'status': 'complete', 'timing_rows': len(raw), 'summary_rows': len(summaries)}))
print(f'\nSaved actual machine results to {out}.')
print('Capture screenshots of the test PASS lines and the final timing/speedup table.')
