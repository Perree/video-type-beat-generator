"""Arma los loops de lowseason desde los clips locales y sube a Dropbox los que falten."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import lowseason_loop
from scripts.wyrescapes_bank import dropbox_client


def main():
    profile = json.loads((ROOT / 'config/lowseason.json').read_text(encoding='utf-8'))
    loops = json.loads((ROOT / 'config/lowseason_loops.json').read_text(encoding='utf-8'))
    dbx = dropbox_client({})
    present = {e.name for e in dbx.files_list_folder(profile['backgrounds_path']).entries}
    for name, shots in loops.items():
        if f'{name}.mp4' in present:
            continue
        with TemporaryDirectory() as tmp:
            built = lowseason_loop.build(shots, ROOT / 'contenido/afro-rnb-b/clips',
                                         Path(tmp) / f'{name}.mp4')
            target = f'{profile["backgrounds_path"]}/{name}.mp4'
            # Sin sobrescribir: un loop ya subido no cambia (para otro, usar otro nombre).
            dbx.files_upload(built.read_bytes(), target, strict_conflict=True)
            print(f'subido: {target} ({built.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
