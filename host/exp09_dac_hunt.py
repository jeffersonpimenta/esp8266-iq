"""TX chain on, no tone. Flip every bit of a window; the HackRF is the witness. Usage: START END"""
import json, sys
from tx import *
from hackrf import HackRF
FC, FS = 2434e6, 16e6; A, Z = (int(x, 0) for x in sys.argv[1:3])
m = Mon(); m.reset(); m.cmd("ch", 6); m.s.timeout = 0.7; out = open(f"../captures/exp09_{A:x}.jsonl", "w"); n = bad = 0; t0 = time.time()
def seen(h):
    f, S = psd(h.fresh(2), FS, 1024); return float(np.median(S)), [(round((FC + a - 2437e6) / 1e6, 3), round(float(b), 1)) for a, b in peaks(f, S, 3)]
with HackRF(fs=FS, bw=14000000) as h:
    h.listen(FC, 16, 20); tx = Tone(m, tone=False); tx.__enter__()
    try:
        for a in range(A, Z, 4):
            if time.time() - t0 > 100: print("time limit at", hex(a)); break
            med, pk = seen(h); base = (med, pk)
            for b in range(32):
                try:
                    o = m.rd(a); rb = m.wr(a, o ^ 1 << b); med, pk = seen(h); m.wr(a, o)
                except RuntimeError:
                    bad += 1; print("hang", hex(a), b, flush=True); m.reset(); m.cmd("ch", 6); m.s.timeout = 0.7; tx.__enter__(); continue
                n += 1; out.write(json.dumps(dict(a=a, b=b, old=o, rb=rb, med=med, pk=pk, base=base)) + "\n")
                if pk[0][1] > base[1][0][1] + 8 or med > base[0] + 4:
                    print(f"{a:#x}.{b:<2} old {o:08x} took {rb != o:d} med {med:.0f} peaks {pk} | base {base[1][0]} med {base[0]:.0f}", flush=True)
    finally: tx.__exit__()
print(n, "flips", bad, "hangs", round(time.time() - t0), "s")
