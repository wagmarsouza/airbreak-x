#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply (or revert, or check) a firmware patch described by patch.json in this folder.

    python apply_patch.py <input.bin> <output.bin>      apply   (input is never modified)
    python apply_patch.py --revert <patched.bin> <output.bin>
    python apply_patch.py --check <image.bin>           say what the image is
    python apply_patch.py --list                        list every patched region

    --model NAME   choose the output when one input image is the starting point of more than one
                   model of the patch (the tool says so and lists the names); not needed otherwise

Python 3 standard library only.  The patch is strict: the input image must have a known SHA-1,
every patched site must contain exactly the expected bytes, and the result must have the expected
SHA-1.  If any of that fails, nothing is written.

This tool only produces a file.  Writing an image to a device is a separate decision.
"""
import binascii, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_patch():
    with open(os.path.join(HERE, 'patch.json'), encoding='utf-8') as f:
        p = json.load(f)
    assert p.get('format') == 's10-patch-1', 'unknown patch format'
    p['_base'] = int(p['base_address'], 16)
    return p


def region_bytes(p, r, side, model):
    """Bytes of region r on side 'old' or 'new' for the given model."""
    v = r[side]
    if isinstance(v, dict) and 'file' in v:
        with open(os.path.join(HERE, v['file']), 'rb') as f:
            b = f.read()
    elif isinstance(v, dict) and 'fill' in v:
        b = bytes.fromhex(v['fill']) * r['length']
    elif isinstance(v, dict):
        b = bytes.fromhex(v[model])
    else:
        b = bytes.fromhex(v)
    assert len(b) == r['length'], 'region %s: %s has %d bytes, expected %d' % (r['id'], side, len(b), r['length'])
    return b


def fix_crcs(p, fw):
    """Each block ends with a big-endian CRC-16/CCITT-FALSE of the rest of the block."""
    for start, size in p['crc_blocks']:
        a, n = int(start, 16), int(size, 16)
        c = a + n - 2
        crc = binascii.crc_hqx(bytes(fw[a:c]), 0xFFFF)
        fw[c] = crc >> 8
        fw[c + 1] = crc & 0xFF
        assert binascii.crc_hqx(bytes(fw[a:a + n]), 0xFFFF) == 0


def crcs_ok(p, fw):
    return all(binascii.crc_hqx(bytes(fw[int(s, 16):int(s, 16) + int(n, 16)]), 0xFFFF) == 0 for s, n in p['crc_blocks'])


def identify_all(p, data):
    """Return every (model, 'input' | 'output') whose recorded SHA-1 equals the image's."""
    h = hashlib.sha1(data).hexdigest()
    found = []
    for model, m in p['models'].items():
        if h == m['input_sha1']:
            found.append((model, 'input'))
        if h == m['output_sha1']:
            found.append((model, 'output'))
    return found


def identify(p, data, need=None, want_model=None):
    """Return (model, 'input' | 'output') or (None, None).

    need: prefer matches of this kind; want_model: the --model value, if given.  When several
    models share the image as the same kind of file and no --model was given, the tool stops."""
    found = identify_all(p, data)
    if want_model is not None:
        if want_model not in p['models']:
            raise SystemExit('REFUSED: unknown model %r (models: %s)' % (want_model, ', '.join(p['models'])))
        found = [f for f in found if f[0] == want_model]
    if need is not None:
        if not any(w == need for _, w in found):
            return found[0] if found else (None, None)     # the caller reports the wrong kind of image
        found = [f for f in found if f[1] == need]
    if not found:
        return None, None
    if len(found) > 1:
        raise SystemExit('REFUSED: this image is the %s of more than one model; choose one with --model %s'
                         % (found[0][1], ' | '.join(m for m, _ in found)))
    return found[0]


def transform(p, data, model, src, dst):
    fw = bytearray(data)
    for r in p['regions']:
        off = int(r['address'], 16) - p['_base']
        want = region_bytes(p, r, src, model)
        have = bytes(fw[off:off + r['length']])
        if have != want:
            raise SystemExit('REFUSED: region %s at %s does not contain the expected bytes\n  expected %s\n  found    %s'
                             % (r['id'], r['address'], want[:32].hex(), have[:32].hex()))
        fw[off:off + r['length']] = region_bytes(p, r, dst, model)
    fix_crcs(p, fw)
    return bytes(fw)


