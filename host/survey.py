"""Wi-Fi traffic per channel, to choose a quiet one for measurements. Only counts, levels and airtime are shown."""
import collections
from rfmon import *
from wifilog import frames
if __name__ == "__main__":
    m = Mon(); m.reset()
    for ch in range(1, 14):
        m.cmd("ch", ch); frames(m); L = []; n = 0; t = time.time()
        while time.time() - t < 1.5: time.sleep(.15); q = frames(m); L += q[0]; n += q[3]
        b = [f for f in L if f[3] == 0x80]; print(f"channel {ch:2}: {n/1.5:5.0f} frames/s, {len({f[4] for f in b})} beacon sources, airtime {sum(f[1] for f in L)/1.5e4:.1f} %, strongest {max((f[2] for f in L), default='-')} dBm", flush=True)
    m.reset()
