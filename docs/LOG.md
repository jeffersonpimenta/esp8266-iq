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
