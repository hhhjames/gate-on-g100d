"""python run.py [target ...] [-k word]: every test_* in test_*.py on every target."""
import importlib
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
args = sys.argv[1:]
word = args.pop(args.index('-k') + 1) if '-k' in args else ''
targets = [a for a in args if a != '-k'] or ['standard', 'cache16']
bad = 0
for file in sorted(Path(__file__).resolve().parent.glob('test_*.py')):
    mod = importlib.import_module(file.stem)
    for name, test in [(n, f) for n, f in vars(mod).items() if n.startswith('test_') and word in n]:
        for target in [t for t in targets if t in getattr(mod, 'TARGETS', targets)]:
            t = time.time()
            try:
                test(target)
                print(f'PASS {target:9} {name} ({time.time() - t:.1f}s)', flush=True)
            except Exception as err:
                bad += 1
                last = traceback.extract_tb(err.__traceback__)[-1]
                print(f'FAIL {target:9} {name}: {type(err).__name__} {str(err)[:200]} [{last.name}:{last.lineno}]', flush=True)
sys.exit(bool(bad))
