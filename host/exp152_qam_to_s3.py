"""QAM from the ESP8266 (tone generator, 13.3 MSa/s) received by the ESP32-S3 through its running estimator (4 MSa/s). Q is read later than I: corrected. No SDR."""
import json, s3tx
from exp151_s3_burst import *
from loopback import polar_words, FORCE
TAU = 87e-9; s3tx.NR, s3tx.FR8 = 1200, 4e6                                       # period 300 us: 4000 words of 75 ns, 1200 samples
def fix(x, fs, tau=TAU):
    """Q back in time by tau (from exp151), and the droop of the averaging over one sample"""
    n = len(x); f = np.fft.fftfreq(n, 1 / fs); q = np.fft.ifft(np.fft.fft(x.imag) * np.exp(-2j * np.pi * f * tau)).real; return np.fft.ifft(np.fft.fft(x.real + 1j * q) / np.sinc(f / fs))
if __name__ == "__main__":
    p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 40); O = []; base = 8
    try:
        for t in (16, -8, 20):
            with Tone(m, t & 0x3ff, 60): x, fs, l = burst(p)
            m.cmd("ch", 11); r = []
            for y in (x, fix(x, fs), fix(x, fs, -TAU)): y = y - y.mean(); S = 20 * np.log10(abs(np.fft.fft(y * np.blackman(len(y))))); f = np.fft.fftfreq(len(y), 1 / fs); i = int(S.argmax()); r.append(round(float(S[abs(f + f[i]).argmin()] - S[i]), 1))
            print("tone", t * 78.125, "kHz: image raw, corrected, corrected the wrong way", r)
        with Tone(m, base, 60, 0):
            m.call(FORCE, 7, 1, 0x0f)
            for M, ns in ((2, 50), (8, 50), (4, 100), (8, 100), (4, 200), (8, 200)):
                R = []
                for i in range(6):
                    s = s3tx.syms(M, ns, 9000 + 10 * ns + i); w = polar_words(s3tx.wave(s, 4000), base, clocks=6, delay=.217e-6); m.load(w); m.s.reset_input_buffer(); m.s.write(f"u 0x600005b8 4000 300\n".encode()); time.sleep(.03); x, fs, l = burst(p); c = int(m.s.readline().split()[1]) / 4000; x = fix(x, fs); R.append(s3tx.demod((x - x.mean())[150:], s, base * 78125 - 31e3))
                bad = s3tx.demod((x - x.mean())[150:], s3tx.syms(M, ns, 1), base * 78125 - 31e3); m.wr(0x600005b8, 0)
                O.append(dict(M=M * M, kbd=round(ns / .3, 1), evm=[round(r[0], 4) for r in R], err=sum(r[1] for r in R), n=6 * ns, wrong=[round(bad[0], 2), bad[1]], cfo=[round(r[2] - base * 78125) for r in R][:3], cyc=c, late=l)); print(O[-1], flush=True)
    finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
    json.dump(O, open("../captures/exp152.json", "w"))
