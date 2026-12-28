# AGENTS.md

Instructions for AI agents working on this repo: a NUCLEO-F446RE depot security monitor, plus a Python serial reader. Known bugs are in `BACKLOG.md`. Read it before changing firmware.

## Which firmware is which

- `firmware/bare-metal-stm32f446re/` is **the product**. Register-level C, no HAL or CMSIS headers, all in `Src/main.c`.
- `firmware/stm32-f446re/smart_monitoring_system_STM32/` is a **HAL wiring test** that cycles the LEDs and beeps the buzzer. Never copy it over the bare-metal `main.c`; that has happened before.

Do not mix the styles: no `HAL_*` calls in the product, no raw register writes in the HAL project.

## Build, flash, observe

Run in Git Bash from the repo root. Needs xPack `arm-none-eabi-gcc` 15.2.1 and xPack OpenOCD 0.12.0-7. Neither is on PATH, so set `GCC_BIN` and `OPENOCD_BIN` to their `bin` folders first. If they are missing, ask before installing anything.

Build the product (output is git-ignored):

```bash
FW=firmware/bare-metal-stm32f446re; mkdir -p $FW/Debug
CPU="-mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard"
"$GCC_BIN/arm-none-eabi-gcc" $CPU -std=gnu11 -O0 -g3 -Wall -Wextra -ffunction-sections -fdata-sections $FW/Src/*.c $FW/Startup/*.s -T $FW/STM32F446RETX_FLASH.ld --specs=nano.specs --specs=nosys.specs -Wl,--gc-sections -o $FW/Debug/fw.elf
"$GCC_BIN/arm-none-eabi-size" $FW/Debug/fw.elf
```

The only expected warning is `FPU is not initialized`. The code uses no floats; enable the FPU before adding any. Also build with `-Os` when touching init code or timing.

Flash, verify and reset:

```bash
"$OPENOCD_BIN/openocd" -f interface/stlink.cfg -f target/stm32f4x.cfg -c "program firmware/bare-metal-stm32f446re/Debug/fw.elf verify reset exit"
```

Capture 5 seconds of serial (needs `pyserial`):

```bash
python -c "import serial,time; s=serial.Serial('COM9',115200,timeout=1); t=time.time()+5
while time.time()<t: print(s.readline().decode(errors='replace').strip())"
```

- The port is the ST-LINK virtual COM port, usually COM9. List ports with `python -m serial.tools.list_ports -v`.
- Only one program can hold the port. If it is busy, ask the user to close their serial monitor.
- `dashboard/serial_reader.py` never exits, so do not use it for automated checks.
- To see `STM32 READY`, start the capture before the reset.

## Testing on the board

A clean build is not proof. Before calling a firmware change done:

1. Build with no new warnings, flash, and see `Verified OK`.
2. See `STM32 READY`, then a well-formed `STATE` line about every 500 ms.
3. Exercise the behaviour that changed. For alert logic, record 60 seconds while the user covers the LDR, waves at the PIR and presses the button.
4. Report what was measured, what was faked and what was not tested. Telemetry does not show the LEDs or buzzer, so ask the user what they saw.

Fake darkness without touching the board by stopping the ADC DMA and writing the reading. Reset afterwards:

```bash
ADDR=0x$("$GCC_BIN/arm-none-eabi-nm" firmware/bare-metal-stm32f446re/Debug/fw.elf | awk '$3=="adc_dma_value"{print $1}')
"$OPENOCD_BIN/openocd" -f interface/stlink.cfg -f target/stm32f4x.cfg -c "init; mmw 0x40026410 0 1; sleep 5; mwh $ADDR 500; shutdown"
"$OPENOCD_BIN/openocd" -f interface/stlink.cfg -f target/stm32f4x.cfg -c "init; reset run; shutdown"
```

The firmware has no automated tests, and there is no CI. PIR motion cannot be faked safely, because the sensor drives PA1.

## Python rules

- Prefer `logging` over `print`. Use a module-level `logger = logging.getLogger(__name__)`, so tests can check the messages with `caplog`.

## Python unit tests

