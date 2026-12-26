"""Packet loss on channel 11 after a full restart (channel, transmitter, gain) each time: level, time of each bad packet, Wi-Fi frames heard."""
import json
from exp63_held_gain import *
from wifilog import frames
def timed(m, sec):
    """like listen(), with the PC time of each line"""
    m.s.reset_input_buffer(); m.s.timeout = sec + 3; m.s.write(f"d {int(sec*1000)}\n".encode()); t0 = time.time(); L = []
    while True:
        l = m.s.readline()
        if l.startswith(b"OK") or not l: return L, l.decode().split()[1:]
        L.append((round(time.time() - t0, 3), l.strip()))
O = []; m = Mon(); m.reset()
with HackRF(fs=FS, bw=1750000) as h:
    for i in range(16):
        v = (20, 10)[i % 2]; m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); m.wr(0x600005b8, 1 << 18 | 16); h.tx(2462e6 + 1.25e6 - 51e3, v, w); time.sleep(.1); m.hold_gain(); g, _ = index(m); frames(m)
        L, r = timed(m, 2.5); F = frames(m); p = [int(l.split()[2]) for _, l in L if l.startswith(b"PKT")]
        O.append(dict(vga=v, gain_index=g, good=int(r[0]), bad=int(r[1]), level=[min(p), float(np.median(p)), max(p)] if p else None, bad_at=[t for t, l in L if l == b"BAD"], wifi_frames=F[3])); print(O[-1], flush=True)
m.wr(0x600005b8, 0); m.reset(); json.dump(O, open("../captures/exp64.json", "w"))
for v in (20, 10): q = [o for o in O if o["vga"] == v]; print("VGA", v, "bad", sum(o["bad"] for o in q), "of", sum(o["bad"] + o["good"] for o in q))
