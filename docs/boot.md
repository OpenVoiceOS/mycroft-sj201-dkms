# Boot and shutdown
<!-- agent-hint
covers: how the ring shows the boot progress stage by stage, and the shutdown pattern
source: driver/leds-sj201.c, systemd/sj201-stage@.service, systemd/sj201-stage-ready.service, driver/install.sh
generated: no
verify: python3 docs/check_examples.py
see: plugin.md
-->

During the boot the ring is a progress bar: it fills as each systemd stage finishes. When the boot stops at one stage, the ring shows that stage, so you can see where the boot hangs. The driver draws each stage. A systemd unit only writes the name of the stage to the file `stage`.

## Example

After the boot, read the last stage that the driver processed:

```bash
cat /sys/class/leds/sj201:rgb:0/device/stage
```

```text
ready
```

```mermaid
flowchart LR
    K["driver loads<br/>blue breathe"] --> L["local-fs<br/>20 %"] --> S["sysinit<br/>40 %"] --> BA["basic<br/>55 %"]
    BA --> N["network-online<br/>75 %, cyan"] --> M["multi-user<br/>90 %, cyan"]
    M --> R["ready<br/>100 %, green"] --> P["optional PHAL plugin<br/>its own states"]
```

## Steps

1. Before the driver loads, the package does not drive the ring.
2. The driver loads and starts `breathe`, blue, with a period of 3 s. The module option `boot_animation=0` turns this off. Then the ring shows no boot stage, only the `shutdown` stage.
3. After each boot target, the unit `sj201-stage@<target>.service` writes the name of the target to `stage`.
4. After `multi-user.target`, the unit `sj201-stage-ready.service` writes `ready` to `stage`. It needs no OVOS and no plugin.

The driver keeps each stage on the ring for 1.5 s or more. It shows the stages that arrive in that time one after the other. The ring only moves forward: the driver ignores a stage that is not after the last one.

A boot stage changes the ring only while the ring shows `pulse`, `breathe` or `progress`. So a stage that finishes late does not replace a different pattern that a program set.

At shutdown, systemd stops the stage units. Each unit writes `shutdown` when it stops, and the ring shows an amber `wipe`. The stage `shutdown` replaces any pattern. At the last step of the shutdown, the driver turns all LEDs off.

A manual stop or restart of a stage unit also writes `shutdown`. The driver then ignores all boot stages until it loads again.

On rev 6, the LED driver starts only after the XVF3510 driver booted the XVF3510. A stage that finishes before that time has no `stage` file, so its unit does not run.

The file `/sys/class/leds/sj201:rgb:0/device/stage` has the same path on rev 6 and rev 10. All users can read it. Root and the group `gpio` can write it. A name that is not in the table below gives the error `Invalid argument`.

## Reference

| Stage | Pattern | Color | Background | Value | Period |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `local-fs` | `progress` | `0040ff` | `000010` | 20 | 1500 ms |
| `sysinit` | `progress` | `0040ff` | `000010` | 40 | 1500 ms |
| `basic` | `progress` | `0040ff` | `000010` | 55 | 1500 ms |
| `network-online` | `progress` | `00c0c0` | `000010` | 75 | 1500 ms |
| `multi-user` | `progress` | `00c0c0` | `000010` | 90 | 1500 ms |
| `ready` | `progress` | `00c000` | `000010` | 100 | 1500 ms |
| `shutdown` | `wipe` | `ffa000` | `000000` | 0 | 2000 ms |

To change a stage, edit the table `stages[]` in `driver/leds-sj201.c`.

To see which stage units ran in the current boot:

```bash
systemctl list-units --all --plain --no-legend 'sj201-stage*'
```

## Delay the ready stage

`sj201-stage-ready.service` depends only on the OS. A systemd drop-in can delay `ready`, for example until a voice assistant is up. The command in this example is your own script. The package does not supply it.

```ini
# /etc/systemd/system/sj201-stage-ready.service.d/wait.conf
[Service]
ExecStartPre=/usr/local/bin/wait-for-assistant
```

---
[← Patterns](patterns.md) · [Home](index.md) · [PHAL plugin →](plugin.md)
