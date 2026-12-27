"""Host side of the second board (firmware-peer, ESP32-S3 with native USB). The ESP8266 is found by its USB bridge, unless RFMON_PORT is set."""
import os, time
import numpy as np, serial
from serial.tools import list_ports
_p = [x for x in list_ports.comports() if x.vid]
if not os.environ.get("RFMON_PORT"):
    _q = [x.device for x in _p if x.vid != 0x303A]
    if len(_q) == 1: os.environ["RFMON_PORT"] = _q[0]
class Peer:
    def __init__(self, port=None):
        port = port or os.environ.get("PEER_PORT") or next(x.device for x in _p if x.vid == 0x303A)
        self.s = serial.Serial(port, 115200, timeout=2); time.sleep(.2); self.s.reset_input_buffer(); self.s.write(b"\n"); self.ping()
    def cmd(self, *a):
        self.s.reset_input_buffer(); self.s.write((" ".join(map(str, a)) + "\n").encode()); r = self.s.readline().decode("latin1").strip()
        if not r.startswith("OK"): raise RuntimeError((a, r))
        return r
    def ping(self): return self.cmd("p")
    def ch(self, n): self.cmd("ch", n)
    def clear(self): self.cmd("z")
    def frames(self):
        """rows us, seq, rssi, noise, rate, mode, len; and (test frames, other frames, crc errors)"""
        r = [int(v) for v in self.cmd("o").split()[1:]]; d = [[int(v) for v in self.s.readline().split()] for _ in range(r[0])]
        return np.array(d, float).reshape(-1, 7), tuple(r[1:])
    def csi(self):
        """rows of (us, sequence control, rssi, noise, complex subcarriers)"""
        o = []
        for _ in range(int(self.cmd("k").split()[1])):
            f = self.s.readline().split(); b = np.frombuffer(bytes.fromhex(f[5].decode()), np.int8).astype(float); o.append((int(f[0]), int(f[1]), int(f[2]), int(f[3]), b[1::2] + 1j * b[0::2]))
        return o
    def send(self, count, gap_us, rate=0, length=100):
        old = self.s.timeout; self.s.timeout = 3 + count * gap_us * 1.5e-6
        try: return int(self.cmd("t", count, gap_us, rate, length).split()[1])
        finally: self.s.timeout = old
def send8266(m, count=100, gap_us=3000, length=100):
    """marked frames from the ESP8266; returns the number the SDK refused"""
    old = m.s.timeout; m.s.timeout = 3 + count * gap_us * 1.5e-6
    try: return int(m.cmd("i", count, gap_us, length).split()[1])
    finally: m.s.timeout = old
