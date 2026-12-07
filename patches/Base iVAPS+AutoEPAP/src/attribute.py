# -*- coding: utf-8 -*-
"""Run the airbreak-plus S10 patcher and record which option wrote which bytes.

    python attribute.py <airbreak-plus checkout> <input image> <output image> <attribution.json> [patcher options...]

The patcher is imported unchanged; only its per-option wrapper is wrapped so that the firmware buffer is
compared before and after each option runs.  Output: {"<option>": [[start_offset, end_offset_exclusive], ...]}
with file offsets, ranges merged when closer than 1 byte, in the order the options ran.
"""
import importlib.util, json, os, sys


def changed_ranges(a, b):
    out = []
    n = len(a)
    step = 4096
    for base in range(0, n, step):
        if a[base:base + step] == b[base:base + step]:
            continue
        for i in range(base, min(base + step, n)):
            if a[i] != b[i]:
                if out and out[-1][1] == i:
                    out[-1][1] = i + 1
                else:
                    out.append([i, i + 1])
    return out


def main():
    repo, inp, outp, js = sys.argv[1:5]
    opts = sys.argv[5:]
    path = os.path.join(repo, 'python', 'patch-airsense.py')
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location('patch_airsense', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    record = {}
    orig = mod.apply_reported_patch

    def wrapped(option, method, args, detail_log=None, deprecated=None, method_args=()):
        asf = method.__self__.asf
        before = bytes(asf.fw)
        try:
            return orig(option, method, args, detail_log, deprecated, method_args)
        finally:
            r = changed_ranges(before, bytes(asf.fw))
            if r:
                record.setdefault(option, []).extend(r)

    mod.apply_reported_patch = wrapped
    rc = mod.main([inp, outp, 'PATCH', '--overwrite'] + opts)
    with open(js, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=0)
    return rc


if __name__ == '__main__':
    sys.exit(main())
