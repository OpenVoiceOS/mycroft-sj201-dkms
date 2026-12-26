# How the driver works
<!-- agent-hint
covers: the WS2812 timing, the PWM serializer, the frame layout, the shared PWM block, the rev 6 transport and the pattern engine
source: driver/leds-sj201.c, driver/sj201-leds-overlay.dts, driver/sj201-rev6-overlay.dts, driver/99-sj201-leds.rules
generated: no
verify: python3 docs/check_examples.py
see: troubleshooting.md
-->

This page explains how the module `leds-sj201` sends data to the ring, and why it is a kernel driver.

## Example

The path of a write on rev 10:

```mermaid
flowchart TB
    subgraph user["User space, group gpio"]
        P["PHAL plugin"]
        S["systemd units sj201-stage"]
        C["shell: echo comet > pattern"]
    end
    subgraph kernel["Kernel: leds-sj201"]
        A["sysfs pattern files"]
        L["12 multicolor LEDs<br/>/sys/class/leds/sj201:rgb:N"]
        E["pattern engine"]
        F["frame encoder and FIFO feed"]
    end
    H["BCM2711 PWM0 channel 1<br/>serializer, 2.4 MHz"] --> G["GPIO12"] --> R["SJ201 WS2812 ring"]
    P --> A
    S --> A
    C --> A
    A --> E --> F
    L --> F
    F --> H
```

## Where the driver fits

The device tree overlay `sj201-leds` describes the hardware: GPIO12 in its PWM function, and a node with the address of the PWM block and a 2.4 MHz clock. The kernel matches the node to the module through the string `mycroft,sj201-leds`.

The probe function maps the registers, sets the clock, and registers 12 LEDs in the Linux LED class. After the probe succeeds, the kernel adds the pattern files to the device. For this reason the udev rule for these files matches the `bind` event.

## Why a kernel driver

- User programs write files. With the udev rule, the group `gpio` needs no root and no `/dev/mem` access.
- The kernel runs the animations, so no process has to stay alive.
- Several programs can use the same files.
- The driver shares the PWM block with the fan driver. In the control register, it changes only the bits of its own channel.

## WS2812 timing

A WS2812 LED reads one bit each 1.25 µs (800 kHz). The length of the high pulse gives the value of the bit. The driver sets the PWM block to serializer mode, which sends one bit of each FIFO word for each clock cycle. At 2.4 MHz, one serializer bit lasts 416.7 ns, so 3 serializer bits make one WS2812 bit:

| WS2812 bit | Serializer bits | High time |
| :--- | :--- | :--- |
| 1 | `110` | 833 ns |
| 0 | `100` | 417 ns |

One LED takes 24 bits (green, red, blue), so 72 serializer bits. The ring takes 864 bits, which is 27 FIFO words.

## Frame layout

When the FIFO is empty, the serializer sends the last word again. For this reason each frame ends with 8 zero words. They keep the line low for 107 µs, and the repeated zero word keeps it low after that time. The source comment gives 50 µs as the latch time of a WS2812B, and 280 µs from the WS2812B v5 datasheet. The driver waits 100 µs after the FIFO is empty before it can send the next frame.

The driver writes the 35 words of a frame with interrupts off, because a gap in the data breaks the timing. It polls the FIFO status before each word, with a timeout of 100 µs. On a timeout, it clears the FIFO and returns an error. A FIFO error flag after a frame also gives an error.

| Constant | Value |
| :--- | :--- |
| `NUM_LEDS` | 12 |
| `PWM_CLK_HZ` | 2400000 |
| `RESET_WORDS` | 8 |
| `LATCH_US` | 100 |
| `WORD_TIMEOUT_US` | 100 |
| `PATTERN_FRAME_MS` | 33 |

## Shared PWM block

The PWM0 block has two channels. On rev 10, the case fan uses channel 2 on GPIO13 through the kernel driver `pwm-bcm2835` and a fan overlay. The overlay `sj201-leds` adds a second node for the same register block. The driver does not request the memory region, and it changes only the channel 1 bits of the control register.

The driver sets the PWM clock to 2.4 MHz, and its probe fails when the rate is more than 2 % from that value. The fan overlay `sj201-rev10-pwm-fan-overlay` sets the same rate.

## SJ201 rev 6 (Mark II devkit)

On rev 6, a controller on I2C bus 1 at address `0x04` drives the LEDs. The module has a second driver, `leds-sj201-rev6`, for this board. The overlay `sj201-rev6` adds a node with the string `mycroft,sj201-rev6-leds`.

The pattern engine, the LED class devices and the pattern files are the same as on rev 10. Only the function that sends a frame differs. For each LED that changed, the driver sends one I2C block write. The command byte is the LED index (0 to 11), and the data is red, green and blue. The command `sudo i2cset -a -f -y 1 0x04 <led> <r> <g> <b> i` sends the same write. `-a` permits the address `0x04`. `-f` is necessary while the driver is loaded. The driver logs a failed write and sends the next LED. It turns all LEDs off at shutdown and at removal.

A reset of the XVF3510 can reset the LED controller. For this reason the probe waits until the XVF3510 driver booted the chip.

## Pattern engine

A pattern is a render function in the table `patterns[]`. A delayed work item calls the render function of an animated pattern, then schedules the next frame after 33 ms. The function computes the 12 colors from the time since the pattern started, and scales them with `pattern_brightness`. A static pattern (`off`, `solid`, `level`) renders once after each change. A mutex protects the pattern state, the LED values and the send of a frame.

---
[← Board audio, fan and buttons](rev6-board.md) · [Home](index.md) · [Troubleshooting →](troubleshooting.md)
