// RF monitor for ESP8266 PHY exploration. ASCII commands in, "OK ..." / "ERR ..." out.
// All numbers are hex or decimal (strtoul base 0).
//   p                       ping
//   r ADDR [N]              read N words
//   w ADDR VAL              write word
//   x ADDR A0..A9           call function at ADDR, prints return value
//   c ADDR N MODE           capture N reads of ADDR, interrupts off; binary reply
//                           "BIN words cycles\n" + words*4 bytes
//                           MODE 0: uniform loop. MODE 1: 8x unrolled (faster, not uniform)
//   u ADDR N REPS           write the loaded buffer to ADDR without pacing, returns cycles per pass
//   n CYC COUNT SHIFT IRQ       narrowband stream from the I/Q estimator: COUNT x int16 I, Q, then "OK late"
//   b BAUD                  answer OK, then change the UART speed (a reset restores 921600)
//   e N                     send N pseudo random bytes (xorshift32, seed 1) to check the link
//   m BASE CYC COUNT        transmit stream: signed bytes from the UART move the frequency word of T1; "R" requests 512 bytes
//   d MS IRQ                receive 2-FSK packets on the chip and print them, then "OK good bad late"
//   k ATT CENTER DEV LEN    send LEN bytes of the loaded buffer as a 2-FSK packet; frequencies in 78.125 kHz / 65536
//   g ADDR N MS             like c, but starts when the AGC sees a signal; TIMEOUT after MS
//   q N                     averaged I/Q burst from the estimator accumulators, 4 MSa/s, N up to 3270
//   o                       log of Wi-Fi frames since the last call: "OK lines total capture_us now_us", then end_us airtime_us rssi type source
//   f                       address of the table of hidden PHY functions
//   y N                     loopback: play the N loaded words to the tone generator and capture the ADC in the same loop
//   z START N               write the low bytes of N loaded words to the predistortion memory of the transmitter
//   h ADDR N                like c, but keeps bits 15:0 only, up to 14336 samples of 2 bytes
//   s ADDR WORDS READS      per word: AND and OR over READS reads (finds live bits)
//   l N                     load N words into the buffer (binary follows the OK)
//   t ADDR N REPS CYC       write the buffer to ADDR, one word every CYC cycles, REPS times,
//                           interrupts off; returns the number of late writes
//   i COUNT GAP_US LEN      send marked Wi-Fi data frames, returns refused frames and microseconds
//   j MASK RATE             wifi_set_user_fixed_rate(), for the frames of "i"
//   v COUNT MS [LO HI]      find Wi-Fi bursts in the raw I/Q and send only their preambles
//   ch N                    Wi-Fi channel
#include <Arduino.h>
#include <algorithm>
#include <ESP8266WiFi.h>
extern "C" {
#include "user_interface.h"
extern "C" const void *const factory_table[];                        // see factory.cpp
}

static const uint32_t MAXN = 7168;
static uint32_t buf[MAXN];
static char line[200];

static inline uint32_t ccount() { uint32_t c; asm volatile("rsr %0, ccount" : "=a"(c)); return c; }

static uint32_t IRAM_ATTR __attribute__((noinline)) cap_uniform(uint32_t reg, uint32_t *p, uint32_t n) {
  uint32_t *e = p + n, t;
  uint32_t ps = xt_rsil(15), c = ccount();
  asm volatile("1: l32i %0, %2, 0\n s32i %0, %1, 0\n addi %1, %1, 4\n bne %1, %3, 1b\n"
               : "=&a"(t), "+a"(p) : "a"(reg), "a"(e) : "memory");
  c = ccount() - c;
  xt_wsr_ps(ps);
  return c;
}

static uint32_t IRAM_ATTR __attribute__((noinline)) cap_fast(uint32_t reg, uint32_t *p, uint32_t n) {
  uint32_t *e = p + (n & ~7u), t;
  uint32_t ps = xt_rsil(15), c = ccount();
#define S(o) " l32i %0, %2, 0\n s32i %0, %1, " #o "\n"
  asm volatile("1:\n" S(0) S(4) S(8) S(12) S(16) S(20) S(24) S(28)
               " addi %1, %1, 32\n bne %1, %3, 1b\n"
               : "=&a"(t), "+a"(p) : "a"(reg), "a"(e) : "memory");
  c = ccount() - c;
  xt_wsr_ps(ps);
  return c;
}

