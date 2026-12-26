# Data

| File | Experiment |
|---|---|
| `exp01.json` | Carrier at five offsets, AGC on. Recorded before the I/Q order was corrected, so the frequency signs are mirrored |
| `exp02.json` | Level against RX gain word, weak carrier. Values near -45 dBFS at high gain are close to the noise |
| `exp03.json` | HackRF level steps (`lin`), passband (`bw`) and channels (`ch`) at fixed gain; dBFS for each capture |
| `exp04.json` | Mux values `0x000`..`0xf3f`: sample statistics, AND (`a`) and OR (`o`) masks, first words. No carrier |
| `exp05.txt` | Which bit fields carry the HackRF tone, for 128 mux values, AGC on |
| `exp06.json` | Passband of four mux formats: level, peak over median, image rejection |
