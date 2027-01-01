"""Works out the tables of gate-films.zip (29) and world-luts.zip (112) beforehand (tables/*.tab), so that packing takes no time.
Run it again when tools/lut_fit.py or either archive has changed; tests/test_toolbox.py notices when it was forgotten."""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
shutil.rmtree(HERE / 'tables', ignore_errors=True)
for arc in ('gate-films.zip', 'world-luts.zip'):
    zp = HERE / arc
    if not zp.is_file():
        continue
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(zp).extractall(tmp)
        subprocess.run([sys.executable, '-B', str(HERE.parents[1] / 'tools' / 'make_luts.py'), tmp, '-o', str(Path(tmp) / 'MYLUTS.BIN'), '--no-hi17', '--cache', str(HERE / 'tables')], check=True)