static uint32_t IRAM_ATTR __attribute__((noinline)) play(volatile uint32_t *reg, uint32_t n, uint32_t reps, uint32_t cyc) {
  uint32_t late = 0, ps = xt_rsil(15), next = ccount() + cyc;
  while (reps--)
    for (uint32_t i = 0; i < n; i++) {
      uint32_t v = buf[i];
      if ((int32_t)(ccount() - next) > 0) late++;
      while ((int32_t)(ccount() - next) < 0) {}
      *reg = v;
      next += cyc;
    }
  xt_wsr_ps(ps);
  return late;
}

// As fast as the bus allows: no pacing, the period is constant inside a pass. Returns the cycles of the last pass.
static uint32_t IRAM_ATTR __attribute__((noinline)) play_free(uint32_t reg, const uint32_t *b, uint32_t n, uint32_t reps) {
  const uint32_t *e = b + n;
  uint32_t t, c = 0, ps = xt_rsil(15);
  while (reps--) {
    const uint32_t *p = b;
    c = ccount();
    asm volatile("1: l32i %0, %1, 0\n addi %1, %1, 4\n s32i %0, %2, 0\n bne %1, %3, 1b\n"
                 : "=&a"(t), "+a"(p) : "a"(reg), "a"(e) : "memory");
    c = ccount() - c;
  }
  xt_wsr_ps(ps);
  return c;
}

// Loopback: write one word to the tone generator and read the ADC once per pass, in a constant period. The samples replace the words.
static uint32_t IRAM_ATTR __attribute__((noinline)) loopback(uint32_t out, uint32_t in, uint32_t *p, uint32_t n) {
  uint32_t *e = p + n, t;
  uint32_t ps = xt_rsil(15), c = ccount();
  asm volatile("1: l32i %0, %1, 0\n s32i %0, %2, 0\n l32i %0, %3, 0\n s32i %0, %1, 0\n addi %1, %1, 4\n bne %1, %4, 1b\n"
               : "=&a"(t), "+a"(p) : "a"(out), "a"(in), "a"(e) : "memory");
  c = ccount() - c;
  xt_wsr_ps(ps);
  return c;
}

// Low half of each word only: twice the samples in the same buffer (7+7 bit mux format).
static uint32_t IRAM_ATTR __attribute__((noinline)) cap_half(uint32_t reg, uint16_t *p, uint32_t n) {
  uint16_t *e = p + n;
  uint32_t t, ps = xt_rsil(15), c = ccount();
  asm volatile("1: l32i %0, %2, 0\n s16i %0, %1, 0\n addi %1, %1, 2\n bne %1, %3, 1b\n"
               : "=&a"(t), "+a"(p) : "a"(reg), "a"(e) : "memory");
  c = ccount() - c;
  xt_wsr_ps(ps);
  return c;
}

// Narrowband stream: the I/Q estimator mixes with tone generator T1; every cyc cycles the accumulators are read while they run.
// Sends count pairs of int16, the differences of (a+d, b-c) >> shift, then the number of late reads.
// Interrupts are off unless irq is set: an interrupt delays a read and spoils two samples.
static void stream(uint32_t cyc, uint32_t count, uint32_t shift, bool irq) {
  volatile uint32_t *ctl = (volatile uint32_t *)0x6000057c;
  volatile int32_t *acc = (volatile int32_t *)0x60000580;
  const uint32_t idle = (*ctl & 0x7ffe0000u) | 32767 << 2, every = 128000 / cyc;  // a run lasts 131068 cycles
  uint32_t late = 0, left = every, next = ccount() + cyc;
  int32_t pi = 0, pq = 0;
  uint32_t ps = irq ? xt_rsil(0) : xt_rsil(15);
  next = ccount() + cyc;
  *ctl = idle; *ctl = idle | 3;
  for (uint32_t i = 0; i < count; i++) {
    while ((int32_t)(ccount() - next) < 0) {}
    if (ccount() - next > cyc / 20) late++;
    int32_t ti = acc[0], tq = acc[1];
    tq -= acc[2]; ti += acc[3];
    int16_t v[2] = {(int16_t)((ti - pi) >> shift), (int16_t)((tq - pq) >> shift)};
    pi = ti; pq = tq;
    if (!--left) { *ctl = idle; *ctl = idle | 3; pi = pq = 0; left = every; }
    next += cyc;
    Serial.write((uint8_t *)v, 4);
    if (!(i & 255)) ESP.wdtFeed();
  }
  *ctl = idle;
  xt_wsr_ps(ps);
  Serial.printf("OK %u\n", late);
}

