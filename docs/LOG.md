# Lab log

Newest entry last. Failures stay in.

## 2026-12-26

**Board.** ESP8266EX, 26 MHz crystal, 4 MB flash, CP210x bridge. Its original flash was backed up and verified
against the chip before anything was written (`backup/`, not in git).

**Finding the register.** `get_adc_rand` in `libphy.a` builds random bits from `0x60009600 + 0x230`.
Reading `0x60009830` in a tight loop gives 20 changing bits, at one read every 28 CPU cycles: 5.714 MSa/s at 160 MHz.

**First carrier test (partial).** Channel 6 (2437 MHz), HackRF carrier at -2.0 MHz, TX VGA 20 dB, over the air:

| HackRF | Peak | Level | Over median |
|---|---|---|---|
| off | mostly 2.71 MHz | -47.0 dBFS | 21.8 dB |
| -2.0 MHz | 1.95 MHz in 8 of 8 captures | -18.2 dBFS | 42.2 dB |

One offset only: the run hung before the others, so this does not yet show that the peak follows the carrier.
The positive sign suggests that I and Q are the other way round from our decoding.

**HackRF hang.** Killing `hackrf_transfer.exe` left a process that Windows could not end and that kept the device open.
`host/hackrf.py` now uses libhackrf directly and stops streams properly.

**Live bit scan.** 300 reads per word over `0x60009800`..`0x600098fc`, `0x60009a00`..`0x60009afc` and
`0x60000500`..`0x600005fc`. Only two words changed: `0x60009830` (mask `0xfffff`) and `0x60009abc` (mask `0xff0000ff`, meaning unknown).

**Fast capture crash.** The unrolled loop raised exception 0 (illegal instruction). `.align` inside the inline assembly
is the likely cause; it was removed.

**PlatformIO side effect.** Building for `espressif8266` in the shared `~/.platformio` replaced esptool 5.4.0 with 3.0,
which broke the shared installation. It was restored. Build with `PLATFORMIO_CORE_DIR` set to `.piocore` instead.

**Carrier test, complete (`exp01`).** HackRF binding, TX VGA 20 dB, AGC on, eight captures per row:

| HackRF offset | Peak | Captures on that peak | Median level |
|---|---|---|---|
| off (before) | no stable peak | - | -48.0 dBFS |
| -2.0 MHz | +1.95 MHz | 8/8 | -25.0 dBFS |
| -1.0 MHz | +0.95 MHz | 6/8 | -39.7 dBFS |
| +0.5 MHz | -0.55 MHz | 7/8 | -40.6 dBFS |
| +1.5 MHz | -1.55 MHz | 8/8 | -16.7 dBFS |
| +2.5 MHz | -2.55 MHz | 8/8 | -17.0 dBFS |
| off (after) | no stable peak | - | -47.6 dBFS |

The peak follows the carrier, so the register carries receiver samples. The mirrored sign means I is bits 19:10 and
Q is bits 9:0; `iq()` was corrected. The constant 50 kHz is the frequency difference of the two boards, about 20 ppm.

**Gain (`exp02`).** After ROM `rom_pbus_debugmode`, `rom_pbus_set_rxgain(word)` changes the level. With a weak tone the
result ran from about -77 dBFS (word 0) to about -43 dBFS (`0x1ff`); the upper end was close to the noise.

**Fixed gain, stronger tone (`exp03`).** Ten captures at `0xff` stay within 1.7 dB. HackRF VGA steps of 5 dB from 20 to
35 dB give steps of 4.0, 5.5 and 4.7 dB. Levels in dBFS against offset, channel 6, gain `0xff`:

| -13 | -11 | -10 | -9 | -5 | -1.5 | +1.5 | +5 | +9 | +10 | +11 | +13 MHz |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -45.8 | -38.5 | -30.2 | -25.7 | -26.0 | -27.3 | -28.2 | -26.6 | -26.2 | -31.8 | -39.5 | -44.8 |

About -45 dBFS is the floor. Sampling at 5.7 MSa/s folds the whole +/-10 MHz band, so out-of-band signals alias.
The tone was received on all channels 1 to 13, between about -29 and -37 dBFS.

**Fast loop fixed.** 6.53 MSa/s, but spacing is not uniform; the uniform loop stays the default.

**Bit-flip sweep.** 14,256 captures over `0x60009800`..`0x60009dfc` and `0x60000540`..`0x600005fc`, no hang. Most of the top
of the ranking is ambient Wi-Fi: it appears on unmapped addresses too, which read `0xf05a55aa`. Seven flips were repeated three
times against interleaved baselines, and all of them repeated:

| Flip | Effect on `0x60009830` |
|---|---|
| `0x60009a28` bits 3, 4, 8, 11 | Different content and different live bits: a source select |
| `0x60009b1c` bit 0 | Reads 0 |
| `0x600005c8` bit 16 | Reads 0 |
| `0x60009840` bit 19 | Bits 19:18 stop changing, large offset. Not understood |

**Mux values (`exp04`).** 1024 values of `0x60009a28` (bits 11:8 and 5:0). None hung the chip.

**First tone test of the mux, invalid.** With the gain fixed through PBUS debug mode, the analysis found no tone even in the
default source. The tone was in the data, but the margin was too small for the score. The scattered hits of 12 to 15 dB
from that run mean nothing.

**PBUS debug mode is a poor way to fix the gain.** The same tone, one after the other: -29 dBFS over a median of -53 with
`fixed_gain()`, and -15.5 dBFS over a median of -70 with the AGC. That is about 30 dB of SNR lost. The passband and linearity
figures of `exp03` were taken in the poor mode.

**Mux with a tone, AGC on (`exp05`).** The tone had to appear at both test frequencies and be absent when the carrier was
elsewhere or off. It was found in 125 of the 128 sources tested (`0x000`..`0x31f`, bits 9:8 and 4:0), mostly 38 to 44 dB above
the controls. The three misses had a single capture each and are not shown to be tone-free.

**Mux formats (`exp06`).** The 10, 9 and 7 bit formats show the same level and the same edge near +/-10 MHz, so they look like
one signal with fewer bits, not the output of a channel filter. They do not help against aliasing. Near the band edge the levels
depend on the AGC state. In-band image rejection is 32 to 41 dB, which also confirms the I/Q order in each format.

**First transmission (`exp07`).** Sequence, taken from how the calibration code in `libphy.a` uses the PHY function table:
`rom_pbus_debugmode`, `rom_pbus_set_txgain`, `rom_pbus_xpd_tx_on`, `rom_start_tx_tone(1, f, att, 0...)`. HackRF at minimum gain:

| Frequency word | Expected offset | Measured peak |
|---|---|---|
| `0x040` | +5.000 MHz | +4.949 MHz |
| `0x020` | +2.500 MHz | +2.449 MHz |
| `0x000` | 0 | -0.051 MHz |
| `0x3c0` | -5.000 MHz | -5.051 MHz |

So the word is signed, 10 bits, and one step is 80 MHz / 1024 = 78.125 kHz. The constant -50 kHz is the crystal difference seen on RX.
With the TX chain on but no tone, nothing was seen above the noise.

**Hang on the second transmission.** Entering debug mode again after `rom_pbus_xpd_tx_off` + `rom_pbus_workmode` hangs, probably because
debug mode waits for the receiver to be powered. `host/tx.py` ends every transmission with a hardware reset instead.

**Levels (`exp08`).** The tone is about 58 dB over the noise per bin, with HackRF LNA 16 dB and VGA 20 dB. It disappears after the reset.
The level fell by several dB while the tone was on, so the attenuation and gain tables of this run are not calibrated.
The second generator, `0x600005bc`, also radiates, with an image 32 dB down. The third, `0x600005c4`, was not seen on the air.

**DAC register hunt, first pass (`exp09`).** TX chain on, no tone, one bit flipped at a time in `0x60000540`..`0x600005fc`, HackRF
watching the carrier leak at the LO (about -48 dBFS). Nothing moved it repeatably. This pass was blind: the switch at ROM `0x4000650c`,
which `rom_start_tx_tone` turns on, was off, and not even the enable bits of the tone generators showed up. It is being repeated with the switch on.

**The tone generator is a phase-continuous NCO (`exp10`).** `play()` wrote `0x600005b8` every 32 CPU cycles (5 MSa/s) with frequency words
whose accumulated phase follows a pseudo-random signal (200 kHz wide, 0.35 turns RMS). The HackRF recording correlates with the ideal signal
at 0.918. A different sequence gives 0.076. 4 of 6.3 million writes were late.

**Attenuation field.** One capture with a staircase, which avoids the drift of `exp08`: words 0 to 128 lower the level smoothly by 29 dB, slowly at the top
(-1.1 dB at 16, -3.7 at 32, -7.5 at 56, -19 at 104). Words above 128 are close to full level, as expected if the field is signed.

**QPSK and 16-QAM (`exp11`).** Frequency words set the phase and the attenuation field sets the amplitude. 250 kBd, root raised cosine 0.35,
5 MSa/s, 2.5 MHz above the LO, received over the air:

| | EVM, no phase tracking | Errors | EVM, phase tracking | Errors |
|---|---|---|---|---|
| QPSK | 35.6 % | 2/350 | 9.9 % | 0/350 |
| 16-QAM | 18.6 % | 15/350 | 8.3 % | 1/350 |

The error without tracking is a slow phase wander of up to 30 degrees in 1.4 ms, from the two oscillators. The tracking is data-aided: it uses the
known neighbours of each symbol, not the symbol itself. One complex gain is fitted and there is no equaliser. Each row is one capture of 1.4 ms.
In simulation the quantised waveform alone gives about 5 %. With the wrong symbol sequence the demodulator finds nothing (EVM over 500 %).

**DAC register hunt, second pass (`exp09b`).** Same method with the tone path switch on and both generators disabled: 14,336 flips in
`0x60000500`..`0x600005fc` and `0x60009800`..`0x60009dfc`, no hang. The positive control works: bit 18 of `0x600005b8` and of
`0x600005bc` put a carrier at the LO at -22 dBFS, against a leak of about -54 dBFS. No other flip gave a carrier above -44 dBFS.
So no single bit in these two windows feeds the DAC in this state. A sample register that needs another enable, or that sits in
another window, is not excluded. Smaller, slow changes of the leak were seen and not followed up.

**`phy_disable_agc` does not hold the gain (`exp12`).** With a carrier stepped by the HackRF, the received level still jumps by up to 18 dB
between captures and does not follow the carrier. The search for a clean fixed gain goes on.

**Transmit spectrum, 2400 to 2500 MHz (`exp12`).** 16-QAM, compared with the ESP off, 9.8 kHz bins, not calibrated:

| Component | Level |
|---|---|
| Signal, total power | -33.2 dBFS |
| LO leak at 2436.94 MHz | -61.7 dBFS, 28.5 dB below the signal |
| Image at -2.64 MHz from the LO | -72.5 dBFS per bin, 26 dB below the signal peak bin |

The other strong lines are also there with the ESP off. Harmonics and frequencies outside this range have not been measured.

**Gain index in the sample word (`exp13`).** With the mux at `0x20`, bits 26:20 follow the receiver gain, as they do on the ESP32. Without a strong
signal they rest at `0x31`. With a carrier the AGC moves between `0x31` and `0x40`, and at a constant carrier the level differs by about 17 dB
between the two: about 1.1 dB per step. The index can change within one capture. Software can therefore undo the AGC from the index.

**Gain force register, negative.** On the ESP32 the force field is at offset `0x2c` of the baseband block. Flipping each bit of `0x6000982c`, the
same offset here, did not pin the index.

**Gain hold found (`exp14` to `exp17`).** `exp14` flipped the bits of 218 mapped baseband registers and watched the gain index, which rests at
`0x31` without a signal. Six flips moved it. The first candidate, `0x60009b00` bit 23, turned out to blank the displayed index only: the AGC
kept working (`exp15`). The level of a real carrier is the witness that counts, so the others were tested with one:

| Change | HackRF +40 dB gives | Verdict |
|---|---|---|
| none (AGC) | level stuck near -15 dBFS from VGA 20 up | AGC |
| `0x60009a2c` bit 21 set | +39.4 dB, floor constant at -75 dBFS | gain held |
| `0x60009b08` bit 27 set | +39.8 dB, floor constant at -76 dBFS | gain held, side effects not checked |
| `0x60009a64` bit 4 cleared | carrier about 40 dB weaker in one run, not in another | unclear |

The hold freezes what the AGC has chosen. Repeated after a hardware reset with the same carrier, the gain came back within 1.3 dB, for three carrier
levels (`exp17`). The index shown while holding does not identify the gain. No field that selects the gain directly was found: 255 flips in
eight registers showed only slow drift and jumps that did not go away when the bit was restored.

