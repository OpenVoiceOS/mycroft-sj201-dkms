# AGENTS.md

mycroft-sj201-dkms drives the SJ201 board of the Mycroft Mark II (Raspberry Pi 4): LED ring, XVF3510, TAS5806, fan on rev 6 and buttons. It has kernel modules built with DKMS, device tree overlays, systemd units for the ring and a PHAL plugin for the OVOS states.

## Map

| Path | Content |
| :--- | :--- |
| `driver/leds-sj201.c` | LED module: rev 10 PWM serializer, rev 6 I2C and fan, pattern engine, `patterns[]`, `stages[]` |
| `driver/snd-soc-sj201.c` | XVF3510 SPI boot, TAS5806, `Master Playback Volume` |
| `driver/sj201-leds-overlay.dts` | Rev 10 LED ring: GPIO12 and the node `mycroft,sj201-leds` |
| `driver/sj201-rev10-overlay.dts` | Rev 10 XVF3510, sound card, TAS5806 and buttons |
| `driver/sj201-rev6-overlay.dts` | Rev 6 whole board, with fan trips |
| `driver/dkms.conf`, `driver/Kbuild`, `driver/Makefile` | DKMS package `leds-sj201/1.0`, modules `leds-sj201` and `snd-soc-sj201` |
| `driver/install.sh` | Root install: DKMS, overlays, `config.txt`, udev rule, units |
| `driver/99-sj201-leds.rules` | Write access for the group `gpio` |
| `systemd/` | Units that write the boot stage to the driver file `stage` |
| `ovos_phal_plugin_sj201_leds/` | PHAL plugin: state table, volume meter, brightness |
| `test/` | Plugin tests against a fake sysfs directory |
| `docs/` | User docs, start at `docs/index.md` |

## Setup and tests

`.github/workflows/build_tests.yml` installs the built wheel with the extra `test` and runs `pytest test/`. In a clone:

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]'
.venv/bin/pytest test/ -v
```

The driver build, as `.github/workflows/build.yml` runs it (arm64, Debian kernel headers, `KDIR` is the headers directory):

```bash
make -C "$KDIR" M=$PWD/driver W=1 modules
make -C driver sj201-leds.dtbo sj201-rev6.dtbo sj201-rev10.dtbo
```

The docs check reads the source files as text: `python3 docs/check_examples.py`. No workflow runs it.

## Rules

- `build.yml` fails on a compiler warning in a module source.
- A new pattern goes in `enum sj201_pattern`, directly before `PAT_COUNT`, and in `patterns[]`. A `static_assert` then fails when the entry in `patterns[]` is missing. It does not find a missing entry for a value in another position.
- A change of a pattern, a stage, a plugin state or a button needs the same change in the docs table. The docs check compares them.
- The driver changes only the channel 1 bits of the PWM control register. The fan driver `pwm-bcm2835` owns channel 2 of the same block.
- Each rev 10 frame ends in zero words, because the serializer repeats the last word when the FIFO is empty.
- The plugin writes only sysfs files.
- `.github/workflows/release_workflow.yml` writes `ovos_phal_plugin_sj201_leds/version.py`. Do not edit that file.
