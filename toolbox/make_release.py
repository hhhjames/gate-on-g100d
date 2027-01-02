"""Puts the toolbox and a small Python into one folder that starts with a double click (Windows).

    python make_release.py <folder> [--name "Gate Toolbox"]

Nothing is downloaded: Python, numpy, pyusb and libusb-package are copied from the Python that runs this script, and the
launcher is built with the C# compiler of Windows. Your own files (toolbox/data, MYLUTS.BIN) and the 100 MB updater
containers are never included.
"""
import argparse
import importlib.util
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
sys.path[:0] = [str(HERE)]
import gate_toolbox as toolbox  # noqa: E402

LEAVE = {'__pycache__', 'test', 'tests', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'site-packages', 'lib2to3', 'distutils', 'venv', 'pydoc_data', 'sqlite3', 'f2py', 'doc'}
DLLS = ('_ctypes', '_socket', 'select', 'unicodedata', '_bz2', '_lzma', '_decimal', '_queue', '_overlapped', '_asyncio', '_multiprocessing', '_uuid', '_elementtree', 'pyexpat')


def tree(src, dst, skip=lambda p: False):
    for p in sorted(src.rglob('*')):
        r = p.relative_to(src)
        if p.is_file() and not LEAVE & set(r.parts[:-1]) and p.suffix not in ('.pyc', '.pyi', '.lib', '.a') and not skip(r):
            (dst / r).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst / r)


def runtime(out):
    base, v = Path(sys.base_prefix), f'python{sys.version_info.major}{sys.version_info.minor}'
    out.mkdir(parents=True)
    for n in ('python.exe', 'pythonw.exe', 'python3.dll', f'{v}.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'):
        shutil.copyfile(base / n, out / n)
    for n in DLLS:
        shutil.copyfile(base / 'DLLs' / f'{n}.pyd', out / f'{n}.pyd')
    shutil.copyfile(next((base / 'DLLs').glob('libffi-*.dll')), out / next((base / 'DLLs').glob('libffi-*.dll')).name)
    lib = base / 'Lib'
    with zipfile.ZipFile(out / f'{v}.zip', 'w', zipfile.ZIP_DEFLATED) as z, tempfile.TemporaryDirectory() as tmp:
        for p in sorted(lib.rglob('*.py')):
            r = p.relative_to(lib)
            if not LEAVE & set(r.parts[:-1]) and p.stem not in ('turtle',):
                py_compile.compile(str(p), str(Path(tmp) / 'x.pyc'), dfile=r.as_posix(), doraise=True, optimize=0)
                z.write(Path(tmp) / 'x.pyc', r.with_suffix('.pyc').as_posix())
    for name in ('numpy', 'usb', 'libusb_package', 'importlib_resources'):
        src = Path(importlib.util.find_spec(name).origin).parent
        tree(src, out / 'site-packages' / name)
        for extra in src.parent.glob(f'{name}.libs'):
            tree(extra, out / 'site-packages' / extra.name)
    # the only places this Python looks in: nothing that is installed on the computer gets in its way
    (out / f'{v}._pth').write_text(f'{v}.zip\n.\nsite-packages\n..\\app\\toolbox\n..\\app\\tools\n..\\app\\port\\installer\n', 'ascii')


