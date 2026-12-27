"""Continuous narrowband I/Q from the ESP32-S3 (command n of firmware-peer)."""
from s3est import *
def stream(p, f, fs=100000, seconds=1., shift=6, fix=True):
    """I/Q around f steps of 156.25 kHz (either sign); returns samples, the rate, and a dict of the counters. fix: scale the samples that lost time at a restart"""
    cyc = round(240e6 / fs); n = int(seconds * 240e6 / cyc); p.wr(T1S3, 1 << 29 | 1 << 18 | f & 0x3ff); old = p.s.timeout; p.s.timeout = seconds + 3; p.s.reset_input_buffer(); p.s.write(f"n {cyc} {n} {shift}\n".encode()); r = p.s.readline().split()
    if r[:1] != [b"OK"]: raise RuntimeError(r)
    k = int(r[1]); d = p.s.read(4 * n); t = p.s.read_until(b"END") + p.s.readline(); p.s.timeout = old; p.wr(T1S3, 1 << 29); e = [int(v) for v in t[t.rfind(b"END") + 3:].split()] if b"END" in t else None
    if e is None or len(d) != 4 * n: raise RuntimeError(("stream", len(d), 4 * n, t[-60:]))
    v = np.frombuffer(d, "<i2").astype(float); x = v[0::2] + 1j * v[1::2]
    if fix: x[k::k] *= cyc / (cyc - e[4])
    return x, 240e6 / cyc, dict(zip(("samples", "late", "lost", "clipped", "dead", "overflow"), e), k=k)
