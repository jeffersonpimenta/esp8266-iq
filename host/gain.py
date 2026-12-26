"""Direct receiver gain for the ESP8266: one gain word written to all 128 entries of the AGC's table.

    dc = calibrate(m)              # once per board; about 4 s, keep the result
    set_gain(m, 0x7008, dc)        # the AGC still runs, but every index now means the same gain

Gain word, 15 bits: 14:12 front end (use 7 for the best noise figure), 11:10 about 4 to 5 dB per step,
9:3 baseband stages, thermometer coded (0x008, 0x038, 0x078, 0x0f8). A hardware reset restores the AGC table."""
from exp23_gain_table import apply as _apply
from exp25_gain_cal import calibrate as _calibrate
def calibrate(m, word=0x078): return tuple(_calibrate(m, word)[0])
def set_gain(m, word, dc, channel=6): _apply(m, word, dc, channel)
