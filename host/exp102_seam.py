"""Where are the last symbol errors? With and without a continuous phase between passes; new symbols for every capture."""
from exp94_loop_qam import *
m = Mon(); O = []; ready(m, 0x40); seed = 500
for M, ns in ((8, 224), (8, 448), (4, 896), (8, 896)):
    R = {False: [], True: []}; pos = {False: [], True: []}
    for i in range(8):
        for j in R:
            seed += 1; s = syms(M, ns, seed); w = polar_words(wave(s), base, seam=j); q = demod(duplex(m, np.r_[w, w]), s); R[j].append(q); A = np.unique(np.round(s, 6)); b = np.flatnonzero(A[abs(q[3][:, None] - A).argmin(1)] != np.round(s, 6)); pos[j] += [int(v) if v < ns / 2 else int(v) - ns for v in b]
    for j, v in R.items(): O.append(dict(M=M * M, kbd=FS * ns / P / 1e3, seam=j, evm=[round(q[0], 4) for q in v], err=sum(q[1] for q in v), n=8 * ns, error_positions=pos[j])); print(M * M, "QAM", O[-1]["kbd"], "kBd joined" if j else "kBd phase step", "median EVM %.1f %%" % (100 * np.median(O[-1]["evm"])), "errors", O[-1]["err"], "/", 8 * ns, "at symbols", pos[j][:24], flush=True)
m.reset(); json.dump(O, open("../captures/exp102.json", "w"))
