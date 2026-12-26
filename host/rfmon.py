"""Host side of the RF monitor."""
import os, re, subprocess, time
import numpy as np, serial
from serial.tools import list_ports

ELF = os.path.join(os.path.dirname(__file__), "../firmware/.pio/build/esp8266/firmware.elf")
NM = os.path.expanduser("~/.platformio/packages/toolchain-xtensa/bin/xtensa-lx106-elf-nm.exe")

def find_port():
    """RFMON_PORT, or the only USB serial port present"""
    if os.environ.get("RFMON_PORT"): return os.environ["RFMON_PORT"]
    p = [x.device for x in list_ports.comports() if x.vid]
    if len(p) != 1: raise RuntimeError(f"set RFMON_PORT; USB serial ports found: {p}")
    return p[0]

class Mon:
    def burst(self, n=14336):
        """7-bit IQ, twice the length of cap(); returns complex samples (full scale 64) and the sample rate"""
        old = self.rd(MUX); self.wr(MUX, 0x30)
        try:
            _, w, c = self.cmd("h", hex(ADC), n).split(); d = self.s.read(int(w) * 2)
        finally: self.wr(MUX, old)
        if len(d) != int(w) * 2: raise RuntimeError("short read")
        v = np.frombuffer(d, "<u2").astype(np.int32); s = lambda x: ((x & 0x7f) ^ 0x40) - 0x40
        return s(v >> 7) + 1j * s(v), 160e6 * int(w) / int(c)
    def __init__(self, port=None):
        port = port or find_port()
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
    def baud(self, rate):
        """change the UART speed on both sides; reset() goes back to 921600"""
        self.cmd("b", rate); time.sleep(.02); self.s.baudrate = rate; time.sleep(.05); self.s.reset_input_buffer()
    def link_errors(self, n=200000):
        """bytes missing and bytes wrong in a pseudo random test block"""
        x = 1; ref = np.empty(n, np.uint8)
        for i in range(n): x ^= x << 13 & 0xffffffff; x ^= x >> 17; x ^= x << 5 & 0xffffffff; ref[i] = x & 255
        t = self.s.timeout; self.s.timeout = 1 + 10 * n / self.s.baudrate; self.s.write(f"e {n}\n".encode()); d = np.frombuffer(self.s.read(n), np.uint8); self.s.timeout = t
        return n - len(d), int((d != ref[:len(d)]).sum())
    def reset(self):
        """pulse EN through RTS and wait for the monitor"""
        self.s.baudrate = 921600; self.s.dtr = False; self.s.rts = True; time.sleep(0.1); self.s.rts = False
        self.s.timeout = 0.4
        for _ in range(20):
            time.sleep(0.25); self.s.reset_input_buffer(); self.s.write(b"\np\n")
            if b"rfmon1" in self.s.readline(): self.s.timeout = 3; return
        raise RuntimeError("no monitor after reset")
    def hold_gain(self, on=True):
        """freeze the gain the AGC has chosen (0x60009a2c bit 21); apply the signal level you want first.
        Strong bursts outside the channel still change the gain (exp73); gain.set_gain() is better for measurements"""
        v = self.rd(0x60009a2c); self.wr(0x60009a2c, v | 1 << 21 if on else v & ~(1 << 21))
    def fixed_gain(self, ch=6, g=0xff):
        """PBUS debug mode; costs about 30 dB of SNR, prefer hold_gain()"""
        self.cmd("ch", ch); self.call(0x4000737c); self.call(0x4000754c, g)
    def tune(self, mhz, off=0):
        """any centre frequency: mhz plus off/1024 MHz. Set a channel first. Transmit only where you are allowed to"""
        self.call("set_rf_freq_offset", 1, mhz, off); time.sleep(.01)
    def ping(self): return self.cmd("p")
    def rd(self, a, n=1):
        v = [int(x, 16) for x in self.cmd("r", hex(a), n).split()[1:]]
        return v[0] if n == 1 else v
    def wr(self, a, v): return int(self.cmd("w", hex(a), hex(v)).split()[1], 16)
    def wrs(self, pairs):
        """many register writes, pipelined"""
        self.s.reset_input_buffer()
        for i in range(0, len(pairs), 24):
            q = pairs[i:i + 24]; self.s.write("".join(f"w {a:#x} {v:#x}\n" for a, v in q).encode())
            for _ in q:
                if not self.s.readline().startswith(b"OK"): raise RuntimeError("write failed")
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
    def load(self, words):
        w = np.asarray(words, "<u4"); self.cmd("l", len(w)); self.s.write(w.tobytes()); r = self.s.readline()
        if not r.startswith(b"OK"): raise RuntimeError(r)
        return len(w)
    def play_free(self, a, words, reps=1):
        """write words to register a as fast as possible; returns CPU cycles per word"""
        n = self.load(words); return int(self.cmd("u", hex(a), n, reps).split()[1]) / n
    def avg_burst(self, n=3270, tau=100e-9, flat=True):
        """complex burst from the 40 MSa/s estimator: averages of 10 samples, 4 MSa/s, at most 3270 samples.
        Q is read tau seconds after I; this is corrected here, and with flat also the droop of the averaging. Returns samples and rate"""
        self.wr(0x600005b8, 0); self.wr(0x600005b8, 1 << 18); self.s.reset_input_buffer()
        self.s.write(f"q {n}\n".encode()); r = self.s.readline().split()
        if r[:1] != [b"BIN"]: raise RuntimeError(r)
        fs = 160e6 / round(int(r[2]) / n); v = np.frombuffer(self.s.read(4 * n), "<i2").reshape(-1, 2); self.wr(0x600005b8, 0)
        d = np.diff(v, axis=0).astype(np.int16).astype(float); f = np.fft.rfftfreq(n - 1, 1 / fs); e = 1 / np.sinc(f / fs) if flat else 1
        return np.fft.irfft(np.fft.rfft(d[:, 0]) * e, n - 1) + 1j * np.fft.irfft(np.fft.rfft(d[:, 1]) * e * np.exp(-2j * np.pi * f * tau), n - 1), fs
    def stream(self, f, fs=20000, seconds=1.0, shift=10, irq=False):
        """continuous narrowband IQ around f Hz from the channel centre (rounded to 78.125 kHz, either sign); returns samples, (late reads, 0)"""
        self.wr(0x600005b8, 1 << 18 | round(f / 78125) & 0x3ff); cyc = round(160e6 / fs); n = int(seconds * fs); old = self.s.timeout
        self.s.reset_input_buffer(); self.s.timeout = seconds + 2
        self.s.write(f"n {cyc} {n} {shift} {int(irq)}\n".encode()); d = self.s.read(4 * n); r = self.s.readline(); self.s.timeout = old; self.wr(0x600005b8, 0)
        if len(d) != 4 * n or not r.startswith(b"OK"): raise RuntimeError(("stream", len(d), r))
        v = np.frombuffer(d, "<i2"); x = v[0::2] + 1j * v[1::2]; k = 128000 // cyc
        x[k::k] *= cyc / (cyc - 97)                          # the sample after an estimator restart misses 97 cycles
        return x, (int(r.split()[1]), 0)
    def tx_stream(self, base, dev, cyc):
        """send signed frequency deviations (78.125 kHz steps), one every cyc CPU cycles, while the PC feeds them; returns underruns.
        Needs the transmit path on (tx.Tone) and at most 10 s"""
        b = np.asarray(dev, np.int8).tobytes(); s = self.s; old = s.timeout; s.reset_input_buffer(); s.timeout = 2 + 512 * cyc / 160e6
        s.write(f"m {base:#x} {cyc} {len(b)}\n".encode())
        for i in range(0, len(b), 512):
            r = s.read(1)
            if r != b"R": raise RuntimeError((r + s.readline())[:60])
            s.write(b[i:i + 512])
        s.timeout = 4; s.readline(); r = s.readline(); s.timeout = old
        if not r.startswith(b"OK"): raise RuntimeError(r)
        return int(r.split()[1])
    def triggered(self, n=1024, ms=500):
        """like cap(ADC, n), but starts when the AGC reacts to a signal; None on timeout. Needs mux bits 2:0 = 010 (default)"""
        self.s.reset_input_buffer(); self.s.write(f"g {ADC:#x} {n} {ms}\n".encode()); r = self.s.readline().split()
        if r[:1] == [b"TIMEOUT"]: return None
        if r[:1] != [b"BIN"]: raise RuntimeError(r)
        d = self.s.read(4 * n); return np.frombuffer(d, "<u4"), 160e6 * n / int(r[2])
    def send_packet(self, text, f, dev=5000., att=48):
        """2-FSK packet, 4 kBd; needs the transmit path on (tx.Tone)"""
        self.load(np.frombuffer(text + bytes(-len(text) % 4), "<u4")); u = lambda h: round(h / 78125 * 65536) & 0xffffffff
        self.cmd("k", att, u(f), u(dev), len(text))
    def cap(self, a, n=4096, mode=0):
        """returns (uint32 samples, sample rate in Hz at 160 MHz CPU)"""
        _, w, c = self.cmd("c", hex(a), n, mode).split()
        d = self.s.read(int(w) * 4)
        if len(d) != int(w) * 4: raise RuntimeError("short read")
        return np.frombuffer(d, "<u4"), 160e6 * int(w) / int(c)

ADC, MUX = 0x60009830, 0x60009a28

def iq(w):
    """word -> complex: I is bits 19:10, Q is bits 9:0, both signed (exp01 fixed the order)"""
    s = lambda v: ((v.astype(np.int32) & 0x3ff) ^ 0x200) - 0x200
    return s(w >> 10) + 1j * s(w)

def spec(x, fs):
    """windowed spectrum, dBFS (full scale 512), DC removed"""
    x = x - x.mean(); w = np.blackman(len(x))
    X = np.fft.fftshift(np.fft.fft(x * w)) / w.sum() / 512
    return np.fft.fftshift(np.fft.fftfreq(len(x), 1 / fs)), 20 * np.log10(np.abs(X) + 1e-9)
