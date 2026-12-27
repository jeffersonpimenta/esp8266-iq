"""ESP32-S3: words of the radio blocks whose bits change by themselves, with the number of live bits. Reads only."""
import json
from peer import *
p = Peer3(); p.ch(1); O = {}
for base, n in ((0x6001c000, 1024), (0x6001d000, 256), (0x60006000, 256)):
    for a in range(base, base + 4 * n, 128):
        try: r = p.scan(a, 32, 150)
        except Exception as e: print(hex(a), repr(e)[:80]); continue
        for i, (lo, hi) in enumerate(r):
            v = lo ^ hi
            if bin(v).count("1") >= 6: O[hex(a + 4 * i)] = [hex(v), bin(v).count("1")]
for a, v in sorted(O.items(), key=lambda q: -q[1][1]): print(a, v)
json.dump(O, open("../captures/exp139.json", "w"))