Follow `dashboard/tests/test_protocol.py` as the example. Run from `dashboard/` (needs `pytest`):

```bash
./.venv/Scripts/python.exe -m pytest -v
```

- Parametrize cases that share an expected result, instead of writing one test function each.
- Add a case only if it covers a check or a realistic fault that no existing case covers, such as `STATE,23STATE,2345,0,1,1,35` (two messages run together after lost serial data).
- Do not add variations of a case that is already covered. They are bloat, even if they pass.
- Test log messages with `caplog`: one case per rejection reason, checking the exact text.
- Add only the cases the user asked for. If a test fails, report it; do not change the code to make it pass unless asked.

## Hardware facts

| Pin | Arduino | Use | Notes |
|---|---|---|---|
| PA0 | A0 | LDR, ADC1_IN0 via DMA2 stream 0 channel 0 | Brighter reads higher |
| PA1 | A1 | HC-SR501 PIR | HIGH means motion, no pull |
| PA2 / PA3 | D1 / D0 | USART2 to ST-LINK, 115200 8N1 | Reserved: the only telemetry link |
| PA8 | D7 | Warning LED | Active high |
| PA10 | D2 | Acknowledge button | Active low, internal pull-up |
| PB4 | D5 | Security light, TIM3_CH1 PWM | 0-100 %, 1 kHz |
| PB5 | D4 | Buzzer via PN2222 | Active high, product firmware does not drive it yet |
| PA13 / PA14 | - | SWD | Never reconfigure, or flashing can be lost |

- The product runs on the 16 MHz HSI with no PLL. The HAL project runs at 84 MHz. Baud rate, SysTick and PWM values do not transfer between them.
- Measured indoors (2026-12-26): uncovered LDR about 1580-2360 depending on room light, covered about 335-1015. The night threshold is 1200.
- The PIR needs 30-60 s to settle after power-on. A reset or reflash does not power-cycle it.
- The acknowledge button belongs in the security office, out of an intruder's reach. Still handle it being stuck or shorted.

## Firmware rules

- Check every register address, bit and alternate function against ST's documents, not memory: RM0390 (registers), DS10693 (pins, electrical), ES0298 (errata), UM1724 (board). State the section used.
- After enabling a peripheral clock, read the RCC register back before using the peripheral (ES0298 2.2.7). Existing code does not do this yet.
- Follow the existing pattern: `REG32()` register macros, named bit masks, `GPIO_SET_MODE` / `GPIO_SET_PUPD`, one `*_init()` per peripheral.
- Mark data shared with an ISR or DMA `volatile`, keep ISRs short, and compare times as `(uint32_t)(now - then) >= interval`.
- Do not block the main loop or use `malloc`.
- An alert must never be lost silently. Consider sensor noise, stuck inputs and power-up for every change to alert logic.
- In the HAL project, edit only inside `USER CODE` blocks. Pin and clock changes go through the `.ioc`. `Drivers/` is git-ignored; regenerate it with CubeMX and STM32Cube FW_F4 V1.28.3.

## Telemetry contract

`STATE,adc,motion,alert,acknowledged,brightness` followed by `\r\n`. If you change it, update these together: `usart2_send_status()`, `dashboard/protocol.py` and `dashboard/README.md`.

## Boundaries

**Always**
- Explain the why behind register-level changes. The owner is using this project to learn embedded C, and records it in `learning-notes/`.
- Update `BACKLOG.md` when you fix or find a bug.
- Run ERC after editing the KiCad schematic.

**Ask first**
- Changing pins, clocks, linker scripts, startup files or wiring.
- Installing tools, committing, pushing or merging.
- Flashing, unless the user has asked for the change to be tested on the board.

**Never**
- Write option bytes, change read protection (RDP) or mass-erase the chip.
- Claim hardware behaviour was tested when it was only built or read.
- Commit `Drivers/`, `Reports/`, build output, secrets or personal details. This repo is public.

## Git

Prefix commits with the area: `firmware:`, `hardware:`, `dashboard:`, `docs:`, `fix:` or `chore:`. Work on a branch, not on `main`.
