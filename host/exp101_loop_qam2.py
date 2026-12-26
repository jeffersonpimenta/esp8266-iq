"""exp94 again with and without the amplitude delay, new random symbols for every capture."""
from exp94_loop_qam import *
m = Mon(); O = []; ready(m, 0x40); seed = 100
for M, ns in ((8, 224), (8, 448), (4, 896), (8, 896)):
    R = {0: [], 175: []}
    for i in range(8):
        for d in R: seed += 1; s = syms(M, ns, seed); w = polar_words(wave(s), base, delay=d * 1e-9, seam=False); R[d].append(demod(duplex(m, np.r_[w, w]), s))
    for d, v in R.items(): O.append(dict(M=M * M, kbd=FS * ns / P / 1e3, delay_ns=d, evm=[round(q[0], 4) for q in v], err=sum(q[1] for q in v), n=8 * ns)); print(M * M, "QAM", O[-1]["kbd"], "kBd delay", d, "median EVM %.1f %%" % (100 * np.median(O[-1]["evm"])), "errors", O[-1]["err"], "/", 8 * ns, flush=True)
m.reset(); json.dump(O, open("../captures/exp101.json", "w"))
