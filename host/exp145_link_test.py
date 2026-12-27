"""Does the ESP32 lose the data of command l? 40 loads with and without a playback in between; the tone stays off."""
from s3tx import *
p = Peer3(); w = np.arange(NW, dtype=np.uint32)
for play in (0, 1):
    bad = []; T = []
    for i in range(40):
        t = time.time()
        try:
            p.load(w); T.append(time.time() - t)
            if play: p.start(T1S3, NW, 40, 30); p.late()
        except Exception as e: bad.append((i, repr(e)[:50])); time.sleep(.3); p.s.reset_input_buffer()
        if len(bad) > 3: break
    print("with playback" if play else "loads only", "runs", i + 1, "median %.3f s" % np.median(T), "failures", bad, flush=True)
print(p.ping())
