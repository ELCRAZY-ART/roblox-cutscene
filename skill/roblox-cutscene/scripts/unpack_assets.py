#!/usr/bin/env python3
"""unpack_assets.py - make downloaded Roblox files readable: undo gzip / zstd transport packing in place
and report what each file is.    python unpack_assets.py assets/      (pip install zstandard if needed)"""
import sys, os, gzip
d = sys.argv[1]
for f in sorted(os.listdir(d)):
    p = os.path.join(d, f)
    if not os.path.isfile(p) or f.endswith('.json'): continue
    b = open(p, 'rb').read(); how = 'plain'
    if b[:2] == b'\x1f\x8b': b = gzip.decompress(b); how = 'gzip'
    elif b[:4] == b'\x28\xb5\x2f\xfd':
        import zstandard; b = zstandard.ZstdDecompressor().decompressobj().decompress(b); how = 'zstd'
    kind = 'png' if b[:8] == b'\x89PNG\r\n\x1a\n' else 'jpeg' if b[:3] == b'\xff\xd8\xff' else ('mesh ' + b[:12].decode('latin1').strip()) if b[:7] == b'version' else 'unknown'
    if how != 'plain': open(p, 'wb').write(b)
    print('%-28s %-6s %-18s %d bytes' % (f, how, kind, len(b)))
