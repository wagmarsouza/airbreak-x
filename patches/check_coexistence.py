#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prove that the patch packages in this folder coexist in one image.

    python check_coexistence.py --stock <stock SX567-0401 image>
    python check_coexistence.py --base ASV=<ASV base image> --base ForHer=<ForHer base image>
    (add --report <file.md> to also write the result as Markdown)

With --stock the whole chain is rebuilt in memory, for both models, from the stock image through every
package listed in PACKAGES.  With --base the chain starts at the base images and the first package is
skipped.  No file is written except the optional report, and no image on disk is modified.

Checks (all must pass for exit code 0):
  1. every package applies to the output of the one before it and gives the expected SHA-1;
  2. no injected block (region kind "payload") of any package shares a byte with any region of any
     other package - injected code and data of different packages never overlap;
  3. every injected block is intact in the final image (no later package changed a byte of it);
  4. every byte a package injects was erased (0xFF) or font storage released by the base in the
     image it was applied to (packages after the base: erased only);
  5. every branch written by a hook that is still present in the final image lands in firmware code
     or inside an injected block - never in erased flash (regions of kind "hook", and every branch
     found in regions of kind "code" that leads into an injected block or into erased flash);
  6. sites changed by more than one package are listed with their bytes at every stage, and the final
     bytes are those of the last package that wrote them.
It also prints the allocation map of the injected blocks and the erased flash that remains, and, for
packages listed in SIDE_PACKAGES (other work in this folder that applies to an image of the chain
without being part of it), checks that none of their regions overlaps an injected block of the chain.

