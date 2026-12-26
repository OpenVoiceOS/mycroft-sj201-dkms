# Troubleshooting
<!-- agent-hint
covers: what to check when the ring stays dark, a write fails, or the ring shows the wrong state
source: driver/leds-sj201.c, driver/99-sj201-leds.rules, driver/install.sh, ovos_phal_plugin_sj201_leds/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page lists the checks for a ring that stays dark or shows the wrong state. Do the checks in order.

## Example

Three commands show the state of an install:

```bash
/usr/sbin/dkms status leds-sj201
journalctl -k -b | grep sj201
cat /sys/class/leds/sj201:rgb:0/device/frame
```

On a good install, the DKMS line of the running kernel ends with `installed`, and the kernel log has `12 LEDs ready`. The file `frame` has 12 color values.

## Steps

1. **The modules are built for this kernel.** Run `/usr/sbin/dkms status leds-sj201`. When the running kernel is not in the list, install its headers (`sudo apt install linux-headers-$(uname -r)`) and run `sudo dkms autoinstall`.
2. **The overlay is applied.** On rev 10, `/boot/firmware/config.txt` must have `dtoverlay=sj201-leds`. On rev 6, it must have `dtoverlay=sj201-rev6`. The `.dtbo` file of the overlay must be in `/boot/firmware/overlays/`.
3. **The analog audio is off.** On rev 10, `config.txt` must have `dtparam=audio=off`.
4. **The driver probed.** The kernel log has `12 LEDs ready`. A line with `cannot set PWM clock` or `need 2400000` means that the PWM clock rate is wrong. On rev 6, the LED driver waits for the XVF3510, so check the XVF3510 lines first.
5. **Your user can write.** Run `ls -l /sys/class/leds/sj201:rgb:0/device/pattern`. It must show the group `gpio` with write access, and `id` must list `gpio`. If not, check `/etc/udev/rules.d/99-sj201-leds.rules`, then reboot.
6. **The plugin found the driver.** The log of `ovos-PHAL` has `PHAL plugin loaded: ovos-phal-plugin-sj201-leds`. When the log also has `leds-sj201 driver not loaded`, correct the driver, then restart the service.

## Known failures

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Ring dark after a kernel upgrade | No headers for the kernel, so DKMS did not build the module | Install `linux-headers-rpi-v8`, then `sudo dkms autoinstall` |
| `Invalid argument` on a write | A value out of range, a bad color or an unknown name | See [Patterns](patterns.md) |
| One LED changes and the pattern stops | A write to an LED file sets `pattern` to `off` | Write the pattern again |
| Boot progress replaces a state | A boot stage finished late while the ring showed `pulse`, `breathe` or `progress` | The next state change corrects it |
| `stage` reads `shutdown` on a running system | A stage unit stopped | Reboot |
| Ring stays on `thinking` | Empty transcription ([issue 9](https://github.com/OpenVoiceOS/mycroft-sj201-dkms/issues/9)) | The next state change corrects it |
| Volume meter while you speak | `listener.fake_barge_in` is on ([issue 10](https://github.com/OpenVoiceOS/mycroft-sj201-dkms/issues/10)) | Set `listener.fake_barge_in` to `false` |

---
[← How the driver works](driver.md) · [Home](index.md)
