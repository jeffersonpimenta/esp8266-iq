"""Health of the link after experiments with registers: frames and tone from the ESP8266 at the ESP32-S3. Good: 20 of 20 frames, tone some hundred times above off."""
from s3est import *
from rfmon import *
from tx import *
p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); r = []
for _ in range(3): p.clear(); send8266(m, 20, 1500); time.sleep(.01); d, c = p.frames(); r.append((len(np.unique(d[:, 1])), round(float(np.median(d[:, 2]))) if len(d) else None))
ready(p); p.call("phy_force_rx_gain", 1, 30); q = lambda: round(float(np.median([abs(measure(p, 8, 1024)[0]) for _ in range(7)])))
with Tone(m, 16, 60): a = q()
m.cmd("ch", 11); print("frames of 20, rssi", r, "| tone", a, "off", q()); p.call("phy_force_rx_gain", 0, 0); off(p); p.reset(); m.reset()
