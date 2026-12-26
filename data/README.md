# Data

| File | Experiment |
|---|---|
| `exp01.json` | Carrier at five offsets, AGC on. Recorded before the I/Q order was corrected, so the frequency signs are mirrored |
| `exp02.json` | Level against RX gain word, weak carrier. Values near -45 dBFS at high gain are close to the noise |
| `exp03.json` | HackRF level steps (`lin`), passband (`bw`) and channels (`ch`) at fixed gain; dBFS for each capture |
| `exp04.json` | Mux values `0x000`..`0xf3f`: sample statistics, AND (`a`) and OR (`o`) masks, first words. No carrier |
| `exp05.txt` | Which bit fields carry the HackRF tone, for 128 mux values, AGC on |
| `exp06.json` | Passband of four mux formats: level, peak over median, image rejection |
| `exp08.json` | TX attenuation and gain words, affected by drift |
| `exp10.npz` | HackRF recordings (complex64, 8 MSa/s, 2438.2 MHz): attenuation staircase and pseudo-random phase |
| `exp11.npz`, `exp11.json` | HackRF recordings of QPSK and 16-QAM, and the demodulated symbols |
| `exp09b.csv` | DAC register hunt: carrier near the LO for each flipped bit |
| `exp12.npz` | Spectrum from 2400 to 2500 MHz with the 16-QAM transmission on and off (MHz, dBFS per bin) |
| `exp13.json` | Tone level and gain index, AGC on (`agc`), and with each bit of `0x6000982c` flipped (`force`) |
| `exp15.json`, `exp16.json`, `exp17.json` | Gain hold candidates: tone level, floor, gain index and its share for each capture |
| `exp18.json` | Passband (`bw`), linearity (`lin`), carrier off (`off`): level, spread, floor, clipping |
| `exp19.json` | Transmit update rate: late writes and correlation |
| `exp20.json` | 10-bit captures and 7-bit bursts of a carrier |
| `exp21.json` | Held gain over time: seconds, carrier level, floor |
| `exp22.json` | Second harmonic: tone, harmonic, word looked at, level, floor |
| `exp23.json` | Gain table filled with one word, DC words not calibrated |
| `exp25.json`, `exp26.json`, `exp27.json` | Direct gain: DC calibration, upper gain bits, linearity. Lists are level, spread, floor, DC I, DC Q, index |
| `exp28.json` | Gain map: gain word, HackRF VGA, then the same list as above |
| `exp29.json` | I/Q correction field: value, level, image rejection, its spread, floor |
| `exp30.json`, `exp31.json` | Both tone generators: line levels, and intermodulation against the attenuation field |
| `exp32.json` | Unpaced transmit loop: cycles per word (or late writes), correlation |
| `exp33.json`, `exp34.json` | Fast QPSK, 16-QAM and 64-QAM: EVM, errors, received symbols |
| `exp35.json` | QAM received by the ESP8266: EVM, errors, received symbols |
| `exp36.json` | Bits 31:20 for each mux selector: duty, toggles and most frequent values |
| `exp37.json`, `exp38.json` | Hardware correlator: raw accumulators, frequency response, scans |
| `exp39.json` | Continuous stream: carrier phase statistics, QPSK errors, delay of each block |
| `exp40.json` | Mux bits 9:8: bit fields that carry the tone |
| `exp41.json`, `exp42.json`, `exp43.json` | Stream rate limits, UART speeds, 40 s run |
| `exp44.json` | Continuous 4-FSK transmission: errors, control, timing drift |
| `exp45.json` | AGC state and gain index against the time since a pulse edge |
| `exp46.json` | Packets demodulated on the chip: counts for each case |
| `exp47.json`, `exp48.json`, `exp49.json` | Packet error rate, packets sent by the chip, captures started by the AGC |
| `exp50.json` | Spectrum of packets and tones: strongest lines in MHz from the channel, and level |
| `exp51_old.json`, `exp51_new.json`, `exp51_new2.json`, `exp51_levels.json` | Selectivity before and after the filter; levels with the new receiver |
| `exp51_live.json`, `exp51_live2.json`, `exp51_levels_live.json` | The same with live accumulator reads |
| `exp52.json`, `exp53.json` | Accumulators during a run; averaged bursts against raw samples |
| `exp54.json`, `exp55.json`, `exp55_droop.json` | Averaged I/Q bursts: phase, delay, band; QAM against raw samples; the same without droop correction |
| `exp56.json`, `exp56_uncorrected.json` | Stream with live reads, with and without the restart correction |
| `exp57_ch6.json`, `exp57_ch11.json`, `exp58.json`, `exp59.json` | Failed captures: kinds of failure, prediction from beacon times, stream on four channels |
| `exp60.json` | `exp55` on the quiet channel 11 |
| `exp61.json` to `exp65.json` | Packet loss: channels, levels, held gain, restarts, demodulation on the PC |
| `exp67.json` to `exp71.json` | Drops of the amplitude: signals, period, Bluetooth LE channels, interrupts, short drops |
| `exp72.json` to `exp74.json` | Drops against gain; held gain and fixed gain table, with a carrier, packets and Wi-Fi beacons |
| `exp75.jsonl`, `exp76.json`, `exp77.json` | Bit flips against the hold leak; packet loss with the fixed gain table, and against held gain |
| `exp78.json` | Sensitivity limit of the packet receiver with the fixed table |
| `exp79.json` | Gain changes seen in the DC offset, without a transmitter |
| `exp82.json` to `exp85.json` | Hidden PHY functions: read-out, continuous transmit, loss of reception, check of the carrier offset |
| `exp86.json`, `exp87.json` | Tone power meter and temperature functions; free tuning |
| `exp88.json` to `exp96.json` | Loopback: level, DC offset, transmitter gain, QAM of the chip to itself, emission on the air |
| `exp97.json` to `exp102.json` | Correction of the transmitter with the loopback: amplitude delay, model in software, same burst on the air, joined passes |
| `exp103*.json` to `exp106.json` | Fast 64-QAM on the air: corrected words, split of the error, phase noise, output gain |
| `exp107.json` to `exp112.json` | Predistortion block of the transmitter |