**Passband and linearity with the gain held (`exp18`).** This replaces the figures of `exp03`. The -3 dB points are near +/-9.7 MHz, and the level varies
by about 5 dB inside +/-9 MHz. This includes the HackRF and the antennas. Over HackRF VGA 0 to 45 dB the level rises by 42.5 dB.

**Gain table.** `set_rx_gain_testchip_50` in `libphy.a` writes the table at `0x60009e00 + 4 * index`, two words per index, with `0x60009a68` set to 30
before the first and to `0x1e0` before the second. Reading the table back returns the unmapped pattern `0xf05a55aa`.

**Transmit update rate (`exp19`).** 200 kHz wide phase signal, correlation with the ideal waveform:

| MSa/s | 4.00 | 5.00 | 5.71 | 6.15 | 6.67 | 7.27 | 8.00 |
|---|---|---|---|---|---|---|---|
| Late writes | 0 % | 0 % | 0.02 % | 0.05 % | 0.10 % | 0.39 % | 100 % |
| Correlation | 0.971 | 0.959 | 0.986 | 0.975 | 0.951 | 0.934 | 0.153 |

The limit is the present C loop, not necessarily the hardware.

**Bursts of twice the length (`exp20`).** The new command `h` keeps the low 16 bits of each read, which is all that the 7+7 bit format needs. 14,336 samples,
2.51 ms, at the same 5.714 MSa/s. With a carrier, the peak stands 49 to 65 dB above the median bin, against 55 to 61 dB for 10-bit captures of half the length.
Phase steps between blocks of 256 samples stay below 5 degrees, so no samples are lost.

**Is the held gain stable? (`exp21`)** The carrier level moved by several dB between captures although the gain was held. Over five runs of 6 s, the noise
floor of the captures without Wi-Fi traffic stayed between -64.3 and -62.1 dBFS, while the carrier wandered between about -12 and -23 dBFS. In earlier runs the floor
moved with the gain (-57, -64 and -74 dBFS for three held states). This points to a constant gain and a changing path over the air. A cabled test is needed to prove it.
Captures with Wi-Fi traffic can show the carrier up to 11 dB off.

**Second harmonic (`exp22`).** With a tone at the LO + 2.5 MHz a line appears at twice its frequency, and it moves when the tone moves. It reads 30.7 dB below
the fundamental, with 30 dB more gain set in the HackRF: about 60 dB down, not calibrated between the bands. Distortion inside the HackRF is not excluded.

**Direct gain control (`exp23` to `exp27`).** The idea: if all entries of the AGC's gain table are the same, the AGC can do what it likes. The entry layout was read
from `set_rx_gain_testchip_50`.

1. *First try.* All 128 entries got one gain word and DC words at their middle. The noise floor became constant for each word (-81, -77, -70, -63 dBFS)
   while the displayed index kept changing. From word `0x0f8` up the DC offset saturated the output at 227.
2. *DC words (`exp24`).* The four 9-bit fields are coarse I, fine I, coarse Q and fine Q offsets.
3. *Calibration that got stuck.* The first bisection ended at the limits for most words, and even gain 0 stayed saturated. The receiver takes over an
   entry only when the index changes, and a saturated receiver keeps its index. `wifi_set_channel` forces a reload; ten other register and function
   actions were tried, and none of the others did so in a useful way.
4. *Calibration that works (`exp25`).* With the reload, all seven gain words converge to nearly the same DC words, about (223, 258, 246, 256) on this board.
5. *Poor SNR, explained (`exp26`).* These words gave about 23 dB where the held AGC gives much more. Bits 14:12, which the ROM function does not
   reach, are the front end. With the same carrier the SNR goes from 6 dB (bits 14:12 = 0) to 40 dB (7). The held AGC gave 39 dB.
6. *Linearity (`exp27`).* Words `0x7000` and `0x7008` give 0.955 dB per dB of HackRF VGA over 45 dB. The held AGC gave 0.94 with the same source, so part of the
   deviation is likely the HackRF's. `0x7038` and `0x7078` saturate at the strong end.

This also explains why PBUS debug mode was poor: its gain function never switched the front end on.

**Gain map (`exp28`).** 224 gain words, two carrier levels 20 dB apart. Over the air, HackRF VGA 30 dB; levels in dBFS, baseband field 0x000:

| Front end (14:12) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Level, bits 11:10 = 0 | -64.2 | -52.1 | -59.1 | -44.3 | -48.1 | -34.9 | -44.0 | -28.1 |
| Peak above median bin | 17 | 27 | 22 | 36 | 33 | 43 | 37 | 50 |

Each thermometer step of the baseband field (`0x000`, `0x008`, `0x018`, `0x038`, `0x078`, `0x0f8`) adds about 6 dB; `0x1f8` adds nothing more. With the front end
at 7 the gain can be set over about 46 dB, as the sum of 16 dB from bits 11:10 and 30 dB from the baseband field. A carrier above about -6 dBFS is compressed. The front-end code is not monotonic.

**I/Q correction field (`exp29`), negative.** Fifteen bit patterns in bits 12:2 of the second word, interleaved with four controls of value 0: the image stays 37.7 to 38.8 dB down
everywhere, controls 37.9 to 38.6. The field does not act before the point where `0x60009830` taps the signal. Correct the image in software.

**Both tone generators at once (`exp30`, `exp31`).** `T1` at word 32 and `T2` at word 13 give two carriers at the same time. Each one alone leaves nothing at the other's
frequency (about 60 dB down), so they are independent. The sum drives the transmitter into compression. Third order products relative to the
weaker carrier, against the attenuation field of both generators:

| Attenuation field | 0 | 24 | 48 | 64 | 80 | 96 |
|---|---|---|---|---|---|---|
| Carrier, dB relative to field 0 | 0 | 0 | -3 | -6 | -8 | -12 |
| IM3, dBc | -8.6 | -13.5 | -17.7 | -18.0 | -30.9 | -39.3 |

Signals with a varying envelope should use an attenuation field of 80 or more. The 16-QAM test of `exp11` corrected the amplitude
with a table and stayed 3 dB below full level. The HackRF's own
intermodulation is included.

**Unpaced transmit loop (`exp32`).** Without the timing check, one word leaves every 12 CPU cycles: 13.34 MSa/s. Correlation of a phase modulated signal with the ideal one:

| Phase signal bandwidth | 200 kHz | 500 kHz | 1 MHz |
|---|---|---|---|
| Paced, 5 MSa/s | 0.974 | 0.955 | 0.958 |
| Unpaced, 13.34 MSa/s | 0.974 | 0.963 | 0.905 |
| Unpaced, compared with the wrong sequence | 0.269 | 0.187 | 0.162 |

**Fast QAM (`exp33`, `exp34`).** The unpaced loop leaves room for faster symbols. Root raised cosine, roll-off 0.35, no equaliser, one pass of the buffer (0.53 ms) per measurement.
One complex gain, one frequency and one delay are fitted. EVM figures use the data-aided phase tracking of `exp11`; it hardly matters here (untracked EVM is within 0.5 points).

| Symbol rate | 333 kBd | 667 kBd | 1333 kBd | 1667 kBd |
|---|---|---|---|---|
| QPSK EVM | 7.3 % | 6.9 % | 9.3 % | 10.9 % |
| 16-QAM EVM (symbol errors) | 6.9 % (0/176) | 6.5 % (0/352) | 9.7 % (2/704) | 10.0 % (1/880) |

*Amplitude and phase are not aligned.* Writing the attenuation one word (75 ns) later than the frequency improves the result. Part of this follows from the way we
define the phase: a frequency word reaches its target phase only at the end of its period. Three interleaved rounds with new random symbols, 1.67 MBd:

| Case | EVM in rounds 1, 2, 3 | Symbol errors |
|---|---|---|
| 16-QAM, delay 0 | 9.9, 10.5, 15.0 % | 4 / 2640 |
| 16-QAM, delay 1 | 7.7, 8.0, 7.2 % | 0 / 2640 |
| 16-QAM, delay 2 | 10.5, 10.8, 11.3 % | 1 / 2640 |
| 64-QAM, delay 1 | 8.1, 6.7, 7.7 % | 67 / 2640 |

16-QAM at 1.67 MBd is 6.67 Mbit/s of raw symbols inside a burst. 64-QAM is recognisable, but 2.5 % of the symbols are wrong without coding. Demodulating with the wrong symbol sequence fails in every case (`exp33`).

**Receiving QAM (`exp35`).** The reverse direction: the HackRF repeats a known QAM sequence and the ESP8266 takes one burst with the gain held. Demodulated on the PC, no
equaliser and no phase tracking. Gain, delay and frequency are fitted for each 252 us period, using the known symbols.

| Signal | HackRF VGA | 10-bit burst: EVM, errors | 7-bit burst: EVM, errors |
|---|---|---|---|
| QPSK, 1 MBd | 40 dB | 4.1 %, 0/1008 | 4.4 %, 0/2268 |
| 16-QAM, 1 MBd | 40 dB | 4.0 %, 0/1008 | 4.7 %, 0/2268 |
| 16-QAM, 2 MBd | 40 dB | 6.0 %, 0/2016 | 6.7 %, 0/4536 |
| 64-QAM, 1 MBd | 40 dB | 4.6 %, 0/1008 | 5.0 %, 1/2268 |
| 64-QAM, 2 MBd | 40 dB | 5.9 %, 0/2016 | 6.9 %, 19/4536 |
| 16-QAM, 1 MBd | 25 dB | 13.6 %, 3/1008 | 16.1 %, 22/2268 |
| 16-QAM, 1 MBd | 10 dB | 78 %, 674/1008 | 96 %, 1664/2268 |

The wrong symbol sequence gives an EVM above 400 % in all cases. A blind software I/Q correction changes the EVM by 0.1 points at most, so it is not needed. The gain held for
the strong signal was a low one; weak signals would do better with a gain chosen for them.

**Status bits next to the samples (`exp36`).** 48 combinations of selector (mux bits 2:0), signal and round. Selectors 0 and 4 show the gain index. 1, 3, 5 and 7
show nothing. 2 and 6 show bits 31:29, never two at a time in the common values. Their share of time follows the gain index: bit 29 is as frequent as index `0x31` (rest), bit 30 as
frequent as `0x3a` (intermediate), and neither as `0x40` (settled on a signal). They look like the state of the AGC. The index and the state were not captured at the same instant, so this is a hypothesis.

**The hardware estimator is a correlator (`exp37`).** `rom_iq_est_enable(arg, length)` starts it, bit 31 of `0x6000057c` is set when we read it afterwards. With the four accumulators a, b, c, d,
(a+d)^2 + (b-c)^2 is the power at the frequency of tone generator `T1`, and (a-d)^2 + (b+c)^2 is the power at the negative of that frequency:

| HackRF carrier at +1.25 MHz, length 4096 | Positive side | Negative side |
|---|---|---|
| `T1` at +1.25 MHz | 139 to 147 dB | 105 to 108 dB |
| `T1` at -1.25 MHz | 87 to 109 dB | 143 to 147 dB |
| `T1` at +3.125 MHz | 84 to 91 dB | 79 to 87 dB |
| Carrier off, any `T1` | 74 to 90 dB | 73 to 88 dB |

Without `T1` the four accumulators stay 0. `0x600005e4` follows the total power: 2.3 million with the carrier, 11 thousand without. The first argument (0 to 3) had no clear effect.
The transmit path was off.

**Its sample rate is 40 MSa/s (`exp38`).** Moving the carrier around the `T1` frequency gives a sinc response. The first nulls are about 9.8 kHz from the peak at length 4096 and
about 2.4 kHz at 16384. 40 MHz / 4096 = 9.77 kHz and 40 MHz / 16384 = 2.44 kHz. So the estimator does not suffer from the aliasing of the CPU loop. `hwscan.py` steps `T1` and scans
the band: carriers at +6.25 and -5.0 MHz appeared in the right bins, at least 30 dB above every other bin, and disappeared with the HackRF off. The bin at 0 MHz is the DC offset.

**Continuous narrowband reception (`exp39`).** The new firmware command `n` uses the correlator as a down-converter: `T1` is the local oscillator, the estimator integrates 1880
samples (47 us) every 50 us, and each result goes out over the UART as two 16-bit numbers. 20 kSa/s without a time limit in principle; tested for 6 s at a time.

1. *Frozen values.* The first version toggled bit 0 of `0x6000057c` only and sent the same number 120,000 times. Setting bit 1 to 0 is what clears the accumulators and bit 31.
2. *Overflow.* With a shift of 8 bits the strong carrier wrapped around in 16 bits. 10 bits are right for this level.
3. *Result.* Carrier level 10,245 against 17 with the HackRF off: 56 dB. 3 of 120,000 starts were late and 4 integrations unfinished, probably because of interrupts. An
   unfinished one gives a wrong sample; the largest phase step was 163 degrees, the RMS step 1.3 degrees.
