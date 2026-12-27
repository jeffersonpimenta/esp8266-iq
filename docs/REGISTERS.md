# ESP8266EX PHY registers relevant to raw IQ

Undocumented by Espressif. Register names are ours. Evidence tags:

| Tag | Meaning |
|---|---|
| **[RE]** | Read from disassembly of the mask ROM or `libphy.a` (NONOS SDK 3.0.5) |
| **[HW]** | Measured on the board described in `LOG.md` |
| **[Hyp]** | Inference, not tested |

## Live ADC word: `0x60009830`

- [RE] `get_adc_rand` in `libphy.a` reads this address four times and keeps bits 1:0 and 9:8 of each read as random bits.
  This is what led us to the register.
- [HW] Bits 19:0 change between consecutive reads. Bit 29 reads as 1. The other bits read as 0 in the first capture.
- [HW] Bits 19:10 are I and bits 9:0 are Q, both signed. Proven with a HackRF carrier at five offsets (`exp01`).
- [HW] The passband is about +/-9 MHz, set by the analog filter; polling is slower than that, so signals fold.

## Debug source select: `0x60009a28`

Selects what `0x60009830` shows. Default `0x22`.

| Bits | Effect | Tag |
|---|---|---|
| 4:3 = `00` | I in 19:10, Q in 9:0 (10 bits) | [HW] |
| 4:3 = `01` | I in 17:9, Q in 8:0 (9 bits) | [HW] |
| 4:3 = `1x` | I in 13:7, Q in 6:0 (7 bits) | [HW] |
| 2:0 | Select the bits above the samples. `000`: bits 26:20 are the receiver gain index, about 1.1 dB per step. `010`: AGC state, bit 29 rest, bit 31 first reaction to a signal, bit 30 gain adjustment. `100` and `110` look the same as `000` and `010`; odd values show 0 | [HW] |
| 5 | No difference seen | [HW] |
| 9:8 | Bit 8 with 4:3 = `00`: only one 7-bit component, in bits 6:0. Bit 9: no effect seen | [HW] |
| 11 | With 4:3 = `00`: constant word | [HW] |

Two other bits stop the word, which then reads 0: `0x60009b1c` bit 0 and `0x600005c8` bit 16 [HW]. They may be enables or clocks [Hyp].

Unmapped addresses in this window read `0xf05a55aa` [HW]. Reads of some blocks above `0x60002000` hang the chip [HW].

## RX gain

- **Hold:** set `0x60009a2c` bit 21 [HW]. The receiver keeps the gain that the AGC had chosen; clear the bit to release it. Levels then follow the input
  dB for dB and the noise floor stays constant. `Mon.hold_gain()` does this. The bit is 0 by default.
  **Not complete:** strong bursts outside the channel, such as Bluetooth LE advertising, still lower the gain for the time of the burst (`exp73`). No single bit in `0x60009a00` to `0x60009afc` prevents this (`exp75`). A constant gain table (`host/gain.py`) does not have this problem.
- `0x60009b08` bit 27 also holds the gain [HW]; side effects unknown.
- `0x60009b00` bit 23 only blanks the displayed gain index [HW].
- **Gain table:** `0x60009e00 + 4 * index`, 128 entries, two words each. Set `0x60009a68` to 30, write the first word, set it to `0x1e0`, write the second
  to the same address [RE, HW]. Reads return the unmapped pattern [HW]. An entry takes effect when the index changes or the channel is set [HW].

  | Word | Bits | Meaning |
  |---|---|---|
  | 1 | 31:17 | Gain word, 15 bits: 14:12 front end, 11:10 about 5 dB per step, 8:3 baseband, thermometer coded, 6 dB per step up to `0x0f8` |
  | 1 | 16:8 | I offset, coarse |
  | 1, 2 | 7:0 and 31 | I offset, fine: bits 8:1 in word 1, bit 0 in word 2 |
  | 2 | 30:22 | Q offset, coarse |
  | 2 | 21:13 | Q offset, fine |
  | 2 | 12:2 | I/Q imbalance correction [RE]; no effect at the ADC tap [HW] |

  Filling all entries with one word gives a direct, fixed gain: `host/gain.py`.
- ROM `rom_pbus_debugmode` (`0x4000737c`) then `rom_pbus_set_rxgain(word)` (`0x4000754c`) sets a chosen gain, but costs about 30 dB of SNR [HW],
  because it does not reach the front-end bits.

## Hardware IQ estimator (base `0x60000200`)

