# mycroft-sj201-dkms documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/, driver/leds-sj201.c
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

The Linux kernel drives the SJ201 board, so a user in the group `gpio` starts a ring animation with one write to a file.

The ring has 12 LEDs and 20 patterns.

## Quickstart

Install the driver first ([README](../README.md#install)). After the boot, read the last boot stage and the pattern names:

```bash
cat /sys/class/leds/sj201:rgb:0/device/stage
cat /sys/class/leds/sj201:rgb:0/device/patterns
```

```text
ready
off solid pulse spin rainbow breathe heartbeat strobe comet bounce chase dual-spin wipe candle twinkle rainbow-spin gradient alternate level progress
```

## Pages

| Page | What you get there |
| :--- | :--- |
| [Install](install.md) | Build the driver, install it with the overlays, the udev rule and the units, and check that it loaded |
| [Patterns](patterns.md) | The sysfs files, each pattern, and the attributes that change them |
| [Boot and shutdown](boot.md) | The ring as a boot progress bar, stage by stage, and the shutdown wipe |
| [PHAL plugin](plugin.md) | The OVOS states on the ring, the volume meter, the configuration and the known limits |
| [Board audio, fan and buttons](rev6-board.md) | XVF3510 boot, amplifier, mixer and buttons of both revisions, and the rev 6 fan |
| [How the driver works](driver.md) | WS2812 timing, the PWM serializer, the frame layout, and why the driver is in the kernel |
| [Troubleshooting](troubleshooting.md) | What to check when the ring stays dark or a write fails |
