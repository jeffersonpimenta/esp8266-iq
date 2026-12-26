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

## RX gain

[HW] ROM `rom_pbus_debugmode` (`0x4000737c`) then `rom_pbus_set_rxgain(word)` (`0x4000754c`) fixes the gain.
`rom_pbus_workmode` (`0x40007648`) returns to normal operation. The word has about 10 bits [RE].

## Hardware IQ estimator (base `0x60000200`)

The base is the ROM literal at `0x40000fc4`, read from the chip [HW].

| Address | Use | Tag |
|---|---|---|
| `0x6000057c` | Control. `rom_iq_est_enable` writes the length to bits 16:2 and its first argument from bit 18 up, and sets bit 1. `rom_iq_est_disable` clears bit 0 | [RE] |
| `0x60000580`..`0x6000058c` | Four accumulators, combined as (a+d)^2 + (b-c)^2: a correlation with the tone generator | [RE], meaning [Hyp] |
| `0x600005dc`, `0x600005e0` | Two accumulators that `rom_dc_iq_est` divides by the length: mean I and mean Q | [RE] |
| `0x600005e4` | Accumulator, probably total power | [Hyp] |

## Tone generators (base `0x60000200`)

`rom_start_tx_tone` (`0x400068b4`) programs up to three generators: `0x600005b8`, `0x600005bc`, `0x600005c4`.

| Bits | Meaning | Tag |
|---|---|---|
| 9:0 | Frequency word | [RE], scale unknown |
| 17:10 | Negated attenuation argument | [RE] |
| 18 | Enable | [RE] |

## Not found so far

No equivalent of the ESP32 dump engine (RX to SRAM) or of its direct DAC register has been identified.
That is absence of evidence, not proof that they do not exist.
