#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check README.md against the images, independently of gen_docs.py.

    python verify_docs.py

Checks (base-image facts on BOTH models):
  1. patch.json applied to the stock image gives each base image;
  2. every line of every code block headed '; image: stock' or '; image: base': bytes and disassembly;
  3. the hook table (stock bytes, base bytes, decoded target, block + offset) and the counts quoted in the text;
  4. the dispatcher handler table, the registry table, the heap table, the checksum and SHA-1 tables;
  5. the lineage table (needs the parent images named in tools/sources.json);
  6. the feature table against listing/regions.tsv, and regions.tsv against patch.json;
  7. the two allocation tables (erased / in use, contiguity) and tools/base_allocation.json;
  8. coexistence: every payload region of the two later packages (their patch.json files, if present
     next to this folder) is erased in the base images and overlaps no block of the base.
Image paths come from tools/sources.json.  Exit code 0 only if everything passes.  Needs "capstone".
"""
import hashlib, json, os, re, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 0x08000000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
src = json.load(open(os.path.join(HERE, 'sources.json'), encoding='utf-8'))
patch = json.load(open(os.path.join(ROOT, 'patch.json'), encoding='utf-8'))
readme = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
stock = open(src['stock'], 'rb').read()
MODELS = list(src['models'])
base = {m: open(src['models'][m]['base'], 'rb').read() for m in MODELS}
bad = []
count = {}


def fail(msg):
    bad.append(msg)


def tick(what, n=1):
    count[what] = count.get(what, 0) + n


def rows_after(heading_cell):
    """Rows of the first table whose header starts with the given first cell."""
    m = re.search(r'^\| %s \|.*\n\|[-| ]+\|\n((?:\|.*\n)+)' % re.escape(heading_cell), readme, re.M)
    assert m, 'table not found: ' + heading_cell
    return [[c.strip() for c in l.strip().strip('|').split('|')] for l in m.group(1).splitlines()]


def u32(img, a):
    return struct.unpack_from('<I', img, a - BASE)[0]


def branch(img, a):
    h1, h2 = struct.unpack_from('<HH', img, a - BASE)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0x8000) != 0x8000 or (h2 & 0x5000) == 0x4000:
        return None
    s = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
    off = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        off -= 1 << 25
    return ('bl' if h2 & 0x4000 else 'b.w'), a + 4 + off


# 1. the patch reproduces the bases
sys.path.insert(0, ROOT)
import apply_patch as ap
ap.HERE = ROOT
p = ap.load_patch()
for m in MODELS:
    if ap.transform(p, stock, m, 'old', 'new') != base[m]:
        fail('patch.json does not turn the stock image into the %s base' % m)
    tick('patch application')

# blocks
blocks = []
for c in rows_after('Block'):
    name = c[0].strip('`'); s, e = [int(x, 16) for x in re.findall(r'0x([0-9A-F]{8})', c[1])]
    blocks.append((s, e + 1, name))
    if int(c[2]) != e + 1 - s:
        fail('block table: size of ' + name)
    for m in MODELS:
        if all(x == 0xFF for x in base[m][s - BASE:s - BASE + 16]) or not all(x == 0xFF for x in stock[s - BASE:e + 1 - BASE]) and name != 'autoepap':
            fail('block table: %s is not injected into erased flash' % name)
    f = os.path.join(ROOT, 'payload', name + '.bin')
    if not os.path.exists(f):
        fail('missing payload file for ' + name)
    tick('block rows')


def block_of(a):
    for s, e, n in blocks:
        if s <= a < e:
            return n, a - s
    return None, None


# 2. code blocks
for blk in re.findall(r'```\n; image: (stock|base)\n(.*?)```', readme, re.S):
    tag, body = blk
    imgs = [stock] if tag == 'stock' else [base[m] for m in MODELS]
    for line in body.splitlines():
        mm = re.match(r'^([0-9A-F]{8})  ([0-9a-f]+)\s+(.*)$', line)
        if not mm:
            fail('unparsed code line: ' + line); continue
        a = int(mm.group(1), 16); raw = bytes.fromhex(mm.group(2)); text = ' '.join(mm.group(3).split())
        for img in imgs:
            if img[a - BASE:a - BASE + len(raw)] != raw:
                fail('code line bytes %s (%s)' % (mm.group(1), tag))
        ins = next(md.disasm(raw, a), None)
        got = '.short' if ins is None else ' '.join(('%s %s' % (ins.mnemonic, ins.op_str)).split())
        if got != text:
            fail('code line text %s: %r vs %r' % (mm.group(1), text, got))
        tick('code lines')

# 3. hook table
hooks = rows_after('Site')
for c in hooks:
    a = int(c[0].strip('`'), 16); kind = c[2]; old = c[3].strip('`'); new = c[4].strip('`'); tgt = int(c[5].strip('`'), 16)
    blk, off = re.match(r'`(\w+)` \+ 0x([0-9A-F]+)', c[6]).groups()
    if stock[a - BASE:a - BASE + 4].hex() != old:
        fail('hook %08X stock bytes' % a)
    for m in MODELS:
        if base[m][a - BASE:a - BASE + 4].hex() != new:
            fail('hook %08X base bytes (%s)' % (a, m))
        if kind == 'pointer':
            got = u32(base[m], a) & ~1
        else:
            b = branch(base[m], a)
            got = b[1] if b and b[0] == kind else None
        if got != tgt:
            fail('hook %08X target (%s)' % (a, m))
    if block_of(tgt) != (blk, int(off, 16)):
        fail('hook %08X block/offset' % a)
    tick('hook rows')
n_aep = sum(1 for c in hooks if c[1].startswith('autoepap_')); n_ptr = sum(1 for c in hooks if c[2] == 'pointer' and (c[1].startswith('autoepap_')))
mm = re.search(r'the (\d+) `autoepap_\*` rows and the `start` row of the hook\s+table\. (\w+) of them replace pointers', readme)
words = {'Nine': 9, 'Ten': 10, 'Eleven': 11}
if not mm or int(mm.group(1)) != n_aep or words.get(mm.group(2)) != n_ptr:
    fail('hook counts in the text: table has %d autoepap rows, %d of them pointers' % (n_aep, n_ptr))

# 4. dispatcher table, registry, heap, checksums, sha
for c in rows_after('Table entry'):
    a = int(c[0].strip('`'), 16); v = int(c[1].strip('`'), 16)
    for m in MODELS:
        if u32(base[m], a) != v:
            fail('dispatcher table %08X' % a)
    if '+' in c[2]:
        blk, off = re.match(r'`(\w+)` \+ 0x([0-9A-F]+)', c[2]).groups()
        if block_of(v & ~1) != (blk, int(off, 16)):
            fail('dispatcher table target %08X' % a)
    tick('dispatcher rows')
for c in rows_after('Record address'):
    a = int(c[0].strip('`'), 16); raw = bytes.fromhex(c[1].strip('`'))
    for m in MODELS:
        if base[m][a - BASE:a - BASE + 8] != raw:
            fail('registry %08X' % a)
    if 'end' not in c[2]:
        sec, fl, var, mask = struct.unpack('<BBHI', raw)
        if (int(c[2]), int(c[3].strip('`'), 16), int(c[4].strip('`'), 16), int(c[5].strip('`'), 16)) != (sec, fl, var, mask):
            fail('registry fields %08X' % a)
    tick('registry rows')
for c in rows_after('Word at'):
    a = int(c[0].strip('`'), 16)
    if u32(stock, a) != int(c[2].strip('`'), 16) or any(u32(base[m], a) != int(c[3].strip('`'), 16) for m in MODELS):
        fail('heap table %08X' % a)
    tick('heap rows')
m_crc = re.search(r'^\| Block \| Range \| Checksum at.*\n\|[-| ]+\|\n((?:\|.*\n)+)', readme, re.M)
for l in m_crc.group(1).splitlines():
    c = [x.strip().strip('`') for x in l.strip().strip('|').split('|')]
    a = int(c[2], 16) - BASE
    if stock[a:a + 2].hex() != c[3] or base['ASV'][a:a + 2].hex() != c[4] or base['ForHer'][a:a + 2].hex() != c[5]:
        fail('checksum row ' + c[0])
    tick('checksum rows')
for l in re.search(r'^\| Model \| Role \|.*\n\|[-| ]+\|\n((?:\|.*\n)+)', readme, re.M).group(1).splitlines():
    c = [x.strip().strip('`') for x in l.strip().strip('|').split('|')]
    img = stock if 'stock' in c[1] else base[c[0]]
    if hashlib.sha1(img).hexdigest() != c[3]:
        fail('sha row %s %s' % (c[0], c[1]))
    tick('sha rows')

# 5. lineage
try:
    par = {m: open(src['models'][m]['parent'], 'rb').read() for m in MODELS}
    imgs = {'stock': stock}
    for m in MODELS:
        imgs['%s parent' % m] = par[m]; imgs['%s base' % m] = base[m]
    for l in re.search(r'^\| From \| To \|.*\n\|[-| ]+\|\n((?:\|.*\n)+)', readme, re.M).group(1).splitlines():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        a, b = imgs[c[0]], imgs[c[1]]
        d = [i for i in range(len(a)) if a[i] != b[i]]
        parts = [sum(1 for i in d if i < 0x4000), sum(1 for i in d if 0x4000 <= i < 0x40000), sum(1 for i in d if i >= 0x40000)]
        if int(c[2].replace(',', '')) != len(d) or [int(x) for x in c[3].split('/')] != parts:
            fail('lineage row %s -> %s' % (c[0], c[1]))
        tick('lineage rows')
    delta = json.load(open(os.path.join(ROOT, 'src', 'parent_delta.json'), encoding='utf-8'))['models']
    for m in MODELS:
        if hashlib.sha1(par[m]).hexdigest() != delta[m]['sha1']:
            fail('parent sha ' + m)
except OSError as exc:
    print('NOTE: parent images not available, lineage table not checked (%s)' % exc)

# 6. feature table, regions.tsv, patch.json
tsv = [l.split('\t') for l in open(os.path.join(ROOT, 'listing', 'regions.tsv'), encoding='utf-8').read().splitlines()[1:]]
agg = {}
for a, n, feat, rid in tsv:
    s = agg.setdefault(feat, [0, 0, 1 << 32]); s[0] += 1; s[1] += int(n); s[2] = min(s[2], int(a, 16))
rows = rows_after('Feature')
if {c[0].strip('`') for c in rows} != set(agg):
    fail('feature table: set of features differs from listing/regions.tsv')
for c in rows:
    k = c[0].strip('`')
    if k in agg and (int(c[1]), int(c[2].replace(',', '')), int(c[3].strip('`'), 16)) != tuple(agg[k]):
        fail('feature row ' + k)
    tick('feature rows')
if [(r['address'], r['length'], r['id']) for r in patch['regions']] != [(a, int(n), rid) for a, n, feat, rid in tsv]:
    fail('listing/regions.tsv does not match patch.json')
mm = re.search(r'`patch\.json` describes them as (\d+) regions\s+totalling ([\d,]+) bytes', readme)
if not mm or int(mm.group(1)) != len(patch['regions']) or int(mm.group(2).replace(',', '')) != sum(r['length'] for r in patch['regions']):
    fail('region totals in the text')
for m, word in (('ASV', 'ASV'), ('ForHer', 'ForHer')):
    n = sum(1 for i in range(len(stock)) if stock[i] != base[m][i])
    if not re.search(r'%s\s+\(%s\)' % (format(n, ','), word), readme):
        fail('differing-byte total for ' + m)

# 7. allocation tables
prev = None
later_rows = []
for c in rows_after('Range'):
    s, e = [int(x, 16) for x in re.findall(r'0x([0-9A-F]{8})', c[0])]
    if prev is not None and s != prev:
        fail('tail table not contiguous at %08X' % s)
    prev = e + 1
    if int(c[1]) != e + 1 - s:
        fail('tail table size %08X' % s)
    st_used = any(x != 0xFF for x in stock[s - BASE:e + 1 - BASE])
    if (c[2] == 'in use') != st_used:
        fail('tail table stock status %08X' % s)
    for m in MODELS:
        seg = base[m][s - BASE:e + 1 - BASE]
        if c[3] == 'erased' and any(x != 0xFF for x in seg):
            fail('tail table: %08X not erased in %s base' % (s, m))
        if c[3].startswith('in use') and all(x == 0xFF for x in seg):
            fail('tail table: %08X not in use in %s base' % (s, m))
    if c[4]:
        later_rows.append((s, e + 1, c[4]))
    tick('tail rows')
if prev != 0x08100000:
    fail('tail table does not end at the end of the image')
for c in rows_after('Font-storage range freed by the repack'):
    for a, e, st in re.findall(r'`0x([0-9A-F]{8})`-`0x([0-9A-F]{8})` (erased|in use)', c[2]):
        a = int(a, 16); e = int(e, 16)
        for m in MODELS:
            seg = base[m][a - BASE:e + 1 - BASE]
            if st == 'erased' and any(x != 0xFF for x in seg) or st == 'in use' and (seg[0] == 0xFF or seg[-1] == 0xFF):
                fail('cave table %08X (%s)' % (a, m))
    for a, e, n in re.findall(r'`0x([0-9A-F]{8})`-`0x([0-9A-F]{8})` ([A-Z][^;|]*)', c[3] if len(c) > 3 else ''):
        later_rows.append((int(a, 16), int(e, 16) + 1, n.strip()))
    tick('cave rows')
alloc = json.load(open(os.path.join(HERE, 'base_allocation.json'), encoding='utf-8'))
for f in alloc['free_after_base']:
    a = int(f['start'], 16); e = int(f['end_exclusive'], 16)
    for m in MODELS:
        if any(x != 0xFF for x in base[m][a - BASE:e - BASE]):
            fail('base_allocation.json: free range %s not erased' % f['start'])
    tick('free ranges')
for inj in alloc['injected']:
    a = int(inj['start'], 16); e = int(inj['end_exclusive'], 16)
    if all(x == 0xFF for x in base['ASV'][a - BASE:e - BASE]):
        fail('base_allocation.json: injected range %s is erased' % inj['start'])

# 8. coexistence with the two later packages
for folder in ('Full iVAPS+AutoEPAP', 'Learn Targets'):
    pj = os.path.join(os.path.dirname(ROOT), folder, 'patch.json')
    if not os.path.exists(pj):
        print('NOTE: %s not found next to this folder, coexistence not checked for it' % folder); continue
    other = json.load(open(pj, encoding='utf-8'))
    for r in other['regions']:
        if r['kind'] != 'payload':
            continue
        a = int(r['address'], 16); e = a + r['length']
        for s, x, n in blocks:
            if a < x and e > s:
                fail('%s payload %s overlaps base block %s' % (folder, r['id'], n))
        for m in MODELS:
            if any(v != 0xFF for v in base[m][a - BASE:e - BASE]):
                fail('%s payload %s is not in erased flash of the %s base' % (folder, r['id'], m))
        if not any(s <= a and e <= x for s, x, n in later_rows):
            fail('%s payload %s (0x%08X-0x%08X) is not shown in the allocation tables' % (folder, r['id'], a, e - 1))
        tick('later payload regions')

for k, v in count.items():
    print('%5d  %s' % (v, k))
if bad:
    print('\n%d PROBLEM(S):' % len(bad))
    for b in bad[:40]:
        print('  ' + b)
    sys.exit(1)
print('\nREADME.md agrees with the images.')