4. *QPSK, 4 kBd, 6 s:* 24,000 symbols in a row, none wrong, EVM 8.1 % (worst 16 ms block 28 %). Frequency, delay and gain are fitted for each block of 64 symbols, with
   the known symbols. The wrong sequence gives 241 %. The delay moved by 2.5 samples in 6 s, which is 21 ppm: the known clock difference of the two boards.

**Mux bits 9:8 (`exp40`).** Eight mux values with a carrier. Bit 9 changes nothing visible. Bit 8 changes the word only when bits 4:3 are 00: bits 6:0 then hold one 7-bit component of the
signal (carrier 56 dB above the median bin) and all other bits were constant in the capture. With one component only, this format is of no use for IQ.

**Faster and longer streams (`exp41` to `exp43`).** At 921600 baud the stream works up to 23 kSa/s; at 25 kSa/s nearly every start is late. The new command `b` changes the UART speed. A 200 kB
pseudo random block arrives without an error at 921600, 1200000 and 1500000 baud. At 1843200 and 2000000 nothing arrives; the USB bridge of this board is the likely limit. At 1.5 Mbaud the stream reaches
36.7 kSa/s. The firmware now waits for an unfinished integration instead of sending a partial sum.

A 40 s run at 36.7 kSa/s delivered all 1,469,912 samples. 181 starts were late, 699 integrations had to be waited for, and 1066 phase steps were larger than 20 degrees
(0.07 %; Wi-Fi traffic in the band is a possible cause). Negative tuning works: with the carrier at -2.5 MHz the level is 5179 there and 63 at +2.5 MHz, 38 dB lower.

**Continuous transmission fed by the PC (`exp44`).** With the firmware command `m`, each byte from the UART moves the frequency word of `T1` for one symbol. The board asks for blocks of 512 bytes,
so its buffer stays filled. Test: 80,000 random 4-FSK symbols at 20 kBd (160 kbit in 4 s), deviations -3, -1, 1 and 3 steps of 78.125 kHz, recorded in full by the HackRF.

- First run: no underrun, one wrong symbol, the last one. The firmware switched the tone off as soon as it had written that symbol. It now waits for its end.
- Second run: no underrun, 0 wrong symbols in 80,000. Shifted symbols as a control: 74.8 % wrong, as expected for four levels.
- The known sequence is used to find the start only; the receiver then follows the clock by itself. The symbol timing moved by about 150 samples of 0.5 us in 4 s, 19 ppm.

The `exp39` QPSK reception test was repeated with this firmware: again no wrong symbol in 24,000.

**What the AGC does when a signal appears (`exp45`).** Carrier pulses, 200 us on and 800 us off. The status bits and the samples share one word, so the time since the edge is exact to
the length of the edge detector (1.4 us). About 50 rising edges per selector:

| Time after the rising edge | State bits 31:29 (selector 2) | Gain index (selector 0) |
|---|---|---|
| up to 0.5 us | bit 29 (100 %) | `0x31` |
| 1.5 us | bit 31 (44 %), bit 30 (26 %) | `0x31`, `0x34`, `0x32` |
| 4 to 6 us | bit 30 (98 %) | `0x3a` (100 %) |
| 8 us | bit 29 (74 %), none (26 %) | `0x31` (62 %), `0x40` (32 %) |
| 12 to 110 us | bit 29 (100 %) | `0x31` (94 to 98 %) |

This corrects the reading of `exp36`. Bit 31 marks the first reaction, bit 30 the gain adjustment, bit 29 the rest state. The AGC does not stay settled on a plain carrier: it returns to
rest after about 10 us although the carrier is still on, presumably because no Wi-Fi preamble follows. That explains why levels jump between captures without the gain hold.
Bit 31 could serve as a signal trigger with a delay of 1 to 2 us. A first run of this experiment was cut off by its time limit; its rising edges of selector 0 (210) agree with the table.

**Demodulation on the chip (`exp46`).** The firmware command `d` receives 2-FSK packets without help from the PC: 4 kBd, +/-5 kHz, 40 kSa/s from the correlator, phase step discriminator,
sync word, length and CRC-16. It prints the text. The HackRF repeats three different packets of 24 to 31 bytes; about 45 fit in each 4 s run, and one is usually cut by the start or the end.

| Case | HackRF VGA | Good CRC | Bad CRC |
|---|---|---|---|
| Strong, medium, weak | 38, 25, 15 dB | 44, 44, 44 | 0, 0, 0 |
| Weaker | 5 dB | 43 | 1 |
| Weakest | 0 dB | 33 | 8 |
| Carrier 2 kHz too high, too low | 38 dB | 44, 44 | 0, 0 |
| HackRF off | - | 0 | 0 |
| 200 kHz away | 38 dB | 40 | 4 |

Every packet with a good CRC had the right text. The last row was meant as a control and was a bad choice: 200 kHz is five times the sample rate of 40 kSa/s, so the signal folds onto the
channel, weakened only by the side lobes of the integrator (about 23 dB in theory). Selectivity is poor at multiples of the sample rate.

The first run stopped after three cases, because the script restarted the HackRF transmitter without stopping it. Those cases gave 56, 0 (off) and 56 good packets in 5 s.

**Packet error rate (`exp47`).** 50 s for each level with the packets of `exp46`, about 564 sent: 558 good and 3 bad at VGA 30 dB, 539 good and 24 bad at 5 dB. That is about 1 % and 4 % lost.

**Packets sent by the chip (`exp48`).** The firmware command `k` frames a text and sends it in the format that the command `d` receives. The deviation of 5 kHz is far below the 78.125 kHz step of
the tone generator. A first order sigma-delta switches between neighbouring words every 40 CPU cycles (4 MSa/s), which also allows any carrier frequency; the test used +1.27 MHz.
Demodulated from a HackRF recording: 20 of 20 packets with a good CRC and the right text, none in a recording with the transmitter off. The spurious signals of the sigma-delta have not been measured.

**Captures started by the AGC (`exp49`).** The firmware command `g` waits for bit 31 of the debug word (first AGC reaction, `exp45`) and then captures. Carrier pulses of 200 us every 10 ms,
120 captures of 1024 samples each, counted when the first 35 us contain the carrier:

| | Pulses on | Pulses off |
|---|---|---|
| Started by the AGC | 100 of 120 | 0 of 120 |
| Random start | 1 of 120 (5 of 120 in an earlier run) | 0 of 120 |

The other 20 triggers, and all triggers without pulses, were probably other signals in the band, such as Wi-Fi. The first 1 to 2 us of a signal are lost.

**Spurious signals of the sigma-delta (`exp50`).** 20 MSa/s recording, levels relative to the strongest bin (2.4 kHz) of each signal:

| | Plain tone | Packet at 1.27 MHz | Packet at 1.25 MHz |
|---|---|---|---|
| LO leak | -29.0 dB | -26.1 dB | -25.5 dB |
| Image at the negative frequency | -29.2 dB | -29.2 dB | -28.9 dB |
| Strongest line of the sigma-delta | none | -35.8 dB, 0.77 MHz from the carrier | -34.2 dB, 0.26 MHz from the carrier |

Attenuation field 48. At field 80 the LO leak is 11 dB worse relative to the signal and the other lines stay the same. The plain tone also shows weaker lines 0.67 MHz on either side (-45 dB).

**Selectivity of the packet receiver (`exp51`), partly solved.** The first receiver integrated 22 us every 25 us, so signals at every multiple of 40 kHz folded onto the channel. The new one
integrates 11.1 us every 12.5 us (80 kSa/s), filters with 8 taps and uses every second result. The folding should then remain at multiples of 80 kHz only. 27 packets fit in each run of 2.4 s; good packets:

| Packets sent off the channel (should be 0) | 0 kHz (wanted) | 20 | 40 | 80 | 120 | 160 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|
| Before | 27 | 0 | 27 | 27 | 26 | 26 | 25 | 5 |
| After, two runs | 27, 27 | 0, 0 | 0, 0 | 24, 27 | 0, 0 | 26, 27 | 0, 0 | 19, 27 |

| Packets on the channel plus a stronger carrier (should be 27) | 40 kHz, +15 dB | 80 kHz, +15 dB | 160 kHz, +15 dB | 250 kHz, +15 dB | 250 kHz, +25 dB |
|---|---|---|---|---|---|
| Before | 16 | 27 | 27 | 27 | 1 |
| After, two runs | 27, 26 | 8, 9 | 12, 14 | 27, 27 | 0, 0 |

With a carrier as strong as the packets (+0 dB) nothing was lost at 40, 80 and 160 kHz, before and after. So the change is a trade: 40, 120 and 200 kHz are now rejected, a strong carrier at 80 or 160 kHz
hurts more than before. The sensitivity is about the same (`exp51_levels.json`: 44, 44, 44, 40 and 33 good packets at VGA 38, 25, 15, 5 and 0 dB; before: 44, 44, 44, 43 and 33).
The packet error rates of `exp47` were measured with the old receiver.

*Why it does not go further.* Reading and restarting the estimator takes about 200 CPU cycles, during which it is blind. Integration lengths up to 450 samples (1800 of 2000 cycles) keep up; 460 does not.
Without this gap the zeros of the integrator would fall exactly on the folding frequencies. With it, the theoretical rejection there is only about 19 dB.

*Failed on the way.* 160 kSa/s with 12 taps: nearly every sample late, no packets, with integrations of 235 and of 225 samples. Also, after printing a packet the loop needed hundreds of samples to get back on time;
it now starts a new time grid.

**The accumulators can be read while they run (`exp52`).** During one run of 32,767 samples (0.82 ms), a, b, mean I and total power changed at every one of the 4,400 reads, and stopped when bit 31 came up.
So there is no need to stop the estimator to get a result: the difference of two reads is the sum over the time between them, without a blind gap. The mean I register `0x600005dc` moves in steps of
64, a to d and the power register in steps of 1.

**Selectivity, second step.** The packet receiver now takes differences every 12.5 us and restarts the estimator only every 64 slots. Same test as above, 27 packets per run, two runs:

| | 40 kHz | 80 kHz | 160 kHz | 400 kHz | 250 kHz, +25 dB |
|---|---|---|---|---|---|
| Packets sent off the channel (should be 0) | 0, 0 | 23, 21 | 4, 1 | 0, 0 | |
| Packets plus a carrier of +15 dB (should be 27) | 25, 27 | 26, 26 | 26, 26 | | 21, 25 |

Before this step the carrier at 80 and 160 kHz left 8 to 14 packets, and the one at 250 kHz none. Now it does almost no harm. Packets sent 80 kHz away are still received when nothing else is on the
channel: the integrator has a zero at 80 kHz exactly, but the signal is 10 kHz wide. Sensitivity (`exp51_levels_live.json`): 44, 44, 44, 43 and 39 good packets at VGA 38, 25, 15, 5 and 0 dB. One run per level.

**Bursts with less aliasing (`exp53`).** Polling accumulator a in a loop, with the tone generator at 0 Hz, and taking differences gives samples that are averages over the sample period. This register reads faster than
`0x60009830`: 22 cycles, 7.27 MSa/s. Level against a carrier at 0.3 MHz:

| Carrier offset, MHz | 1.0 | 2.0 | 3.3 | 4.7 | 5.4 | 6.3 | 6.8 | 7.6 | 8.5 |
|---|---|---|---|---|---|---|---|---|---|
| Averaged samples, dB | -1.5 | -2.7 | -3.9 | -7.2 | -10.6 | -16.2 | -23.6 | -27.8 | -16.5 |
| Theory (sinc) | -0.3 | -1.1 | -3.2 | -7.1 | -10.2 | -16.5 | -23.2 | -27.3 | -17.2 |
| Raw samples, dB | -0.3 | -0.8 | -0.9 | -0.3 | -0.2 | -0.1 | -0.2 | -0.1 | 0.5 |

The carrier stands 62 dB above the median bin, against 56 dB for raw samples. Limits: only one component was read (I and Q need two registers), and 22 cycles are 5.5 estimator samples, which gives a mirror line
22 dB down. A first analysis assumed the wrong sample rate and showed nonsense.

**Complete I/Q from the accumulators (`exp54`, `exp55`).** The firmware command `q` reads accumulators a and b in one loop of 40 cycles, 10 estimator samples: 4 MSa/s complex, up to 3270 samples (0.82 ms), one
estimator run. It stores bits 19:4 of each; the differences survive the wrap around.

- *Generator phase.* With `T1` at 0 Hz, a is I and b is Q only if the phase of the generator is 0. Switching `T1` off and on sets it to 0 (3 degrees in 4 of 4 tries). Changing the frequency to 0 without that
  leaves a random phase (20 to 87 degrees).
