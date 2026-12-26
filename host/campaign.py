"""Resumable unattended sweeps. Usage: campaign.py JOB [JOB...]

Every finished unit is one line in captures/JOB.jsonl; a restart skips units already there.
A crash or hang of the chip is recorded as a result and followed by a hardware reset.
Create captures/STOP to stop cleanly. captures/heartbeat.json shows progress.
Flips are limited to baseband/RF windows: never SPI, eFuse, RTC, GPIO or UART registers.
"""
import ctypes, json, os, sys
from rfmon import *

CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../captures")
FLIP = [(0x60009800, 0x60009e00), (0x60000540, 0x60000600)]   # [start, end)

def feat(w):
    x = iq(w)
    return dict(si=float(x.real.std()), sq=float(x.imag.std()), mi=float(x.real.mean()), mq=float(x.imag.mean()),
                a=int(np.bitwise_and.reduce(w)), o=int(np.bitwise_or.reduce(w)),
                rep=float(np.mean(w[1:] == w[:-1])), w=[int(v) for v in w[:8]])

def job_readmap(m):
    """read-only: constant and changing bits of each peripheral word, 16 words at a time"""
    skip = {0x60000000, 0x60000f00}                            # UART FIFOs
    # Pages the SDK uses. Above 0x60002000 every second 64-byte block hangs the chip, so no blind sweep there.
    for base, end in ((0x60000000, 0x60002000), (0x60009000, 0x6000b000), (0x3ff00000, 0x3ff01000), (0x3ff20000, 0x3ff22000)):
        for a in range(base, end, 64):
            if a not in skip: yield hex(a), lambda a=a: m.scan(a, 16, 60)

def job_flip(m):
    """flip one bit, watch the ADC word, restore. Baseline is stored every 32 flips."""
    def unit(a, b):
        old = m.rd(a); rb = m.wr(a, old ^ (1 << b))
        try: d = m.cap(ADC, 512)[0]
        finally: back = m.wr(a, old)
        return dict(old=old, rb=rb, back=back, **feat(d))
    for s, e in FLIP:
        for a in range(s, e, 4):
            yield f"base-{a:#x}", lambda: feat(m.cap(ADC, 512)[0])
            for b in range(32): yield f"{a:#x}.{b}", lambda a=a, b=b: unit(a, b)

def run(name):
    path = os.path.join(CAP, name + ".jsonl"); done = set()
    if os.path.exists(path):
        for l in open(path):
            try: done.add(json.loads(l)["k"])
            except ValueError: pass                            # torn last line
    m = Mon(); m.reset(); m.s.timeout = 0.7; m.fixed_gain(); t0 = time.time(); n = bad = streak = 0
    with open(path, "a") as f:
        for k, fn in globals()["job_" + name](m):
            if os.path.exists(os.path.join(CAP, "STOP")): print("STOP file"); return
            if k in done: continue
            try: r = dict(k=k, r=fn()); streak = 0
            except (RuntimeError, ValueError, IndexError) as e:
                r = dict(k=k, err=str(e)[:200]); bad += 1; streak += 1
                if streak > 25: raise RuntimeError("25 failures in a row")
                m.reset(); m.s.timeout = 0.7; m.fixed_gain()
            f.write(json.dumps(r) + "\n"); f.flush(); n += 1
            if n % 100 == 0:
                json.dump(dict(job=name, at=k, n=n, bad=bad, s=time.time() - t0, time=time.ctime()),
                          open(os.path.join(CAP, "heartbeat.json"), "w"))
    print(f"{name}: {n} units, {bad} failures, {time.time()-t0:.0f} s")

if __name__ == "__main__":
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # keep the PC awake while running
    for j in sys.argv[1:]: run(j)
