# Method

## How the register was found

1. ESP32 projects showed that Espressif's PHY exposes 10-bit I and Q to the CPU, so we looked for something similar here.
2. `libphy.a`, shipped with the ESP8266 SDK, still has its symbol names. One function is called `get_adc_rand`.
3. Its disassembly reads one word four times and keeps bits 1:0 and 9:8 of each read. Low bits of an ADC are a natural
   source of random numbers.
4. The literal it uses is `0x60009600` and the offset is `0x230`, which gives `0x60009830`.
5. Reading that word in a loop showed 20 changing bits, not just the four that the function uses.
6. A HackRF carrier at known offsets showed that they are receiver samples, and which half is I.

The relevant part of the mask ROM (`0x40006000`, 2688 bytes) was read from the chip with `esptool dump-mem` and disassembled too.
Vendor binaries and ROM dumps are not included in this repository.

## Rules for claims

- Every register fact is tagged: **[RE]** from disassembly, **[HW]** measured, **[Hyp]** not tested.
- An RF claim needs a control with the signal source off, taken before and after.
- A frequency claim needs several offsets, because one peak can be a spur.
- Failed experiments stay in the log.

## Bit-flip sweep

`host/campaign.py flip` inverts one register bit, captures 512 samples, and restores the bit. A capture without a change
is stored for each register as the baseline. Ambient Wi-Fi traffic also changes the samples, so a single difference is
only a candidate. It counts as an effect when it repeats against interleaved baselines.