Python 3 standard library only.
"""
import hashlib, importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_ADDR = 0x08000000

# Packages in order of application: (short name, folder).  A folder that does not exist is skipped
# only if it is the first one and --base is used.
PACKAGES = [
    ('base', 'Base iVAPS+AutoEPAP'),
    ('menu', 'Full iVAPS+AutoEPAP'),
    ('learn', 'Learn Targets'),
]
MODELS = ('ASV', 'ForHer')
# Packages of other work in this folder that apply to an image of the chain without being part of it.
SIDE_PACKAGES = ['Roof 12cmH2O']


def load_package(folder):
    path = os.path.join(HERE, folder, 'apply_patch.py')
    spec = importlib.util.spec_from_file_location('apply_patch_' + str(abs(hash(folder))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, mod.load_patch()


def regions_of(mod, patch, model):
    """[(start_offset, end_offset, region dict, new bytes)] for one model."""
    out = []
    for r in patch['regions']:
        off = int(r['address'], 16) - BASE_ADDR
        out.append((off, off + r['length'], r, mod.region_bytes(patch, r, 'new', model)))
    return out


def branch_target(img, off):
    """Target of a Thumb-2 BL / B.W at file offset off, or None."""
    h1, h2 = struct.unpack_from('<HH', img, off)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0x9000) != 0x9000:
        return None
    s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    i1 = 1 - (j1 ^ s); i2 = 1 - (j2 ^ s)
    v = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        v -= 1 << 25
    return BASE_ADDR + off + 4 + v


def runs(flags):
    """[(start, end)] of consecutive True entries."""
    out = []; start = None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i)); start = None
    if start is not None:
        out.append((start, len(flags)))
    return out


def main(argv):
    stock = None; bases = {}; report = None
    it = iter(argv)
    for a in it:
        if a == '--stock':
            stock = next(it)
        elif a == '--base':
            k, v = next(it).split('=', 1); bases[k] = v
        elif a == '--report':
            report = next(it)
        else:
            raise SystemExit(__doc__)
    if not stock and set(bases) != set(MODELS):
        raise SystemExit(__doc__)

    lines = []; problems = []

    def say(s=''):
        lines.append(s); print(s)

    def bad(s):
        problems.append(s); say('**PROBLEM:** ' + s)

    pkgs = PACKAGES if stock else PACKAGES[1:]
    loaded = [(name, folder) + load_package(folder) for name, folder in pkgs]

    say('# Coexistence of the patch packages')
    say()
    say('Chain: %s%s' % ('stock -> ' if stock else '(starting at the base images) ', ' -> '.join(folder for _, folder, _, _ in loaded)))
    say()
    for model in MODELS:
        say('## %s' % model)
        say()
        img0 = open(stock if stock else bases[model], 'rb').read()
        stages = [('stock' if stock else 'base', img0)]
        regs = []                                     # per package: region list
        # 1. chain
        say('| Stage | SHA-1 |')
        say('|---|---|')
        say('| input | `%s` |' % hashlib.sha1(img0).hexdigest())
        cur = img0
        for name, folder, mod, patch in loaded:
            m = patch['models'][model]
            if hashlib.sha1(cur).hexdigest() != m['input_sha1']:
                bad('%s: input of package "%s" has an unexpected SHA-1' % (model, folder))
            cur = mod.transform(patch, cur, model, 'old', 'new')
            ok = hashlib.sha1(cur).hexdigest() == m['output_sha1']
            say('| after %s | `%s`%s |' % (folder, hashlib.sha1(cur).hexdigest(), '' if ok else ' **UNEXPECTED**'))
            if not ok:
                bad('%s: output of package "%s" has an unexpected SHA-1' % (model, folder))
            stages.append((folder, cur))
            regs.append(regions_of(mod, patch, model))
        final = cur
        say()

        # owner map of every region byte, and of payload bytes
        owner = {}        # offset -> list of (package index, region id, kind)
        freed = 0         # bytes a package leaves erased (runs of 64 or more 0xFF in a data region)
        for pi, rl in enumerate(regs):
            before = stages[pi][1]
            for s, e, r, new in rl:
                erased = set()
                if r['kind'] != 'payload':
                    for a, b in runs([v == 0xFF for v in new]):
                        if b - a >= 64 and any(v != 0xFF for v in before[s + a:s + b]):
                            erased.update(range(s + a, s + b))
                freed += len(erased)
                for o in range(s, e):
                    if o not in erased:
                        owner.setdefault(o, []).append((pi, r['id'], r['kind']))
        # 2. payload vs anything of another package
        n = 0
        for o, lst in owner.items():
            if len({pi for pi, _, _ in lst}) > 1 and any(k == 'payload' for _, _, k in lst):
                n += 1
                if n <= 5:
                    bad('%s: 0x%08X belongs to an injected block and to another package: %s' % (
                        model, BASE_ADDR + o, ', '.join('%s/%s' % (loaded[pi][1], rid) for pi, rid, _ in lst)))
        say('- Injected blocks sharing a byte with another package: **%d**' % n)
        say('  (flash that a package itself erases, %d bytes of former font storage in the base, is free for a later package)' % freed)
        # 3. payload intact in the final image; 4. injected into erased flash
        n3 = n4 = 0
        for pi, rl in enumerate(regs):
            before = stages[pi][1]
            for s, e, r, new in rl:
                if r['kind'] != 'payload':
                    continue
                if final[s:e] != new:
                    n3 += 1; bad('%s: injected block %s/%s is not intact in the final image' % (model, loaded[pi][1], r['id']))
                first_pkg = stock is not None and pi == 0
                if not first_pkg and before[s:e] != b'\xff' * (e - s):
                    n4 += 1; bad('%s: injected block %s/%s was written over non-erased flash' % (model, loaded[pi][1], r['id']))
        say('- Injected blocks changed by a later package: **%d**' % n3)
        say('- Injected blocks of the later packages written over non-erased flash: **%d**' % n4)
        # 5. hook targets
        payload_ranges = [(s, e, loaded[pi][1], r['id']) for pi, rl in enumerate(regs) for s, e, r, _ in rl if r['kind'] == 'payload']
        n5 = 0; hooks = []
        for pi, rl in enumerate(regs):
            for s, e, r, new in rl:
                if r['kind'] not in ('hook', 'code') or final[s:e] != new:
                    continue
                for o in range(s, e - 3, 2):
                    t = branch_target(final, o)
                    if t is None or not 0 <= t - BASE_ADDR < len(final) - 4:
                        continue
                    to = t - BASE_ADDR
                    where = next(('%s / %s' % (f, rid) for ps, pe, f, rid in payload_ranges if ps <= to < pe), None)
                    if where is None and r['kind'] == 'code' and final[to:to + 4] != bytes([0xFF] * 4):
                        continue                      # ordinary code: only branches into injected or erased flash matter
                    if where is None:
                        erased = final[to:to + 4] == b'\xff\xff\xff\xff'
                        where = 'ERASED FLASH' if erased else ('firmware code' if stock else 'code already in the input image')
                        if erased:
                            n5 += 1; bad('%s: hook %s at 0x%08X branches to erased flash 0x%08X' % (model, r['id'], BASE_ADDR + o, t))
                    hooks.append((BASE_ADDR + o, loaded[pi][1], r['id'], t, where))
                    break
        say('- Hooks present in the final image that branch into erased flash: **%d** (of %d hooks checked)' % (n5, len(hooks)))
        # 6. shared sites
        shared = runs([len({pi for pi, _, _ in owner.get(o, [])}) > 1 for o in range(len(final))])
        say('- Sites changed by more than one package: **%d**' % len(shared))
        say()
        if shared:
            say('| Address | Bytes | ' + ' | '.join(nm for nm, _ in stages) + ' | Written by |')
            say('|---|---|' + '---|' * (len(stages) + 1))
            for s, e in shared:
                who = sorted({(pi, rid) for o in range(s, e) for pi, rid, _ in owner[o]})
                last = max(pi for pi, _ in who)
                want = b''.join(next(new[o - rs:o - rs + 1] for rs, re_, r, new in regs[last] if rs <= o < re_) if any(rs <= o < re_ for rs, re_, _, _ in regs[last]) else final[o:o + 1] for o in range(s, e))
                if final[s:e] != want:
                    bad('%s: shared site 0x%08X does not hold the bytes of its last writer' % (model, BASE_ADDR + s))
                say('| `0x%08X` | %d | %s | %s |' % (BASE_ADDR + s, e - s, ' | '.join('`%s`' % img[s:e].hex() for _, img in stages),
                                                  ', '.join('%s (`%s`)' % (loaded[pi][1], rid) for pi, rid in who)))
            say()
        if model == MODELS[0]:
            say('### Allocation map of injected blocks (same for both models unless stated)')
            say()
            say('| Range | Bytes | Package | Block |')
            say('|---|---|---|---|')
            for s, e, f, rid in sorted(payload_ranges):
                say('| `0x%08X`-`0x%08X` | %d | %s | `%s` |' % (BASE_ADDR + s, BASE_ADDR + e - 1, e - s, f, rid))
            say()
            say('### Erased flash remaining in the final image (runs of 32 bytes or more, from `0x080FC000`)')
            say()
            say('| Range | Bytes |')
            say('|---|---|')
            lo = 0xFC000
            used = {o for ps, pe, _, _ in payload_ranges for o in range(ps, pe)}
            for s, e in runs([final[o] == 0xFF and o not in used for o in range(lo, len(final) - 2)]):
                if e - s >= 32:
                    say('| `0x%08X`-`0x%08X` | %d |' % (BASE_ADDR + lo + s, BASE_ADDR + lo + e - 1, e - s))
            say()
            say('### Hooks in the final image and where they lead')
            say()
            say('| Hook address | Package | Region | Target | Target is in |')
            say('|---|---|---|---|---|')
            for a, f, rid, t, where in sorted(hooks):
                say('| `0x%08X` | %s | `%s` | `0x%08X` | %s |' % (a, f, rid, t, where))
            say()
    # packages that are not part of the chain but apply to one of its images: static range check
    say('## Other packages in this folder')
    say()
    chain_payload = []
    for name, folder, mod, patch in loaded:
        for r in patch['regions']:
            if r['kind'] == 'payload':
                a = int(r['address'], 16); chain_payload.append((a, a + r['length'], folder, r['id']))
    def later_sites(input_shas):
        # sites written by the chain packages that come after the image the side package applies to
        first = 0
        for k, (name, folder, mod, patch) in enumerate(loaded):
            if input_shas & {v['output_sha1'] for v in patch['models'].values()}:
                first = k + 1
        sites = {}
        for name, folder, mod, patch in loaded[first:]:
            for r in patch['regions']:
                if r['kind'] != 'payload':
                    a = int(r['address'], 16)
                    for o in range(a, a + r['length']):
                        sites.setdefault(o, set()).add(folder)
        return sites
    found = False
    for folder in SIDE_PACKAGES:
        pj = os.path.join(HERE, folder, 'patch.json')
        if not os.path.exists(pj):
            continue
        found = True
        import json
        side = json.load(open(pj, encoding='utf-8'))
        say('**%s** (applies to an image with SHA-1 `%s...`; not part of the chain above):' % (folder, sorted(v['input_sha1'] for v in side['models'].values())[0][:8]))
        say()
        clash = 0; shared = []
        chain_sites = later_sites({v['input_sha1'] for v in side['models'].values()})
        for r in side['regions']:
            a = int(r['address'], 16); e = a + r['length']
            for s, x, f, rid in chain_payload:
                if a < x and e > s:
                    clash += 1; bad('%s region %s (0x%08X-0x%08X) overlaps injected block %s / %s' % (folder, r['id'], a, e - 1, f, rid))
            if r['kind'] == 'payload':
                say('- injected block `%s` at `0x%08X`-`0x%08X` (%d bytes)' % (r['id'], a, e - 1, r['length']))
            hit = sorted({f for o in range(a, e) for f in chain_sites.get(o, ())})
            if hit:
                shared.append('`0x%08X` (`%s`; also written by %s)' % (a, r['id'], ', '.join(hit)))
        say('- regions overlapping an injected block of the chain: **%d**' % clash)
        if shared:
            say('- sites that later packages of the chain also write: %s. This package and those cannot both be applied as they are: each expects the bytes of its own input image there.' % '; '.join(shared))
        else:
            say('- sites that later packages of the chain also write: none')
        say()
    if not found:
        say('None.')
        say()
    say('## Result')
    say()
    say('**%s**' % ('All checks passed: the packages coexist.' if not problems else '%d problem(s) found.' % len(problems)))
    if report:
        with open(report, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
