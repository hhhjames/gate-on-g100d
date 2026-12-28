"""Works out the tables of the films in gate-films.zip beforehand (tables/*.tab), so that packing them takes no time.
Run it again when tools/lut_fit.py or the archive has changed; tests/test_toolbox.py notices when it was forgotten."""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    zipfile.ZipFile(HERE / 'gate-films.zip').extractall(tmp)
    shutil.rmtree(HERE / 'tables', ignore_errors=True)
    subprocess.run([sys.executable, '-B', str(HERE.parents[1] / 'tools' / 'make_luts.py'), tmp, '-o', str(Path(tmp) / 'MYLUTS.BIN'), '--no-hi17', '--cache', str(HERE / 'tables')], check=True)