The base is the ROM literal at `0x40000fc4`, read from the chip [HW].

| Address | Use | Tag |
|---|---|---|
| `0x6000057c` | Control: bit 0 start; bit 1 low clears the accumulators and bit 31, must be high to run; 16:2 length in samples of 40 MSa/s; bit 31 done. Reading the result and restarting costs about 200 CPU cycles, but the accumulators can be read during a run: take differences. ROM `0x40006430(arg, length)` starts, `0x40006400()` clears bit 0 | [RE, HW] |
| `0x60000580`..`0x6000058c` | Accumulators a, b, c, d: the received signal mixed with tone generator `T1`. Positive frequency: (a+d) and (b-c). Negative: (a-d) and (b+c) | [HW] |
| `0x600005dc`, `0x600005e0` | Two accumulators that `rom_dc_iq_est` divides by the length: mean I and mean Q | [RE] |
| `0x600005e4` | Accumulator of the total power | [HW] |

## Tone generators (base `0x60000200`)

`rom_start_tx_tone` (`0x400068b4`) programs up to three generators: `0x600005b8`, `0x600005bc`, `0x600005c4`.

| Bits | Meaning | Tag |
|---|---|---|
| 9:0 | Frequency word, signed, 80 MHz / 1024 = 78.125 kHz per step | [HW] |
| 17:10 | Negated attenuation, signed. 0 to 128 covers about 29 dB, not linear in dB near the top | [HW] |
| 18 | Enable | [RE] |

The phase is continuous when the word is rewritten [HW], so paced writes give phase and amplitude modulation (`exp10`, `exp11`).
The first two generators reach the antenna [HW]; the third was not seen on the air [HW].
`rom_start_tx_tone(en1, f1, att1, en2, f2, att2, en3, f3, att3)` needs the TX chain on first; see `host/tx.py`.

## Not found so far

No equivalent of the ESP32 dump engine (RX to SRAM) or of its direct DAC register has been identified.
That is absence of evidence, not proof that they do not exist.

## Per-frame results of the Wi-Fi receiver
- `0x60009800` [HW]: bit 0 valid; bits 15:8 carrier offset of the last frame, signed, 107/64 kHz per step (transmitter minus ESP8266), checked with the HackRF to about 2 kHz (`exp85`); only after frames of 1 to 11 Mbit/s, not after OFDM (`exp126`); bits 28:16 read by `phy_get_bb_evm`, meaning open.
- `0x60000d48` bit 0 [HW]: a pulse stops reception until a reset (`exp84`).
- `0x60000594` bits 20 and 21 [HW]: both must be 1 to receive; clearing them does not disturb transmitted frames (`exp123`).
- `0x60000598`, `0x6000059c`: changed by `tx_cont_en`; no effect on a tone (`exp83`). Do not write 0x1fffffff to `0x60000598` alone, the transmitter stops (`exp122`).

## Useful hidden functions of libphy
- `set_rf_freq_offset(1, MHz, offset)` [HW]: free tuning, 1/1024 MHz per step, receive and transmit (`exp87`).
- `meas_tone_pwr_db(attenuation)` [HW]: sends a tone and returns the detector reading, about 1/8 dB per unit at low power (`exp86`). Needs the transmit path on (see `host/tx.py`).

## Transmitter and receiver together (debug mode)
- PBUS (7,1) [HW]: output gain of the transmitter, 48 dB between 0x00 and 0x7f, not in steps of equal size (`exp96`). Write with `rom_pbus_force_test` (`0x4000747c`).
- PBUS (4,1), (5,1) [HW]: DC offset of I and Q of the receiver, fine words (4,2), (5,2) (`exp90`).
- Bits 17:10 of the tone generator are a signed number: attenuation 0 to 127 steps of 0.25 dB; beyond that the output is at full power again (`exp89`).
- Analog block 119, register 15 [HW]: 0x2a as found; bit 1 bypasses the predistortion block, bit 2 is its write strobe, bits 1 and 3 must be 1 for an output. Registers 27 (data), 5 and 6 (address), 8 (scale) belong to the block. The function of its memory is not understood (`exp107` to `exp112`).
- Analog block 100, register 4 [HW]: tuning value set by the PHY at a channel change, usually 0x4a on channels 1 to 7, 0x49 on 8 to 13; 0x49 gives 2.9 dB more loopback level than 0x4a (`exp116` to `exp118`). Read with `0x40007268(block, host 0, register)`.
