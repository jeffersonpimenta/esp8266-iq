# esp8266-iq

Raw IQ on the ESP8266EX through undocumented registers: receive bursts, and transmit arbitrary waveforms.

The ESP32 family has several raw-IQ projects. We found none for the older ESP8266, so this repository explores that chip:
what works, how it was found, and what failed.

> **Status: research in progress.** RX works in short wideband bursts, or as a continuous narrowband stream (up to 36.7 kSa/s). TX works as a polar modulator, shown with 16-QAM and 64-QAM. Tested on one board only.

## Transmit

![Received 16-QAM and 64-QAM constellations](docs/img/tx_fast_qam.png)

The chip has a tone generator for calibration, controlled by `0x600005b8`. Its phase is continuous when the frequency changes,
and the same word holds an attenuation. Writing that word at a fixed rate therefore sets phase and amplitude: a polar modulator.

| Property | Measured |
|---|---|
| Update rate | 13.3 MSa/s unpaced, or any paced rate up to about 7 MSa/s; written by the CPU from a buffer of 7168 words that can loop |
| Frequency step | 78.125 kHz (80 MHz / 1024) |
| Amplitude range | about 29 dB |
| 16-QAM, 1.67 MBd | EVM 7.2 to 8.0 %, no wrong symbol in 2640, no equaliser |
| 64-QAM, 1.67 MBd, full power | EVM 6.7 to 8.1 %, 2.5 % of the symbols wrong |
| 64-QAM, 1.67 MBd, output word 0x0f (about 12 dB less) | EVM 3.9 to 4.7 %, 0 of 2640 symbols wrong |
| Continuous FSK | Fed by the PC while it transmits: 80,000 4-FSK symbols at 20 kBd without an error (`Mon.tx_stream`) |
| Packets from the chip | 2-FSK, 4 kBd, framed by the firmware, any carrier frequency by sigma-delta: 20 of 20 received (`Mon.send_packet`) |
| Two carriers | Both tone generators work together; third order products are 39 dB down at 12 dB below full level |

Interrupts are off while a buffered waveform plays. No register that takes I and Q samples directly has been found yet.

## Receive

The CPU can poll the live receiver samples at `0x60009830`:

```
 31           20 19                10 9                  0
┌───────────────┬────────────────────┬────────────────────┐
│ other bits    │  I (10-bit signed) │  Q (10-bit signed) │
└───────────────┴────────────────────┴────────────────────┘
```

| Property | Measured |
|---|---|
| Sample rate | 5.71 MSa/s with uniform spacing, CPU at 160 MHz |
| Burst length | 7168 samples (1.25 ms) at 10 bits, or 14,336 samples (2.51 ms) at 7 bits |
| Loopback | The chip receives what it sends, 4 MSa/s both ways: 64-QAM at 1 MBd with 4.2 % EVM and 0 errors in 7168 symbols, no other equipment (`host/loopback.py`) |
| Tuning | Any frequency in the band in steps of 977 Hz, receive and transmit (`Mon.tune`) |
| Carrier offset | The chip measures it for each Wi-Fi frame of 1 to 11 Mbit/s: `0x60009800`, 1.7 kHz per step |
| Wi-Fi channel state information | 52 carriers from the raw preamble of OFDM frames. The chip finds about 150 preambles per second (command `v`), the PC pools about 40 to 50 for one estimate (`host/csi8266.py`). Frames not used for the estimate are predicted with a correlation of 0.98 to 0.999 |
| Averaged bursts | 4 MSa/s complex, 0.82 ms, from the hardware correlator: about 5 dB better for weak signals, less aliasing (`Mon.avg_burst`) |
| Passband | -3 dB near +/-9.7 MHz around the channel |
| 64-QAM, 2 MBd | EVM 5.9 %, no wrong symbol in 2016, no equaliser |
| Gain | AGC, held at the AGC's choice by one register bit, or set directly over more than 60 dB (`host/gain.py`) |
| Continuous stream | 23 kSa/s complex over the UART at 921600 baud, 36.7 kSa/s at 1.5 Mbaud, tunable in the passband in 78 kHz steps; 24,000 QPSK symbols in a row without an error (`Mon.stream`) |
| Demodulation on the chip | 2-FSK packets, 4 kBd, with CRC: about 1 % lost at a medium level and 4 % at a weak one, no PC involved (`d` command). A carrier 15 dB stronger at 40 to 250 kHz does little harm; packets 80 kHz away still get in |
| Trigger | A capture can start 1 to 2 us after the AGC sees a signal (`Mon.triggered`) |
| Hardware correlator | 40 MSa/s, tuned by the tone generator: spectrum scan of the whole passband without aliasing (`host/hwscan.py`) |
| Image rejection | 32 to 41 dB inside the band |
| Debug mux | `0x60009a28` selects 10, 9 or 7 bit samples and other internal signals |

![Received QAM constellations](docs/img/rx_qam.png)

![Receiver passband](docs/img/rx_passband.png)