- *Delay.* Q is read after I. The best correction was 98 to 102 ns at four carrier offsets, which is 16 CPU cycles. Uncorrected, the image is only 10 dB down; corrected 38 to 40 dB, at ten offsets from -1.9 to +1.7 MHz.
- *Outside the band* carriers fold with the attenuation of the averaging, within about 2 dB of the sinc function: 9 to 10 dB at 2.8 MHz, 20 dB at 3.6, 13 dB at 5.2, 28 dB at 7.7. The delay
  correction is wrong for folded signals, so they mostly appear on the mirrored side.
- *A trap.* GCC ignored the IRAM attribute on a C++ template. The loop ran from flash and the first pass was 630 cycles late.

QAM at 1 MBd from the HackRF, four captures of three periods for each case, both methods interleaved with the same held gain:

| Signal, HackRF VGA | Averaged: median EVM, errors | Raw `0x60009830`: median EVM, errors |
|---|---|---|
| 64-QAM, 40 dB | 4.0 %, 3 | 4.4 %, 686 |
| 64-QAM, 30 dB | 5.5 %, 109 | 7.5 %, 729 |
| 16-QAM, 25 dB | 7.3 %, 0 | 11.0 %, 4 |
| 16-QAM, 20 dB | 11.3 %, 1 | 19.1 %, 726 |
| QPSK, 15 dB | 18.1 %, 0 | 32.2 %, 361 |
| QPSK, 10 dB | 29.4 %, 1 | 53.7 %, 186 |

Errors are out of 3024 symbols. The high counts at VGA 15 dB and above come from single captures that failed (one of four in each case, EVM 13 % to above 100 %); the cause is not known, Wi-Fi traffic is likely. The medians are the
fair comparison: for weak signals averaging gains about 5 dB. A first version without correction of the averaging droop (up to 3 dB inside this signal) was limited to 6.4 % (`exp55_droop.json`).

**Stream with live reads (`exp56`).** The command `n` now takes differences of the running accumulators and restarts the estimator once every 128,000 CPU cycles at most. Its argument LEN is gone. A late read only
moves the border between two samples, so there are no unfinished integrations any more.

- The sample after a restart was 1.2 % too small at 20 kSa/s and 2.2 % at 36.7 kSa/s: 97 CPU cycles are missed. `Mon.stream` corrects this; the deviation is then below 0.1 %.
- Phase steps above 20 degrees at 36.7 kSa/s: 341 and 265 in 734,956 samples (0.04 to 0.05 %), against 0.07 % in `exp43`. At 20 kSa/s: 25 in 160,000 and 81 in 120,000, against 54 in 60,000 in `exp41`. They come in
  about 10 groups in 6 to 8 s, so they are bursts and not single bad samples. Wi-Fi traffic remains the likely cause; this was not shown.
- The QPSK test of `exp39` again gives no wrong symbol in 24,000, EVM 7.9 %.

**Why single captures fail (`exp57` to `exp59`): Wi-Fi beacons, shown.** Question left open in `exp55` and `exp56`.

1. *What a failure looks like (`exp57`).* 90 captures of known QAM on channel 6. The ideal signal was fitted and subtracted in blocks of 25 us. 11 captures had bad blocks. In every bad block the residual was high; no block had a
   changed signal with a normal residual. So something is added: the HackRF does not drop out, and the gain of the ESP8266 does not jump. With the HackRF off, 8 of 90 captures showed activity. The bad captures
   came in steps of 6, about 0.72 s or 7 beacon intervals.
2. *A frame log.* The new firmware command `o` lists the time, airtime, level and type of received Wi-Fi frames, without addresses. A strong access point on channel 3, 15 MHz below channel 6, sends two beacons of
   2.9 and 3.4 ms every 102.4 ms.
3. *Prediction (`exp58`).* The beacon times were learned on channel 3 before and after 170 captures on channel 6, with a timing error of 9 us (median). Then the bad blocks were predicted from the clock alone:

   | | Blocks predicted | of these bad |
   |---|---|---|
   | Beacon times | 269 | 269 (100 %) |
   | Beacon times shifted by 17, 33, 51, 71, 87 ms | 322 to 421 | 0 to 8 (0 to 2.5 %) |

   The beacons explain 269 of 320 bad blocks and 10 of 15 bad captures. The other five captures were probably other traffic; this was not checked.
4. *Quiet channel (`exp59`).* No frame was heard on channel 11. There, 0 of 90 captures failed. Phase steps above 20 degrees in the stream, 146,991 samples each, two rounds:

   | Channel | 3 | 6 | 11 | 13 |
   |---|---|---|---|---|
   | Phase steps | 4228, 4079 | 47, 52 | 0, 0 | 39, 20 |

   Something not decoded as Wi-Fi disturbs channel 13.

Consequence: choose the channel with `host/survey.py` before a measurement. The failed captures in earlier entries on channel 6 say nothing about the receiver.

**QAM on the quiet channel (`exp60`).** `exp55` repeated on channel 11. Median EVM, averaged against raw: 64-QAM at VGA 40 dB 4.1 / 3.9 %, at 30 dB 4.9 / 16.1 %; 16-QAM at 25 dB 6.0 / 8.0 %, at 20 dB 8.0 / 12.5 %;
QPSK at 15 dB 12.3 / 21.2 %, at 10 dB 20.6 / 35.6 %. Averaging still gains 4 to 5 dB for weak signals. Two of the 24 raw captures were bad here too, both 64-QAM at 30 dB; the averaged captures had none.

**The rest of the packet loss (`exp61` to `exp71`).** Without Wi-Fi the on-chip packet receiver still lost some strong packets on channel 11: 12 of 134 at VGA 20 dB, 2 of 134 at 10 dB, 0 of 134 at 30 dB (`exp62`).

1. *Not the held gain (`exp63`, `exp64`).* The suspicion was that `hold_gain()` freezes a bad moment of the AGC. The received level was the same in every hold, and losses still came one by one: 6 of 224 and 2 of 223 after 16 full restarts.
2. *Not the receiver code (`exp65`).* The same packets were streamed and demodulated on the PC: 8 of 438 had bit errors, a similar rate. All 10 wrong bits lie on a short drop of the amplitude; only 1.7 % of the
   packet time is that close to one.
3. *Two kinds of drops (`exp67`, `exp71`).* Long ones, about 380 us, in pairs 540 us apart, with a carrier as well as with FSK and at two HackRF sample rates; they vanish on channel 11 when the wanted signal is stronger. Short ones, one or two
   samples. The wrong bits: 8 on short drops, 2 on longer ones (0.6 and 0.9 ms).
4. *The long ones are Bluetooth LE advertising (`exp68`, `exp69`).* They do not repeat with a fixed period. The interval is 100 ms plus a random time up to 10 ms, which is the rule for BLE advertising. The
   HackRF, listening to 2402, 2426 and 2480 MHz, hears bursts of about 380 us with the same spacing. No content was demodulated.

   | | Shortest interval | Mean | Longest |
   |---|---|---|---|
   | Drops in the ESP8266, tuned to 2462 MHz | 100.01 ms | 104.8 ms | 109.39 ms |
   | HackRF on the three advertising channels | 100.01 to 100.02 ms | 103.9 to 106.0 ms | 109.39 ms |

   On 2462 MHz itself the HackRF heard next to nothing. The transmitter is thus far outside the channel, and the wanted signal gets weaker during its bursts. The next entry shows why.
5. *Interrupts are not the cause of the short ones (`exp70`).* An interrupt delays a read, and the idea was that this makes a short drop. With interrupts off there were no late reads, but as many short drops. Packet loss: 0 of 198 with
   interrupts, 2 of 198 without. The loops of `n` and `d` now run with interrupts off; a last argument of 1 leaves them on.
6. *The short ones are radio too, source unknown (`exp71`).* The amplitude falls to 0.05 to 0.6 and the phase stays. They come in groups, about 80 us apart, and the groups repeat after about 50 ms or about 1000 ms.


**`hold_gain()` does not hold everything (`exp72` to `exp74`).** The first explanation for the long drops was overload of the receiver input. A test with less gain contradicted it: with a gain word written to the
whole AGC table (`host/gain.py`) there were no long drops at any gain setting but the highest, also with the same front end setting (7). Interleaved comparison, channel 11, carrier at the same level (11,500 to 13,000 against 12,200 to 12,300):

| | Long drops in 4 x 2 s | Short drops | Bad packets |
|---|---|---|---|
| `0x60009a2c` bit 21 (`hold_gain`) | 153 | 61 | 1 of 199 |
| Fixed table, word `0x7038` | 0 | 4 | 0 of 198 |

So a strong burst outside the channel still changes the gain while the hold bit is set. Which part of the AGC does this is not known. The packet numbers alone are too small to show a difference.

*Beacons are another matter (`exp74`).* Raw captures on channel 6, 180 for each mode: 21 bad with hold, 18 with the table. The wanted signal is unchanged in the bad blocks and a residual of 0.2 is added, as in `exp57`.
A fixed gain does not help there; a quiet channel does.

*Repeatability.* Three holds at the same input froze gains of 128, 459 and 506. The table gave 201 to 202 three times. Use the table for measurements.

**No single bit closes the leak (`exp75`).** With the hold bit set and the Bluetooth LE bursts as the test signal, each of the 712 writable bits in `0x60009a00` to `0x60009afc` was flipped alone. A reference showed about 6 long drops in
0.3 s. No flip gave fewer than 2. Bit 15 of `0x60009a38` made it worse: 34. A combination of bits or a register in another block was not tested.

**Packets with the fixed gain table (`exp76`, `exp77`).** On-chip receiver, channel 11. First, bad packets at different levels, 66 to 68 sent for each case; with the HackRF off there were no packets, good or bad:

| Level (HackRF VGA; below 0 dB the wave is scaled) | 20 dB | 10 dB | 0 dB | -6 dB | -12 dB |
|---|---|---|---|---|---|
| Word `0x7038` | 0 | 0 | 0 | 6 | 5 |
| Word `0x7078` | 0 | 0 | 0 | 2 | 4 |

Second, weak packets with `hold_gain()` and with the table (`0x7078`), interleaved:

| | 0 dB | -12 dB |
|---|---|---|
| `hold_gain()` | 9 bad of 132 | 40 bad of 131 |
| Fixed table | 0 bad of 132 | 5 bad of 132 |

The table was better in all 8 pairs. The earlier packet error rates and sensitivity limits in this log were measured with `hold_gain()`, so they are too pessimistic. Why hold costs so much for weak packets was not separated: the drops
and a poorer choice of the frozen gain are both possible.

**Sensitivity limit with the fixed table (`exp78`).** Same setup, about 45 packets sent for each case; good / bad packets:

| Level | -12 dB | -18 dB | -24 dB | -30 dB | -36 dB |
|---|---|---|---|---|---|
| Word `0x7038` | 42 / 2 | 12 / 31 | 0 / 7 | 0 / 0 | 0 / 0 |
| Word `0x7078` | 43 / 1 | 13 / 31 | 0 / 5 | 0 / 0 | 0 / 0 |
| Word `0x70f8` | 40 / 3 | 19 / 24 | 0 / 8 | 0 / 0 | 0 / 0 |

Half of the packets are lost between -12 and -18 dB. More baseband gain changes little, so noise from the front end or from outside sets the limit. The levels are relative to the HackRF at VGA 0 dB over the
air; the power at the antenna is not known.

**The short drops are Wi-Fi from channel 3 (`exp79` to `exp81`).** The HackRF cannot send the test carrier and listen at once. But the DC offset of the ESP8266 receiver scales with its gain, so a stream at 0 Hz shows gain
changes without any transmitter (`exp79`; a rise as well as a fall is seen this way). That left the HackRF free to listen at the same time, one slice of the band after the other.

- *Failed on the way.* `exp80` had no common clock and its alignment was meaningless: delays from 160 to 1400 ms. At 20 MSa/s the HackRF recording lost about 4 % of its samples. `exp81` logs the PC time of each USB block and
  records at 8 MSa/s; most recordings were then complete, some in the second round lagged by up to 37 ms, with no visible effect on the result.
- *Control.* On 2402, 2426 and 2480 MHz, 17 to 21 of 18 to 25 BLE bursts in the first two rounds coincide with a gain change, with 0.1 expected by chance.
- *Result.* Short gain changes away from BLE events, compared with bursts in each MHz:

  | Slice around | 2404 | 2411 | 2418 | 2425 | 2432 | 2439 | 2446 | 2453 to 2481 |
  |---|---|---|---|---|---|---|---|---|
  | Coincidences, round 2 | 30 of 58 | 56 of 68 | 53 of 68 | 37 of 87 | 56 of 64 | 33 of 39 | 4 of 122 | 0 |
  | Expected by chance | 0.1 | 0.2 | 0.3 | 0.6 | 1.8 | 0.1 | 0.0 | below 0.5 |

  The delay is -0.7 to -0.8 ms in all of them, the same as for the BLE bursts. The active range, about 2400 to 2442 MHz, is centred on 2422 MHz, the channel of the strong access point (channel 3). It may be a 40 MHz signal or a strong 20 MHz signal with its skirts. Not every short change has a
  partner, so other sources remain possible.