// Transmit stream: every cyc cycles one byte from the UART is added (signed) to the frequency field of base and written to T1.
// The host must keep the receive buffer filled; "R" asks for the next 512 bytes. Returns the underruns.
static uint32_t txstream(uint32_t base, uint32_t cyc, uint32_t count) {
  volatile uint32_t *t1 = (volatile uint32_t *)0x600005b8;
  uint32_t under = 0, asked = 0, got = 0;
  for (; asked < count && asked < 1536; asked += 512) Serial.write('R');
  for (uint32_t t0 = millis(); Serial.available() < (int)(count < 1024 ? count : 1024);)
    if (millis() - t0 > 1000) return 0xffffffff;
  uint32_t next = ccount() + cyc;
  while (got < count) {
    int v = Serial.read();
    while ((int32_t)(ccount() - next) < 0) {}
    next += cyc;
    if (v < 0) {
      if (++under > 20000) break;
      continue;
    }
    *t1 = (base & ~0x3ffu) | ((base + (int8_t)v) & 0x3ff);
    if (!(++got & 511)) {
      if (asked < count) { Serial.write('R'); asked += 512; }
      ESP.wdtFeed();
    }
  }
  while ((int32_t)(ccount() - next) < 0) {}   // let the last symbol finish
  *t1 = 0;
  return under;
}

// On-chip 2-FSK packet receiver: 4 kBd, samples from the I/Q estimator, T1 is the local oscillator.
// Packet: preamble 0xAA.., sync 0xAAAA2DD4 (preamble tail included), length, payload, CRC-16/CCITT (init 0xffff) over length and payload.
static uint16_t crc16(const uint8_t *p, size_t n) {
  uint16_t c = 0xffff;
  while (n--) {
    c ^= *p++ << 8;
    for (int i = 0; i < 8; i++) c = c & 0x8000 ? c << 1 ^ 0x1021 : c << 1;
  }
  return c;
}

// atan2 in 1/65536 turns, error below 0.3 degrees; |y|, |x| < 2^30
static int32_t atan2i(int32_t y, int32_t x) {
  uint32_t ay = abs(y), ax = abs(x), hi = ay > ax ? ay : ax, lo = ay > ax ? ax : ay;
  if (!hi) return 0;
  while (hi >= 1u << 16) { hi >>= 1; lo >>= 1; }
  int32_t z = (lo << 14) / hi;                                          // 0..1 in 2^-14
  int32_t a = (z * (8192 + ((2847 * (16384 - z)) >> 14))) >> 14;        // atan(z) = z * (45 + 15.6 * (1 - z)) degrees
  if (ay > ax) a = 16384 - a;
  if (x < 0) a = 32768 - a;
  return y < 0 ? -a : a;
}

