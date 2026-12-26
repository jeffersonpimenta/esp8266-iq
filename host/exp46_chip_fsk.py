"""Packets demodulated by the ESP8266 itself. The HackRF sends 2-FSK, 4 kBd, +/-5 kHz; the PC only reads text."""
import json, re, collections
from rfmon import *
from hackrf import HackRF
FS, BD, DEV = 2e6, 4000, 5e3
def crc(b):
    c = 0xffff
    for x in b:
        c ^= x << 8
        for _ in range(8): c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xffff
    return c
def packet(msg): b = bytes([len(msg)]) + msg; return b"\xaa" * 6 + b"\x2d\xd4" + b + crc(b).to_bytes(2, "big")
def wave(msgs, gap=40):
    s = []
    for x in msgs: s += list(np.unpackbits(np.frombuffer(packet(x), np.uint8)) * 2. - 1) + [0.] * gap
    f = np.repeat(s, int(FS / BD)); return .9 * np.exp(2j * np.pi * np.cumsum(f) * DEV / FS) * (f != 0)
def listen(m, sec):
    m.s.reset_input_buffer(); m.s.timeout = sec + 3; m.s.write(f"d {int(sec*1000)}\n".encode()); L = []
    while True:
        l = m.s.readline()
        if l.startswith(b"OK") or not l: return L, l.decode().split()[1:]
        L.append(l.strip())
if __name__ == "__main__":
    msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; w = wave(msgs); T = len(w) / FS; O = []
    m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); m.wr(0x600005b8, 1 << 18 | 16)
    with HackRF(fs=FS, bw=1750000) as h:
        for name, df, v, neg in (("strong", 0, 38, 0), ("off", 0, None, 0), ("medium", 0, 25, 0), ("weak", 0, 15, 0), ("weaker", 0, 5, 0), ("weakest", 0, 0, 0), ("+2 kHz", 2e3, 38, 0), ("-2 kHz", -2e3, 38, 0), ("200 kHz away", 2e5, 38, 0)):
            m.hold_gain(False)
            if v is None: h.stop()
            else: h.stop(); h.tx(2438.25e6 - 51e3 + df, v, w); time.sleep(.1)
            m.hold_gain(); L, r = listen(m, 4); c = collections.Counter(re.sub(rb"^PKT \d+ -?\d+ ", b"", l) for l in L if l.startswith(b"PKT")); known = sum(c[x] for x in msgs)
            O.append(dict(case=name, vga=v, sent=0 if v is None else round(3 * 4 / T), good=r[0], bad=r[1], late=r[2], text_ok=known, text_unknown=sum(c.values()) - known)); print(O[-1], L[:3] if name == "strong" else "", flush=True)
    m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp46.json", "w"))
