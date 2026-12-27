# Monitor serial protocol

921600 baud, 8N1. Commands are ASCII lines ending in `\n`. Numbers are decimal or `0x` hex.
Replies start with `OK`, `ERR` or `BIN`. A command that crashes the chip gives no reply, and the board restarts.

| Command | Action | Reply |
|---|---|---|
| `p` | Ping | `OK rfmon1 heap=.. ch=.. sdk=..` |
| `r ADDR [N]` | Read N words | `OK` and N hex words |
| `w ADDR VAL` | Write a word | `OK` and the value read back |
| `x ADDR A0 .. A9` | Call a function with up to 10 arguments | `OK` and the return value |
| `s ADDR WORDS READS` | AND and OR of repeated reads | `OK` and `and:or` for each word |
| `c ADDR N MODE` | Read ADDR N times with interrupts off. Mode 0 is uniform, mode 1 is unrolled and faster | `BIN words cycles`, then the words, little endian |
| `u ADDR N REPS` | Write the loaded buffer to ADDR without pacing. N x REPS up to 10,000,000 | `OK cycles` for the last pass |
| `n CYC COUNT SHIFT IRQ` | Continuous narrowband stream: read the running estimator every CYC CPU cycles (1000 to 64000), COUNT times. Set `T1` first | COUNT x int16 I, Q, then `OK late` |
| `b BAUD` | Change the UART speed after the answer. A reset restores 921600 | `OK` |
| `e N` | Link test: N bytes of xorshift32, seed 1 | the bytes |
| `m BASE CYC COUNT` | Transmit stream, 10 s at most: every CYC cycles one signed byte from the UART is added to the frequency field of BASE and written to `T1` | `R` for each 512 bytes wanted, then a line `OK underruns` |
| `d MS IRQ` | Receive 2-FSK packets on the chip for MS milliseconds, 60000 at most. Set `T1` first. | `PKT length level text` or `BAD` lines, then `OK good bad late` |
| `k ATT CENTER DEV LEN` | Send LEN bytes of the loaded buffer as a 2-FSK packet. CENTER and DEV in 78.125 kHz / 65536. Transmit path must be on | `OK` |
| `g ADDR N MS` | Like `c` mode 0, but wait for the AGC to see a signal, MS milliseconds at most. Needs mux bits 2:0 = `010` | as `c`, or `TIMEOUT` |
| `q N` | Averaged I/Q burst, 4 MSa/s, N up to 3270. Needs `T1` freshly started at 0 Hz | `BIN words cycles`, then bits 19:4 of accumulators a and b |
| `o` | Wi-Fi frames received since the last call (128 at most), without addresses | `OK lines total capture_us now_us`, then lines `end_us airtime_us rssi type source` |
| `f` | Address of the table of hidden PHY functions (`factory.cpp`) | `OK address` |
| `y N` | Loopback: play the N loaded words to `T1` and read the ADC in the same loop, 40 cycles per word | `BIN words cycles`, then the samples |
| `z START N` | Write the low bytes of the N loaded words to the predistortion memory, bypass off. Experimental, no use known | `OK` |
| `h ADDR N` | Like `c` mode 0, but keeps bits 15:0 of each word. N up to 14336 | `BIN samples cycles`, then 2 bytes per sample |
| `l N` | Load N words into the buffer | `OK`, then send the data, then `OK bytes` |
| `t ADDR N REPS CYC` | Write the buffer to ADDR, one word every CYC cycles | `OK` and the number of late writes |
| `i COUNT GAP LEN` | Send COUNT marked Wi-Fi data frames of LEN bytes, one every GAP microseconds | `OK refused microseconds` |
| `j MASK RATE` | `wifi_set_user_fixed_rate()`, for the frames of `i` | `OK 0` |
| `v COUNT MS [LO HI]` | Find bursts of LO to HI samples (700 to 1300) in raw captures and send only the first 112 samples of each, 5.71 MSa/s. Stops after COUNT bursts or MS milliseconds | per burst a line `F micros level` and 112 words as in `c`; then `OK found captures ms` |
| `ch N` | Select a Wi-Fi channel | `OK 1` |

The buffer holds 7168 words. The sample rate of a capture is `160e6 * words / cycles`.
`t` is refused above 320 million cycles in total (2 s).
