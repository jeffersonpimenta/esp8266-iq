"""The chip finds the preambles itself (command v): speed, and the position of the training field; control with the ESP32 silent."""
import sys
from peer import *
from rfmon import *
import preamble as P
PRE = 112
def preambles(m, count, ms=3000):
    """times (us), levels, samples (rows), and (found, captures, ms)"""
    s = m.s; s.reset_input_buffer(); s.write(f"v {count} {ms}\n".encode()); T, L, X = [], [], []
    while True:
        r = s.readline().split()
        if r[:1] == [b"OK"]: return np.array(T), np.array(L), np.array(X), tuple(int(v) for v in r[1:])
        if r[:1] != [b"F"]: raise RuntimeError(r)
        T.append(int(r[1])); L.append(int(r[2])); X.append(iq(np.frombuffer(s.read(4 * PRE), "<u4")))
if __name__ == "__main__":
    p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 1); p.ch(1); m.s.timeout = 5
    T, L, X, c = preambles(m, 200, 2000); print("silent: found %d in %d captures, %d ms" % c)
    p.s.write(b"t 1500 1000 11 100\n"); time.sleep(.05); T, L, X, c = preambles(m, 200, 2500); print("sending: found %d in %d captures, %d ms" % c, "level median", np.median(L)); p.s.timeout = 4; p.s.readline()
    r = np.array([P.find(x, 30e3, t0=5e-6, t1=18e-6, step=50e-9) for x in X[:80]]); print("corr median %.3f, share above 0.6: %.2f" % (np.median(r[:, 1]), np.mean(r[:, 1] > .6)), "T1 us percentiles 1 50 99", np.percentile(r[:, 0] * 1e6, (1, 50, 99)).round(2)); m.reset()
