"""Free running captures (1.25 ms) while the ESP32 sends 6 Mbit/s frames all the time: whole frames with their preamble. usage: channel count label"""
import sys
from peer import *
from rfmon import *
ch, cnt, lab = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; p = Peer(); m = Mon(); m.reset(); m.cmd("ch", ch); p.ch(ch); X = []; end = 0; p.s.timeout = 4
for _ in range(cnt):
    if time.time() > end:
        if end: p.s.readline()
        p.s.write(b"t 1500 1000 11 100\n"); end = time.time() + 1.4; time.sleep(.03)
    X.append(iq(m.cap(ADC, 7168)[0]).astype(np.complex64))
p.s.readline(); m.reset(); X = np.array(X); np.savez_compressed(f"../captures/exp135_{lab}.npz", x=X, ch=ch)