**Hidden factory functions, first pass (`exp82` to `exp85`).** The symbol tables of libphy (SDK 3.0.5) and of the ROM list many functions for calibration and test. `firmware/src/factory.cpp` links 27 of them, so that they can be called
by address; `host/linked.py` shows a linked function with its register addresses.

- *Carrier offset per frame, in hardware.* `phy_get_bb_freqoffset` reads `0x60009800`: bit 0 valid, bits 15:8 a signed code, scaled by 107/64 to kHz. Plain reads are enough. Beacons of the strong access point gave code 15 or 16
  in most cases, mean 15.7: +26.3 kHz against the ESP8266. Check with the HackRF: the squared beacon has a line that puts the access point 21.2 kHz below the HackRF, and the ESP8266 is 49.5 kHz below it. That makes
  +28.3 kHz (`exp85`). The unit of kHz and the sign are thus right; the difference of 2 kHz is about one step (1.7 kHz).
- *EVM.* `phy_get_bb_evm` returns bits 28:16 of the same word. The values jump between about 100 and 2000 for the same source; their meaning is open.
- *`phy_get_bb_evm` stops reception.* It pulses bit 0 of `0x60000d48`. After that no frame was received until a reset; the pulse alone does the same (`exp84`). Read the register directly instead.
- *`tx_cont_en`* sets bits in `0x60000598` and `0x6000059c`, clears bits 21:20 of `0x60000594`, and changes one analog register. Alone it transmits nothing (first run of `exp83`). On top of our transmit path the
  tone has the same level with and without it (-27.6 dBFS, `exp83`). It probably matters only for packets from the MAC, which was not tested.
- *Mistake on the way.* The first runs of `exp82` wrote to `0x60009adc` instead of `0x600098dc` and blamed the wrong step for the loss of reception. `exp84` tested every step alone.
- `app_test_code` is empty (it only returns). `get_chip_version` returned 2.

Not tried yet: `test_tout`, `tsen_meas` and `rom_abs_temp` (temperature), `dpd_mem_write` (predistortion memory), `meas_tone_pwr_db`, `rom_set_loopback_gain`, `set_rf_freq_offset`, `set_rx_gain_testchip_50`.

**Hidden functions, second pass (`exp86`, `exp87`).**

- *Free tuning.* `set_rf_freq_offset(crystal, MHz, offset)` sets the synthesizer to any frequency; crystal is 1 for 26 MHz, the unit of offset is 1/1024 MHz. Receive: a fixed carrier moved by -905 Hz for one step, -97.6 kHz for 100 and
  -488.3 kHz for 500 (977 Hz per step expected), and it came back to within 44 Hz. Eleven frequencies between 2402 and 2481 MHz, most of them not Wi-Fi channels, gave the carrier where it should be. Transmit: four settings, all within 0.4 kHz of
  the usual -50 kHz of this board. `Mon.tune()` does this. Nothing was sent or tested outside 2400 to 2483 MHz.
- *A power meter for the chip's own tone.* `meas_tone_pwr_db(attenuation)` sends a tone and returns a reading from a detector. Attenuation is in steps of 0.25 dB:

  | Attenuation | 0 | 20 | 40 | 60 | 80 | 100 | 120 |
  |---|---|---|---|---|---|---|---|
  | Reading | 182 | 180 | 158 | 139 | 105 | 65 | 27 |

  Below 80 the curve bends, as expected from a compressing amplifier. At the weak end 20 steps (5 dB) change the reading by 38 to 40, so one unit is about 1/8 dB there. Repeated readings differ by 1 to 3 units. The zero of the scale is not known.
- *No effect:* `chip_v6_set_chan_offset(11, offset)` did not move the carrier. Its code only retunes when a flag in the init data allows it.
- *Temperature:* `tsen_meas` returned 0 three times. The eight detector words after it differ by up to 60 units between runs; no temperature was derived.

**Loopback: the chip receives its own signal (`exp88` to `exp96`).** Transmitter and receiver on at the same time in debug mode, as the calibration code does. No other equipment is needed.

- *Saturated at first (`exp88`, `exp89`).* The tone appeared at 49.2 dB whatever the receiver gain. With the receiver off it vanished, so it is an analog signal and not a digital copy; it was simply too strong. The attenuation
  field of the tone generator is signed: values above 127 mean full power again.
- *DC offset (`exp90`, `exp91`).* In debug mode I sat at the rail. PBUS words (4,1) and (5,1) move I and Q; `null_dc()` finds them by bisection.
- *PBUS word (7,1) is the output gain of the transmitter (`exp92`, `exp93`, `exp96`).* The ROM function `rom_set_loopback_gain` writes it. Tone at attenuation 40, loopback in dB of an LSB, air in dBFS of the HackRF:

  | Word | 0x00 | 0x04 | 0x08 | 0x20 | 0x40 | 0x0f | 0x1f | 0x7f |
  |---|---|---|---|---|---|---|---|---|
  | Loopback | 17.2 | 22.5 | 26.1 | 27.4 | 32.0 | 43.5 | 48.6 | 49.2 (saturated) |
  | On the air | -78.5 | -72.8 | -68.1 | -68.0 | -61.3 | -43.3 | -37.7 | -29.8 |

  Both move together, over 48 dB on the air. With words up to 0x40 the loopback is linear over the attenuator: 10 dB for 40 steps.
- *The calibration's switches do not matter here (`exp95`).* Register 16 bit 2 and register 24 bit 7 of analog block 119 changed the level by at most 0.2 dB. Where the signal crosses from transmitter to receiver is not known.
- *Full duplex.* The new command `y` writes one word to the tone generator and reads the ADC once in each pass of 40 CPU cycles: 4 MSa/s both ways.
- *QAM to itself (`exp94`).* Transmitter and receiver share the oscillator, so only one gain and one delay are fitted. Four captures for each row, word 0x20 / 0x40:

  | Signal | EVM | Symbol errors |
  |---|---|---|
  | 64-QAM, 250 kBd | 2.9 / 2.8 % | 0 of 896 / 0 of 896 |
  | 64-QAM, 500 kBd | 5.1 / 5.0 % | 0 of 1792 / 0 of 1792 |
  | 16-QAM, 1 MBd | 10.9 / 10.6 % | 5 of 3584 / 4 of 3584 |

  A wrong symbol sequence gives more than 1000 %, so does a silent transmitter. The four EVM values of a row differ by 0.2 points at most: the error is mostly a fixed distortion and not noise.

The four captures of a row send the same symbols, so the error counts are not from independent data. This is a self-test of one chip; clock errors cannot show up in it.

**The fixed distortion of the transmitter found and corrected with the loopback (`exp97` to `exp102`).** Two causes, both in the way the words were made.

1. *The amplitude was sent too early.* A word sets a frequency, so the phase arrives at its target at the end of the word, but the attenuation acts from the start. An ideal chip in software (`exp99_sim`) already wants the amplitude half a word later,
   125 ns at 4 MSa/s. In the measurement 150 to 200 ns is best (`exp98`). The same burst heard by the chip and by the HackRF has its best delay in this range on both (`exp100`), so the effect is in the transmitted signal. `polar_words()` now uses 175 ns.
2. *A phase step where two passes of the buffer meet.* All of the last symbol errors were at this seam, symbols -2 to 1 (`exp102`). The words now start from the phase of the last sample.

New random symbols in every capture, 8 captures per row, no HackRF:

| Signal | Before: EVM, errors (`exp101`) | After: EVM, errors (`exp102`) |
|---|---|---|
| 64-QAM, 250 kBd | 3.3 %, 5 of 1792 | 1.5 %, 0 of 1792 |
| 64-QAM, 500 kBd | 6.2 %, 8 of 3584 | 2.2 %, 0 of 3584 |
| 16-QAM, 1 MBd | 11.3 %, 11 of 7168 | 4.2 %, 0 of 7168 |
| 64-QAM, 1 MBd | 11.3 %, 574 of 7168 | 4.2 %, 0 of 7168 |

The software model gives about 1.7 % and 4 % for 500 kBd and 1 MBd at its best delay, so what is left is mostly the coarse steps of the method (one word per 250 ns).

What did not work:
- *Learning the waveform by iteration (`exp97`).* A little better at 500 kBd (3.1 to 2.1 %), but at 1 MBd it diverged to 24 %. A linear filter made no clear difference.
- *Delay against word length on the air (`exp99_air`).* The paced player `t` gave 13 to 35 % EVM for words of 250 and 300 ns, growing with the length of the word; the reason was not looked into. With 75 ns words the best delay was 50 to 150 ns.
  Not used for the conclusions above. Use the constant loops `u` and `y` for modulation.
- `exp100` on the air is limited by noise, 16 to 18 dB of SNR: 8.5 to 9.7 % at the best delay against 12 to 13 % without.

**64-QAM at 1.67 MBd on the air without errors (`exp103` to `exp106`).** The corrections from the loopback, taken to the fast player (13.3 MSa/s), made little difference: at 75 ns per word the old delay of one word was already near the best value.
On channel 11, 65 ns gave 6.1 to 6.9 % against 6.5 to 7.6 % for the old words (three rounds). So the limits were looked for one by one.

- *The receiver, on channel 6.* 12 to 13 % EVM on this day, against 7 to 8 % earlier. `exp104` compares 17 passes of the same signal: 10 to 12 % does not repeat, so it is noise. On channel 11 this part is 3.4 to 3.9 %.
- *Phase noise.* A plain carrier shows 3.1 to 3.5 % of phase noise within 1 MHz, both oscillators together (`exp105`). Rewriting the word 13 million times per second does not change it. In the loopback the oscillator is common, so this part cancels there.
- *Compression at full power.* 5.5 % repeats and a linear equaliser does not remove it. With PBUS (7,1) = 0x0f the output is lower and the attenuator is linear, 0.256 dB per step, without the measured table (`exp106`):

  | Output word | Attenuator | EVM, three rounds | Symbol errors |
  |---|---|---|---|
  | not changed (full power) | table | 6.7 to 7.3 % | 86 of 2640 |
  | not changed (full power) | linear | 12.8 to 13.0 % | 424 of 2640 |
  | 0x1f | linear | 7.1 to 8.0 % | 121 of 2640 |
  | **0x0f** | **linear** | **3.9 to 4.7 %** | **0 of 2640** |
  | 0x0f | table | 6.5 to 7.6 % | 9 of 2640 |

The case 0x40 in the data is not valid: the HackRF was saturated. What is left at 0x0f is close to the phase noise alone. The price is power: about 12 dB less than full power for a plain tone at attenuation 40 (`exp96`).

**Do not call `tsen_meas`.** Its code writes to `0x60000750` and `0x6000075c`, in the RTC and SAR block, which the limits of this campaign exclude. It was called once in the second pass over the factory functions, before the code had been read; it returned 0 and no lasting effect was seen.
The temperature is dropped from the queue.

**The predistortion block: it acts on the transmitter, but no usable table was found (`exp107` to `exp112`).** `dpd_mem_write(address, data, control)` of libphy writes analog block 119: data to register 27, address to registers 5 and 6, a strobe in bit 2 of register 15. `set_dpd_bypass` sets bit 1 of register 15.

- Register 15 is 0x2a as found, so the block is bypassed from the factory. Setting bit 1 to 0 (bypass off) removes the tone, 72 dB. So does bit 3; inverting bit 6 or 7 costs 30 dB; bits 0, 2, 4, 5 change less than 1 dB (`exp108`). Register 8, the scale, does nothing with the bypass on.
- With the bypass off and register 27 at 0xff the tone comes back, but it is lost again at full amplitude (-53 dBFS against -6). This could be repeated in every run.
- *From a reset, the values written to the 4096 addresses made no difference* (0x00, 0x40, 0x80, 0xff; two rounds, shuffled, `exp112`). Only the resting value of register 27 counted, and whether it had been 0xff before.
- In `exp109` and `exp110`, without resets in between, the block kept working with register 27 at 0, with two different curves for the same settings. So it has a state that depends on its history. Two explanations were tried, a table indexed by the amplitude and plain registers with hysteresis; `exp111` and `exp112` contradict both in the simple form.
- No state gave a clearly better transmitter than the factory setting. Lower power with 0x0f (`exp106`) is the way to a linear output. Not followed further.

