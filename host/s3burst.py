"""Bursts from the ESP32-S3 at any frequency: tuning with set_rf_freq_offset, trigger on the chip (command e of firmware-peer)."""
from s3est import *
from exp152_qam_to_s3 import fix
def tune(p, mhz, gain=50, khz=0):
    p.wr(CT, p.rd(CT) & ~3); par = p.call_sym("phy_param") + 243; w = p.rd(par & ~3); p.call("set_rf_freq_offset", w >> 8 * (par & 3) & 255, mhz, khz); time.sleep(.01); ready(p); p.wr(T1S3, 1 << 29 | 1 << 18); p.call("phy_force_rx_gain", 1, gain)
def wait(p, thresh, ms=1000, cyc=80, k=1200, extra=1, qd=21):
    """one array of complex samples over all runs (gaps filled, Q delay and droop corrected), the rate, time in us of the chip, late reads; or None. qd: cycles from the read of I to that of Q"""
    p.s.reset_input_buffer(); p.s.write(f"e {cyc} {k} {extra} {int(thresh)} {ms}\n".encode()); r = p.s.readline().split()
    if r[:2] == [b"OK", b"none"]: return None
    if r[:1] != [b"BIN"]: raise RuntimeError(r)
    n = int(r[1]); part = int(r[4]); d = p.s.read(4 * n)
    if len(d) != 4 * n: raise RuntimeError(("short read", len(d)))
    v = np.frombuffer(d, "<u4").reshape(extra + 1, k, 2); fs = 240e6 / cyc; x = np.diff(v, axis=1).astype(np.int32).astype(float); f = v[:, 0].astype(np.int32).astype(float); o = [x[0]]
    for a in range(1, extra + 1): first = f[a] * [cyc / part, cyc / (part + qd)]; lost = (o[-1][-1] + first) / 2; o += [lost[None], first[None], x[a]]
    y = np.concatenate(o); return fix(y[:, 0] + 1j * y[:, 1], fs), fs, int(r[3]), int(r[2]), part
def level(p, **k):
    """sum of |dI| over 32 samples in quiet runs: median of the runs' medians, and of their maxima"""
    o = []
    for _ in range(12): r = wait(p, 0, 100, extra=0, **k)[0]; n = len(r) // 32 * 32; s = abs(r.real[:n] - r.real.mean()).reshape(-1, 32).sum(1); o.append((np.median(s), s.max()))
    return np.median(o, 0)
