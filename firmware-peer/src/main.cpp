// Second radio for the ESP8266 experiments: counts and measures the test frames of the board under test.
// Test frame: 802.11 data frame, source MAC_TEST, broadcast, payload "IQ66" + uint32 sequence number.
//   p            ping
//   ch N         channel
//   z            clear the log
//   o            "OK lines test_frames other_frames crc_errors", then: us seq rssi noise rate sig_mode len
//   k            "OK lines", then for the last CSI records: us seq rssi noise bytes hex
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
static void run(char *s) {
  uint32_t a[4] = {0}; int n = 0; char *cmd = strtok(s, " "); if (!cmd) return;
  for (char *t; n < 4 && (t = strtok(NULL, " "));) a[n++] = strtoul(t, NULL, 0);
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
  } else Serial.println("ERR cmd");
}
void setup() {
  Serial.setTxBufferSize(4096); Serial.setTxTimeoutMs(500); Serial.begin(115200);
  WiFi.persistent(false); WiFi.mode(WIFI_STA); esp_wifi_set_ps(WIFI_PS_NONE); esp_wifi_set_max_tx_power(8);
  wifi_promiscuous_filter_t f = {.filter_mask = WIFI_PROMIS_FILTER_MASK_ALL}; esp_wifi_set_promiscuous_filter(&f);
  esp_wifi_set_promiscuous_rx_cb(on_frame); esp_wifi_set_promiscuous(true); esp_wifi_set_channel(11, WIFI_SECOND_CHAN_NONE);
  wifi_csi_config_t c = {}; c.lltf_en = c.htltf_en = c.stbc_htltf2_en = true; esp_wifi_set_csi_config(&c); esp_wifi_set_csi_rx_cb(on_csi, NULL); esp_wifi_set_csi(true);
}
void loop() {
  static char line[80]; static size_t n;
  while (Serial.available()) { char c = Serial.read(); if (c == '\n') { line[n] = 0; n = 0; run(line); } else if (c != '\r' && n < sizeof line - 1) line[n++] = c; }
}
