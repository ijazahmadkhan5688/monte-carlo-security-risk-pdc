"""Compare sequential and OpenMP samples and summaries in the same toolchain."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, help='New CSV file for side-by-side comparisons')
args = parser.parse_args()
seq = str(Path('build/sequential').resolve())
par = str(Path('build/openmp').resolve())
workers = [1, 2, 4, 8]
fields = ['mean_pkr', 'median_pkr', 'p95_pkr', 'probability_exceeding', 'mean_standard_error_pkr']
rows = []

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

for p in workers:
    subprocess.run([par, '--self-test', '--threads', str(p)], check=True)
for bad in [['--threads', '0'], ['--threads', '-1'], ['--threads', '257'],
            ['--threads', '1.5'], ['--threads']]:
    run = subprocess.run([par, *bad], capture_output=True, text=True)
    check(run.returncode != 0 and 'Error:' in run.stderr, f'Invalid option accepted: {bad}')

with tempfile.TemporaryDirectory() as folder:
    a, b = Path(folder)/'seq.csv', Path(folder)/'par.csv'
    # Single trial, partial batch, exact batches, nondefault seed and batch size.
    cases = [(1, 1000, 42), (2501, 1000, 42), (10000, 1000, 42), (2053, 127, 7)]
    for scenario in ['phishing', 'ransomware', 'dos']:
        for n, batch, seed in cases:
            common = ['--scenario', scenario, '--trials', str(n), '--batch-size', str(batch),
                      '--seed', str(seed), '--csv']
            run = subprocess.run([seq, *common, '--losses', str(a)], check=True, capture_output=True, text=True)
            baseline = next(csv.DictReader(io.StringIO(run.stdout)))
            for p in workers:
                run = subprocess.run([par, *common, '--threads', str(p), '--losses', str(b)],
                                     check=True, capture_output=True, text=True)
                parallel = next(csv.DictReader(io.StringIO(run.stdout)))
                check(int(parallel['actual_threads']) == p, 'Actual thread count differs from request')
                check(a.read_bytes() == b.read_bytes(), f'Sample mismatch: {scenario}, N={n}, p={p}')
                row = dict(scenario=scenario, trials=n, batch_size=batch, seed=seed,
                           requested_threads=p, actual_threads=parallel['actual_threads'],
                           samples_identical=True)
                for f in fields:
                    check(baseline[f] == parallel[f], f'Summary mismatch: {f}')
                    row['sequential_'+f] = baseline[f]
                    row['openmp_'+f] = parallel[f]
                rows.append(row)
    print('PASS: 48 sequential/OpenMP comparisons; all exported losses and summaries match exactly.')
    print('PASS: 1, 2, 4, 8 actual threads; 3 scenarios; partial batches; nondefault seed/batch; 5 invalid thread options.')
if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'Saved side-by-side comparisons: {args.out}')
