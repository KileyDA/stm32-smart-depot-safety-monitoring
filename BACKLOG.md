# Backlog

Known bugs from the code review and board testing on 2026-12-26. None are fixed yet.

**Status key**

- **Seen on board**: happened during live testing on the NUCLEO-F446RE
- **Confirmed**: proven from the code, or by KiCad's ERC and netlist
- **Not reproduced**: the cause is in the code, but the fault has not been seen live

## Firmware

File: `firmware/bare-metal-stm32f446re/Src/main.c`

- [ ] **FW-1: Light clears an alert nobody acknowledged** (Seen on board)
  - Problem: the day branch resets `alert_active` whenever the LDR reads 1200 or more, so a torch or headlights can cancel an active alert.
  - Fix: keep the alert latched until it is acknowledged. Daylight should only stop new alerts.

- [ ] **FW-2: A held or stuck acknowledge button disables the alarm** (Confirmed)
  - Problem: the code checks the button level, not a new press. If PA10 is held LOW, each alert is cleared in the same loop pass, before the warning LED turns on.
  - Fix: acknowledge only on a debounced new press after the alert starts, and report a stuck button as a fault.

- [ ] **FW-3: The buzzer never sounds during an alert** (Confirmed)
  - Problem: the README says Alert Mode turns on the buzzer, but this firmware never configures or drives PB5.
  - Fix: set PB5 as an output and drive it HIGH while an alert is active.

- [ ] **FW-4: Day/night mode can flicker around dusk** (Not reproduced)
  - Problem: a single raw ADC reading is compared with one threshold (1200), with no hysteresis or filtering. Each switch to day mode also resets the alert and acknowledge flags.
  - Fix: use separate enter-dark and exit-dark thresholds, and filter the readings.

- [ ] **FW-5: Powering on in the dark can raise a false alert** (Not reproduced)
  - Problem: PIR motion is trusted immediately, but the HC-SR501 output can be unstable for 30-60 seconds after power-on.
  - Fix: ignore motion until a warm-up period has passed.

## Hardware

File: `hardware/kicad/smart-depot-safety-monitoring-circuits/smart-depot-safety-monitoring-circuits.kicad_sch`

These are errors in the drawing, not the breadboard circuit. Fix them before making a PCB.

- [ ] **HW-1: Two resistors are both named R2** (Confirmed)
  - Problem: the 220 Ohm warning LED resistor and the 10k LDR divider resistor share a reference, so the netlist merges them into one part and links the two circuits.
  - Fix: re-annotate the schematic, then run ERC.

- [ ] **HW-2: Labels beside J2-J5 are not connected** (Confirmed)
  - Problem: all 11 labels (5V, GND and signal names) are detached from their wires, so the separate circuits do not share a ground or 5V net.
  - Fix: move each label onto its wire, or use power symbols for 5V and GND, then run ERC.
