"""Does the ROM tone generator reach the antenna? HackRF at 2434 MHz, ESP LO at 2437 MHz."""
from tx import *
from hackrf import HackRF
FC, FS = 2434e6, 16e6
def look(h, tag, lna=0, vga=0):
    x = h.rx(FC, 160000, lna=lna, vga=vga)[80000:]; f, S = psd(x, FS)
    print(f"{tag:34} med {np.median(S):6.1f} max|x| {abs(x).max():.2f} | " + "  ".join(f"{(FC+a-2437e6)/1e6:+.3f}:{b:.0f}" for a, b in peaks(f, S)), flush=True)
m = Mon(); m.reset(); m.cmd("ch", 6); print("regs idle", [hex(m.rd(a)) for a in (T1, T2, T3)])
with HackRF(fs=FS, bw=14000000) as h:
    look(h, "idle")
    with Tone(m, tone=False): look(h, "TX chain on, no tone")
    for f, a, g in ((64, 40, 0), (64, 0, 0), (32, 0, 0), (0, 0, 0), (0x3c0, 0, 0)):
        with Tone(m, f, a, g): r = hex(m.rd(T1)); look(h, f"f={f:#x} att={a} gain={g:#x} reg={r}")
    look(h, "idle after")
print(m.ping())
