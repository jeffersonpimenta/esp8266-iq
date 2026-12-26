# Campaign state

Read this first when resuming. Update it whenever a job or a question closes.

## Goal
Find and document hidden radio functions of the ESP8266EX: RX IQ, TX IQ, dump engines, debug muxes.

## Confirmed
- RX: `0x60009830` holds live samples, I in bits 19:10, Q in bits 9:0. 5.71 MSa/s uniform, 6.53 MSa/s unrolled.
- Passband about +/-9 MHz. Fixed gain through PBUS debug mode works but costs about 30 dB of SNR: use the AGC.
- `0x60009a28` is the debug source select: 10, 9 or 7 bit IQ plus status bits.

- TX: `0x600005b8` works as a polar modulator at 5 MSa/s. Always leave TX through a hardware reset (`tx.Tone`).

## Done
- `flip` and `readmap` sweeps; mux enumeration (`exp04`), tone (`exp05`), passband per format (`exp06`)

- TX: tone (`exp07`), levels (`exp08`), polar modulation (`exp10`), QPSK and 16-QAM (`exp11`)

- DAC register hunt in the front-end and baseband windows: negative (`exp09b`). `phy_disable_agc` does not hold the gain (`exp12`)

## Queue
1. RX: hold the gain. Flip sweep with a stepped carrier as witness; PBUS receive settings that differ between debug and work mode
2. TX: harmonics; faster update rate; both generators together
3. TX: DAC register hunt in other windows (`0x60000a00`, `0x60000e00`), with bits set in pairs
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
