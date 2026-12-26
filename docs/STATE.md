# Campaign state

Read this first when resuming. Update it whenever a job or a question closes.

## Goal
Find and document hidden radio functions of the ESP8266EX: RX IQ, TX IQ, dump engines, debug muxes.

## Confirmed
- RX: `0x60009830` holds live samples, I in bits 19:10, Q in bits 9:0. 5.71 MSa/s uniform, 6.53 MSa/s unrolled.
- Fixed gain through ROM `rom_pbus_debugmode` + `rom_pbus_set_rxgain`. Passband about +/-9 MHz.

## Queue
1. [running] `campaign.py readmap flip`: register map, then single bit flips with the ADC word as witness
2. Check first: `0x60009800` bit 5, which changed the constant bits of the ADC word in one capture
3. Rank flips by effect: muxes, sample format, decimation, gain, clocks
4. TX: tone generator with the HackRF receiving; frequency and attenuation scale; `play()` modulation
5. TX: look for a direct DAC register like the ESP32's `0x600050d0`
6. Dump engine: look for RAM changing by itself after flips
7. Hardware IQ estimator as a narrowband detector
8. Better capture: faster loop, timing proof, continuous decimated stream over UART

## How to resume
- `cd host && python campaign.py JOB` continues where `captures/JOB.jsonl` ends. `captures/STOP` stops it.
- One process at a time may use the serial port and the HackRF.
- Never kill `hackrf_transfer`; use `host/hackrf.py`.
- Build only with `PLATFORMIO_CORE_DIR` set to `.piocore`.

## Limits for unattended runs
- HackRF: amplifier off, TX VGA at most 40 dB, no TX left on between experiments.
- ESP: no long forced TX. No writes to SPI, eFuse, RTC, GPIO or UART registers.