def cmd_list(p):
    print('%s' % p['name'])
    total = 0
    for r in p['regions']:
        total += r['length']
        print('  %s  %5d B  %-8s %s' % (r['address'], r['length'], r['kind'], r['title']))
    print('  %d regions, %d bytes, plus the block CRCs at %s' % (
        len(p['regions']), total, ', '.join('0x%08X' % (p['_base'] + int(s, 16) + int(n, 16) - 2) for s, n in p['crc_blocks'])))
    for model, m in p['models'].items():
        print('  %-7s input  %s  %s' % (model, m['input_sha1'], m['input_name']))
        print('  %-7s output %s  %s' % ('', m['output_sha1'], m['output_name']))


def cmd_check(p, path):
    data = open(path, 'rb').read()
    found = identify_all(p, data)
    print('sha1 %s  size %d  block CRCs %s' % (hashlib.sha1(data).hexdigest(), len(data), 'ok' if len(data) == p['image_size'] and crcs_ok(p, data) else 'BAD'))
    for model, what in found:
        print('%s image, %s' % (model, 'UNPATCHED input of this patch' if what == 'input' else 'ALREADY PATCHED output of this patch'))
    if found:
        return 0
    print('unknown image: neither the input nor the output of this patch')
    if len(data) == p['image_size']:
        for side in ('old', 'new'):
            for model in p['models']:
                n = sum(1 for r in p['regions']
                        if data[int(r['address'], 16) - p['_base']:][:r['length']] == region_bytes(p, r, side, model))
                print('  %-7s regions matching the %s bytes: %d of %d' % (model, 'original' if side == 'old' else 'patched', n, len(p['regions'])))
    return 1


def cmd_apply(p, src_path, dst_path, revert, overwrite, want_model=None):
    if os.path.abspath(src_path) == os.path.abspath(dst_path):
        raise SystemExit('REFUSED: output must be a different file from the input')
    if os.path.exists(dst_path) and not overwrite:
        raise SystemExit('REFUSED: %s already exists (use --overwrite)' % dst_path)
    data = open(src_path, 'rb').read()
    if len(data) != p['image_size']:
        raise SystemExit('REFUSED: image size is %d, expected %d' % (len(data), p['image_size']))
    need = 'output' if revert else 'input'
    model, what = identify(p, data, need, want_model)
    if model is None:
        raise SystemExit('REFUSED: unknown image (sha1 %s). Run --check for details.' % hashlib.sha1(data).hexdigest())
    if what != need:
        raise SystemExit('REFUSED: this is the %s image of the patch; %s' % (
            'patched' if what == 'output' else 'unpatched', 'nothing to apply' if not revert else 'nothing to revert'))
    out = transform(p, data, model, 'new' if revert else 'old', 'old' if revert else 'new')
    expect = p['models'][model]['input_sha1' if revert else 'output_sha1']
    got = hashlib.sha1(out).hexdigest()
    if got != expect:
        raise SystemExit('REFUSED: result sha1 %s, expected %s (nothing written)' % (got, expect))
    with open(dst_path, 'wb') as f:
        f.write(out)
    print('%s %s: %s' % (model, 'reverted' if revert else 'patched', dst_path))
    print('  sha1 %s (as expected), %d bytes differ from the input' % (got, sum(1 for a, b in zip(data, out) if a != b)))
    return 0


def main(argv):
    p = load_patch()
    want_model = None
    if '--model' in argv:
        i = argv.index('--model')
        if i + 1 >= len(argv):
            raise SystemExit('--model needs a name')
        want_model = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    flags = [a for a in argv if a.startswith('--')]
    args = [a for a in argv if not a.startswith('--')]
    unknown = set(flags) - {'--revert', '--check', '--list', '--overwrite'}
    if unknown:
        raise SystemExit('unknown option(s): %s\n%s' % (' '.join(sorted(unknown)), __doc__))
    if '--list' in flags:
        return cmd_list(p) or 0
    if '--check' in flags and len(args) == 1:
        return cmd_check(p, args[0])
    if len(args) == 2 and '--check' not in flags:
        return cmd_apply(p, args[0], args[1], '--revert' in flags, '--overwrite' in flags, want_model)
    raise SystemExit(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