**How we know the receiver is real.** A HackRF carrier was placed at five offsets from channel 6. The spectral peak followed it each
time, with the same 50 kHz (20 ppm) difference between the two boards. With the carrier off, before and after, there was
no stable peak. Numbers are in [docs/LOG.md](docs/LOG.md) and [data/](data/).

## The same functions on the ESP32-S3

`firmware-peer/` turns an ESP32-S3 into a second radio and probes the same hidden functions there. The tone generator has the same word layout at `0x60006040` (steps of 156.25 kHz):
the S3 sent 64-QAM at 571 kBd and the ESP8266 received it, 0 of 1680 symbols wrong, EVM 4.5 to 4.9 %, no SDR involved. The hardware correlator is there too (`0x60006144`, 80 MSa/s instead of 40), and gives bursts of I/Q at 4 MSa/s: 64-QAM at 667 kBd from the ESP8266 to the S3, 1 of 1200 symbols wrong. Restarted every 380 us it also gives a continuous narrowband stream up to 170 kSa/s: 400,000 bits of 2-FSK from the ESP8266 without an error. With the loopback switch of the ROM the S3 measures its own radio path, repeatable to 0.02 dB between setups. The same receiver path decodes Bluetooth LE advertising and 802.15.4 (Zigbee) frames on the PC; the test frames for the latter came from the ESP8266. A register with live samples, like that of the ESP8266, was not found.
For serious work on the S3 use [ESP-SDR](https://github.com/ESPARGOS/esp-sdr) to receive and [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx) to transmit.

## Limits

- **Aliasing.** The passband is wider than the sample rate, so signals beyond +/-2.86 MHz fold into the spectrum.
- **Wideband reception is in bursts.** Interrupts are off during a capture, and the samples then go out over the UART.
  Only the narrowband stream is continuous. On a quiet channel no sample showed a phase jump in 8 s; near a strong access point its beacons spoil bursts of samples.
- **Wi-Fi traffic.** Beacons on nearby channels spoil single captures. `host/survey.py` helps to find a quiet channel.
- **Gain hold.** The hold bit leaks: Bluetooth LE bursts far outside the channel still lower the gain. The fixed gain table in `host/gain.py` does not have this problem.
- **Emissions only partly checked.** Between 2400 and 2500 MHz the largest extra component is the LO leak, 28.5 dB below the signal.
  The second harmonic is about 60 dB down, uncalibrated. Other bands have not been measured.
- **No absolute power calibration.** Levels are in dBFS.

## Quick start

You need an ESP8266 board with 4 MB of flash, [PlatformIO](https://platformio.org), esptool and Python 3.
The experiments that use a signal source also need a HackRF One and libhackrf.

```sh
# 1. Back up your flash. The backup can contain Wi-Fi credentials: do not publish it.
esptool --port PORT read-flash 0 0x400000 backup/flash_original.bin

# 2. Build and flash the monitor. This overwrites the firmware on the board.
cd firmware
PLATFORMIO_CORE_DIR=../.piocore pio run
esptool --port PORT write-flash 0 .pio/build/esp8266/firmware.bin

# 3. Capture
cd ../host
pip install -r ../requirements.txt
python -c "from rfmon import *; m = Mon(); w, fs = m.cap(ADC, 4096); print(fs, iq(w)[:8])"
```

Set `RFMON_PORT` if you have more than one USB serial port. `PLATFORMIO_CORE_DIR` keeps this build apart from a shared
PlatformIO installation, where it can replace the esptool used for ESP32 projects.

`host/hackrf.py` looks for `hackrf-0.dll` in a Windows radioconda installation. Other systems need a change there.

## Contents

| Path | Content |
|---|---|
| [docs/REGISTERS.md](docs/REGISTERS.md) | Registers and ROM functions, each with an evidence tag |
| [docs/METHOD.md](docs/METHOD.md) | How the register was found and how claims are tested |
| [docs/PROTOCOL.md](docs/PROTOCOL.md) | Serial commands of the monitor firmware |
| [docs/LOG.md](docs/LOG.md) | Lab log, including failures |
| [docs/STATE.md](docs/STATE.md) | Current state and open questions |
| `firmware/` | RF monitor: peek, poke, call, capture, paced writes |
| `host/` | Python control, HackRF binding, experiments, sweep runner |
| `data/` | Results behind the numbers in the log |

## Safety and legal

The monitor can write any register and call any function, so it can crash the board, erase its flash or switch the
transmitter on. Follow your local radio rules, and use a shielded or cabled setup for transmit tests. For a cabled
setup, put at least 60 dB of attenuation between the boards.

## Prior work

This project started from the ESP32 findings of [ESP-SDR](https://github.com/ESPARGOS/esp-sdr),
[ESPIQ](https://github.com/Andste82/espiq), [eSpDR](https://github.com/h0m3us3r/eSpDR),
[esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx) and [zsdr](https://github.com/cyber-murmel/zsdr).
No code was copied from them.

This project is not affiliated with Espressif. Parts of the code and documentation were written with an AI assistant
(Claude), and the measurements were made on real hardware.

## License

[MIT](LICENSE)
