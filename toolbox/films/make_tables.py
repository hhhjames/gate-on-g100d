"""Works out the tables of gate-films.zip and world-luts.zip beforehand (tables/*.tab, two for a LUT), so that packing takes no time.
Run it again when tools/lut_fit.py or either archive has changed; tests/test_toolbox.py notices when it was forgotten. Tables that are
still right are kept, the others are deleted; with --fresh every one is worked out again."""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLES = HERE / 'tables'
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import make_luts  # noqa: E402

if '--fresh' in sys.argv:
    shutil.rmtree(TABLES, ignore_errors=True)
kept, used = make_luts.Kept(TABLES), set()
for arc in ('gate-films.zip', 'world-luts.zip'):
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(HERE / arc).extractall(tmp)
        subprocess.run([sys.executable, '-B', make_luts.__file__, tmp, '-o', str(Path(tmp) / 'MYLUTS.BIN'), '--no-hi17', '--cache', str(TABLES)], check=True)
        for p in Path(tmp).rglob('*.cube'):
            used |= {kept.place(p, (base,)) for base in make_luts.variants('709')}
for p in TABLES.glob('*.tab'):
    if p not in used:
        p.unlink()
print(f'{len(used)} tables')
