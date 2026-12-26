"""Show functions of the linked firmware with resolved addresses. usage: linked.py DISASSEMBLY ELF FUNCTION [...]   (disassembly from objdump -d)"""
import re, sys, struct
d = open(sys.argv[2], 'rb').read(); sh, = struct.unpack_from('<I', d, 32); n, = struct.unpack_from('<H', d, 48); S = [struct.unpack_from('<10I', d, sh + 40 * i) for i in range(n)]
def w(a):
    for s in S:
        if s[1] == 1 and s[3] <= a < s[3] + s[5]: return struct.unpack_from('<I', d, s[4] + a - s[3])[0]
sy = {}; body = {}; cur = None
for l in open(sys.argv[1], errors='replace'):
    m = re.match(r'([0-9a-f]+) <(\w+)>:', l)
    if m: cur = m[2]; sy[int(m[1], 16)] = cur; body[cur] = []; continue
    m = re.match(r'\s*[0-9a-f]+:\t[0-9a-f ]+\t(.*)', l)
    if m and cur: body[cur].append(m[1].replace('\t', ' '))
for f in sys.argv[3:]:
    o = []
    for t in body.get(f, ['MISSING']):
        m = re.match(r'l32r (a\d+), ([0-9a-f]+)', t)
        if m: v = w(int(m[2], 16)); t = f"{m[1]}={v:#x}" + (f"<{sy[v]}>" if v in sy else '') if v is not None else t
        if not t.startswith(('memw', 'addi a1', 's32i.n a0, a1', 'l32i.n a0, a1')): o.append(t.replace('.n ', ' '))
    print('\n==', f, ';'.join(o)[:int(__import__("os").environ.get("MAX", 1250))])