static void IRAM_ATTR fsk_listen(uint32_t ms, bool irq) {
  // 80 kSa/s from the estimator, low-pass (8 taps), every 2nd output used: 40 kSa/s
  const uint32_t cyc = 2000, SPS = 10, WIN = 160;
  static const int16_t TAP[8] = {1, 13, 43, 71, 71, 43, 13, 1};
  volatile uint32_t *ctl = (volatile uint32_t *)0x6000057c;
  volatile int32_t *acc = (volatile int32_t *)0x60000580;
  const uint32_t idle = (*ctl & 0x7ffe0000u) | 32767 << 2;  // the accumulators can be read during a run: take differences,
                                                              // and restart only every 64 slots (32000 samples)
  static int32_t hist[WIN];
  static int32_t li[16], lq[16];                                         // each value twice, so that a window is contiguous
  static uint8_t pkt[260];
  uint32_t reg[SPS] = {0}, good = 0, bad = 0, late = 0, n = 0, at = 0, bits = 0, pos = 0;
  int32_t pi = 0, pq = 0, ip = 0, qp = 0, sum = 0, avg = 0, thr = 0;
  float pwr = 0;
  bool lock = false, resync = false;
  memset(hist, 0, sizeof hist); memset(li, 0, sizeof li); memset(lq, 0, sizeof lq);
  uint32_t ps = irq ? xt_rsil(0) : xt_rsil(15);                                   // see stream()
  uint32_t next = ccount() + cyc, ph = 0, hp = 0;                        // ph = n % SPS, hp = n % WIN
  *ctl = idle; *ctl = idle | 3;
  for (uint32_t k4 = 1, end = ms * 80; k4 < end; k4++) {
    while ((int32_t)(ccount() - next) < 0) {}
    if (ccount() - next > cyc / 20) late++;
    if (!lock && ccount() - next > cyc / 20) { next = ccount(); resync = true; }            // printing took too long: start a new time grid
    int32_t ti = acc[0], tq = acc[1];
    tq -= acc[2]; ti += acc[3];
    int32_t i = (ti - pi) >> 8, q = (tq - pq) >> 8;
    pi = ti; pq = tq;
    if (resync || !(k4 & 63)) { *ctl = idle; *ctl = idle | 3; pi = pq = 0; resync = false; }
    next += cyc;
    li[pos] = li[pos + 8] = i; lq[pos] = lq[pos + 8] = q;
    if (++pos == 8) pos = 0;
    if (k4 & 1) continue;
    n++;
    if (++ph == SPS) ph = 0;
    if (++hp == WIN) hp = 0;
    i = q = 0;
    for (int k = 0; k < 8; k++) { i += TAP[k] * li[pos + k]; q += TAP[k] * lq[pos + k]; }
    i >>= 8; q >>= 8;
    int32_t x = atan2i(q * ip - i * qp, i * ip + q * qp);               // phase step
    ip = i; qp = q;
    int32_t &h = hist[hp];
    avg += x - h; sum += x - hist[hp >= SPS ? hp - SPS : hp + WIN - SPS]; h = x;        // 16 symbols and 1 symbol
    if (!lock) {
      uint32_t &r = reg[ph];
      r = r << 1 | (sum > avg / 16);
      if (__builtin_popcount(r ^ 0xAAAA2DD4u) <= 1) { lock = true; thr = avg / 16; at = n + 3 + SPS; bits = 0; pwr = (float)i * i + (float)q * q; }
    } else if (n == at) {
      at += SPS;
      uint8_t &b = pkt[bits >> 3];
      b = b << 1 | (sum > thr);
      bits++;
      uint32_t want = bits < 8 ? 24 : 8u * (pkt[0] + 3);
      if (bits == want) {
        uint32_t len = pkt[0];
        bool ok = crc16(pkt, len + 1) == (pkt[len + 1] << 8 | pkt[len + 2]);
        ok ? good++ : bad++;
        if (ok) { Serial.printf("PKT %u %d ", len, (int)(10 * log10f(pwr + 1))); Serial.write(pkt + 1, len); Serial.write('\n'); }
        else Serial.println("BAD");
        lock = false; memset(reg, 0, sizeof reg);
      }
    }
    if (!(n & 1023)) ESP.wdtFeed();
  }
  *ctl = idle;
  xt_wsr_ps(ps);
  Serial.printf("OK %u %u %u\n", good, bad, late);
}

// Send one packet in the format above. The generator steps by 78.125 kHz; a first order sigma-delta over a word every 40 cycles gives
// the fine frequency. center and dev are in 1/65536 of a step.
static void IRAM_ATTR __attribute__((noinline)) fsk_bits(uint32_t top, int32_t center, int32_t dev, const uint8_t *p, uint32_t nbits) {
  volatile uint32_t *t1 = (volatile uint32_t *)0x600005b8;
  uint32_t ps = xt_rsil(15), next = ccount() + 40;
  int32_t acc = 0;
  for (uint32_t i = 0; i < nbits; i++) {
    int32_t f = p[i >> 3] >> (7 - (i & 7)) & 1 ? center + dev : center - dev;
    for (uint32_t k = 0; k < 1000; k++) {
      acc += f;
      int32_t w = acc >> 16;
      acc &= 0xffff;
      while ((int32_t)(ccount() - next) < 0) {}
      *t1 = top | (w & 0x3ff);
      next += 40;
    }
  }
  *t1 = 0;
  xt_wsr_ps(ps);
}

