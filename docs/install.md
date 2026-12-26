# Install
<!-- agent-hint
covers: how to build and install the modules, the overlays, the udev rule and the systemd units for SJ201 rev 10 and rev 6
source: driver/install.sh, driver/dkms.conf, driver/Makefile, driver/sj201-leds-overlay.dts, driver/sj201-rev10-overlay.dts, driver/sj201-rev6-overlay.dts, driver/99-sj201-leds.rules
generated: no
verify: python3 docs/check_examples.py
see: patterns.md
-->

This page installs the kernel modules, the device tree overlays, the udev rule and the systemd units on a Mycroft Mark II.

## Example

Run these commands in a clone of this repository. They install the driver on the retail Mark II (SJ201 rev 10):

```bash
sudo apt install dkms device-tree-compiler linux-headers-rpi-v8 linux-headers-$(uname -r)
cd driver && make
sudo ./install.sh rev10 /path/to/app_xvf3510_int_spi_boot_v4_2_0.bin
sudo reboot
```

When the script succeeds, its last line is:

```text
installed; reboot to apply the overlay
```

After the reboot, `journalctl -k -b` has a line from `leds-sj201` with `12 LEDs ready`. `aplay -l` shows the card `sj201`.

The package does not contain the XMOS image `app_xvf3510_int_spi_boot_v4_2_0.bin`. Give its path as the second argument, or copy it to `/lib/firmware/sj201/` first. Without the image, the script stops with `missing /lib/firmware/sj201/app_xvf3510_int_spi_boot_v4_2_0.bin`.

## Steps

1. Install DKMS, the device tree compiler, the headers of the running kernel, and `linux-headers-rpi-v8`. The last package brings the headers of later kernels, so DKMS can build the modules for them.
2. Run `make` in `driver/`. It builds the two modules and the three overlays.
3. Run `sudo ./install.sh rev10 <path of the XMOS image>` in `driver/`. Without an argument, the script installs for `rev10`. The script does these steps:
   - It copies the image to `/lib/firmware/sj201/`, when you give a path.
   - It copies the module source to `/usr/src/leds-sj201-1.0/` and runs `dkms install leds-sj201/1.0`. When DKMS has that version, the script removes it first.
   - It copies the overlays `sj201-leds.dtbo` and `sj201-rev10.dtbo` to `/boot/firmware/overlays/`.
   - It adds `dtoverlay=sj201-leds`, `dtoverlay=sj201-rev10`, `dtparam=i2c_arm=on` and `dtparam=spi=on` to `/boot/firmware/config.txt`, when a line is not there.
   - It installs the udev rule `99-sj201-leds.rules`, which gives the group `gpio` write access to the LED files and the pattern files.
   - It installs `sj201-stage@.service`, adds one instance to each boot target, and enables `sj201-stage-ready.service` ([Boot and shutdown](boot.md)).
   - It removes the units, the helper script and the modprobe file that have names with `sj201-leds`.
4. For rev 10, make sure that `/boot/firmware/config.txt` has `dtparam=audio=off`. The script does not change this line. The Mark II plays audio through the SJ201, so it does not use the analog audio of the Raspberry Pi.
5. Add the user that runs OVOS to the group `gpio`: `sudo usermod -aG gpio $USER`.
6. Reboot.
7. Install the [PHAL plugin](plugin.md), if you want the OVOS state on the ring.

The overlay `sj201-rev10` describes the XVF3510, the sound card `sj201` with the TAS5806, and the buttons. The overlay `sj201-leds` describes the LED ring. The package has no fan overlay for rev 10. `ovos-installer` adds `sj201-rev10-pwm-fan-overlay` from [VocalFusionDriver](https://github.com/OpenVoiceOS/VocalFusionDriver) for that fan.

## SJ201 rev 6 (Mark II devkit)

On rev 6, a controller on I2C drives the LEDs and the fan, and one overlay describes the whole board. Give `rev6` and the path of the XMOS image:

```bash
cd driver && make
sudo ./install.sh rev6 /path/to/app_xvf3510_int_spi_boot_v4_2_0.bin
sudo reboot
```

The script does the same steps with one overlay. It installs `sj201-rev6.dtbo` and adds `dtoverlay=sj201-rev6`.

## Mute switch

The overlays of this package report the mute slide switch as the switch `SW_MUTE_DEVICE`, code 14. The value is 1 while GPIO25 is high. The buttons overlay of VocalFusionDriver reports the same pin as the key `KEY_MICMUTE`, code 248. The PHAL plugin of this repository does not read the switch. It follows the bus messages `mycroft.mic.mute` and `mycroft.mic.unmute`.

[ovos-PHAL-plugin-hotkeys](https://github.com/OpenVoiceOS/ovos-PHAL-plugin-hotkeys) 0.2.0a1 or later reads switches and sends those messages:

```bash
uv pip install --prerelease=allow ovos-PHAL-plugin-hotkeys
```

`--prerelease=allow` is necessary because switch support is only in pre-releases. Set the board in `mycroft.conf`:

```json
{
  "PHAL": {
    "ovos-PHAL-plugin-hotkeys": {
      "board": "mark2"
    }
  }
}
```

Without `board`, map code 14 under `switch_on` and `switch_off`. A configuration that maps key 248 under both `key_down` and `key_up` also maps switch 14. The hotkeys plugin sends the position of the switch once when it starts.

## Other drivers for the board

Remove other drivers for the SJ201 before you install this package. Do not load the overlays `sj201` or `sj201-buttons-overlay` of VocalFusionDriver. Do not run a userspace init service for the board, for example `sj201.service`.

`install.sh` only adds lines to `/boot/firmware/config.txt`. Before you install for the other board revision, remove the `dtoverlay=sj201-*` lines of the earlier install.

## After a kernel upgrade

A module works only with the kernel that it was built for. `dkms.conf` sets `AUTOINSTALL="yes"`, so DKMS builds the modules again for each kernel that `apt` installs with its headers. To check:

```bash
/usr/sbin/dkms status leds-sj201
```

The line for the running kernel ends with `installed`.

## Reference

| File | Installed to |
| :--- | :--- |
| `driver/leds-sj201.c`, `driver/snd-soc-sj201.c`, `driver/Kbuild`, `driver/dkms.conf` | `/usr/src/leds-sj201-1.0/` |
| the modules that DKMS builds | under `/lib/modules/<kernel>/` |
| the XMOS image (not in the package) | `/lib/firmware/sj201/app_xvf3510_int_spi_boot_v4_2_0.bin` |
| `driver/sj201-leds-overlay.dts`, compiled (rev 10) | `/boot/firmware/overlays/sj201-leds.dtbo` |
| `driver/sj201-rev10-overlay.dts`, compiled (rev 10) | `/boot/firmware/overlays/sj201-rev10.dtbo` |
| `driver/sj201-rev6-overlay.dts`, compiled (rev 6) | `/boot/firmware/overlays/sj201-rev6.dtbo` |
| `driver/99-sj201-leds.rules` | `/etc/udev/rules.d/99-sj201-leds.rules` |
| `systemd/sj201-stage@.service`, `systemd/sj201-stage-ready.service` | `/etc/systemd/system/` |

---
[Home](index.md) · [Patterns →](patterns.md)
