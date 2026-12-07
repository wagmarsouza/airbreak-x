#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build patch.json (and payload .bin files) for apply_patch.py from before/after image pairs.

    python make_patch.py <annotations.json> <output_folder>

annotations.json:
{
  "name": "...", "description": "...",
  "models": {"ASV":    {"input": "<path>", "output": "<path>"},
             "ForHer": {"input": "<path>", "output": "<path>"}},
             (optional per model: "input_name" / "output_name", the file names to record when the
              files at those paths are named differently)
  "regions": [ {"id": "short_id", "address": "0x08062414", "length": 4,
                "kind": "hook" | "data" | "code" | "payload",
                "title": "one line",
                "file": "payload/name.bin"   (optional: store the new bytes in a file; needs equal bytes in all models)
               }, ... ]
}

The tool refuses to write unless the annotated regions cover EVERY differing byte other than the
block CRCs, no region overlaps another, and no region is byte-identical before/after in all models.
Region old/new bytes are stored once when equal across models, per model otherwise; a region whose
old bytes are a single repeated value is stored as {"fill": "ff"}.
"""
import binascii, hashlib, json, os, sys

BASE = 0x08000000
SIZE = 0x100000
CRC_BLOCKS = [(0x00000, 0x04000), (0x04000, 0x3C000), (0x40000, 0xC0000)]
CRC_BYTES = {a + n - 2 + k for a, n in CRC_BLOCKS for k in (0, 1)}


def main(ann_path, out_dir):
    ann = json.load(open(ann_path, encoding='utf-8'))
    img = {}
    for model, m in ann['models'].items():
        a = open(m['input'], 'rb').read(); b = open(m['output'], 'rb').read()
        assert len(a) == SIZE and len(b) == SIZE, 'unexpected image size'
        for blob, nm in ((a, 'input'), (b, 'output')):
            for s, n in CRC_BLOCKS:
                assert binascii.crc_hqx(blob[s:s + n], 0xFFFF) == 0, '%s %s: block CRC bad' % (model, nm)
        img[model] = (a, b)
    covered = set()
    regions = []
    for r in sorted(ann['regions'], key=lambda r: int(r['address'], 16)):
        off = int(r['address'], 16) - BASE; n = r['length']
        span = set(range(off, off + n))
        assert not (span & covered), 'region %s overlaps another' % r['id']
        assert not (span & CRC_BYTES), 'region %s covers a CRC (CRCs are recomputed, do not annotate them)' % r['id']
        covered |= span
        olds = {m: img[m][0][off:off + n] for m in img}
        news = {m: img[m][1][off:off + n] for m in img}
        assert any(olds[m] != news[m] for m in img), 'region %s does not change anything' % r['id']
        out = {'id': r['id'], 'address': '0x%08X' % (BASE + off), 'length': n, 'kind': r['kind'], 'title': r['title']}

        def pack(d, side):
            vals = set(d.values())
            if len(vals) == 1:
                b = next(iter(vals))
                if side == 'new' and r.get('file'):
                    path = os.path.join(out_dir, r['file'])
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    open(path, 'wb').write(b)
                    return {'file': r['file'], 'sha1': hashlib.sha1(b).hexdigest()}
                if n >= 8 and len(set(b)) == 1:
                    return {'fill': '%02x' % b[0]}
                return b.hex()
            assert not (side == 'new' and r.get('file')), 'region %s: file= needs identical bytes in all models' % r['id']
            return {m: d[m].hex() for m in d}

        out['old'] = pack(olds, 'old'); out['new'] = pack(news, 'new')
        regions.append(out)
    for model, (a, b) in img.items():
        stray = [i for i in range(SIZE) if a[i] != b[i] and i not in covered and i not in CRC_BYTES]
        assert not stray, '%s: %d differing bytes are not annotated, first at 0x%08X' % (model, len(stray), BASE + stray[0])
    patch = {
        'format': 's10-patch-1',
        'name': ann['name'],
        'description': ann['description'],
        'base_address': '0x%08X' % BASE,
        'image_size': SIZE,
        'crc_blocks': [['0x%05X' % a, '0x%05X' % n] for a, n in CRC_BLOCKS],
        'models': {m: {'input_name': ann['models'][m].get('input_name') or os.path.basename(ann['models'][m]['input']),
                       'input_sha1': hashlib.sha1(img[m][0]).hexdigest(),
                       'output_name': ann['models'][m].get('output_name') or os.path.basename(ann['models'][m]['output']),
                       'output_sha1': hashlib.sha1(img[m][1]).hexdigest()}
                   for m in img},
        'regions': regions,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'patch.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(patch, f, ensure_ascii=False, indent=1); f.write('\n')
    print('patch.json: %d regions, %d bytes' % (len(regions), sum(r['length'] for r in regions)))
    for m in img:
        print('  %s: %s -> %s' % (m, patch['models'][m]['input_sha1'][:8], patch['models'][m]['output_sha1'][:8]))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
