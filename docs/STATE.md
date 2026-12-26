# Campaign state

Read this first when resuming. Update it whenever a job or a question closes.

## Goal
Find and document hidden radio functions of the ESP8266EX: RX IQ, TX IQ, dump engines, debug muxes.

## Confirmed
- RX: `0x60009830` holds live samples, I in bits 19:10, Q in bits 9:0. 5.71 MSa/s uniform, 6.53 MSa/s unrolled.
- Passband about +/-9 MHz. Gain: let the AGC settle, then `hold_gain()` (`0x60009a2c` bit 21).
- `0x60009a28` is the debug source select: 10, 9 or 7 bit IQ plus status bits.

- TX: `0x600005b8` works as a polar modulator at 5 MSa/s. Always leave TX through a hardware reset (`tx.Tone`).

## Done
- `flip` and `readmap` sweeps; mux enumeration (`exp04`), tone (`exp05`), passband per format (`exp06`)

- TX: tone (`exp07`), levels (`exp08`), polar modulation (`exp10`), QPSK and 16-QAM (`exp11`)

- DAC register hunt in the front-end and baseband windows: negative (`exp09b`). `phy_disable_agc` does not hold the gain (`exp12`)

- RX gain hold (`exp14` to `exp17`), passband with held gain (`exp18`), TX rate (`exp19`)

- Half-word bursts of 14,336 samples (`exp20`), hold stability (`exp21`)
- Second harmonic (`exp22`), direct gain control (`exp23` to `exp27`, `host/gain.py`)

## Queue
1. [running] Gain map over front end, middle and baseband bits (`exp28`)
2. RX I/Q correction field of the gain table: can it improve the image rejection of 32 to 41 dB?
3. TX: tighter write loop; both generators together (two carriers, or finer steps)
4. Mux bits 2:0 and 9:8: decode the other status bits and the third word format
5. Hardware IQ estimator as a narrowband detector
6. Continuous decimated receive stream over the UART
7. With the user: cabled test of gain stability (cable and at least 60 dB of attenuation)

Not worth hunting for a DAC register: `0x60000a00` holds I2C and other digital functions, `0x60000e00` is I2S, `0x60000700` is RTC.

## How to resume
- `cd host && python campaign.py JOB` continues where `captures/JOB.jsonl` ends. `captures/STOP` stops it.
- One process at a time may use the serial port and the HackRF.
- Never kill `hackrf_transfer`; use `host/hackrf.py`.
- Build only with `PLATFORMIO_CORE_DIR` set to `.piocore`.

## Limits for unattended runs
- HackRF: amplifier off, TX VGA at most 40 dB, no TX left on between experiments.
- ESP: no long forced TX. No writes to SPI, eFuse, RTC, GPIO or UART registers.
