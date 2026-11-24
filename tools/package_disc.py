"""Archive the exact mixed-mode payload referenced by a built CUE."""
import argparse
from pathlib import Path
import re
import zipfile


def package(cue: Path, archive: Path):
    names = re.findall(r'^FILE "([^"]+)" (?:BINARY|WAVE)$', cue.read_text(encoding='ascii'), re.M)
    if not names or any(Path(n).name != n for n in names) or len(set(names)) != len(names):
        raise ValueError('CUE must contain distinct sibling payloads')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in [cue.name, *names]:
            z.write(cue.parent / name, name)
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f'archive CRC failed: {bad}')
        print(f'{archive}: {len(z.namelist())} entries, {archive.stat().st_size:,} bytes')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cue',type=Path);p.add_argument('archive',type=Path)
    a=p.parse_args();package(a.cue,a.archive)
