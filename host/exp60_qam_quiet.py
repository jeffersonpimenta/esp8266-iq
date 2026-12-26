"""exp55 on the quiet channel 11: QAM received with averaged bursts (4 MSa/s) and with raw samples (5.71 MSa/s), interleaved, same number of periods, strong to weak."""
import json
import exp35_rx_qam as E
from exp35_rx_qam import *
def dem(x, fs, s): E.FE, E.P = fs, round(T * fs); return E.demod(x[:3 * E.P], s, OFF)
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 11); O = []
    with HackRF(fs=HS, bw=7000000) as h:
        for M, v in ((8, 40), (8, 30), (4, 25), (4, 20), (2, 15), (2, 10)):
            s = syms(M, 252); m.hold_gain(False); h.stop(); h.tx(2462e6 + 2 * OFF, v, wave(s)); time.sleep(.15); m.hold_gain(); R = {"avg": [], "raw": []}
            for _ in range(4):
                x, fs = m.avg_burst(); R["avg"].append(dem(x, fs, s)); d, _ = m.cap(ADC, 4400); R["raw"].append(dem(iq(d), 160e6 / 28, s)); w = dem(x, fs, syms(M, 252, 77))[0]
            for k, L in R.items():
                r = dict(M=M * M, vga=v, kind=k, evm=[round(q[0], 4) for q in L], err=sum(q[1] for q in L), n=sum(q[2] for q in L), wrong=w); O.append(r); print(r, flush=True)
    m.reset(); json.dump(O, open("../captures/exp60.json", "w"))
