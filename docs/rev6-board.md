# Board audio, fan and buttons
<!-- agent-hint
covers: XVF3510 boot, TAS5806, mixer and buttons on SJ201 rev 10 and rev 6, and the rev 6 fan
source: driver/snd-soc-sj201.c, driver/leds-sj201.c, driver/sj201-rev6-overlay.dts, driver/sj201-rev10-overlay.dts
generated: no
verify: python3 docs/check_examples.py
see: install.md
-->

This page tells how the kernel sets up the audio, the buttons and the fan of the SJ201. No userspace script or service sets up the hardware. SJ201 rev 6 (Mark II devkit) uses the overlay `sj201-rev6`. Rev 10 uses `sj201-rev10` for the same audio and buttons.

## Example

After the [install](install.md) and a reboot:

```bash
journalctl -k -b | grep sj201
amixer -c sj201 controls
speaker-test -D plughw:sj201 -c 2 -t sine -f 440 -l 1
```

The kernel log has a line with `booted sj201/app_xvf3510_int_spi_boot_v4_2_0.bin`. The control list has `Master Playback Volume`.

## Boot order

1. The SPI driver `sj201-xvf3510` (module `snd-soc-sj201`) sets the master clock GPCLK0 (GPIO4) to 24.576 MHz and sets the power pin GPIO16 high.
2. It reads the image with `request_firmware()`. The overlay property `firmware-name` gives the name under `/lib/firmware/`.
3. It holds BOOT_SEL (GPIO26) high and pulses the reset (GPIO27, active low), so the XVF3510 boots as an SPI slave.
4. It sends the image on SPI0 CE0 at 5 MHz in blocks of 4096 bytes, with the bits of each byte reversed. Then it sets BOOT_SEL back to an input.
5. It registers the I2S DAI of the XVF3510. The sound card `sj201` binds only after this step.
6. The amplifier driver `sj201-tas5806` (I2C address `0x2f`) waits for the XVF3510 driver, then starts the amplifier. On rev 6, the LED driver `leds-sj201-rev6` waits too.

When the image is missing, the probe fails and the kernel log names the file.

## Audio format and mixer

The XVF3510 takes and gives 2 channels of 32-bit samples at 48 kHz. Capture channel 0 is the output for speech recognition, and channel 1 is the communications output.

The card has the control `Master Playback Volume`. It sets the digital volume of the TAS5806 from -103 dB to 0 dB, in steps of 0.5 dB. The dB data of the control marks the minimum as mute, so a mixer program can show it as mute. The driver sets -26 dB when it starts. The card has no capture control.

## Fan

This section applies to rev 6 only. The LED controller at `0x04` also drives the case fan. The driver registers the fan as the thermal cooling device `sj201-fan`, and the overlay connects it to `cpu-thermal`.

| CPU temperature | State | Fan PWM value |
| :--- | :--- | :--- |
| below 50 °C | 0 | 0 |
| 50 °C | 1 | 80 |
| 60 °C | 2 | 130 |
| 70 °C | 3 | 190 |
| 78 °C | 4 | 255 |

Each trip has a hysteresis of 3 °C. The overlay parameters `fan_temp0` to `fan_temp3` set the trip temperatures in millidegrees, for example `dtoverlay=sj201-rev6,fan_temp0=45000`. `install.sh` looks for the line `dtoverlay=sj201-rev6`. After you add a parameter, a second run of the script adds that line again, so remove it.

To read the fan state:

```bash
grep -l sj201-fan /sys/class/thermal/cooling_device*/type | xargs -n1 dirname | xargs -I{} cat {}/cur_state
```

## Buttons

The overlays add the buttons as `gpio-keys`:

| GPIO | Event |
| :--- | :--- |
| 22 | `KEY_VOLUMEUP` |
| 23 | `KEY_VOLUMEDOWN` |
| 24 | `KEY_VOICECOMMAND` |
| 25 | `SW_MUTE_DEVICE` |

GPIO25 is a slide switch (`EV_SW`), which keeps its position. To read it: `sudo evtest --query /dev/input/eventN EV_SW SW_MUTE_DEVICE; echo $?`. The command prints only the exit status: 10 when the value of the switch is 1, and 0 when the value is 0. The value is 1 while GPIO25 is high. See [Mute switch](install.md#mute-switch).

---
[← PHAL plugin](plugin.md) · [Home](index.md) · [How the driver works →](driver.md)
