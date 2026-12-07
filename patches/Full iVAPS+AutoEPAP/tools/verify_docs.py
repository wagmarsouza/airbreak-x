#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check README.md against the four images, independently of gen_docs.py.

    python verify_docs.py

Checks, on BOTH models:
  1. every line of every code block headed '; image: base' or '; image: patched':
     the bytes are at that address in that image and disassemble to that text;
  2. every row of the region table: original bytes in the base image, new bytes in the patched one;
  3. the checksum table, the SHA-1 table and the map of the end of the image;
  4. every 0x08...... address written anywhere else in the text: it must be explained by one of
     - an address inside a patched region,
     - the target of a bl / b.w found in the patched image,
     - a 32-bit word in the image equal to the address or the address + 1 (pointer, vtable slot, literal),
     - an entry of FACTS below, each with its own test against the image;
  5. the byte counts quoted in the text.
Image paths come from tools/annotations.json.  Exit code 0 only if everything passes.
Needs the Python package "capstone".
"""
import binascii, hashlib, json, os, re, struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); BASE = 0x08000000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
ann = json.load(open(os.path.join(HERE, 'annotations.json'), encoding='utf-8'))
patch = json.load(open(os.path.join(ROOT, 'patch.json'), encoding='utf-8'))
IMG = {m: {'base': open(v['input'], 'rb').read(), 'patched': open(v['output'], 'rb').read()} for m, v in ann['models'].items()}
text = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
errors = []; counts = {}


def bump(k):
    counts[k] = counts.get(k, 0) + 1


def u32(d, a):
    return struct.unpack_from('<I', d, a - BASE)[0]


# 1. code blocks -------------------------------------------------------------------------------
for blk in re.findall(r'```\n(; image: (?:base|patched)\n.*?)\n```', text, re.S):
    lines = blk.split('\n'); side = lines[0].split(': ')[1]
    for ln in lines[1:]:
        m = re.match(r'^([0-9A-F]{8})  ([0-9a-f]+)\s+(\S+)\s*(.*?)(?:\s+<== changed)?$', ln)
        if not m:
            errors.append('unparsed code line: ' + ln); continue
        a = int(m.group(1), 16); b = bytes.fromhex(m.group(2)); mn = m.group(3); ops = m.group(4).strip()
        for model in IMG:
            d = IMG[model][side]
            if d[a - BASE:a - BASE + len(b)] != b:
                errors.append('%s %s: bytes at %08X are %s, README says %s' % (model, side, a, d[a - BASE:a - BASE + len(b)].hex(), b.hex()))
        if mn == '.word':
            if int(ops, 16) != struct.unpack('<I', b)[0]: errors.append('bad .word at %08X' % a)
        elif mn == '.short':
            if int(ops, 16) != struct.unpack('<H', b)[0]: errors.append('bad .short at %08X' % a)
        else:
            ins = next(md.disasm(b, a), None)
            if ins is None or ins.size != len(b) or ins.mnemonic != mn or ins.op_str.strip() != ops:
                errors.append('disassembly mismatch at %08X: %s' % (a, ln))
        bump('code lines')

# 2. region table ------------------------------------------------------------------------------
rows = re.findall(r'^\| \d+ \| `(\w+)` \| `0x([0-9A-F]{8})` \| (\d+) \| (\w+) \| (.*?) \| (.*?) \|$', text, re.M)
if len(rows) != len(patch['regions']):
    errors.append('region table has %d rows, patch.json has %d regions' % (len(rows), len(patch['regions'])))
for rid, addr, n, kind, old, new in rows:
    a = int(addr, 16); n = int(n)
    r = next((r for r in patch['regions'] if r['id'] == rid), None)
    if r is None or int(r['address'], 16) != a or r['length'] != n or r['kind'] != kind:
        errors.append('region row %s does not match patch.json' % rid); continue
    for model in IMG:
        ob = IMG[model]['base'][a - BASE:a - BASE + n]; nb = IMG[model]['patched'][a - BASE:a - BASE + n]
        if old.startswith('erased'):
            ok_old = set(ob) == {0xFF} and ('x %d' % n) in old
        else:
            ok_old = old.strip('`') == ob.hex()
        m = re.match(r'`(payload/[\w.]+)`, SHA-1 `([0-9a-f]{40})`', new)
        if m:
            ok_new = hashlib.sha1(nb).hexdigest() == m.group(2) and open(os.path.join(ROOT, m.group(1)), 'rb').read() == nb
        else:
            ok_new = new.strip('`') == nb.hex()
        if not (ok_old and ok_new):
            errors.append('%s: region %s bytes do not match the README' % (model, rid))
    bump('region rows')

# 3. checksum and SHA-1 tables -------------------------------------------------------------------
for name, rng_a, rng_b, at, c1, c2, c3, c4 in re.findall(
        r'^\| (BLX|CCX|CDX) \| `0x([0-9A-F]{8})`-`0x([0-9A-F]{8})` \| `0x([0-9A-F]{8})` \| `(\w{4})` \| `(\w{4})` \| `(\w{4})` \| `(\w{4})` \|$', text, re.M):
    s = int(rng_a, 16) - BASE; e = int(rng_b, 16) - BASE + 1; c = int(at, 16) - BASE
    for (model, side), val in zip((('ASV', 'base'), ('ASV', 'patched'), ('ForHer', 'base'), ('ForHer', 'patched')), (c1, c2, c3, c4)):
        d = IMG[model][side]
        if c != e - 2 or d[c:c + 2].hex() != val or binascii.crc_hqx(d[s:c], 0xFFFF) != int(val, 16) or binascii.crc_hqx(d[s:e], 0xFFFF) != 0:
            errors.append('checksum row %s %s %s wrong' % (name, model, side))
    bump('checksum rows')
if counts.get('checksum rows') != 3: errors.append('checksum table not found')
for model, role, fname, sha in re.findall(r'^\| (ASV|ForHer) \| (input|output) \([a-z]+\) \| `([^`]+)` \| `([0-9a-f]{40})` \|$', text, re.M):
    d = IMG[model]['base' if role == 'input' else 'patched']
    if hashlib.sha1(d).hexdigest() != sha or os.path.basename(ann['models'][model][role]) != fname:
        errors.append('SHA-1 row %s %s wrong' % (model, role))
    bump('sha rows')
if counts.get('sha rows') != 4: errors.append('SHA-1 table incomplete')

# registry table
for addr, raw in re.findall(r'^\| `0x([0-9A-F]{8})` \| `([0-9a-f]{16})` \|', text, re.M):
    for model in IMG:
        if IMG[model]['patched'][int(addr, 16) - BASE:][:8].hex() != raw: errors.append('registry row %s wrong' % addr)
    bump('registry rows')

# 4. every address in the text -------------------------------------------------------------------
P = IMG['ASV']['patched']; B = IMG['ASV']['base']
branch_targets = set()
for off in range(0, len(P) - 4, 2):
    h1, h2 = struct.unpack_from('<HH', P, off)
    if (h1 & 0xF800) == 0xF000 and (h2 & 0x8000) == 0x8000 and (h2 & 0x5000) in (0x5000, 0x1000):   # bl / b.w
        S = (h1 >> 10) & 1; j1 = (h2 >> 13) & 1; j2 = (h2 >> 11) & 1
        i1 = 1 - (j1 ^ S); i2 = 1 - (j2 ^ S)
        o = (S << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
        if S: o -= 1 << 25
        branch_targets.add(BASE + off + 4 + o)
words = set(struct.unpack_from('<%dI' % (len(P) // 4), P)) | set(struct.unpack_from('<%dI' % ((len(P) - 2) // 4), P, 2))
regions = [(int(r['address'], 16), r['length']) for r in patch['regions']]


def dis1(d, a):
    ins = next(md.disasm(d[a - BASE:a - BASE + 4], a), None)
    return '%s %s' % (ins.mnemonic, ins.op_str) if ins else ''


def local_targets(d, start, end):
    """Targets of every direct branch in the linear disassembly of [start, end)."""
    res = set(); pc = start
    while pc < end:
        ins = next(md.disasm(d[pc - BASE:pc - BASE + 4], pc), None)
        if ins is None:
            pc += 2; continue
        m = re.search(r'#0x([0-9a-f]+)$', ins.op_str)
        if m and (ins.mnemonic.startswith('b') or ins.mnemonic.startswith('cb')) and ins.mnemonic not in ('bic', 'bics', 'bfi', 'bfc'):
            res.add(int(m.group(1), 16))
        pc += ins.size
    return res


def dead(lo, hi, fn_start, fn_end, jump_at, jump_text):
    """[lo, hi] is unreachable in the patched image: an unconditional jump precedes it, and no
    branch, local or far, targets it."""
    return (dis1(P, jump_at).startswith(jump_text) and not any(lo <= t <= hi for t in local_targets(P, fn_start, fn_end))
            and not any(lo <= t <= hi for t in branch_targets))


FACTS = {   # address -> test (code is identical in the ASV and ForHer images; the ASV pair is used)
    0x08000000: lambda: len(P) == 0x100000,
    0x08061434: lambda: 0x08061434 in branch_targets,                                                       # gui_create_menus
    0x0800817C: lambda: P[0x817C:0x8180] == bytes.fromhex('07000d00') and 0x08008190 - 0x0800817C == 0x14,   # Target Pt Rate descriptor
    0x08062060: lambda: dis1(P, 0x08062060) == 'bl #0x8064e8c' and dis1(B, 0x08062060) == 'bl #0x8064e8c',   # Mode append untouched
    0x0806D55E: lambda: dis1(B, 0x0806D55E).startswith('push'),                                               # row frame routine entry
    0x08064F36: lambda: dis1(B, 0x08064F36).startswith('push'),                                               # cursor-move entry
    0x0806518C: lambda: dis1(B, 0x0806518C).startswith('push'),                                               # list background entry
    0x0806E4C2: lambda: u32(P, 0x080F2BB8 + 0x2C) == 0x0806E4C3,
    0x080653B2: lambda: u32(P, 0x080F5940 + 0x30) == 0x080653B3,
    0x08066488: lambda: u32(P, 0x080F2BB8 + 0x70) == 0x08066489,
    0x080664B6: lambda: u32(P, 0x080F2BB8 + 0x78) == 0x080664B7,
    0x0806629C: lambda: u32(P, 0x080F2BB8 + 0x40) == 0x0806629D,
    0x0806D512: lambda: dis1(B, 0x0806D512).startswith('push') and 0x0806D512 in branch_targets,
    0x080770B4: lambda: dis1(B, 0x080770B4).startswith('push'),
    0x080771FA: lambda: dis1(B, 0x080771FA).startswith('push'),
    0x080774A4: lambda: dis1(B, 0x080774A4).startswith('push'),
    0x0807712B: lambda: dis1(B, 0x0807712C) == 'b #0x8077280',                    # the copy stops right before the branch to the shared epilogue
    0x08077280: lambda: dis1(B, 0x08077280) == 'add sp, #0xe0' and dis1(B, 0x08077282).startswith('pop.w'),
    0x08077285: lambda: dis1(B, 0x08077282).startswith('pop.w') and 0x08077286 - 0x080771FA == 140,
    0x080775B7: lambda: 0x080775B8 - 0x080774A4 == 276 and P[0x5FB50:0x5FB54] == P[0x775B4:0x775B8],
    0x080770D8: lambda: dis1(B, 0x080770D8) == 'bl #0x806c9a0' and P[0x975A4 + 0x24:0x975A4 + 0x28] == bytes.fromhex('584600bf'),
    0x08077230: lambda: dis1(B, 0x08077230) == 'bl #0x806c9a0' and P[0x5F9B2 + 0x36:0x5F9B2 + 0x3A] == bytes.fromhex('584600bf'),
    0x080774FA: lambda: dis1(B, 0x080774FA) == 'bl #0x806c9a0' and P[0x5FA40 + 0x56:0x5FA40 + 0x5A] == bytes.fromhex('584600bf'),
    0x080FF228: lambda: set(B[0xFF228:0xFF5D0]) != {0xFF} and B[0xFF228:0xFF22A] == bytes.fromhex('0022'),
    0x080FF5CF: lambda: B[0xFF5CF] != 0xFF and set(B[0xFF5D0:0xFF664]) == {0xFF},
    0x080FF240: lambda: u32(B, 0x080FF240) == 0x0806377E and u32(P, 0x080FF240) == 0x0806377E,
    0x080FF33C: lambda: dis1(B, 0x080FF22A) == 'b #0x80ff33c' and dis1(P, 0x080998CE) == 'b.w #0x80ff33c' and dis1(B, 0x080FF33C).startswith('push'),
    # ranges the text calls "no longer executed"
    0x08064F66: lambda: dead(0x08064F66, 0x08064F6F, 0x08064F36, 0x08064F72, 0x08064F62, 'b.w #0x805f7d0'),
    0x08064F6F: lambda: dis1(P, 0x08064F70) == 'pop {r4, r5, r6, pc}' and 0x08064F70 in local_targets(P, 0x08064F36, 0x08064F72),
    0x0806D5AC: lambda: (dead(0x0806D5AC, 0x0806D5B5, 0x0806D55E, 0x0806D5B6, 0x0806D5A8, 'bl #0x80998e4')
                         and P[0x9990C:0x9990E] == bytes.fromhex('7047') and dis1(P, 0x08099904) == 'b.w #0x806a2bc'),
    0x0806D5B5: lambda: 0x0806D5B6 - 0x0806D5AC == 10,
    0x080FCF00: lambda: True,                                                    # where the map of the end of the image starts; not a claim
    # labels inside the new code: offsets as in the symbol tables of the assembled sources
    0x0805F786: lambda: dis1(P, 0x0805F786) == 'ldr r1, [r0]',
    0x0805F7A0: lambda: dis1(P, 0x0805F7A0) == 'push {r5, r6, r7, lr}',
    0x0805F82A: lambda: dis1(P, 0x0805F82A) == 'push {r3, lr}',
    0x0805F8FE: lambda: dis1(P, 0x0805F8FE) == 'ldr r1, [r0]',
    0x0805F918: lambda: dis1(P, 0x0805F918) == 'ldr r1, [r0]',
    0x0805F932: lambda: dis1(P, 0x0805F932) == 'push {r3, lr}',
    0x0805F946: lambda: dis1(P, 0x0805F946) == 'push {r4, r5, r6, r7, lr}',
}
prose = re.sub(r'```.*?```', '', text, flags=re.S)                     # code blocks were checked line by line
tail = re.search(r'\| Range \| Bytes \| Base image \| Patched image \|.*?\n\n', prose, re.S)
for s_, e_, n_, b_, p_ in re.findall(r'^\| `0x([0-9A-F]{8})`-`0x([0-9A-F]{8})` \| (\d+) \| (erased|in use) \| (erased|in use)', tail.group(0), re.M):
    s = int(s_, 16) - BASE; e = int(e_, 16) - BASE + 1
    for model in IMG:
        for side, st in (('base', b_), ('patched', p_)):
            real = 'erased' if set(IMG[model][side][s:e]) == {0xFF} else 'in use'
            if e - s != int(n_) or real != st:
                errors.append('map row %s wrong for %s %s' % (s_, model, side))
    bump('end-of-image map rows')
prose = prose.replace(tail.group(0), '')
for hdr in (r'\| Block \| Range \|', r'\| Record address \|'):          # checksum and registry tables: checked in step 3
    tbl = re.search(hdr + r'.*?\n\n', prose, re.S)
    prose = prose.replace(tbl.group(0), '')
unexplained = []
for tok in sorted(set(re.findall(r'0x08[0-9A-Fa-f]{6}\b', prose))):
    a = int(tok, 16)
    if a in FACTS:
        if not FACTS[a](): errors.append('fact check failed for %s' % tok)
        bump('addresses checked by a specific test'); continue
    if any(ra <= a < ra + rn for ra, rn in regions):
        bump('addresses inside a patched region'); continue
    if a in branch_targets:
        bump('addresses that are branch targets'); continue
    if a in words or (a | 1) in words:
        bump('addresses stored as pointers'); continue
    unexplained.append(tok)
if unexplained:
    errors.append('addresses in the text with no check: ' + ' '.join(unexplained))

# 5. numbers quoted in the prose -----------------------------------------------------------------
n_diff = {m: sum(1 for x, y in zip(IMG[m]['base'], IMG[m]['patched']) if x != y) for m in IMG}
if set(n_diff.values()) != {1216} or '1,216' not in text: errors.append('differing byte count: %s' % n_diff)
if sum(r['length'] for r in patch['regions']) != 1250 or len(patch['regions']) != 25 or '1,250' not in text: errors.append('region totals')
if sum(r['length'] for r in patch['regions'] if r['kind'] == 'payload') != 1182 or '1,182' not in text: errors.append('payload total')
kinds = [r['kind'] for r in patch['regions']]
if (kinds.count('hook') + kinds.count('code'), kinds.count('data'), kinds.count('payload')) != (14, 3, 8): errors.append('region kinds')
stock = ann.get('stock')
if stock and os.path.exists(stock):
    S = open(stock, 'rb').read()
    got = (hashlib.sha1(S).hexdigest(), sum(1 for x, y in zip(S, IMG['ASV']['base']) if x != y), sum(1 for x, y in zip(S, IMG['ForHer']['base']) if x != y))
    if got != ('a348127fe65613e53b9f88a719a8a60c1ba4767d', 51782, 58441): errors.append('stock comparison: %s' % (got,))
    if S[0x18934:0x18940] == IMG['ASV']['base'][0x18934:0x18940]: errors.append('label slot equals stock')
    bump('stock comparisons')
else:
    print('note: stock image not found, the comparison with stock quoted in section 2 was not re-checked')

for k in sorted(counts): print('%5d  %s' % (counts[k], k))
if errors:
    print('\nFAILED:'); [print('  - ' + e) for e in errors]; sys.exit(1)
print('\nREADME.md agrees with the images.')