static void fsk_send(uint32_t att, int32_t center, int32_t dev, const uint8_t *text, uint32_t len) {
  static uint8_t p[8 + 1 + 255 + 2 + 1];
  memset(p, 0xaa, 6); p[6] = 0x2d; p[7] = 0xd4; p[8] = len;
  memcpy(p + 9, text, len);
  uint16_t c = crc16(p + 8, len + 1);
  p[9 + len] = c >> 8; p[10 + len] = c; p[11 + len] = 0xaa;
  ESP.wdtFeed();
  fsk_bits(1u << 18 | (-att & 0xff) << 10, center, dev, p, 8 * (12 + len));
}

// Wait until the AGC reports a signal (bit 31 of the ADC word with mux bits 2:0 = 010), then capture n words.
static uint32_t IRAM_ATTR __attribute__((noinline)) cap_trigger(uint32_t reg, uint32_t *p, uint32_t n, uint32_t timeout) {
  uint32_t ps = xt_rsil(15), t0 = ccount(), c = 0;
  while (!(*(volatile uint32_t *)reg >> 31))
    if (ccount() - t0 > timeout) goto out;
  c = cap_uniform(reg, p, n);
out:
  xt_wsr_ps(ps);
  return c;
}

// Averaged I/Q burst: poll accumulators a and b while one estimator run is going, keep bits 19:4 of each. The host takes differences.
// The loop takes 40 cycles, 10 estimator samples.
static uint32_t IRAM_ATTR __attribute__((noinline)) cap_acc(uint32_t *p, uint32_t n) {
  volatile uint32_t *ctl = (volatile uint32_t *)0x6000057c;
  const uint32_t idle = (*ctl & 0x7ffe0000u) | 32767 << 2;
  uint32_t *e = p + n, reg = 0x60000580, t, u, ps = xt_rsil(15);
  *ctl = idle; *ctl = idle | 3;
  uint32_t c = ccount();
  asm volatile("1: l32i %0, %3, 0\n l32i %1, %3, 4\n srli %0, %0, 4\n s16i %0, %2, 0\n srli %1, %1, 4\n s16i %1, %2, 2\n"
               " addi %2, %2, 4\n bne %2, %4, 1b\n"
               : "=&a"(t), "=&a"(u), "+a"(p) : "a"(reg), "a"(e) : "memory");
  c = ccount() - c;
  if (*ctl >> 31) c = 0;                                                 // the run ended before the last read
  *ctl = idle;
  xt_wsr_ps(ps);
  return c;
}

// Log of received Wi-Fi frames, to explain interference: time, airtime, level, type. Addresses stay in RAM; the log shows a running
// number for each beacon source only.
struct Frame { uint32_t end_us; uint16_t air_us; int8_t rssi; uint8_t type, src; };
static Frame flog[128];
static volatile uint32_t nlog = 0;
static uint32_t cap_us = 0;                                              // micros() at the start of the last capture
static void on_frame(uint8_t *b, uint16_t len) {
  static uint8_t known[32][6];
  static uint8_t nknown = 0;
  uint32_t w = b[0] | b[1] << 8 | b[2] << 16 | b[3] << 24, w1 = b[4] | b[5] << 8 | b[6] << 16 | b[7] << 24;
  uint32_t rate = w >> 8 & 15, ht = w >> 14 & 3, bytes = ht ? w1 >> 8 & 0xffff : w >> 16 & 0xfff;
  static const uint16_t KBPS100[16] = {10, 20, 55, 110, 0, 20, 55, 110, 480, 240, 120, 60, 540, 360, 180, 90};
  Frame &f = flog[nlog % 128];
  f.end_us = micros();
  f.rssi = (int8_t)b[0];
  f.type = len > 12 ? b[12] : 0xff;                                      // first byte of the frame control field
  f.src = 0xff;
  f.air_us = ht ? 0 : rate < 8 ? 192 + bytes * 80 / (KBPS100[rate] ? KBPS100[rate] : 10) : 20 + bytes * 80 / KBPS100[rate];
  if (len == 128 && f.type == 0x80) {
    uint8_t i = 0;
    while (i < nknown && memcmp(known[i], b + 12 + 16, 6)) i++;
    if (i == nknown && nknown < 32) memcpy(known[nknown++], b + 12 + 16, 6);
    f.src = i;
  }
  nlog++;
}

