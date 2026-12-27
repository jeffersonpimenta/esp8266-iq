#!/bin/bash
# Waits for the build and for the board in bootloader mode (BOOT + RESET), then writes the peer firmware.
# PEER_SERIAL: USB serial number of the board without colons; no other board is touched.
: "${PEER_SERIAL:?set PEER_SERIAL}"
export PYTHONIOENCODING=utf-8; PY=~/.platformio/penv/Scripts/python.exe; B=.pio/build/peer
for i in $(seq 1800); do
  P=$($PY -c "
from serial.tools import list_ports
print(next((p.device for p in list_ports.comports() if p.vid==0x303a and (p.serial_number or '').replace(':','').upper()=='$PEER_SERIAL'),''))" | tr -d '\r')
  if [ -n "$P" ] && [ -s $B/firmware.bin ] && [ -s $B/partitions.bin ] && [ -s $B/bootloader.bin ]; then
    sleep 1; A=$(find ~/.platformio/packages/framework-arduinoespressif32 -name boot_app0.bin | head -1)
    $PY -m esptool --chip esp32s3 --port $P --after watchdog-reset write-flash 0x0 $B/bootloader.bin 0x8000 $B/partitions.bin 0xe000 "$A" 0x10000 $B/firmware.bin 2>&1 | grep -v "^Writing\|%" | tail -14; exit ${PIPESTATUS[0]}
  fi; sleep 2
done; echo "no bootloader"; exit 1
