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
        self.s = serial.Serial(port, 115200, timeout=4.5, write_timeout=3); time.sleep(.2); self.s.reset_input_buffer(); self.s.write(b"\n"); self.ping()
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
ELF3 = os.path.join(os.path.dirname(__file__), "../firmware-peer/.pio/build/peer/firmware.elf")
class Peer3(Peer):
    """register access and hidden functions of the ESP32-S3"""
    sym = None
    def rd(self, a, n=1): v = [int(x, 16) for x in self.cmd("r", hex(a), n).split()[1:]]; return v[0] if n == 1 else v
    def wr(self, a, v): return int(self.cmd("w", hex(a), hex(v & 0xffffffff)).split()[1], 16)
    def scan(self, a, n, reads=200): return [tuple(int(y, 16) for y in x.split(":")) for x in self.cmd("s", hex(a), n, reads).split()[1:]]
    def call_sym(self, f):
        """address of a symbol of the firmware"""
        if isinstance(f, str):
            if self.sym is None:
                import glob, subprocess
                nm = glob.glob(os.path.expanduser("~/.platformio/packages/toolchain-xtensa-esp-elf/bin/xtensa-esp32s3-elf-nm.exe"))[0]; o = subprocess.run([nm, ELF3], capture_output=True, text=True, check=True).stdout
                self.sym = {l.split()[2]: int(l.split()[0], 16) for l in o.splitlines() if len(l.split()) == 3}
            f = self.sym[f]
        return f
    def call(self, f, *args):
        f = self.call_sym(f); return int(self.cmd("x", hex(f), *[hex(x & 0xffffffff) for x in args]).split()[1], 16)
    def cap(self, a, n=8192):
        """uint32 samples and the sample rate"""
        self.s.reset_input_buffer(); self.s.write(f"c {a:#x} {n}\n".encode()); r = self.s.readline().split()
        if r[:1] != [b"BIN"]: raise RuntimeError(r)
        d = self.s.read(4 * n)
        if len(d) != 4 * n: raise RuntimeError(("short read", len(d)))
        return np.frombuffer(d, "<u4"), 1e6 * int(r[3]) * n / int(r[2])
    def load(self, w):
        w = np.asarray(w, "<u4"); self.cmd("l", len(w)); b = w.tobytes()
        for i in range(0, len(b), 1024): self.s.write(b[i:i + 1024]); self.s.flush(); time.sleep(.001)       # one large write loses data
        r = self.s.readline()
        if not r.startswith(b"OK"): raise RuntimeError(r)
        return len(w)
    def start(self, a, n, reps, cyc): self.cmd("u", hex(a), n, reps, cyc)
    def late(self): r = self.s.readline().split(); return int(r[1])
    def reset(self):
        """hardware reset through the USB bridge; also the safe way to end a transmission"""
        port = self.s.port; self.s.dtr = False; self.s.rts = True; time.sleep(.1); self.s.rts = False; time.sleep(.1); self.s.close(); time.sleep(2.5); self.__init__(port)
