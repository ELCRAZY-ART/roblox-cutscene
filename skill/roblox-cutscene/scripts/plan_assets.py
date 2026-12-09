#!/usr/bin/env python3
"""plan_assets.py - turn the Studio rig dump into (1) rigs.json for avatar.py and (2) a download list.

    python plan_assets.py dump.json assets/

dump.json is what roblox/dump_rigs.luau returns. Rigs get tags A, B, ... in the order listed.
Writes assets/rigs.json  {tag: {name, skin, accessories: [{name, part, scale, rel}]}}
and    assets/downloads.json  [{"id": "<asset id>", "file": "A_head.mesh"}, ...]
Each id is then resolved through Open Cloud asset delivery and saved under that file name.
"""
import json, sys, os, re
dump = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
rigs, dl = {}, []
for i, r in enumerate(dump):
    tag = chr(ord('A') + i); spec = {'name': r['name'], 'skin': r['skin'], 'accessories': []}
    def want(aid, fname):
        if aid: dl.append({'id': str(aid), 'file': '%s_%s' % (tag, fname)})
    if r.get('head'): want(r['head'].get('mesh'), 'head.mesh'); want(r['head'].get('texture'), 'head.tex')
    want(r.get('shirt'), 'shirt.tex'); want(r.get('pants'), 'pants.tex')
    for k, a in enumerate(r.get('accessories', [])):
        if not a.get('mesh'): continue
        short = re.sub(r'[^a-z0-9]+', '', a['name'].lower().replace('accessory', ''))[:12] or 'acc'
        short = '%s%d' % (short, k)
        want(a['mesh'], short + '.mesh'); want(a.get('texture'), short + '.tex')
        spec['accessories'].append({'name': short, 'part': a['part'], 'scale': a.get('scale', [1, 1, 1]), 'rel': a['rel']})
    rigs[tag] = spec
json.dump(rigs, open(os.path.join(out, 'rigs.json'), 'w'), indent=1)
json.dump(dl, open(os.path.join(out, 'downloads.json'), 'w'), indent=1)
print('rigs:', {t: s['name'] for t, s in rigs.items()}, '| files to fetch:', len(dl))
