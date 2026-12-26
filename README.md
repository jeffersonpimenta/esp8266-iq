# ESP8266 raw IQ exploration

Can the ESP8266EX be used as a crude 2.4 GHz SDR, as ESP-SDR and ESPIQ do for the ESP32 family?

**Status:** RX works. Register `0x60009830` exposes live 10-bit I and Q, polled by the CPU at 5.7 MSa/s, confirmed with a
HackRF carrier at five offsets. Gain can be fixed. Captures are bursts of up to 7168 samples. TX is not tested.

- [docs/STATE.md](docs/STATE.md): current state and queue
- [docs/LOG.md](docs/LOG.md): what was tried, including failures
- [docs/REGISTERS.md](docs/REGISTERS.md): register notes with evidence tags
- `firmware/`: serial RF monitor (peek, poke, call, capture, paced writes)
- `host/`: Python control, HackRF binding, experiments

## Build and flash

Back up the flash first: `esptool --port COM13 read-flash 0 0x400000 backup/flash_original.bin`.
The backup can contain Wi-Fi credentials, so `backup/` is ignored by git.

```sh
cd firmware
PLATFORMIO_CORE_DIR=../.piocore pio run          # isolated: see the log for why
esptool --port COM13 write-flash 0 .pio/build/esp8266/firmware.bin
cd ../host && python exp01_adc_tone.py
```

## RF safety

The HackRF transmits at low gain with its amplifier off. For a cabled setup use at least 60 dB of attenuation.

## Prior work

[ESP-SDR](https://github.com/ESPARGOS/esp-sdr), [ESPIQ](https://github.com/Andste82/espiq),
[eSpDR](https://github.com/h0m3us3r/eSpDR), [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx),
[zsdr](https://github.com/cyber-murmel/zsdr). None of them supports the ESP8266.