**The chip as a network analyser of itself (`exp113`).** One loopback burst steps a tone through 32 offsets from about -9 to +9 MHz; the receiver measures level and phase of each. PBUS (7,1) = 0x40, attenuation 40 and 60, channels 1, 4, 7, 10, 11, 13 and 11 again. Only relative phase is known, one common phase is removed per burst.

- *Control.* With the transmitter silent the same fit gives about -25 dB of an LSB, against +24 to +35 dB with the tone.
- *Repeatability inside a run.* 0.01 to 0.1 dB and 0.1 to 0.2 degrees (medians). 20 attenuation steps change the level by 5.1 to 5.3 dB (5.12 expected).
- *Baseband response.* 1.8 to 2.2 dB of ripple over the 18 MHz, nearly the same shape on all channels, so it belongs to the baseband of transmitter and receiver together. The delay is about 695 ns (707 ns in the run on channel 13); this includes the software loop and the ADC.
  About 50 degrees of phase error stay after removing the delay; the reason was not looked into.
- *Channels.* The mean level is 29.3 to 30.0 dB on channels 1, 4, 7 and 33.5 to 34.2 dB on 10, 11, 13. One round only; the cause of the step is not known.
- *No sign of the surroundings.* The response on another channel differs from the first run by 1.4 to 2.8 %, but channel 11 measured again after a reset differs by 2.6 % too. Reflections of the antenna, if present, are below this. Nothing was moved near the board, so this is not a test of motion.

**The level step between channel 7 and 8 explained (`exp114` to `exp116`).** All 13 channels in shuffled order, two rounds: 29.2 to 30.2 dB on channels 1 to 7, 33.2 to 34.3 dB on 8 to 13. The step is between 7 and 8, about 3.2 dB, in both rounds.

- None of the 64 words at `0x60000580` and `0x60009a00` separates the two groups. Of the analog registers (blocks 97 to 111 and 119, read only) five do, three of them besides the synthesizer words in block 99 (`exp115`).
- Swap test (`exp116`): block 100, register 4 is 0x4a up to channel 7 and 0x49 from 8. Writing 0x49 on channel 7 raises the level by 2.9 dB, writing 0x4a on channel 8 lowers it by 2.9 dB, and it returns when the value is put back; two rounds each. Block 119 register 26 has no effect.
- Block 98 register 5 and block 106 register 5 read back the same value they had, so the swap did not test them.
- Not known yet: whether the register acts on the transmitter, the receiver or both. A tuning setting that follows the channel is the obvious guess [Hyp]. The second board can tell.

**Block 100, register 4 is a tuning value that the PHY works out at each channel change (`exp117`, `exp118`).** This corrects the entry above: it is not a fixed table by channel. Over five resets channels 1 and 6 always gave 0x4a and 8, 9, 13 always 0x49, but channel 7 gave 0x4a nine times and 0x49 once, in one session. Channel 7 is at the edge.

Loopback level in dB for the low four bits, up and down averaged, at most 0.23 dB apart:

| Channel | 0 | 2 | 4 | 6 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 36.2 | 36.2 | 36.0 | 35.5 | 33.8 | 32.0 | 29.3 | 25.0 | 17.4 | 16.3 | 22.3 | 25.7 |
| 7 | 37.4 | 37.5 | 37.4 | 36.8 | 34.8 | 33.0 | 30.2 | 26.4 | 22.2 | 22.0 | 24.6 | 26.9 |
| 13 | 39.8 | 39.9 | 39.8 | 39.0 | 36.6 | 34.4 | 31.4 | 28.4 | 26.5 | 27.5 | 29.0 | 30.6 |

The curve is a smooth notch with its minimum at 12 to 13, not a peak. The factory value lies on the slope, 5 to 7 dB below the loopback maximum. The loopback path is not the antenna path, so this does not say that another value is better for the radio. For loopback measurements that must be compared, set this register to a fixed value.

**A second board: ESP32-S3 with `firmware-peer` (`exp119`, `exp120`).** The ESP8266 sends marked Wi-Fi data frames (command `i`), the ESP32 logs level and sequence number, and the other way round. 1 Mbit/s, boards on the same desk, no HackRF.

- *Link.* 200 frames on each of six channels: every frame that the SDK accepted arrived (1191; 9 were refused by the SDK for lack of a free slot or a similar reason, not looked into). No marked frame in the silent control before each run. RSSI -57 to -66 dBm.
- *Block 100, register 4 acts on the receiver only.* Nine values, three shuffled rounds, 40 frames each way. Frames sent by the ESP8266 arrive with the same RSSI for all values, within 0.5 dB on channel 11 and 0.9 dB on channel 1. Frames received by the ESP8266 change (mean of the rounds, dBm):

  | Low four bits | 0 | 4 | 8 | 9 | 10 | 11 | 12 | 13 | 15 |
  |---|---|---|---|---|---|---|---|---|---|
  | Channel 11 | -76.6 | -74.1 | -70.2 | -72.0 | -72.0 | -73.2 | -73.6 | -74.6 | -76.1 |
  | Channel 1 | -73.1 | -70.7 | -68.0 | -67.9 | -67.6 | -67.3 | -67.7 | -69.7 | -71.0 |

  The best range is broad, 8 to 12, and contains the factory value (9 and 10). Rounds differ by up to 3.7 dB, so the order inside this range is not significant. So it tunes the receiver input. The loopback curve, highest at 0 and lowest at 12, is a leakage path and says nothing about sensitivity.

**`tx_cont_en` with MAC packets: the receiver goes deaf, the transmitter works as usual (`exp121` to `exp123`).**

- *The function.* After `tx_cont_en()` the second board still gets 60 of 60 frames at the same level (-66 to -67 dBm) and the same spacing. The ESP8266 receives 0 of 40, in three rounds of three. `tx_cont_dis()` brought everything back in two rounds; in the first one the transmitter then refused 59 of 60 frames and a reset was needed.
  Whether a carrier stays on between the frames was not measured, that needs the HackRF.
- *Which write.* Clearing bits 21:20 of `0x60000594` alone makes the receiver deaf; the raw ADC drops from about 10 to 1 LSB. Writing the function's value to `0x6000059c` alone changes nothing. Writing it to `0x60000598` alone is bad: one frame leaves, then the transmitter stops, and the ADC is offset by 225 LSB.
- *Single bits, two shuffled rounds.* Both bit 20 and bit 21 are needed for receiving. With bit 20 clear the ADC still shows about 4 LSB, with bit 21 clear 1 LSB. None of the 16 bits that the function sets in `0x60000598` has a clear effect alone.
- *Use.* These two bits switch the receiver off and leave the transmitter alone.

**The ESP8266 receives the ESP32 at every rate (`exp124`, `exp125`).** Twelve rates from 1 to 54 Mbit/s, 120 frames of 100 bytes each at about -73 dBm: at most one frame lost per rate, 3 of 1440 in all. The rates were checked with 1000 byte frames: the air time computed from the received header fits each one.

- *HT rates.* `exp124` counted no MCS frames, which was a fault of the count: they arrive (30 of 30 for MCS 0, 3 and 7), but the SDK hands them over without the MAC header, so they cannot be told from other frames by type.
- *Carrier offset, `0x60009800`.* With 1 to 11 Mbit/s the value is steady, 30.1 kHz (one reading of 31.8). With OFDM frames the medians scatter from -3 to 69 kHz. So the scale of 107/64 kHz is only confirmed for the DSSS and CCK rates; what the field means after OFDM frames is open.

**Carrier offset: field calibrated for DSSS, and what each modulation tolerates (`exp126`).** The ESP8266 was tuned away from channel 11 with `Mon.tune()`; 30 frames of the ESP32 per step and rate. The boards themselves are 30 kHz apart.

| ESP8266 shifted by, kHz | -400 | -250 | -150 | -80 | 0 | 80 | 150 | 250 | 400 |
|---|---|---|---|---|---|---|---|---|---|
| 1 Mbit/s, frames of 30 | 0 | 0 | 5 | 30 | 30 | 30 | 30 | 0 | 0 |
| 1 Mbit/s, median code | | | | 64 | 18 | -29 | -70 | | |
| 11 Mbit/s, frames of 30 | 0 | 0 | 0 | 30 | 30 | 30 | 30 | 0 | 0 |
| 6 Mbit/s, frames of 30 | 30 | 29 | 30 | 30 | 30 | 30 | 30 | 30 | 27 |
| 54 Mbit/s, frames of 30 | 29 | 30 | 30 | 30 | 30 | 30 | 29 | 24 | 26 |