def licences(out):
    out.mkdir(parents=True)
    shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', out / 'Python.txt')
    for name in ('numpy', 'pyusb', 'libusb_package', 'importlib_resources'):
        site = Path(importlib.util.find_spec('numpy').origin).parents[1]
        found = sorted(p for d in site.glob(f'{name}-*.dist-info') for p in d.rglob('*') if p.is_file() and any(w in p.name.upper() for w in ('LICENSE', 'LICENCE', 'COPYING', 'NOTICE')))
        if not found:
            sys.exit(f'no licence found for {name}')
        more = 'libusb-1.0.dll in this package is libusb, LGPL 2.1 or later, https://libusb.info, unchanged.\n\n' if name == 'libusb_package' else ''
        (out / f'{name}.txt').write_text(more + '\n\n'.join(f'==== {p.name}\n\n{p.read_text("utf8", "replace")}' for p in found), 'utf8')
    for src, name in ((HERE / 'web' / 'gate_ui-OFL.txt', 'GlowSans-OFL.txt'), (HERE / 'films' / 'README.md', 'gate-films.md'), (TOP / 'tools' / 'shutter' / 'CREDITS.md', 'shutter-sounds.md'), (TOP / 'LICENSE', 'Gate-LICENSE.txt'),
                      (TOP / 'port' / 'LICENSE', 'Gate-LICENSE.txt'), (TOP / 'THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.md'), (TOP / 'port' / 'THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.md'),
                      (TOP / 'core' / 'LICENSE', 'NOVA-LICENSE.txt'),
                      (TOP / 'port' / 'developer' / 'licenses' / 'GateSkin-Fonts-OFL.txt', 'GateSkin-Fonts-OFL.txt')):
        if src.is_file():
            shutil.copyfile(src, out / name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', type=Path)
    ap.add_argument('--name', default='Gate Toolbox')
    a = ap.parse_args()
    out = a.folder.resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f'{out} is not empty')
    app = out / 'app'
    tree(HERE, app / 'toolbox', lambda r: r.parts[0] in ('data', 'data-test', 'firmware', 'make_release.py', 'make_icon.py', 'make_screen.py', 'launcher.cs', 'requirements.txt', 'README.md', 'icon.ico') or r.name == 'make_tables.py' or r.suffix == '.bat')
    for n in ('make_luts.py', 'lut_fit.py', 'lut_tone.py', 'lut_box.py', 'photo_stats.npz', 'english.py', 'make_sound.py'):
        (app / 'tools').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TOP / 'tools' / n, app / 'tools' / n)
    tree(TOP / 'tools' / 'shutter', app / 'tools' / 'shutter')
    tree(toolbox.INSTALLER, app / 'port' / 'installer', lambda r: r.parts[0] == 'flash_assets')
    fw = app / 'toolbox' / 'firmware'
    for words, to in (('zh', fw), ('en', fw / 'en')):           # the English edition: what differs is there twice
        to.mkdir()
        toolbox.words = lambda words=words: words
        shutil.copyfile(toolbox.firmware() / 'G100DLDR.BIN', to / 'G100DLDR.BIN')
        shutil.copyfile(toolbox.default_myluts(), to / 'MYLUTS.BIN')
    for n in toolbox.card.ALONG:
        shutil.copyfile(toolbox.bundled(n), fw / n)
    runtime(out / 'runtime')
    licences(out / 'licenses')
    shutil.copyfile(HERE / 'README.md', out / 'README.md')
    csc = Path(os.environ['WINDIR']) / 'Microsoft.NET' / 'Framework64' / 'v4.0.30319' / 'csc.exe'
    subprocess.run([str(csc), '/nologo', '/target:winexe', '/optimize', f'/win32icon:{HERE / "icon.ico"}', '/r:System.Windows.Forms.dll', f'/out:{out / (a.name + ".exe")}', str(HERE / 'launcher.cs')], check=True)
    # does it stand on its own? Without the environment of this computer's Python
    check = 'import gate_toolbox as t, english, sounds, luts, packs, make_luts, lut_box, usb.core, libusb_package, service, g100d_installer, sys; assert libusb_package.get_libusb1_backend(); ' \
            'assert len(t.sound_list()["items"]) == 4 and len(t.sound_list()["more"]) == 6; assert t.lut_list()["films"] and t.lut_list()["world"] and len(packs.licences(t.TOP)) == 5; ' \
            'assert [(t.remember(words=w), t.firmware().name, t.default_myluts().parent.name)[1:] for w in ("en", "zh")] == [("en", "en"), ("firmware", "firmware")]; bad = [m.__file__ for m in list(sys.modules.values()) if getattr(m, "__file__", None) and not m.__file__.lower().startswith(sys.argv[1].lower())]; assert not bad, bad'
    with tempfile.TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'GATE_'))}
        subprocess.run([str(out / 'runtime' / 'python.exe'), '-B', '-c', check, str(out)], check=True, env={**env, 'GATE_DATA': tmp}, cwd=tmp)
    n = [p.stat().st_size for p in out.rglob('*') if p.is_file()]
    print(f'{out}: {len(n)} files, {sum(n) / 1e6:.0f} MB, {toolbox.card.version_of(fw / "G100DLDR.BIN")["name"]}')


if __name__ == '__main__':
    main()
