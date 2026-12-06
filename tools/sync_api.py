#!/usr/bin/env python3
"""Check the bundled API, or explicitly copy the canonical source to it."""
import argparse
from datetime import datetime
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src/dimplex_modbus'
DST = ROOT / 'custom_components/dimplex_modbus/api'


def files(path):
    if not (path / '__init__.py').is_file():
        raise ValueError(f'Not an API package: {path}')
    return {p.relative_to(path): p for p in path.rglob('*.py') if '__pycache__' not in p.parts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Back up and copy source files to bundled API')
    args = parser.parse_args()
    src, dst = files(SRC), files(DST)
    extra = sorted(dst.keys() - src.keys())
    different = sorted(p for p in src if p not in dst or src[p].read_bytes() != dst[p].read_bytes())
    for p in extra:
        print(f'Only in bundled API: {p}')
    for p in different:
        print(f'Different or missing in bundled API: {p}')
    if extra:
        raise SystemExit('Resolve extra bundled files manually; nothing changed.')
    if not different:
        print('API copies match.')
        return
    if not args.apply:
        raise SystemExit('API copies differ; review before using --apply. Nothing changed.')
    backup = ROOT / 'backup' / f'api-sync-{datetime.now():%Y%m%d-%H%M%S-%f}'
    shutil.copytree(DST, backup, ignore=shutil.ignore_patterns('__pycache__'))
    for p in different:
        target = DST / p
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src[p], target)
    print(f'Synced; previous bundled API saved in {backup}')


if __name__ == '__main__':
    main()
