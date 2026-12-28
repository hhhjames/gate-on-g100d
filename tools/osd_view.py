"""python osd_view.py OSD.BIN [out.png]: the camera's own display as Gate saved it (see gate_view.inc, view_dump)."""
import sys
from pathlib import Path

from PIL import Image

data = Path(sys.argv[1]).read_bytes()
assert len(data) == 320 * 213, 'not an OSD.BIN'
rgb = b''.join(bytes((40, 60, 90)) if not v else bytes(((v - 1 >> 4) * 255 // 7, (v - 1 >> 2 & 3) * 85, (v - 1 & 3) * 85)) for v in data)
Image.frombytes('RGB', (320, 213), rgb).resize((960, 639), Image.NEAREST).save(sys.argv[2] if len(sys.argv) > 2 else 'OSD.png')
