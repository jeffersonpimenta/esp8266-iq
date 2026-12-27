"""The candidates of exp164 one by one, on and off in turn: frames received by the ESP32-S3 and frames it sends, counted by the ESP8266. Forced receiver gain: with the AGC free reception failed that day without any change of bits."""
import json
from peer import *
from rfmon import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); O = []; N = 20
def fresh(): p.ch(1); p.ch(11); p.call('phy_force_rx_gain', 1, 30)
fresh()
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return len([x for x in r if x[3] == 8])
def both():
    p.clear(); bad = send8266(m, N, 1500); time.sleep(.004); r = len(np.unique(p.frames()[0][:, 1])); rx8266(); t = 0; s = 0
    for _ in range(2): s += 10 - p.send(10, 2000, 11); t += rx8266()
    return r / max(1, N - bad), t / max(1, s)
try:
    print('reference', [both() for _ in range(3)])
    for a, b in ((0x600060c0, 0), (0x6000608c, 26), (0x60006074, 8), (0x60006078, 9), (0x60006078, 20), (0x60006110, 24), (0x60006074, 17), (0x60006074, 15), (0x60006074, 20), (0x60006074, 12)):
        v = p.rd(a); on = []; of = []
        for _ in range(3): p.wr(a, v & ~(1 << b)); of.append(both()); p.wr(a, v); on.append(both())
        if np.mean(on, 0)[0] < .7: p.reset(); fresh(); note = "needed a reset or channel change"
        else: note = ""
        O.append((hex(a), b, of, on)); print(hex(a), "bit", b, "| off: receives %.2f sends %.2f" % tuple(np.mean(of, 0)), "| on: receives %.2f sends %.2f" % tuple(np.mean(on, 0)), note, flush=True)
finally: p.reset(); m.reset(); json.dump(O, open("../captures/exp165.json", "w"))
