# Campaign state

Read this first when resuming. Update it whenever a job or a question closes.

## Goal
Find and document hidden radio functions of the ESP8266EX: RX IQ, TX IQ, dump engines, debug muxes.

## Confirmed
- RX: `0x60009830` holds live samples, I in bits 19:10, Q in bits 9:0. 5.71 MSa/s uniform, 6.53 MSa/s unrolled.
- Passband about +/-9 MHz. Gain: use the fixed table (`host/gain.py`); `hold_gain()` (`0x60009a2c` bit 21) leaks when strong bursts arrive (`exp73`).
- `0x60009a28` is the debug source select: 10, 9 or 7 bit IQ plus status bits.

- TX: `0x600005b8` works as a polar modulator at 5 MSa/s. Always leave TX through a hardware reset (`tx.Tone`).

## Done
- `flip` and `readmap` sweeps; mux enumeration (`exp04`), tone (`exp05`), passband per format (`exp06`)

- TX: tone (`exp07`), levels (`exp08`), polar modulation (`exp10`), QPSK and 16-QAM (`exp11`)

- DAC register hunt in the front-end and baseband windows: negative (`exp09b`). `phy_disable_agc` does not hold the gain (`exp12`)

- RX gain hold (`exp14` to `exp17`), passband with held gain (`exp18`), TX rate (`exp19`)

- Half-word bursts of 14,336 samples (`exp20`), hold stability (`exp21`)
- Second harmonic (`exp22`), direct gain control (`exp23` to `exp27`, `host/gain.py`)

- Gain map (`exp28`), I/Q correction field: no effect at the tap (`exp29`)

- Two generators (`exp30`, `exp31`), unpaced TX at 13.3 MSa/s (`exp32`), 16-QAM and 64-QAM at 1.67 MBd (`exp33`, `exp34`)

- QAM received by the ESP8266 (`exp35`); software I/Q correction not needed

- Status bits (`exp36`), hardware correlator (`exp37`) at 40 MSa/s (`exp38`, `host/hwscan.py`)

- Continuous narrowband stream (`exp39`, `Mon.stream`)

- Mux bits 9:8 (`exp40`): nothing useful

- Stream at 36.7 kSa/s and 1.5 Mbaud, 40 s without loss (`exp41` to `exp43`)

- Continuous 4-FSK transmission fed by the PC (`exp44`, `Mon.tx_stream`)

- AGC reaction to a pulse edge (`exp45`)

- 2-FSK packet receiver on the chip (`exp46`, command `d`)

- Packet error rate (`exp47`), packets sent by the chip (`exp48`), AGC trigger (`exp49`)

- Spurious signals of the sigma-delta transmitter (`exp50`)

- Selectivity of the packet receiver (`exp51`): better at 40, 120, 200 kHz, still folds at multiples of 80 kHz

- Accumulators are readable during a run (`exp52`); used in the packet receiver (`exp51_live`) and for bursts (`exp53`)

- Averaged complex bursts (`exp54`, `exp55`, `Mon.avg_burst`)

- Stream with live accumulator reads (`exp56`)

- Failed captures and phase jumps are Wi-Fi beacons (`exp57` to `exp59`). Measure on a quiet channel: 11 was quiet on 2026-12-26 (`host/survey.py`)

- Loss of strong packets on channel 11 (`exp61` to `exp74`): amplitude drops; the long ones are Bluetooth LE bursts moving the "held" gain, gone with the fixed table
- Packet loss with the fixed table (`exp76`, `exp77`): none in 396 from 0 to 20 dB. No single AGC bit closes the hold leak (`exp75`)
- Sensitivity limit (`exp78`): half of the packets lost between -12 and -18 dB, same for three gain words
- Short drops (`exp79` to `exp81`): Wi-Fi of the access point on channel 3, seen through gain changes with a common clock
- Hidden functions, first pass (`exp82` to `exp85`): carrier offset per frame at `0x60009800`; never call `phy_get_bb_evm`, it stops reception
- Free tuning and the tone power meter (`exp86`, `exp87`)
- Predistortion block: acts on the output, no usable table (`exp107` to `exp112`)
- Fast 64-QAM on the air at PBUS (7,1) = 0x0f, 0 errors in 2640 (`exp103` to `exp106`)
- Distortion of the transmitter: amplitude delay and phase step between passes (`exp97` to `exp102`)
- Loopback and the output gain of the transmitter (`exp88` to `exp96`, `host/loopback.py`)

- Self network analyser over the loopback (`exp113`): 2 dB baseband ripple, no reflections seen above 2.6 % reset-to-reset change

- Loopback level depends on a tuning value in analog block 100, register 4 (`exp114` to `exp118`)

- Channel state information on the ESP8266 from raw I/Q (`exp133` to `exp136`, `host/csi8266.py`)
- Free tuning with real frames (`exp132`), loss at 54 Mbit/s against length (`exp131`)

- Hidden functions compared with the ESP32-S3 (`exp139` to `exp146`): tone generator, attenuation, second tone and synthesizer offset replicate, QAM up to 1.1 MBd; live I/Q in a register does not

## Queue
- More of the S3: `set_txcap_reg`, use of the self analyser (does it see the antenna?). The second board goes back to its original firmware after `exp172`: flash `firmware-peer` again before using it. Done: why its AGC loses strong frames (`exp170` to `exp172`), Bluetooth LE and 802.15.4 through the estimator (`exp166` to `exp169`), receiver enable bits (`exp164`, `exp165`), clean loopback and self analyser (`exp157` to `exp163`), continuous narrowband stream up to 170 kSa/s (`exp153` to `exp156`), correlator at 80 MSa/s, bursts, power meter, QAM both ways (`exp147` to `exp152`)
- Motion with the ESP8266 as the sensor (`exp137`, `exp138`), with a labelled recording; why the short captures predict worse (0.985 against 0.998)
0. With the second board (`firmware-peer`, `host/peer.py`): channel state information as a motion sensor (needs a run with nobody near and a run with known motion); the remaining loss at 54 Mbit/s. Done: link, block 100 register 4 (receiver only), all rates both ways, carrier offset, transmit power (`exp119` to `exp128`)
1. With the HackRF: does `tx_cont_en` leave a carrier on between frames? (With frames it only makes the receiver deaf, `exp121` to `exp123`.) Meaning of the offset field after OFDM frames (`exp124`)
2. Continuous full duplex: how long can transmit and receive run together, and what can the board measure with it (own frequency response, reflections of the antenna)
3. The second board is an ESP32-S3 with `firmware-peer`
4. With the user: cabled test of gain stability (cable and at least 60 dB of attenuation)

Not worth hunting for a DAC register: `0x60000a00` holds I2C and other digital functions, `0x60000e00` is I2S, `0x60000700` is RTC.

## How to resume
- `cd host && python campaign.py JOB` continues where `captures/JOB.jsonl` ends. `captures/STOP` stops it.
- One process at a time may use the serial port and the HackRF.
- Never kill `hackrf_transfer`; use `host/hackrf.py`.
- Build only with `PLATFORMIO_CORE_DIR` set to `.piocore`.

## Limits for unattended runs
- HackRF: amplifier off, TX VGA at most 40 dB, no TX left on between experiments.
- ESP: no long forced TX. No writes to SPI, eFuse, RTC, GPIO or UART registers.
