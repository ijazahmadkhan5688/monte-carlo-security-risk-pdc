"""CLI checks. Run from the repository root after compiling."""
import csv
import io
import math
from pathlib import Path
import subprocess
import tempfile

exe = str(Path('build/sequential').resolve())
subprocess.run([exe, '--self-test'], check=True)
for args in [ ['--trials','0'], ['--trials','-1'], ['--trials','1.5'],
              ['--trials','10000001'], ['--trials','18446744073709551616'],
              ['--batch-size','0'], ['--scenario','unknown'], ['--trials'], ['--unknown','1'] ]:
    run = subprocess.run([exe, *args], capture_output=True, text=True)
    assert run.returncode != 0, args
    assert 'Error:' in run.stderr, args
with tempfile.TemporaryDirectory() as folder:
    losses = Path(folder)/'losses.csv'
    for scenario in ['phishing','ransomware','dos']:
        run = subprocess.run([exe,'--scenario',scenario,'--trials','2501',
                              '--csv','--losses',str(losses)], check=True, capture_output=True, text=True)
        rows=list(csv.DictReader(io.StringIO(run.stdout)))
        assert len(rows)==1
        row=rows[0]
        samples=list(csv.DictReader(io.StringIO(losses.read_text())))
        assert len(samples)==2501
        assert [int(x['trial']) for x in samples]==list(range(2501))
        values=[float(x['annual_loss_pkr']) for x in samples]
        assert all(math.isfinite(x) and x>=0 for x in values)
        assert math.isclose(float(row['mean_pkr']),sum(values)/len(values),rel_tol=1e-12)
        empirical=sum(x>float(row['threshold_pkr']) for x in values)/len(values)
        assert float(row['probability_exceeding'])==empirical
print('PASS: 9 invalid CLI cases and exported samples for all 3 scenarios.')