// Start of a burst of LO to HI samples in the captured buffer, or -1. The level is |I|+|Q| without the offset, in blocks of 16 samples;
// the threshold is 2.5 times the median block, so frames may fill less than half of the capture.
static int find_burst(uint32_t n, uint32_t lo, uint32_t hi, uint32_t *level) {
  static uint16_t blk[MAXN / 16], srt[MAXN / 16];
  int32_t si = 0, sq = 0;
  auto I = [](uint32_t w) { return (int32_t)(w << 12) >> 22; };
  auto Q = [](uint32_t w) { return (int32_t)(w << 22) >> 22; };
  for (uint32_t i = 0; i < n; i += 8) { si += I(buf[i]); sq += Q(buf[i]); }
  si /= (int32_t)(n / 8); sq /= (int32_t)(n / 8);
  uint32_t nb = n / 16;
  for (uint32_t b = 0; b < nb; b++) {
    uint32_t a = 0;
    for (uint32_t i = 0; i < 16; i++) { uint32_t w = buf[16 * b + i]; a += abs(I(w) - si) + abs(Q(w) - sq); }
    blk[b] = srt[b] = a;
  }
  std::nth_element(srt, srt + nb / 2, srt + nb);
  uint32_t th = srt[nb / 2] * 5 / 2;
  for (uint32_t b = 1; b < nb;) {
    if (blk[b] <= th) { b++; continue; }
    uint32_t e = b, sum = 0;
    while (e < nb && blk[e] > th) sum += blk[e++];
    if (blk[b - 1] <= th && e < nb && (e - b) * 16 >= lo && (e - b) * 16 <= hi) {
      // the first sample from which 8 samples together are above the threshold
      uint32_t s = 16 * (b - 1);
      for (; s < 16 * (b + 1); s++) {
        uint32_t a = 0;
        for (uint32_t i = 0; i < 8; i++) { uint32_t w = buf[s + i]; a += abs(I(w) - si) + abs(Q(w) - sq); }
        if (2 * a > th) break;
      }
      *level = sum / (e - b);
      return s;
    }
    b = e;
  }
  return -1;
}

// Preambles of Wi-Fi frames: capture, find the burst, send only PRE samples from the start of the burst on.
static const uint32_t PRE = 112;
static void preambles(uint32_t count, uint32_t ms, uint32_t lo, uint32_t hi) {
  uint32_t t0 = millis(), found = 0, caps = 0;
  while (found < count && millis() - t0 < ms) {
    uint32_t us = micros(), level;
    cap_uniform(0x60009830, buf, MAXN);
    caps++;
    int s = find_burst(MAXN, lo, hi, &level);
    if (s >= 0 && s + PRE <= MAXN) {
      Serial.printf("F %u %u\n", us + s * 28 / 160, level);
      Serial.write((uint8_t *)(buf + s), PRE * 4);
      found++;
    }
    yield();
  }
  Serial.printf("OK %u %u %u\n", found, caps, millis() - t0);
}

typedef uint32_t (*fn_t)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

