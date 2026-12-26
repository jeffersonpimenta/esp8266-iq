# Lab log

Newest entry last. Failures stay in.

## 2026-12-26

**Board.** ESP8266EX, 26 MHz crystal, 4 MB flash, CP210x bridge. Its original flash was backed up and verified
against the chip before anything was written (`backup/`, not in git).

**Finding the register.** `get_adc_rand` in `libphy.a` builds random bits from `0x60009600 + 0x230`.
Reading `0x60009830` in a tight loop gives 20 changing bits, at one read every 28 CPU cycles: 5.714 MSa/s at 160 MHz.

**First carrier test (partial).** Channel 6 (2437 MHz), HackRF carrier at -2.0 MHz, TX VGA 20 dB, over the air:

| HackRF | Peak | Level | Over median |
|---|---|---|---|
| off | mostly 2.71 MHz | -47.0 dBFS | 21.8 dB |
| -2.0 MHz | 1.95 MHz in 8 of 8 captures | -18.2 dBFS | 42.2 dB |

One offset only: the run hung before the others, so this does not yet show that the peak follows the carrier.
The positive sign suggests that I and Q are the other way round from our decoding.

**HackRF hang.** Killing `hackrf_transfer.exe` left a process that Windows could not end and that kept the device open.
`host/hackrf.py` now uses libhackrf directly and stops streams properly.

**Live bit scan.** 300 reads per word over `0x60009800`..`0x600098fc`, `0x60009a00`..`0x60009afc` and
`0x60000500`..`0x600005fc`. Only two words changed: `0x60009830` (mask `0xfffff`) and `0x60009abc` (mask `0xff0000ff`, meaning unknown).

**Fast capture crash.** The unrolled loop raised exception 0 (illegal instruction). `.align` inside the inline assembly
is the likely cause; it was removed.

**PlatformIO side effect.** Building for `espressif8266` in the shared `~/.platformio` replaced esptool 5.4.0 with 3.0,
which broke the shared installation. It was restored. Build with `PLATFORMIO_CORE_DIR` set to `.piocore` instead.

**Carrier test, complete (`exp01`).** HackRF binding, TX VGA 20 dB, AGC on, eight captures per row:

| HackRF offset | Peak | Captures on that peak | Median level |
|---|---|---|---|
| off (before) | no stable peak | - | -48.0 dBFS |
| -2.0 MHz | +1.95 MHz | 8/8 | -25.0 dBFS |
| -1.0 MHz | +0.95 MHz | 6/8 | -39.7 dBFS |
| +0.5 MHz | -0.55 MHz | 7/8 | -40.6 dBFS |
| +1.5 MHz | -1.55 MHz | 8/8 | -16.7 dBFS |
| +2.5 MHz | -2.55 MHz | 8/8 | -17.0 dBFS |
| off (after) | no stable peak | - | -47.6 dBFS |

The peak follows the carrier, so the register carries receiver samples. The mirrored sign means I is bits 19:10 and
Q is bits 9:0; `iq()` was corrected. The constant 50 kHz is the frequency difference of the two boards, about 20 ppm.

**Gain (`exp02`).** After ROM `rom_pbus_debugmode`, `rom_pbus_set_rxgain(word)` changes the level. With a weak tone the
result ran from about -77 dBFS (word 0) to about -43 dBFS (`0x1ff`); the upper end was close to the noise.

**Fixed gain, stronger tone (`exp03`).** Ten captures at `0xff` stay within 1.7 dB. HackRF VGA steps of 5 dB from 20 to
35 dB give steps of 4.0, 5.5 and 4.7 dB. Levels in dBFS against offset, channel 6, gain `0xff`:

| -13 | -11 | -10 | -9 | -5 | -1.5 | +1.5 | +5 | +9 | +10 | +11 | +13 MHz |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -45.8 | -38.5 | -30.2 | -25.7 | -26.0 | -27.3 | -28.2 | -26.6 | -26.2 | -31.8 | -39.5 | -44.8 |

About -45 dBFS is the floor. Sampling at 5.7 MSa/s folds the whole +/-10 MHz band, so out-of-band signals alias.
The tone was received on all channels 1 to 13, between about -29 and -37 dBFS.

**Fast loop fixed.** 6.53 MSa/s, but spacing is not uniform; the uniform loop stays the default.
