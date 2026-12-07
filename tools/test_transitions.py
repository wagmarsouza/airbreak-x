#!/usr/bin/env python3
"""Rebuild exact reachable patch transitions in memory; never flash or save firmware."""
from pathlib import Path
import argparse
import binascii
import hashlib
import json
from verify_repository import ROOT, region_bytes


def transform(folder, patch, data, model, before, after):
    if len(data) != patch['image_size']:
        raise ValueError('image size mismatch')
    output = bytearray(data)
    base = int(patch['base_address'], 16)
    for r in patch['regions']:
        off = int(r['address'], 16)-base
        if bytes(output[off:off+r['length']]) != region_bytes(folder, r, before, model):
            raise ValueError('unexpected original region bytes: '+r['id'])
        output[off:off+r['length']] = region_bytes(folder, r, after, model)
    for start, length in patch['crc_blocks']:
        off, size = int(start, 16), int(length, 16)
        end = off+size-2
        crc = binascii.crc_hqx(output[off:end], 0xffff)
        output[end:end+2] = crc.to_bytes(2, 'big')
        if binascii.crc_hqx(output[off:off+size], 0xffff):
            raise ValueError('CRC failure')
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock', required=True, type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    data = args.stock.read_bytes()
    stock_sha = hashlib.sha1(data).hexdigest()
    if stock_sha != 'a348127fe65613e53b9f88a719a8a60c1ba4767d':
        raise SystemExit('REFUSED: expected SX567-0401 stock SHA-1 a348127fe65613e53b9f88a719a8a60c1ba4767d')
    images = {stock_sha: data}
    pending = []
    results = []
    for p in sorted((ROOT/'patches').rglob('patch.json')):
        d = json.loads(p.read_text(encoding='utf-8-sig'))
        pending.extend((p.parent,d,model,info) for model,info in d['models'].items())
    while pending:
        remaining = []
        progressed = False
        for folder, patch, model, info in pending:
            if info['input_sha1'] not in images:
                remaining.append((folder,patch,model,info))
                continue
            progressed = True
            result = {'path':folder.relative_to(ROOT).as_posix(),'model':model,
                      'input_sha1':info['input_sha1'],'output_sha1':info['output_sha1']}
            try:
                src = images[info['input_sha1']]
                out = transform(folder,patch,src,model,'old','new')
                if hashlib.sha1(out).hexdigest() != info['output_sha1']:
                    raise ValueError('output SHA-1 mismatch')
                reverted = transform(folder,patch,out,model,'new','old')
                if reverted != src:
                    raise ValueError('reversal did not reproduce input')
                images[info['output_sha1']] = out
                result['status'] = 'passed'
            except (ValueError, KeyError, OSError) as error:
                result.update(status='failed',error=str(error))
            results.append(result)
        pending = remaining
        if not progressed:
            break
    for folder,patch,model,info in pending:
        results.append({'path':folder.relative_to(ROOT).as_posix(),'model':model,
                        'input_sha1':info['input_sha1'],'output_sha1':info['output_sha1'],
                        'status':'not_tested','reason':'exact input is not reachable from the supplied stock using packaged transitions'})
    summary = {status:sum(r['status']==status for r in results) for status in ['passed','failed','not_tested']}
    report = {'scope':'offline apply/revert, expected region bytes, image hashes and block CRCs; no emulation or hardware',
              'stock_sha1':stock_sha,'total_transitions':len(results),'summary':summary,'results':results}
    if args.report:
        args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'total_transitions':len(results),**summary}))
    return 1 if summary['failed'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
