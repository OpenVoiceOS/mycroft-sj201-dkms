# mycroft-sj201-dkms
<!-- agent-hint
covers: what the package drives on the SJ201 board, how to install it, one example, the pages
source: driver/, systemd/, ovos_phal_plugin_sj201_leds/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This repository holds the Linux drivers for the SJ201 board, the audio board of the Mycroft Mark II, on a Raspberry Pi 4. It drives the 12-LED ring, the XVF3510 microphone processor and the TAS5806 amplifier, and it adds the buttons. An optional [OpenVoiceOS](https://github.com/OpenVoiceOS) plugin shows the state of the voice assistant on the ring.

| Part | Path | What it does |
| :--- | :--- | :--- |
| Kernel modules | `driver/` | DKMS builds `leds-sj201` (LED ring, and the fan on rev 6) and `snd-soc-sj201` (XVF3510 boot and TAS5806). |
| Device tree overlays | `driver/` | Describe the LED ring, the sound card and the buttons of the board. |
| systemd units | `systemd/` | Show the boot progress and the shutdown on the ring. |
| PHAL plugin (optional) | `ovos_phal_plugin_sj201_leds/` | Shows listening, thinking, speaking, muted and the volume on the ring. |

The package supports two board revisions: `rev10`, the retail Mark II, and `rev6`, the Mark II devkit.

## Install

### Driver

The package does not contain the XMOS firmware `app_xvf3510_int_spi_boot_v4_2_0.bin`. Get that file first.

```bash
sudo apt install dkms device-tree-compiler linux-headers-rpi-v8 linux-headers-$(uname -r)
git clone https://github.com/OpenVoiceOS/mycroft-sj201-dkms
cd mycroft-sj201-dkms/driver && make
sudo ./install.sh rev10 /path/to/app_xvf3510_int_spi_boot_v4_2_0.bin
sudo reboot
```

For the devkit, give `rev6` instead of `rev10`. Read [Install](docs/install.md) before you run the commands. It covers `dtparam=audio=off`, the group `gpio` and other SJ201 drivers.

### PHAL plugin

```bash
uv pip install --prerelease=allow ovos-phal-plugin-sj201-leds
```

Run the command in the environment that runs `ovos-PHAL` or the HiveMind voice satellite, then restart that service. PyPI has only pre-releases of the plugin, and `--prerelease=allow` lets uv install pre-releases.

## Example

On a Mark II with the driver installed, as a user in the group `gpio`:

```bash
D=/sys/class/leds/sj201:rgb:0/device
echo 00c0c0 > $D/pattern_color
echo comet > $D/pattern
```

A cyan comet runs around the ring. `cat $D/patterns` lists the 20 patterns.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Install](docs/install.md) | The DKMS build, the overlays, the udev rule and the units |
| [Patterns](docs/patterns.md) | The sysfs files and each pattern |
| [Boot and shutdown](docs/boot.md) | The boot progress ring and the shutdown wipe |
| [PHAL plugin](docs/plugin.md) | OVOS states, the volume meter, the configuration and the known limits |
| [Board audio, fan and buttons](docs/rev6-board.md) | XVF3510, amplifier, mixer, rev 6 fan and buttons |
| [How the driver works](docs/driver.md) | WS2812 timing and the PWM serializer |
| [Troubleshooting](docs/troubleshooting.md) | Checks for a dark ring or a failed write |
| [Mark 2 hardware, OVOS technical manual](https://openvoiceos.github.io/beta-technical-manual/mark2/) | How an OVOS install sets up the Mark 2, with `ovos-installer` |

## License

The repository has the license Apache-2.0 ([LICENSE](LICENSE)). The sources of the two kernel modules carry `SPDX-License-Identifier: GPL-2.0 OR MIT`.
