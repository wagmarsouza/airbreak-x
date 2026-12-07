#!/usr/bin/env python3
"""Verify the published package inventory without firmware or hardware access."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def region_bytes(folder, region, side, model):
    value = region[side]
    if isinstance(value, dict) and 'file' in value:
        target = (folder / value['file']).resolve()
        if not target.is_relative_to(ROOT):
            raise ValueError('payload reference outside repository')
        return target.read_bytes()
    if isinstance(value, dict) and 'fill' in value:
        return bytes.fromhex(value['fill']) * region['length']
    return bytes.fromhex(value[model] if isinstance(value, dict) else value)


def main():
    manifest = json.loads((ROOT/'docs/publication-manifest.json').read_text(encoding='utf-8'))
    expected = {item['path'] for item in manifest['included']}
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT/'patches').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    if expected != actual:
        raise ValueError(f'inventory mismatch: missing={expected-actual}, extra={actual-expected}')
    for item in manifest['included']:
        content = (ROOT/item['path']).read_bytes()
        if len(content) != item['bytes'] or hashlib.sha256(content).hexdigest() != item['sha256']:
            raise ValueError('file changed: '+item['path'])
    for p in (ROOT/'patches').rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'), filename=p.relative_to(ROOT).as_posix())
    for p in (ROOT/'patches').rglob('*.json'):
        json.loads(p.read_text(encoding='utf-8-sig'))
    variants = []
    count = 0
    for p in sorted((ROOT/'patches').rglob('patch.json')):
        d = json.loads(p.read_text(encoding='utf-8-sig'))
        if d['format'] != 's10-patch-1':
            raise ValueError('unknown patch format')
        base = int(d['base_address'], 16)
        for model, info in d['models'].items():
            for key in ['input_sha1', 'output_sha1']:
                if not re.fullmatch('[0-9a-f]{40}', info[key]):
                    raise ValueError('invalid SHA-1')
            variants.append({'path':p.parent.relative_to(ROOT).as_posix(), 'model':model,
                             'input_sha1':info['input_sha1'],'output_sha1':info['output_sha1']})
            for r in d['regions']:
                offset = int(r['address'], 16)-base
                if not 0 <= offset < offset+r['length'] <= d['image_size']:
                    raise ValueError('region out of bounds')
                for side in ['old', 'new']:
                    if len(region_bytes(p.parent, r, side, model)) != r['length']:
                        raise ValueError(f'payload size mismatch: {p.relative_to(ROOT)} / {r["id"]}')
        count += 1
    indexed = json.loads((ROOT/'docs/variants.json').read_text(encoding='utf-8'))
    order = lambda row: (row['path'], row['model'])
    if sorted(variants, key=order) != sorted(indexed, key=order):
        raise ValueError('variant index out of date')
    print(f'PASS: {len(actual)} package files, {count} patch manifests, {len(variants)} model transitions; SHA-256, JSON, Python syntax and region references checked.')
    print('No firmware, emulation, hardware or clinical verification performed by this command.')


if __name__ == '__main__':
    main()
