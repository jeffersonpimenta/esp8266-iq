// Second radio for the ESP8266 experiments: counts and measures the test frames of the board under test.
// Test frame: 802.11 data frame, source MAC_TEST, broadcast, payload "IQ66" + uint32 sequence number.
//   p            ping
//   ch N         channel
//   z            clear the log
//   o            "OK lines test_frames other_frames crc_errors", then: us seq rssi noise rate sig_mode len
//   k            "OK lines", then for the last CSI records: us seq rssi noise bytes hex
//   r ADDR [N]   read words;  w ADDR VAL  write a word (radio blocks only);  s ADDR WORDS READS  "and:or" of repeated reads
//   x ADDR A0 .. A7   call a function;  f  address of the table of hidden PHY functions (factory.cpp)
//   c ADDR N     N reads of ADDR at a constant rate, interrupts off: "BIN words cycles cpu_mhz", then the words
//   u ADDR N REPS CYC   write the N loaded words to ADDR, one every CYC cycles, 100 ms at most: "OK" at the start, "OK late" at the end
//   q N CYC      start the I/Q estimator and read two accumulators N times while it runs: "BIN words late cpu_mhz", then the words
//   n CYC COUNT SHIFT   continuous narrowband I/Q, one sample every CYC cycles (300 to 91200), tuned by tone generator 1: "OK K", COUNT x int16 I, Q,
//                then "END samples late lost clipped dead_cycles overflow". The first sample after each K misses dead_cycles
//   e CYC K EXTRA THRESH MS   wait for a burst: runs of K pairs of accumulators, one pair every CYC cycles; "BIN words late us part" and the run with the start and
//                EXTRA (0 to 3) more, or "OK none"
//   l N          load words
//   t COUNT GAP_US RATE LEN   send test frames, RATE is wifi_phy_rate_t; at low power
#include <Arduino.h>
#include <WiFi.h>
#include "esp_wifi.h"
static const uint8_t MAC_TEST[6] = {0x02, 0x82, 0x66, 0x49, 0x51, 0x01}, MAC_PEER[6] = {0x02, 0x32, 0x53, 0x49, 0x51, 0x02};
struct Rec { uint32_t us, seq; int8_t rssi, noise; uint8_t rate, mode; uint16_t len; };
struct Csi { uint32_t us; int8_t rssi, noise; uint16_t seqctl, len; int8_t d[384]; };
static Rec rec[1024]; static Csi csi[32];
static volatile uint32_t nrec, nother, nbad, ncsi;
static void on_frame(void *b, wifi_promiscuous_pkt_type_t t) {
  auto *p = (wifi_promiscuous_pkt_t *)b; auto &c = p->rx_ctrl;
  if (c.rx_state) { nbad = nbad + 1; return; }
  if (t != WIFI_PKT_DATA || c.sig_len < 36 || memcmp(p->payload + 10, MAC_TEST, 6) || memcmp(p->payload + 24, "IQ66", 4)) { nother = nother + 1; return; }
  uint32_t s; memcpy(&s, p->payload + 28, 4);
  rec[nrec % 1024] = {c.timestamp, s, (int8_t)c.rssi, (int8_t)c.noise_floor, (uint8_t)c.rate, (uint8_t)c.sig_mode, (uint16_t)c.sig_len};
  nrec = nrec + 1;
}
static void on_csi(void *, wifi_csi_info_t *i) {
  if (memcmp(i->mac, MAC_TEST, 6)) return;
  Csi &c = csi[ncsi % 32]; c.us = i->rx_ctrl.timestamp; c.rssi = i->rx_ctrl.rssi; c.noise = i->rx_ctrl.noise_floor; c.seqctl = i->rx_seq;
  c.len = min<int>(i->len, 384); memcpy(c.d, i->buf, c.len); ncsi = ncsi + 1;
}
extern "C" const void *const factory_table[];
static const uint32_t MAXN = 16384;
static uint32_t *buf;
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static inline uint32_t cc() { uint32_t c; asm volatile("rsr %0, ccount" : "=a"(c)); return c; }
static uint32_t IRAM_ATTR __attribute__((noinline)) cap(uint32_t reg, uint32_t *p, uint32_t n) {
  uint32_t *e = p + n, t; portENTER_CRITICAL(&mux); uint32_t c = cc();
  asm volatile("1: memw\n l32i %0, %2, 0\n s32i %0, %1, 0\n addi %1, %1, 4\n bne %1, %3, 1b\n" : "=&a"(t), "+a"(p) : "a"(reg), "a"(e) : "memory");
  c = cc() - c; portEXIT_CRITICAL(&mux); return c;
}
// One word every CYC cycles, REPS passes of the buffer, interrupts off; returns the late writes
static uint32_t IRAM_ATTR __attribute__((noinline)) play(volatile uint32_t *reg, const uint32_t *p, uint32_t n, uint32_t reps, uint32_t cyc) {
  uint32_t late = 0; portENTER_CRITICAL(&mux); uint32_t next = cc() + 200;
  while (reps--) for (uint32_t i = 0; i < n; i++) {
    uint32_t v = p[i]; if ((int32_t)(cc() - next) > 0) late++;
    while ((int32_t)(cc() - next) < 0) {}
    *reg = v; next += cyc;
  }
  portEXIT_CRITICAL(&mux); return late;
}
// Starts the I/Q estimator and reads two of its accumulators again and again while it runs; two words per sample
static uint32_t IRAM_ATTR __attribute__((noinline)) acc(volatile uint32_t *ctl, volatile uint32_t *r1, volatile uint32_t *r2, uint32_t *p, uint32_t n, uint32_t cyc) {
  uint32_t c = (*ctl & 0xfffe0000) | 0x7fff << 2, late = 0; portENTER_CRITICAL(&mux);
  *ctl = c; *ctl = c | 1; *ctl = c | 3; uint32_t next = cc() + 100;
  while (n--) { if ((int32_t)(cc() - next) > 0) late++; while ((int32_t)(cc() - next) < 0) {} p[0] = *r1; p[1] = *r2; p += 2; next += cyc; }
  portEXIT_CRITICAL(&mux); return late;
}
// Captures bursts: runs of the estimator of K samples, one after another, 4 of them kept. When the sum of |dI - mean of the run before| over 32 samples
// passes THRESH, EXTRA more runs follow on the same time grid: the restart costs one sample and a part of the next, of which PART cycles are left.
// Returns the number of the run with the start, or -1 after MS milliseconds.
static int IRAM_ATTR __attribute__((noinline)) burst_wait(uint32_t cyc, uint32_t k, uint32_t extra, int32_t thresh, uint32_t ms, uint32_t *late, uint32_t *part) {
  volatile uint32_t *ctl = (volatile uint32_t *)0x60006144, *ra = (volatile uint32_t *)0x60006148, *rb = (volatile uint32_t *)0x6000614c;
  uint32_t c = (*ctl & 0xfffe0000) | 0x7fff << 2, t0 = millis(); int32_t dc = 0;
  for (uint32_t run = 0;; run++) {
    uint32_t l = 0, left = extra; bool on = false; int hit = run;
    portENTER_CRITICAL(&mux); *ctl = c; *ctl = c | 1; *ctl = c | 3; uint32_t next = cc() + 60;
    for (;; run++) {
      uint32_t *p = buf + (run % 4) * 2 * k, *end = p + 2 * k, i = 0; int32_t e = 0, pa = 0;
      while (p < end) {
        if ((int32_t)(cc() - next) > 8) l++;
        while ((int32_t)(cc() - next) < 0) {}
        int32_t a = *ra; p[0] = a; p[1] = *rb; p += 2; next += cyc;
        int32_t d = a - pa - dc; pa = a; e += d < 0 ? -d : d; if (!(++i & 31)) { on |= e > thresh; e = 0; }
      }
      if (!on || hit == 0 || !left) { if (!on || hit == 0) dc = pa / (int32_t)k; break; }
      left--; *ctl = c; *ctl = c | 1; *ctl = c | 3; uint32_t t = cc(); do next += cyc; while ((int32_t)(next - t) < 20); *part = next - t;
    }
    portEXIT_CRITICAL(&mux);
    if (on && hit > 0) { *late = l; return hit; }
    if (millis() - t0 > ms) return -1;
  }
}
// Continuous narrowband receiver: the estimator mixes with tone generator 1 and adds up; the sum is read every CYC cycles. A run ends after 410 us, so
// it is restarted every K samples, which costs DEAD cycles. This core reads, the other one sends.
struct Ring { volatile uint32_t head, tail, count; volatile bool stop, done; };
static Ring st;
static void sender(void *) {
  while (!st.stop && st.tail < st.count) {
    uint32_t t = st.tail, n = st.head - t;
    if (n < 64 && st.head < st.count) { vTaskDelay(1); continue; }
    uint32_t o = t % MAXN; n = min<uint32_t>(min<uint32_t>(n, MAXN - o), 512);
    size_t k = Serial.write((uint8_t *)(buf + o), 4 * n) / 4;
    st.tail = t + k; if (!k) vTaskDelay(1);
  }
  st.done = true; vTaskDelete(NULL);
}
struct StreamResult { uint32_t late, lost, clipped, dead, runs; bool over; };
static StreamResult IRAM_ATTR __attribute__((noinline)) stream(uint32_t cyc, uint32_t count, uint32_t shift) {
  volatile uint32_t *ctl = (volatile uint32_t *)0x60006144, *ac = (volatile uint32_t *)0x60006148;
  uint32_t c0 = (*ctl & 0xfffe0000) | 0x7fff << 2, K = 91200 / cyc, k = 0, pa = 0, pb = 0, pc = 0, pd = 0; StreamResult r = {};
  *ctl = c0; *ctl = c0 | 1; *ctl = c0 | 3; uint32_t next = cc() + cyc, start = cc();
  for (uint32_t i = 0; i < count; i++) {
    if ((int32_t)(cc() - next) > (int32_t)(cyc / 8)) r.late++;
    while ((int32_t)(cc() - next) < 0) {}
    next += cyc; bool last = ++k >= K; if (last) portENTER_CRITICAL(&mux); uint32_t t0 = cc(), a = ac[0], b = ac[1], c = ac[2], d = ac[3];
    if (t0 - start > 97500) r.lost++;
    int32_t I = (int32_t)(a - pa + d - pd) >> shift, Q = (int32_t)(b - pb - c + pc) >> shift;
    if (last) { *ctl = c0; *ctl = c0 | 1; *ctl = c0 | 3; start = cc(); portEXIT_CRITICAL(&mux); r.dead += start - t0; r.runs++; k = 0; pa = pb = pc = pd = 0; }
    else { pa = a; pb = b; pc = c; pd = d; }
    if (I != (int16_t)I) { I = I < 0 ? -32768 : 32767; r.clipped++; }
    if (Q != (int16_t)Q) { Q = Q < 0 ? -32768 : 32767; r.clipped++; }
    if (st.head - st.tail >= MAXN) { r.over = true; break; }
    buf[st.head % MAXN] = (uint32_t)(uint16_t)I | (uint32_t)Q << 16; st.head = st.head + 1;
  }
  *ctl = c0; return r;
}
// Radio front end, RF and baseband blocks. Everything else (flash, eFuse, RTC, USB) must not be written.
static bool radio(uint32_t a) { return !(a & 3) && ((a >= 0x60006000 && a < 0x60007000) || (a >= 0x6001c000 && a < 0x6001e000)); }
static void out(const uint8_t *p, size_t n) { while (n) { size_t k = Serial.write(p, min<size_t>(n, 1024)); if (!k) return; p += k; n -= k; } }
typedef uint32_t (*fn_t)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
static void run(char *s) {
  uint32_t a[10] = {0}; int n = 0; char *cmd = strtok(s, " "); if (!cmd) return;
  for (char *t; n < 10 && (t = strtok(NULL, " "));) a[n++] = strtoul(t, NULL, 0);
  if (!strcmp(cmd, "p")) { uint8_t ch; wifi_second_chan_t x; esp_wifi_get_channel(&ch, &x); Serial.printf("OK peer1 heap=%u ch=%u\n", ESP.getFreeHeap(), ch); }
  else if (!strcmp(cmd, "ch")) Serial.printf("OK %d\n", esp_wifi_set_channel(a[0], WIFI_SECOND_CHAN_NONE));
  else if (!strcmp(cmd, "z")) { nrec = nother = nbad = ncsi = 0; Serial.println("OK"); }
  else if (!strcmp(cmd, "o")) {
    uint32_t e = nrec, k = min<uint32_t>(e, 1024); Serial.printf("OK %u %u %u %u\n", k, e, nother, nbad);
    for (uint32_t i = e - k; i < e; i++) { Rec r = rec[i % 1024]; Serial.printf("%u %u %d %d %u %u %u\n", r.us, r.seq, r.rssi, r.noise, r.rate, r.mode, r.len); }
  } else if (!strcmp(cmd, "k")) {
    uint32_t e = ncsi, k = min<uint32_t>(e, 32); Serial.printf("OK %u\n", k);
    for (uint32_t i = e - k; i < e; i++) { Csi &c = csi[i % 32]; Serial.printf("%u %u %d %d %u ", c.us, c.seqctl, c.rssi, c.noise, c.len); for (int j = 0; j < c.len; j++) Serial.printf("%02x", (uint8_t)c.d[j]); Serial.println(); }
  } else if (!strcmp(cmd, "t")) {
    if (a[0] > 2000 || a[1] < 1000 || a[1] > 100000 || a[3] < 32 || a[3] > 1400) { Serial.println("ERR range"); return; }
    static uint8_t f[1400]; memset(f, 0x5a, sizeof f); memset(f, 0, 24); f[0] = 8; memset(f + 4, 255, 6); memcpy(f + 10, MAC_PEER, 6); memcpy(f + 16, MAC_PEER, 6); memcpy(f + 24, "IQ66", 4);
    esp_wifi_config_80211_tx_rate(WIFI_IF_STA, (wifi_phy_rate_t)a[2]); uint32_t bad = 0;
    for (uint32_t i = 0; i < a[0]; i++) { memcpy(f + 28, &i, 4); if (esp_wifi_80211_tx(WIFI_IF_STA, f, a[3], true)) bad++; if (a[1] >= 5000) delay(a[1] / 1000); else delayMicroseconds(a[1]); }
    Serial.printf("OK %u\n", bad);
  } else if (!strcmp(cmd, "r")) { Serial.print("OK"); for (uint32_t i = 0; i < (n > 1 ? a[1] : 1); i++) Serial.printf(" %08x", *(volatile uint32_t *)(a[0] + 4 * i)); Serial.println(); }
  else if (!strcmp(cmd, "w")) { if (!radio(a[0])) { Serial.println("ERR address"); return; } *(volatile uint32_t *)a[0] = a[1]; Serial.printf("OK %08x\n", *(volatile uint32_t *)a[0]); }
  else if (!strcmp(cmd, "x")) { uint32_t v = ((fn_t)a[0])(a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8]); Serial.printf("OK %08x\n", v); }
  else if (!strcmp(cmd, "f")) Serial.printf("OK %08x\n", (uint32_t)factory_table);
  else if (!strcmp(cmd, "s")) {
    Serial.print("OK");
    for (uint32_t i = 0; i < a[1]; i++) { volatile uint32_t *q = (volatile uint32_t *)(a[0] + 4 * i); uint32_t lo = ~0u, hi = 0; for (uint32_t k = 0; k < a[2]; k++) { uint32_t v = *q; lo &= v; hi |= v; } Serial.printf(" %08x:%08x", lo, hi); }
    Serial.println();
  } else if (!strcmp(cmd, "c")) {
    if (!a[1] || a[1] > MAXN) { Serial.println("ERR n"); return; }
    uint32_t c = cap(a[0], buf, a[1]); Serial.printf("BIN %u %u %u\n", a[1], c, getCpuFrequencyMhz()); out((uint8_t *)buf, 4 * a[1]);
  } else if (!strcmp(cmd, "q")) {
    // q N CYC: N pairs of the accumulators at 0x60006148 (I) and 0x6000614c (Q), one pair every CYC cycles; the run lasts 410 us
    if (!a[0] || a[0] > MAXN / 2 || a[1] < 40) { Serial.println("ERR range"); return; }
    uint32_t l = acc((volatile uint32_t *)0x60006144, (volatile uint32_t *)0x60006148, (volatile uint32_t *)0x6000614c, buf, a[0], a[1]);
    Serial.printf("BIN %u %u %u\n", 2 * a[0], l, getCpuFrequencyMhz()); out((uint8_t *)buf, 8 * a[0]);
  } else if (!strcmp(cmd, "e")) {
    if (a[0] < 60 || !a[1] || a[1] > 2048 || a[0] * a[1] > 97000 || a[2] > 3 || a[4] > 4000) { Serial.println("ERR range"); return; }
    uint32_t late = 0, part = 0; int h = burst_wait(a[0], a[1], a[2], a[3], a[4], &late, &part);
    if (h < 0) { Serial.println("OK none"); return; }
    Serial.printf("BIN %u %u %u %u\n", 2 * a[1] * (a[2] + 1), late, micros(), part);
    for (uint32_t r = 0; r <= a[2]; r++) out((uint8_t *)(buf + ((h + r) % 4) * 2 * a[1]), 8 * a[1]);
  } else if (!strcmp(cmd, "n")) {
    if (a[0] < 300 || a[0] > 91200 || !a[1] || a[2] > 24 || (uint64_t)a[0] * a[1] > 600ull * 240000000) { Serial.println("ERR range"); return; }
    st.head = st.tail = 0; st.count = a[1]; st.stop = st.done = false; Serial.printf("OK %u\n", 91200 / a[0]); Serial.flush();
    xTaskCreatePinnedToCore(sender, "sender", 4096, NULL, 5, NULL, 0);
    StreamResult r = stream(a[0], a[1], a[2]); if (r.over) st.stop = true;
    uint32_t t = millis(); while (!st.done && millis() - t < 3000) delay(1);
    st.stop = true; Serial.printf("\nEND %u %u %u %u %u %u\n", st.head, r.late, r.lost, r.clipped, r.runs ? r.dead / r.runs : 0, r.over);
  } else if (!strcmp(cmd, "l")) {
    if (!a[0] || a[0] > MAXN) { Serial.println("ERR n"); return; }
    Serial.println("OK"); Serial.setTimeout(3000); size_t g = Serial.readBytes((char *)buf, 4 * a[0]); Serial.printf(g == 4 * a[0] ? "OK %u\n" : "ERR short %u\n", g);
  } else if (!strcmp(cmd, "u")) {
    // at most 100 ms, below the interrupt watchdog
    if (!radio(a[0]) || !a[1] || a[1] > MAXN || !a[2] || !a[3] || (uint64_t)a[1] * a[2] * a[3] > 100000ull * getCpuFrequencyMhz()) { Serial.println("ERR range"); return; }
    Serial.println("OK"); Serial.flush(); delay(2); Serial.printf("OK %u\n", play((volatile uint32_t *)a[0], buf, a[1], a[2], a[3]));
  } else Serial.println("ERR cmd");
}
void setup() {
  buf = (uint32_t *)heap_caps_malloc(4 * MAXN, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  Serial.setRxBufferSize(4096);  Serial.setTxBufferSize(4096); Serial.setTxTimeoutMs(500);
  // begin() on core 0 puts the USB interrupt there; core 1 stays free for the time critical loops
  static volatile bool up = false; xTaskCreatePinnedToCore([](void *) { Serial.begin(115200); up = true; vTaskDelete(NULL); }, "usb", 4096, NULL, 5, NULL, 0); while (!up) delay(1);
  WiFi.persistent(false); WiFi.mode(WIFI_STA); esp_wifi_set_ps(WIFI_PS_NONE); esp_wifi_set_max_tx_power(8);
  wifi_promiscuous_filter_t f = {.filter_mask = WIFI_PROMIS_FILTER_MASK_ALL}; esp_wifi_set_promiscuous_filter(&f);
  esp_wifi_set_promiscuous_rx_cb(on_frame); esp_wifi_set_promiscuous(true); esp_wifi_set_channel(11, WIFI_SECOND_CHAN_NONE);
  wifi_csi_config_t c = {}; c.lltf_en = c.htltf_en = c.stbc_htltf2_en = true; esp_wifi_set_csi_config(&c); esp_wifi_set_csi_rx_cb(on_csi, NULL); esp_wifi_set_csi(true);
}
void loop() {
  static char line[160]; static size_t n;
  while (Serial.available()) { char c = Serial.read(); if (c == '\n') { line[n] = 0; n = 0; run(line); } else if (c != '\r' && n < sizeof line - 1) line[n++] = c; }
}
