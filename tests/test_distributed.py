"""Verify all distributed loss samples against the sequential baseline."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from suite_common import SETTINGS, RISK_FIELDS, command, environment, execute, write_csv

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path)
args = parser.parse_args()
if args.out and args.out.exists():
    parser.error('Choose a new output CSV path.')
settings = [s for s in SETTINGS if s[0] in ['mpi', 'hybrid']]
for setting in settings:
    run = subprocess.run(command(setting, ['--self-test']), capture_output=True, text=True, env=environment(), timeout=120)
    if run.returncode:
        raise RuntimeError(run.stderr+run.stdout)
    print(run.stdout, end='', flush=True)
rows = []
with tempfile.TemporaryDirectory() as folder:
    a, b = Path(folder)/'seq.csv', Path(folder)/'distributed.csv'
    for scenario in ['phishing', 'ransomware', 'dos']:
        for n, batch, seed in [(1, 1000, 42), (2501, 1000, 42), (10000, 1000, 42), (2053, 127, 7)]:
            baseline = execute(('sequential', 1, 1), n, scenario=scenario, batch=batch, seed=seed, losses=a)
            for setting in settings:
                result = execute(setting, n, scenario=scenario, batch=batch, seed=seed, losses=b)
                if a.read_bytes() != b.read_bytes():
                    raise RuntimeError(f'Indexed loss samples differ: {setting}, {scenario}, N={n}')
                row = {k: result[k] for k in ['mode', 'ranks', 'threads_per_rank', 'workers', 'trials', 'scenario', 'seed', 'batch_size']}
                row['samples_identical'] = True
                for k in RISK_FIELDS:
                    if baseline[k] != result[k]:
                        raise RuntimeError(f'Summary mismatch: {k}')
                    row['sequential_'+k], row['parallel_'+k] = baseline[k], result[k]
                rows.append(row)
            print(f'PASS: all MPI/hybrid layouts, scenario={scenario}, trials={n}, batch={batch}', flush=True)
    for setting in [('mpi', 2, 1), ('hybrid', 2, 2)]:
        for bad in [['--trials', '0'], ['--trials', '-1'], ['--trials', '10000001'], ['--batch-size', '0'], ['--scenario', 'unknown'], ['--trials'], ['--bad', '1']]:
            run = subprocess.run(command(setting, bad), capture_output=True, text=True, env=environment(), timeout=30)
            if run.returncode == 0 or 'Error:' not in run.stderr:
                raise RuntimeError(f'Invalid arguments did not fail cleanly: {setting}, {bad}')
    # A root-only export failure must abort all ranks rather than hang.
    run = subprocess.run(command(('mpi', 2, 1), ['--trials', '1', '--losses', str(Path(folder)/'missing'/'out.csv')]), capture_output=True, text=True, env=environment(), timeout=30)
    if run.returncode == 0:
        raise RuntimeError('Unwritable export was accepted')
print(f'PASS: {len(rows)} exact MPI/hybrid comparisons, 14 invalid CLI cases, and root export failure.')
print('PASS: empty ranks, partial batches, multiple seeds, zero-rate/zero-loss and actual worker counts.')
if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.out, rows)
    print(f'Saved side-by-side evidence: {args.out}')