static void run(char *s) {
  uint32_t a[12] = {0};
  char *cmd = strtok(s, " ");
  if (!cmd) return;
  int n = 0;
  for (char *t; n < 12 && (t = strtok(NULL, " "));) a[n++] = strtoul(t, NULL, 0);
  if (!strcmp(cmd, "p")) {
    Serial.printf("OK rfmon1 heap=%u ch=%u sdk=%s\n", ESP.getFreeHeap(), wifi_get_channel(), system_get_sdk_version());
  } else if (!strcmp(cmd, "r")) {
    if (n < 2) a[1] = 1;
    Serial.print("OK");
    for (uint32_t i = 0; i < a[1]; i++) Serial.printf(" %08x", *(volatile uint32_t *)(a[0] + 4 * i));
    Serial.println();
  } else if (!strcmp(cmd, "w")) {
    *(volatile uint32_t *)a[0] = a[1];
    Serial.printf("OK %08x\n", *(volatile uint32_t *)a[0]);
  } else if (!strcmp(cmd, "x")) {
    uint32_t v = ((fn_t)a[0])(a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], a[10]);
    Serial.printf("OK %08x\n", v);
  } else if (!strcmp(cmd, "c")) {
    if (!a[1] || a[1] > MAXN) { Serial.println("ERR n"); return; }
    if (a[2]) a[1] &= ~7u;
    cap_us = micros();
    uint32_t c = a[2] ? cap_fast(a[0], buf, a[1]) : cap_uniform(a[0], buf, a[1]);
    Serial.printf("BIN %u %u\n", a[1], c);
    Serial.write((uint8_t *)buf, a[1] * 4);
  } else if (!strcmp(cmd, "y")) {
    if (!a[0] || a[0] > MAXN) { Serial.println("ERR n"); return; }
    uint32_t c = loopback(0x600005b8, 0x60009830, buf, a[0]);
    Serial.printf("BIN %u %u\n", a[0], c);
    Serial.write((uint8_t *)buf, a[0] * 4);
  } else if (!strcmp(cmd, "z")) {
    // predistortion memory of the transmitter, as dpd_mem_write() of libphy does it; register 15 is left with the bypass off
    if (a[0] > 4095 || !a[1] || a[1] > MAXN || a[0] + a[1] > 4096) { Serial.println("ERR range"); return; }
    auto wr = (void (*)(int, int, int, int))0x400072d8;
    for (uint32_t i = 0; i < a[1]; i++) {
      uint32_t ad = a[0] + i;
      wr(119, 0, 27, buf[i] & 0xff); wr(119, 0, 5, ad >> 4); wr(119, 0, 6, ad & 15); wr(119, 0, 15, 0x2c); wr(119, 0, 15, 0x28);
      if (!(i & 63)) yield();
    }
    Serial.println("OK");
  } else if (!strcmp(cmd, "u")) {
    if (!a[1] || a[1] > MAXN || !a[2] || (uint64_t)a[1] * a[2] > 10000000) { Serial.println("ERR n"); return; }
    Serial.printf("OK %u\n", play_free(a[0], buf, a[1], a[2]));
  } else if (!strcmp(cmd, "n")) {
    if (a[0] < 1000 || a[0] > 64000 || a[2] > 31) { Serial.println("ERR range"); return; }
    stream(a[0], a[1], a[2], a[3]);
  } else if (!strcmp(cmd, "b")) {
    if (a[0] < 9600 || a[0] > 4000000) { Serial.println("ERR range"); return; }
    Serial.println("OK"); Serial.flush(); delay(5);
    Serial.updateBaudRate(a[0]);
  } else if (!strcmp(cmd, "e")) {
    uint32_t x = 1;
    for (uint32_t i = 0; i < a[0]; i++) { x ^= x << 13; x ^= x >> 17; x ^= x << 5; Serial.write((uint8_t)x); if (!(i & 1023)) ESP.wdtFeed(); }
  } else if (!strcmp(cmd, "m")) {
    if (a[1] < 2000 || !a[2] || (uint64_t)a[1] * a[2] > 1600000000ull) { Serial.println("ERR range"); return; }  // 10 s at most
    uint32_t u = txstream(a[0], a[1], a[2]);
    Serial.printf("\nOK %u\n", u);
  } else if (!strcmp(cmd, "d")) {
    if (a[0] > 60000) { Serial.println("ERR range"); return; }
    fsk_listen(a[0], a[1]);
  } else if (!strcmp(cmd, "k")) {
    if (a[3] > 255 || !a[3]) { Serial.println("ERR n"); return; }
    fsk_send(a[0], a[1], a[2], (const uint8_t *)buf, a[3]);
    Serial.println("OK");
  } else if (!strcmp(cmd, "g")) {
    if (!a[1] || a[1] > MAXN || a[2] > 2000) { Serial.println("ERR n"); return; }
    uint32_t c = cap_trigger(a[0], buf, a[1], a[2] * 160000);
    if (!c) { Serial.println("TIMEOUT"); return; }
    Serial.printf("BIN %u %u\n", a[1], c);
    Serial.write((uint8_t *)buf, a[1] * 4);
  } else if (!strcmp(cmd, "q")) {
    if (!a[0] || a[0] > MAXN) { Serial.println("ERR n"); return; }
    uint32_t c = cap_acc(buf, a[0]);
    if (!c) { Serial.println("ERR too long"); return; }
    Serial.printf("BIN %u %u\n", a[0], c);
    Serial.write((uint8_t *)buf, a[0] * 4);
  } else if (!strcmp(cmd, "f")) {
    Serial.printf("OK %08x\n", (uint32_t)factory_table);
  } else if (!strcmp(cmd, "o")) {
    uint32_t n1 = nlog, k = n1 > 128 ? 128 : n1;
    Serial.printf("OK %u %u %u %u\n", k, n1, cap_us, micros());
    for (uint32_t i = n1 - k; i < n1; i++) {
      Frame f = flog[i % 128];
      Serial.printf("%u %u %d %u %u\n", f.end_us, f.air_us, f.rssi, f.type, f.src);
    }
    nlog = 0;
  } else if (!strcmp(cmd, "h")) {
    a[1] &= ~1u;
    if (!a[1] || a[1] > 2 * MAXN) { Serial.println("ERR n"); return; }
    uint32_t c = cap_half(a[0], (uint16_t *)buf, a[1]);
    Serial.printf("BIN %u %u\n", a[1], c);
    Serial.write((uint8_t *)buf, a[1] * 2);
  } else if (!strcmp(cmd, "s")) {
    Serial.print("OK");
    for (uint32_t i = 0; i < a[1]; i++) {
      volatile uint32_t *q = (volatile uint32_t *)(a[0] + 4 * i);
      uint32_t lo = ~0u, hi = 0;
      for (uint32_t k = 0; k < a[2]; k++) { uint32_t v = *q; lo &= v; hi |= v; }
      Serial.printf(" %08x:%08x", lo, hi);
      yield();
    }
    Serial.println();
  } else if (!strcmp(cmd, "l")) {
    if (!a[0] || a[0] > MAXN) { Serial.println("ERR n"); return; }
    Serial.println("OK");
    Serial.setTimeout(2000);
    size_t got = Serial.readBytes((char *)buf, a[0] * 4);
    Serial.printf(got == a[0] * 4 ? "OK %u\n" : "ERR short %u\n", got);
  } else if (!strcmp(cmd, "t")) {
    // stay well below the hardware watchdog period
    if (!a[1] || a[1] > MAXN || (uint64_t)a[1] * a[2] * a[3] > 320000000ull) { Serial.println("ERR range"); return; }
    Serial.printf("OK %u\n", play((volatile uint32_t *)a[0], a[1], a[2], a[3]));
  } else if (!strcmp(cmd, "i")) {
    // i COUNT GAP_US LEN: marked, harmless Wi-Fi data frames for the second board (firmware-peer)
    if (!a[0] || a[0] > 2000 || a[1] < 500 || a[1] > 100000 || a[2] < 32 || a[2] > 1400) { Serial.println("ERR range"); return; }
    static const uint8_t head[28] = {8, 0, 0, 0, 255, 255, 255, 255, 255, 255, 2, 0x82, 0x66, 0x49, 0x51, 1, 2, 0x82, 0x66, 0x49, 0x51, 1, 0, 0, 'I', 'Q', '6', '6'};
    uint8_t *f = (uint8_t *)buf; uint32_t bad = 0, t0 = micros();
    memset(f, 0x5a, a[2]); memcpy(f, head, 28);
    for (uint32_t i = 0; i < a[0]; i++) {
      memcpy(f + 28, &i, 4); if (wifi_send_pkt_freedom(f, a[2], true)) bad++;
      uint32_t t = micros(); do yield(); while (micros() - t < a[1]);
    }
    Serial.printf("OK %u %u\n", bad, micros() - t0);
  } else if (!strcmp(cmd, "j")) {
    // j MASK RATE: rate of the frames sent by "i"; MASK 0 is the default of the SDK
    Serial.printf("OK %d\n", wifi_set_user_fixed_rate(a[0], a[1]));
  } else if (!strcmp(cmd, "v")) {
    // v COUNT MS LO HI: preambles of bursts of LO to HI samples
    if (!a[0] || a[0] > 5000 || a[1] > 60000) { Serial.println("ERR range"); return; }
    preambles(a[0], a[1], n > 2 ? a[2] : 700, n > 3 ? a[3] : 1300);
  } else if (!strcmp(cmd, "ch")) {
    Serial.printf("OK %u\n", wifi_set_channel(a[0]));
  } else Serial.println("ERR cmd");
}

void setup() {
  Serial.setRxBufferSize(2560);
  Serial.begin(921600);
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  wifi_set_sleep_type(NONE_SLEEP_T);
  wifi_set_promiscuous_rx_cb(on_frame);
  wifi_promiscuous_enable(1);   // keeps the receiver on without an AP
  wifi_set_channel(6);
  Serial.println("\nREADY");
}

void loop() {
  static size_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { line[n] = 0; n = 0; run(line); }
    else if (c != '\r' && n < sizeof(line) - 1) line[n++] = c;
  }
}
