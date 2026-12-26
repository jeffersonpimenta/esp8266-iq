"""Host side of the RF monitor."""
import os, re, subprocess, time
import numpy as np, serial

ELF = os.path.join(os.path.dirname(__file__), "../firmware/.pio/build/esp8266/firmware.elf")
NM = os.path.expanduser("~/.platformio/packages/toolchain-xtensa/bin/xtensa-lx106-elf-nm.exe")

class Mon:
    def __init__(self, port="COM13"):
        s = self.s = serial.Serial(baudrate=921600, timeout=2)
        s.port, s.dtr, s.rts = port, False, False
        s.open()
        for _ in range(12):            # opening the port may reset the board
            time.sleep(0.25); s.reset_input_buffer(); s.write(b"\np\n"); s.timeout = 0.4
            if b"rfmon1" in s.readline(): break
        else: raise RuntimeError("no monitor on " + port)
        s.timeout = 3
        self.sym = None
    def cmd(self, *a):
        self.s.reset_input_buffer()
        self.s.write((" ".join(str(x) for x in a) + "\n").encode())
        r = self.s.readline().decode("latin1").strip()
        if not r.startswith(("OK", "BIN")): raise RuntimeError(f"{a} -> {r!r}")
        return r
    def ping(self): return self.cmd("p")
    def rd(self, a, n=1):
        v = [int(x, 16) for x in self.cmd("r", hex(a), n).split()[1:]]
        return v[0] if n == 1 else v
    def wr(self, a, v): return int(self.cmd("w", hex(a), hex(v)).split()[1], 16)
    def scan(self, a, n, reads=200):
        return [tuple(int(y, 16) for y in x.split(":")) for x in self.cmd("s", hex(a), n, reads).split()[1:]]
    def call(self, f, *args):
        if isinstance(f, str):
            if self.sym is None:
                o = subprocess.run([NM, ELF], capture_output=True, text=True, check=True).stdout
                self.sym = {l.split()[2]: int(l.split()[0], 16) for l in o.splitlines() if len(l.split()) == 3}
            f = self.sym[f]
        return int(self.cmd("x", hex(f), *[hex(x & 0xffffffff) for x in args]).split()[1], 16)
    def play(self, a, words, cyc, reps=1):
        """write words to register a, one every cyc CPU cycles; returns late writes"""
        w = np.asarray(words, "<u4"); self.cmd("l", len(w)); self.s.write(w.tobytes())
        r = self.s.readline()
        if not r.startswith(b"OK"): raise RuntimeError(r)
        return int(self.cmd("t", hex(a), len(w), reps, cyc).split()[1])
    def cap(self, a, n=4096, mode=0):
        """returns (uint32 samples, sample rate in Hz at 160 MHz CPU)"""
        _, w, c = self.cmd("c", hex(a), n, mode).split()
        d = self.s.read(int(w) * 4)
        if len(d) != int(w) * 4: raise RuntimeError("short read")
        return np.frombuffer(d, "<u4"), 160e6 * int(w) / int(c)

ADC = 0x60009830

def iq(w):
    """word -> complex: low 10 bits + 1j * next 10 bits, both signed"""
    s = lambda v: ((v.astype(np.int32) & 0x3ff) ^ 0x200) - 0x200
    return s(w) + 1j * s(w >> 10)

def spec(x, fs):
    """windowed spectrum, dBFS (full scale 512), DC removed"""
    x = x - x.mean(); w = np.blackman(len(x))
    X = np.fft.fftshift(np.fft.fft(x * w)) / w.sum() / 512
    return np.fft.fftshift(np.fft.fftfreq(len(x), 1 / fs)), 20 * np.log10(np.abs(X) + 1e-9)
