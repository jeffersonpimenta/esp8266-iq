# Campaign state

Read this first when resuming. Update it whenever a job or a question closes.

## Goal
Find and document hidden radio functions of the ESP8266EX: RX IQ, TX IQ, dump engines, debug muxes.

## Confirmed
- RX: `0x60009830` holds live samples, I in bits 19:10, Q in bits 9:0. 5.71 MSa/s uniform, 6.53 MSa/s unrolled.
- Passband about +/-9 MHz. Fixed gain through PBUS debug mode works but costs about 30 dB of SNR: use the AGC.
- `0x60009a28` is the debug source select: 10, 9 or 7 bit IQ plus status bits.

## Done
- `flip` and `readmap` sweeps; mux enumeration (`exp04`), tone (`exp05`), passband per format (`exp06`)

## Queue
1. TX: tone generator with the HackRF receiving; frequency and attenuation scale; `play()` modulation
2. TX: look for a direct DAC register like the ESP32's `0x600050d0`
3. Hold the gain without PBUS debug mode (`phy_disable_agc`, AGC registers)
4. Mux bits 2:0 and 9:8: identify status bits (gain index?) and the third word format
5. Double the burst: 7+7 bit format with 16-bit loads
6. Dump engine: look for RAM changing by itself after flips
7. Hardware IQ estimator as a narrowband detector
8. Repeat passband and linearity with good SNR; spectrum figure for the README

## How to resume
- `cd host && python campaign.py JOB` continues where `captures/JOB.jsonl` ends. `captures/STOP` stops it.
- One process at a time may use the serial port and the HackRF.
- Never kill `hackrf_transfer`; use `host/hackrf.py`.
- Build only with `PLATFORMIO_CORE_DIR` set to `.piocore`.

## Limits for unattended runs
- HackRF: amplifier off, TX VGA at most 40 dB, no TX left on between experiments.
- ESP: no long forced TX. No writes to SPI, eFuse, RTC, GPIO or UART registers.
