"""Collect actual local baseline timings; never substitute another machine's data."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import time

parser=argparse.ArgumentParser()
parser.add_argument('--out',default='results/phase1_local')
parser.add_argument('--repeats',type=int,default=5)
args=parser.parse_args()
if args.repeats<5: parser.error('Use at least five measured repetitions.')
exe=Path('build/sequential').resolve()
if not exe.is_file(): parser.error('Compile build/sequential first; see docs/phase1.md.')
out=Path(args.out)
# Refuse to overwrite an earlier measurement set.
out.mkdir(parents=True,exist_ok=False)
def capture(cmd):
    p=subprocess.run(cmd,capture_output=True,text=True)
    return {'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
metadata={'utc_time':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'platform':platform.platform(),'python':platform.python_version(),
          'visible_logical_cpus':os.cpu_count(),
          'compiler':capture(['g++','--version']), 'cpu':capture(['lscpu']),
          'memory':capture(['free','-h']), 'os_release':Path('/etc/os-release').read_text(),
          'commit':capture(['git','rev-parse','HEAD']),
          'git_status':capture(['git','status','--short']),
          'binary_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
          'source_sha256':hashlib.sha256(Path('src/sequential.cpp').read_bytes()).hexdigest(),
          'protocol':'One warm-up per size; five or more subprocess runs; scenario phishing; seed 42; batch 1000. Core timer includes validation, allocation, generator setup, simulation and indexed storage. Statistics and full process timing are reported separately.'}
(out/'environment.json').write_text(json.dumps(metadata,indent=2))
test=capture([str(exe),'--self-test'])
(out/'self_test.txt').write_text(test['stdout']+test['stderr'])
if test['returncode']: raise SystemExit('Self-test failed. Do not use these results.')
raw=[]; summaries=[]
for n in [10000,100000,1000000]:
    cmd=[str(exe),'--scenario','phishing','--trials',str(n),'--seed','42','--batch-size','1000','--csv']
    subprocess.run(cmd,check=True,capture_output=True,text=True)  # untimed warm-up
    size_rows=[]
    for rep in range(1,args.repeats+1):
        started=time.perf_counter()
        run=subprocess.run(cmd,check=True,capture_output=True,text=True)
        process_seconds=time.perf_counter()-started
        row=next(csv.DictReader(io.StringIO(run.stdout)))
        row.update(repetition=rep,process_wall_seconds=process_seconds)
        size_rows.append(row);raw.append(row)
        print(f'N={n:,} repeat={rep}: simulation={float(row["simulation_seconds"]):.6f}s')
    timing=[float(r['simulation_seconds']) for r in size_rows]
    summaries.append({'trials':n,'repeats':args.repeats,'median_simulation_seconds':statistics.median(timing),
        'min_simulation_seconds':min(timing),'max_simulation_seconds':max(timing),
        'sample_sd_simulation_seconds':statistics.stdev(timing),
        'median_statistics_seconds':statistics.median(float(r['statistics_seconds']) for r in size_rows),
        'median_process_wall_seconds':statistics.median(float(r['process_wall_seconds']) for r in size_rows)})
    with (out/'raw_timings.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(raw[0]));w.writeheader();w.writerows(raw)
with (out/'summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(summaries)
print(f'Saved actual machine results to {out}.')
