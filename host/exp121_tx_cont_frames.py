"""tx_cont_en() with real Wi-Fi frames: does the second board still receive them, at which level and spacing, and does the ESP8266 still receive? Short, reset after each round."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); O = []; R = (0x60000594, 0x60000598, 0x6000059c)
def rx8266():
    n = int(m.cmd("o").split()[1]); r = [[int(x) for x in m.s.readline().split()] for _ in range(n)]; return [x[2] for x in r if x[3] == 8]
def look(name, rnd):
    try:
        regs = [hex(m.rd(a)) for a in R]; p.clear(); bad = send8266(m, 60, 2500); time.sleep(.02); d, c = p.frames(); rx8266(); p.send(40, 3000); time.sleep(.02); b = rx8266()
        o = dict(state=name, round=rnd, refused=bad, got=len(d), rssi=round(float(d[:, 2].mean()), 1) if len(d) else None, crc_errors=c[2], gap_us=float(np.median(np.diff(d[:, 0]))) if len(d) > 2 else None, rx_n=len(b), rx=round(float(np.mean(b)), 1) if b else None, regs=regs)
    except Exception as e: o = dict(state=name, round=rnd, error=repr(e)[:200])
    O.append(o); print(o, flush=True); return "error" not in o
for rnd in range(3):
    m.reset(); m.cmd("ch", 11); p.ch(11); ok = look("before", rnd); m.call("tx_cont_en")
    if look("tx_cont_en", rnd): m.call("tx_cont_dis"); look("tx_cont_dis", rnd)
m.reset(); m.cmd("ch", 11); look("after reset", 9); m.reset(); json.dump(O, open("../captures/exp121.json", "w"))