- For 1 and 11 Mbit/s the code of `0x60009800` follows the shift in a straight line, 1.71 kHz per step between -80 and +150 kHz (107/64 = 1.67 in the vendor's code). It returned to 18 at the end.
- After OFDM frames the code does not follow the shift. It is not a carrier offset there.
- With the 30 kHz between the boards, DSSS and CCK work up to about 120 kHz of offset and fail at 180 to 220 kHz. OFDM still works at 370 to 430 kHz, the largest offset tried.

**The transmitter of the ESP8266 at every rate: clean up to 24 Mbit/s, bad at 54, and less power helps (`exp127`, `exp128`).** The new command `j` sets the rate of the test frames (`wifi_set_user_fixed_rate`). 200 byte frames, three shuffled rounds of 60, received by the ESP32.

- *Loss.* From 1 to 24 Mbit/s 2 of 1620 frames are missing. At 36, 48 and 54 Mbit/s 142, 131 and 36 of 180 arrive, the others as CRC errors, at -57 to -68 dBm. In the other direction 54 Mbit/s works (`exp124`), so it is the transmitter of the ESP8266 with this link, not the distance.
- *Power.* `system_phy_set_max_tpw` in steps of 0.25 dBm; frames of 180 at 54 Mbit/s, and at 6 Mbit/s as a control:

  | Limit, dBm | 20.5 | 17.5 | 15 | 12.5 | 10 | 7 | 4 | 1 |
  |---|---|---|---|---|---|---|---|---|
  | 54 Mbit/s | 65 | 73 | 72 | 135 | 152 | 92 | 46 | 6 |
  | 6 Mbit/s | 180 | 180 | 180 | 179 | 180 | 180 | 178 | 177 |

  At high power the loss fits compression, as with our own 64-QAM (`exp106`); at low power the noise takes over. About 10 dBm is best here, and even there 28 of 180 are lost. One board, one distance.
- *Channel state information.* The ESP32 delivers 64 values for each OFDM frame of the ESP8266, none for 1 to 11 Mbit/s. Inside a run of 0.15 s the frames match each other at 0.96 to 0.998 (1 is equal). Between rounds the match fell to between 0.54 and 0.97, and the RSSI, steady within 1 dB in the earlier experiments, moved over 18 dB. Something near the boards changed; what, is not known.

**Channel state information as a motion sensor, first recording (`exp129`).** Bursts of 12 frames at 6 Mbit/s from the ESP8266, about 7 per second, received by the ESP32. The measure is the change of the normalised amplitude over 52 carriers in one second.

| Recording | Bursts | Median | 90th percentile | Maximum | RSSI spread (standard deviation) |
|---|---|---|---|---|---|
| Person near, asked to be still, 60 s | 434 | 0.028 | 0.054 | 0.12 | 0.8 dB |
| Person asked to walk between the boards for a minute and then stand still, 180 s | 1303 | 0.082 | 0.244 | 0.71 | 2.2 dB |

In windows of 3 s, 41 of 60 of the second recording are above the 99th percentile of the first. The others fall back to the level of the still recording, so it is not a drift. The activity is spread over the whole recording, with quiet gaps of 3 to 9 s, and does not show the one minute that was asked for.
Not a proof yet: when the person really moved was not recorded, there is one recording of each kind, and the threshold comes from a single quiet minute. The raw recordings are not in the repository.

**What really happened in `exp129`, told afterwards.** The person walked in a triangle for all of the 3 minutes, and other people entered the area too. The boards were 1.5 m apart with about 40 cm of difference in height. This agrees with activity up to the last second; the quiet gaps of 3 to 9 s are then moments of walking that the sensor missed, about a third of the windows. Because of the other people the recording cannot be used to rate the sensor.

`exp130` looks for the laps: the autocorrelation of the motion measure has its peaks at 22, 46 and 69 s (0.24, 0.22, 0.40), close to multiples of 23 s. Block-shuffled copies reach 0.40 in 1.2 % of the cases. A hint of a lap of about 23 s, not confirmed.

**The rest of the loss at 54 Mbit/s (`exp131`).** Frames received in percent of the frames sent, three shuffled rounds of 50, boards 1.5 m apart:

| Limit | Bytes | Channel 1 | Channel 6 | Channel 11 | Channel 13 |
|---|---|---|---|---|---|
| 10 dBm | 40 / 200 / 600 / 1400 | 94 / 92 / 91 / 87 | 93 / 89 / 85 / 84 | 78 / 58 / 35 / 29 | 39 / 5 / 0 / 0 |
| 20.5 dBm | 40 / 200 / 600 / 1400 | 95 / 87 / 81 / 65 | 93 / 80 / 74 / 62 | 91 / 65 / 33 / 9 | 81 / 40 / 18 / 0 |

On channels 1 and 6 the loss at full power grows with the length, so errors come evenly along the frame, as distortion would give; at 10 dBm it depends much less on it. About 6 % is lost even for the shortest frames at both limits; the reason is open. Channels 11 and 13 arrive 4 and 7 dB weaker here and at 10 dBm are close to the noise limit. The better limit depends on the link: 10 dBm only for long frames on a strong link.

**Free tuning works for complete Wi-Fi frames (`exp132`).** The ESP8266 stays set to channel 1 or 11 and is moved with `Mon.tune()` to the frequency of another channel, where the ESP32 is. Two rounds of 50 frames at 6 Mbit/s each way: 94 to 100 % arrive in both directions, with an RSSI at most 5 dB from the normal channel change. Without the retuning nothing arrives. So frames can be sent and received with the synthesizer set by hand.

**Channel state information on the ESP8266 itself (`exp133` to `exp136`, `host/preamble.py`, `host/csi8266.py`).** We know of no call in the SDK for this. The raw I/Q contains the preamble of OFDM frames, and the known long training field gives the channel on its 52 carriers.

- *Wrong way first.* Captures started by the AGC (`g`) do not contain the training field where we looked: the correlation, 0.40, is the same with a wrong sequence. Free running captures of 1.25 ms while the ESP32 sends a frame about every millisecond do.
- *Found (`exp135`).* Correlation 0.80 with a flat channel, at the same place in all 20 frames checked (14.2 to 14.4 us after the start of the window). Controls: wrong sequence 0.37, conjugate signal 0.41.
- *The sampling is too slow, and it still works.* 5.71 MSa/s for a signal of about 17 MHz, so carriers fold onto each other; the known sequence separates them. One frame has about 43 samples for 52 unknowns, so about 40 frames are pooled, with time, frequency offset, phase and gain fitted for each frame.
- *Checks (`exp136`).* Half of the frames makes the estimate, the other half is predicted:

  | Capture | Frames | Held-out fit, flat channel | Held-out fit, estimate | Two halves agree | Offset, kHz |
  |---|---|---|---|---|---|
  | a, channel 1 | 38 | 0.976 | 0.997 | 0.9998 | 30.6 |
  | b, channel 1 | 42 | 0.979 | 0.996 | 0.9997 | 29.4 |
  | c, channel 11 | 44 | 0.946 | 0.995 | 0.9980 | 30.7 |

  Captures a and b, both on channel 1, agree at 0.9995; channel 11 differs from them (0.94). The offset agrees with the 30.1 kHz that the hardware reports for DSSS frames (`exp124`), which was not used here.
- *Limits.* The estimate contains the filters of both boards. The channel must stay still while the frames are collected, 13 s here, mostly the serial transfer. Not compared with the ESP32's own channel state information yet.

**The chip finds the preambles itself (`exp137`, command `v`).** The firmware captures 1.25 ms, looks for a burst of the right length with the level in blocks of 16 samples, and sends only the first 112 samples of it, 448 bytes instead of 28 kB.

- *Speed.* 200 preambles in 1.34 s, about 150 per second, against about 3 captures per second before. The 40 frames for one estimate take 0.3 s instead of 13 s.
- *Quality.* 79 of the 80 checked contain the training field; its position spreads over 1.2 us (1st to 99th percentile), the fit takes care of this. With the ESP32 silent 3 bursts in 880 captures were reported, probably other Wi-Fi traffic.
- *Limits.* The burst must be 700 to 1300 samples long (123 to 228 us) and lie completely inside the capture. The chip does not check whose frame it is.

**The fit got better and faster (`host/csi8266.py`).** Time, offset, gain and now also a DC term are solved by least squares for each frame. The captures of `exp136` are predicted at 0.998 to 0.999, before 0.995 to 0.997; the table above has the old values.

**Both ends of the link compared (`exp138`).** The ESP8266 measured frames of the ESP32 (command `v`, two halves of about 50 frames), then the ESP32 measured frames of the ESP8266 (its own CSI). Channels 1, 6 and 11, two rounds.

- *Each board with itself.* The same channel in the two rounds agrees at 0.999 or better on both boards, different channels at 0.982 to 0.993.
- *Held-out frames* are predicted at 0.983 to 0.987, less than with the long captures; the reason was not looked for.
- *One board with the other.* On the same channel 0.989 to 0.995. Taking the conjugate of the ESP32's values is worse in all 36 pairs, so the order of the carriers and the sign fit. For channels 1 and 6 the best partner is always the same channel on the other board. For channel 11 it is not: channel 6 fits as well (0.994 against 0.992 to 0.995).
  The filters of the two boards are in the values and were not removed, so this is good agreement but not a proof of equal accuracy.

**Which hidden functions of the ESP8266 exist on the ESP32-S3? (`exp139` to `exp143`)** The PHY library of the S3 still has its symbol names. After removing prefixes such as `rom_` and `ram_`, many functions have the same name on both chips, among them
`get_adc_rand`, `start_tx_tone`, `stop_tx_tone`, `meas_tone_pwr_db`, `set_rf_freq_offset`, `set_loopback_gain`, `iq_est_enable`, `pbus_force_test`, `set_txcap_reg` and `read_hw_noisefloor`. `firmware-peer` got commands to read, write, call and capture; writes are limited to the radio blocks.

| Function or property | ESP8266 | ESP32-S3 | Replicates |
|---|---|---|---|
| Live I/Q in one register | `0x60009830`, 20 bits | no such word in 1536 words of the radio blocks (`exp139`) | no |
| Tone generator word | `0x600005b8`, second `0x600005bc` | `0x60006040`, second `0x60006044` [HW] | yes |
| Fields: bit 18 on, 17:10 minus the attenuation, 9:0 frequency | yes | yes [HW] | yes |
| Frequency step | 78.125 kHz (80 MHz / 1024) | 156.25 kHz (160 MHz / 1024), and two more bits of 39 kHz in `0x60006050` | yes, other scale |
| Attenuation step | 0.25 dB | 0.23 to 0.25 dB above 24 steps, compressed below | yes |
| Two tones at the same time | yes | yes | yes |
| Synthesizer offset, `set_rf_freq_offset` | yes | yes, 200 kHz asked, 199.5 kHz measured | yes |

- *Raw I/Q, negative.* The only word with many live bits is `0x600060c0`, and it just toggles between two values, with or without a tone (`exp140`). `phy_get_adc_rand` of the S3 does not read samples; it switches the ADC to the random number generator. Other projects read I/Q on the S3 through a capture engine that writes to memory
  (see [ESP-SDR](https://github.com/ESPARGOS/esp-sdr)); this was not repeated here.
- *Tone (`exp141`).* `phy_txtone_start(MHz, offset, power)` starts it, `phy_txtone_stop()` ends it. The ESP8266, tuned 1 MHz lower, heard it at 1031 kHz (the boards are 30 kHz apart), 37 dB above the strongest line of the control. It disappeared after each stop.
- *Attenuation (`exp143`).* With the AGC of the ESP8266 the level seems constant, so the gain was fixed. Eleven steps, up and down, within 1.3 dB of each other.

**QAM from an ESP32-S3 with the method of the ESP8266 (`exp144`, `exp146`, `host/s3tx.py`).** The tone word of the S3 is written every 125 ns (30 CPU cycles, no late writes; 24 cycles gave 1 or 2 late of 20,000, 18 cycles 3 %): phase through the frequency field, amplitude through the attenuation. The ESP8266 receives it as raw I/Q, tuned 1 MHz lower, with its gain fixed. No HackRF or other SDR.

New random symbols in each of six captures, carrier off between them (`exp146`):

| Signal | EVM | Symbol errors | Control, same words with bit 18 clear |
|---|---|---|---|
| 64-QAM, 229 kBd | 2.8 to 4.0 % | 2 of 672 | EVM 341 %, 108 of 112 wrong |
| 64-QAM, 571 kBd | 4.5 to 4.9 % | 0 of 1680 | EVM 461 %, 276 of 280 wrong |
| 16-QAM, 1143 kBd | 7.2 to 8.4 % | 0 of 3360 | EVM 709 %, 524 of 560 wrong |

- 64-QAM at 1143 kBd: 7.0 to 10.9 %, 60 errors in 1680 (`exp144`).
- *How it is measured.* Offset, time, one gain and a slow phase (third order over 490 us) are fitted with the known symbols, no equaliser. A wrong symbol sequence gives 290 % or more. The two boards have independent crystals, so unlike the loopback this is a real link.
- *Phase resolution.* One frequency step for 125 ns is 7 degrees, coarser than on the ESP8266 (2 degrees at 75 ns). The two extra bits in `0x60006050` are in another register and were not used.
- *Not settled.* The receiver was driven weakly (about 50 of 512), so part of the EVM may be its noise. About 1 in 7 transfers of the waveform over USB lost bytes while the transmitter was in use, none of 80 with it off; the host repeats them.
- Attenuation again (`exp143`, second run): 0 to 120 steps, 26.9 dB in both directions, straight above 24 steps.

So the transmit method is not special to the ESP8266. For the S3 it is not the best way: [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx) plays real I and Q samples from the RF memory of the chip, OFDM included. The tone word needs only one register and one function call, and it shows that both chips share this block.

**The hardware correlator exists on the ESP32-S3 too, twice as fast (`exp147` to `exp149`, `host/s3est.py`).** Found in `ram_iq_est_enable` and `rxiq_get_mis` of the PHY library.

| | ESP8266 | ESP32-S3 |
|---|---|---|
| Control | `0x6000057c` | `0x60006144` [HW], also bit 26 of `0x60006140` and bits 20:19 = 10 of `0x60006144` [RE] |
| Layout: bits 0 and 1 start, 16:2 length | yes | the same [HW] |
| Accumulators a, b, c, d | `0x60000580` to `0x6000058c` | `0x60006148`, `4c`, `50`, `54` [HW] |
| Positive frequency (a+d, b-c), negative (a-d, b+c) | yes | the same [HW] |
| Done | bit 31 of the control word | bit 16 of `0x60006174` [RE, HW] |
| Sample rate | 40 MSa/s | 80 MSa/s [HW] |

- *Test (`exp149`).* The ESP8266 sent tones at +1.25, +5, -3.125, +7.5 and -7.5 MHz. The scan of the S3 had its peak at the right place, sign included, each time. Image -28.5 to -31 dB, everything else at least 28.5 dB down, at least 36 dB above the strongest point of the scan without a tone.
- *Sample rate.* The level falls with the length of the run, because the boards are 30 kHz apart, and the two extra frequency bits change this. One fit to 24 values gives 80 MSa/s with an rms error of 14; 20, 40 and 160 MSa/s give more than 200. The fit puts the boards 31 kHz apart, which agrees with the earlier measurements.
- *A false start (`exp147`).* The first scan showed all peaks about 1 MHz too low, and noisy. The S3 had not been reset after the tone experiments and its AGC was running. After a reset and with a forced gain this was gone; which of the two mattered was not tested. Reset the S3 after `phy_txtone_start`.
- *Forced gain.* `phy_force_rx_gain(1, index)` works: 20 steps less lowered the level by 18 to 20 dB (`exp148`).

So the S3 has a tuned receiver behind a few registers, with the same method as on the ESP8266.

**Power meter yes, simple loopback no (`exp150`).** `meas_tone_pwr_db(attenuation, frequency, 20)` on the S3 reads 14, -7, -55, -105, -129, -138, -139 for attenuations 0 to 120 in steps of 20, repeatable within 3. It falls with the power as on the ESP8266, with another scale, and is flat below about 100; the unit is not calibrated.
While the tone of `phy_txtone_start` was on, the estimator saw the same small value for every attenuation, so the receiver does not hear the transmitter in this state. On the ESP8266 it needs the PBUS debug mode; that was not tried here.

**I/Q in time on the ESP32-S3 through the running estimator, and QAM to it (`exp151`, `exp152`).** As on the ESP8266 (`exp52`, `exp54`): generator at 0 Hz, start a run, read the accumulators a (I) and b (Q) again and again, take differences. Command `q` of `firmware-peer`: one pair every 60 CPU cycles, 4 MSa/s, at most 410 us.
This corrects the row "Live I/Q in one register" above: there is no register with live samples, but the accumulators do the job.

- *Tones (`exp151`).* 1250, -625, 1562.5 and -1562.5 kHz arrive 32 kHz too low, the difference of the boards, with the right sign; 2187.5 kHz folds to -1844 kHz as it should. Without a tone only a line near 0 Hz.
- *I and Q are not read at the same time.* The image was -3.5 to -15 dB. The four positive and negative tones all ask for the same delay, 87 ns. With Q moved back by that, the image falls to -39 dB in one run and -46 to -49 dB in the next; moved the other way it gets worse.
- *QAM from the ESP8266 to the ESP32-S3 (`exp152`).* Words of 75 ns, output word 0x0f, new symbols in each of six captures, no equaliser, fit as in `exp146`:

  | Signal | EVM | Symbol errors |
  |---|---|---|
  | QPSK, 167 kBd | 2.0 to 2.5 % | 0 of 300 |
  | 64-QAM, 167 kBd | 2.8 to 4.8 % | 1 of 300 |
  | 16-QAM, 333 kBd | 3.2 to 3.7 % | 0 of 600 |
  | 64-QAM, 333 kBd | 3.1 to 4.2 % | 0 of 600 |
  | 16-QAM, 667 kBd | 4.0 to 5.0 % | 0 of 1200 |
  | 64-QAM, 667 kBd | 4.1 to 4.9 % | 1 of 1200 |

  A wrong symbol sequence gives 170 % or more. A first run failed completely: without `start_tx_tone` before the first word only the leak of the oscillator leaves the ESP8266.

With `exp146` there is now a QAM link in both directions between an ESP8266 and an ESP32-S3, made only with the tone generator and the receiver registers of the two chips.

**Continuous reception on the ESP32-S3 (`exp153` to `exp156`, `host/s3stream.py`).** Command `n` of `firmware-peer`: the estimator mixes with the tone generator and adds up, one core reads the sums at a fixed rate and the other sends them over USB. The frequency is set in steps of 39 kHz.

- *No endless run found (`exp153`).* 33 combinations of length and the bits 17 to 20 of the control word: all had stopped 3 ms after the start. So the run is restarted about every 380 us, inside a critical section. This costs 124 to 128 CPU cycles, 0.5 us, or 0.14 % of the time. The sample that loses it is scaled up; the sample times stay regular.
- *Two faults of the first version (`exp154`).* A restart sometimes took 16 us and the phase was useless: interrupts ran on the reading core. The USB interrupt now lives on the other core. At 200 kSa/s USB does not keep up and the stream breaks off.
- *Is anything missing? (`exp155`)* Steady tone, about 42 kHz off the centre, 20 s each:

  | Rate | Samples | Phase step if one sample were lost | Largest step seen |
  |---|---|---|---|
  | 100 kSa/s | 2,000,000 | 2.69 rad | 1.20 rad |
  | 170 kSa/s | 3,399,433 | 1.54 rad | 0.41 rad |

  No step above half of the expected one. With one sample removed on purpose the same test finds it. At 170 kSa/s one sample was read late.
- *Data (`exp156`).* The ESP8266 sent 100,000 random bits as 2-FSK at 20 kBd without a pause (5 s, command `m`), and the S3 streamed at 170 kSa/s. Timing found blindly, one alignment per message. Four messages: **0 errors in 400,000 bits**; compared with wrong bits, half are errors. An earlier session of the same test, stopped by a time limit after two messages, had 7 errors in the first and 0 in the second; where the 7 were was not recorded.
- *Clocks.* The bit timing drifts by 12.9 to 15.2 ppm, which is 32 to 37 kHz at 2462 MHz. The carriers are about 33 kHz apart, so both agree, as they must if each chip takes carrier and bit clock from one crystal.

**The ESP32-S3 hears itself: loopback found (`exp157` to `exp163`, `host/s3loop.py`).** This replaces the "no simple loopback" of `exp150`. The ROM has the same set of functions as that of the ESP8266: PBUS debug mode, forced PBUS words, a loopback switch.

- *The switch.* `rom_loopback_mode_en(1)` (`0x40005da8`) after `rom_pbus_debugmode()`. In the final setting the tone is at 74.5 dB with it and at the noise, 2 to 7 dB, without it (`exp162`).
- *What went wrong first (`exp158` to `exp160`).* With the words we chose for `rom_set_loopback_gain` the image was as strong as the signal and the response jumped by 10 dB from point to point. The mean of I was -507, the end of the converter range: one branch was stuck. The offset words could not move it.
- *What works (`exp161`).* PBUS words (0,1) = 0x184, (1,1) = 0x1f9, (1,2) = 0, (5,1) = 0, (4,1) = 0x7f, then the offset words (2,1), (3,1), (2,2), (3,2) by bisection. Of 48 combinations only this one and the one with (1,2) = 0x10 were both strong and clean. Means of I and Q: `0x6000615c`, `0x60006160`; total power: `0x60006164` (as in `rom_dc_iq_est`).
- *Linearity (`exp162`).* 0 to 60 steps of the attenuator lower the level by 14.27 dB, 0.24 dB per step. Spread 0.07 to 0.2 %, image -24 to -25.5 dB. Beyond 60 steps the image grows to -14.5 dB at 120.
- *Response.* Within 9 MHz of the centre 0.31 dB rms on channels 1, 6 and 11; beyond 10 MHz the channel filter, -40 dB at 20 MHz. Two complete setups agree to 0.011 to 0.022 dB and 0.001 rad.
- *Delay (`exp163`).* 264 ns, measured with steps of 156 kHz. The 1870 ns printed by `exp162` is an alias: steps of 1.25 MHz repeat every 800 ns, and 1870 = 264 + 2 x 800 within the error.
- *It is not silent.* The ESP8266 hears the tone in loopback, 40 dB over its noise without attenuation and 30 dB with 40 steps; the ordinary transmitter gives 59.5 dB with 40 steps. Its AGC was running, so these are not calibrated.

| | ESP8266 (`exp113`) | ESP32-S3 (`exp162`) |
|---|---|---|
| Ripple | about 2 dB over 18 MHz | 0.31 dB rms over 18 MHz |
| Repeatability | 0.1 dB and 0.2 degrees within a run | 0.02 dB and 0.06 degrees between setups |

**Bits of the ESP32-S3 that stop reception (`exp164`, `exp165`).** Each of the 136 nonzero words of `0x60006000` to `0x600063ff` was set to 0 for 12 frames of the ESP8266 and put back (`exp164`). Five words matter, and again the same five 0x200 higher, so the block appears twice. Then single bits of these words, off and on in turn three times, 20 frames each way per step (`exp165`):

| Bit cleared | Receives | Sends |
|---|---|---|
| none | 1.00 | 1.00 |
| `0x600060c0` bit 0 | 0.00 | 1.00 |
| `0x6000608c` bit 26 | 0.00 | 1.00 |
| `0x60006074` bit 15 | 0.00 | 1.00 |
| `0x60006074` bit 17 | 0.00 | 1.00 |
| `0x60006074` bit 8 | 0.00 | 0.00 |
| `0x60006110` bit 24 | 1.00 | 0.00 |
| `0x60006074` bits 12, 20; `0x60006078` bits 9, 20 | 1.00 | 1.00 |

- The first four act like bits 20 and 21 of `0x60000594` on the ESP8266: deaf, but still sending. All come back when the bit is set again. What each one does inside is not known.
- After `0x60006110` bit 24 (the PBUS block) was set back, sending worked but reception needed a reset.
- `0x60006074` bit 20 and the two bits of `0x60006078` stopped reception in `exp164` with free AGC, but not here with a fixed gain.
- Only set bits were cleared; bits that are normally 0 were not tried.

*Trouble on the way.* Between `exp164` and `exp165` the S3 stopped receiving the marked frames, also after resets: 0 to 9 of 20 or 40, without CRC errors. For a while we took it for damage to the receiver; that was wrong, from a check that looked for the tone at twice its frequency. Loopback (65.0 dB, before 64.9), the level of the tone and the register words were unchanged. With a forced gain (index 20 to 50) 40 of 40 frames arrived, with the AGC free almost none. So the AGC was upset. The cause is not known; a new transmitter at -29 dBm on channel 3 is a candidate. `host/s3check.py` tests the link. The cause was found later, see `exp172`; use gain 40.

**Bluetooth LE received with the ESP32-S3 through its estimator (`exp166`, `exp167`, `host/ble.py`, `host/s3burst.py`).** The S3 has a Bluetooth radio of its own; the point here is that the bare receiver path of the chip can take signals other than Wi-Fi.

- *Tuning.* `set_rf_freq_offset(crystal, MHz, kHz)` of the PHY library puts the receiver on any MHz; crystal is byte 243 of `phy_param`.
- *Trigger.* Command `e` of `firmware-peer`: the estimator runs without pause, 3 MSa/s (one pair every 80 cycles), and a run is kept when |I - mean of the run before| gets large. The next runs follow on the same time grid.
- *What the gap costs.* A run lasts 400 us and an advertising packet up to 376 us, so most packets cross a restart. In the first version the restart took too long: in a sample of 60 captures 5 of 6 complete packets inside one run had a good CRC, and 0 of 11 across the gap. With the restart inside the critical section one sample is lost and one is shortened by a known part; good packets went from about 20 % to 67 % (2426 MHz) and 77 % (2480 MHz) of the complete ones.
- *Gain.* One transmitter close by saturates the receiver at gain 50, the others are near the noise. With gain 10 and 30: all 20 complete packets on the three channels good. With gain 60: 54 good, 68 bad, from more devices.
- *Result.* 5 different devices, 4 of them on more than one of the three advertising channels. Types: mostly ADV_NONCONN_IND and ADV_IND, some SCAN_REQ and SCAN_RSP. Frequency deviation about 195 kHz. Good means the 24 bit CRC of the standard after removing the whitening of the channel, so the three channels check each other.
- *Privacy.* Addresses are only hashed to count devices. The raw captures and contents stay out of the repository.

**802.15.4 (Zigbee, Thread): transmitter and receiver (`exp168`, `host/zigbee.py`).** O-QPSK with half sine pulses has a constant envelope, so the tone generator of the ESP8266 can send it. A marked frame of 16 bytes on 2460 MHz (channel 22), reduced output word 0x0f, repeated for 0.27 s: the S3 caught and decoded 16 of 16 captures with a good checksum and the right content, at gain 30 and 50. With the transmitter off 0 of 16; preamble score 0.94 to 0.97 against 0.32 to 0.34. So an ESP8266 can send valid 802.15.4 frames.

**No Zigbee or Thread traffic found here (`exp169`).** Passive scan of all 16 channels with the ESP32-S3, gain 60: 2.5 s per channel, then 12 s per channel with a shorter capture. In the long scan 2445 bursts were caught and none has a preamble: the best score is 0.38, the level of noise, against 0.97 for the test frame.
Control with the settings of the long scan: the frame of the ESP8266 is recognised in 7 of 8 captures and in 0 of 8 with the transmitter off; the checksum is good in only 2 of 8. The likely reason is that two runs often cut the frame, so this scan can find a network but is not made to read it.
Limits: part of the time goes into the transfer of the 4 to 19 other bursts per second, and devices may stay silent longer than 12 s. No beacon requests were sent.

**Why the ESP32-S3 loses frames with its AGC free: the signal is too strong (`exp170` to `exp172`).** This answers the open point of `exp165` and corrects its advice.

- *Two states (`exp170`).* 186 checks in turn on channels 11, 6, 1 and 13. Reception with the AGC free was almost always all or nothing, stayed so for many seconds, and mostly changed on the channels together. A forced gain of 30 worked mostly when the free AGC failed, and failed when it worked.
- *Good state (`exp171`).* 38 shuffled rounds of 5 transmit powers and 7 gain settings: free AGC 97 to 100 % at every power.
- *Bad state (`exp172`).* The script waited for the bad state and then changed the power of the ESP8266. If the signal is too strong, less power must help. 9 cases in which the state lasted through the test, 10 frames per point:

  | Power of the ESP8266 | 20.5 dBm | 18.5 | 16.5 | 14.5 | 12.5 | 10 | 5 | 0 |
  |---|---|---|---|---|---|---|---|---|
  | Bad state, received | 0.01 | 0.02 | 0.86 | 1.00 | 0.98 | 1.00 | 1.00 | 0.98 |
  | Good state (57 cases) | 0.98 | 0.97 | 0.97 | 0.98 | 0.99 | 0.99 | 0.93 | 0.92 |

- So the limit is crossed by a few dB. The level at the receiver changes by that much when the surroundings change; what changed here was not observed. The Bluetooth transmitter close by is not needed for the explanation.
- It is the choice of the AGC that fails, not the receiver: with forced gain 40 and 50 at full power everything arrives in both states. The gain index is not monotonic: 20 works in part, 30 does not, 40 does.
- **When counting frames at short range use `phy_force_rx_gain(1, 40)`, not 30, or 14.5 dBm or less at the ESP8266.**
- The word `0x6001c08c` read 127 in bits 18:12 all the time, also with forced gains, so it did not show the gain here.
