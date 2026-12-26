# Patterns
<!-- agent-hint
covers: the sysfs files of the driver, each pattern, the LED files and the module options
source: driver/leds-sj201.c:patterns, driver/leds-sj201.c:DEVICE_ATTR_RW
generated: no
verify: python3 docs/check_examples.py
see: boot.md
-->

This page lists the sysfs files of the driver and the 20 patterns. The kernel runs each animation, so one write starts it and no process has to stay alive.

## Example

```bash
D=/sys/class/leds/sj201:rgb:0/device
echo ff6000 > $D/pattern_color
echo 2000 > $D/pattern_period_ms
echo pulse > $D/pattern
```

The ring fades up and down in orange, once each 2 seconds, until the next write.

A level bar at 40 %, cyan on dim grey:

```bash
echo 00c0c0 > $D/pattern_color
echo 101010 > $D/pattern_color2
echo 40 > $D/pattern_value
echo level > $D/pattern
```

The path of the directory is the same on rev 10 and rev 6. The file `stage` takes the name of a boot stage ([Boot and shutdown](boot.md)).

## Steps

1. Set the directory: `D=/sys/class/leds/sj201:rgb:0/device`.
2. Write the colors, the period, the brightness or the value first.
3. Write the pattern name to `$D/pattern` last.

A write to a color, the brightness or the value redraws a running pattern at once, and the animation keeps its phase. A write of another name to `pattern`, or a write to `pattern_period_ms`, starts the animation from its beginning.

## Pattern files

The column "At load" gives the value when the driver loads. The boot stages change the pattern, the two colors, the value and the period.

| File | Access | Values | At load | Effect |
| :--- | :--- | :--- | :--- | :--- |
| `patterns` | read | names | - | The names of all patterns, separated by spaces |
| `pattern` | read, write | a name | `breathe` | The running pattern. With `boot_animation=0` it is `off` at load |
| `pattern_color` | read, write | `RRGGBB`, `#RRGGBB` or `0xRRGGBB` | `0040ff` | The main color. The module option `boot_color` sets the value at load |
| `pattern_color2` | read, write | `RRGGBB`, `#RRGGBB` or `0xRRGGBB` | `000000` | The second color of the patterns that use two colors |
| `pattern_period_ms` | read, write | 300 to 20000 | 3000 | The length of one animation cycle |
| `pattern_brightness` | read, write | 0 to 255 | 255 | Scales the output of each pattern |
| `pattern_value` | read, write | 0 to 100 | 0 | The percentage that `level` and `progress` show |
| `stage` | read, write | a stage name | `none` | The last stage that the driver processed |
| `frame` | read | 12 values `RRGGBB` | - | The colors of the last frame, LED 0 first |

The driver clamps a period out of range to 300 or 20000. A brightness above 255, a value above 100, a bad color or an unknown name gives the error `Invalid argument`, and the file keeps its value.

A write to `stage` returns before the driver processes the stage. `frame` holds the colors that the driver computed. When a send to the LEDs fails, the LEDs can show other colors.

## LED files

Each LED is also a Linux multicolor LED, `/sys/class/leds/sj201:rgb:0` to `sj201:rgb:11`, with the channels red, green and blue in `multi_intensity`. A write to the `brightness` or the `multi_intensity` of one LED stops the pattern, and `pattern` becomes `off`. `pattern_brightness` does not scale the LED files.

```bash
echo "255 0 0" > /sys/class/leds/sj201:rgb:0/multi_intensity
echo 255 > /sys/class/leds/sj201:rgb:0/brightness
```

## Pattern reference

LED 0 is the first LED of the ring. "Period" is `pattern_period_ms`. The driver schedules a frame of an animated pattern every 33 ms. `candle` and `twinkle` do not use the period.

| Pattern | Animated | Colors | What it shows |
| :--- | :--- | :--- | :--- |
| `off` | no | - | All LEDs off |
| `solid` | no | color | All LEDs on |
| `pulse` | yes | color | All LEDs fade up and down, from about 3 % to full. At a low brightness or with a dim color, the low point can be off |
| `spin` | yes | color | One bright LED with a 3-LED tail goes round once each period |
| `rainbow` | yes | - | The 12 LEDs show the full color wheel, which turns once each period |
| `breathe` | yes | color | A smooth cosine fade from off to full and back |
| `heartbeat` | yes | color | Two beats at the start of each period, the second one weaker |
| `strobe` | yes | color | All LEDs flash for 70 ms at the start of each period |
| `comet` | yes | color | One bright LED with a 5-LED tail that fades |
| `bounce` | yes | color | One LED goes from LED 0 to LED 6 and back |
| `chase` | yes | color | Each third LED is on, and the group moves one LED at a time |
| `dual-spin` | yes | color | Two spins, on opposite sides of the ring |
| `wipe` | yes | color | The LEDs come on one by one, then go off one by one |
| `candle` | yes | color | Each LED flickers at random, like a flame |
| `twinkle` | yes | color, color2 | Random LEDs fade from color2 to color and back |
| `rainbow-spin` | yes | - | An arc of 6 LEDs in rainbow colors goes round the ring |
| `gradient` | yes | color, color2 | A blend from color to color2 round the ring, which turns once each period |
| `alternate` | yes | color, color2 | Even and odd LEDs swap color and color2 each half period |
| `level` | no | color, color2 | The first `pattern_value` % of the 12 LEDs in color, the rest in color2 |
| `progress` | yes | color, color2 | Like `level`, and the next LED pulses between color2 and color |

## Module options

| Option | Default | Effect |
| :--- | :--- | :--- |
| `boot_animation` | `true` | Starts `breathe` when the driver loads. `false` leaves the ring dark |
| `boot_color` | `0x0040ff` | The value of `pattern_color` when the driver loads |

Set the options in a file in `/etc/modprobe.d/`, then reboot. `install.sh` removes `/etc/modprobe.d/sj201-leds.conf`, so use another file name.

---
[← Install](install.md) · [Home](index.md) · [Boot and shutdown →](boot.md)
