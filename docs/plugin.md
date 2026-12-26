# PHAL plugin
<!-- agent-hint
covers: how the PHAL plugin maps OVOS bus messages to patterns, the volume meter, the brightness, the configuration and the known limits
source: ovos_phal_plugin_sj201_leds/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: rev6-board.md
-->

The PHAL plugin `ovos-phal-plugin-sj201-leds` shows the state of OVOS on the ring. It selects a pattern for each state through the sysfs files of the driver, so it needs no root.

## Example

Install the plugin in the environment that runs `ovos-PHAL` or the HiveMind voice satellite, then restart that service:

```bash
uv pip install --prerelease=allow ovos-phal-plugin-sj201-leds
```

PyPI has only pre-releases of the plugin, and `--prerelease=allow` lets uv install pre-releases. The user of the service must be in the group `gpio`. The satellite loads PHAL plugins only when `ovos-PHAL` is installed.

Say the wake word. With `listener.fake_barge_in` set to `false`, the ring shows a blue `spin` while OVOS records and a purple `pulse` while OVOS thinks. It shows a cyan `pulse` while OVOS speaks, then it goes off. OVOS sets `listener.fake_barge_in` to `true` by default, and then the volume meter covers part of the `spin` and the `pulse` ([Known limits](#known-limits)).

## Steps

1. When the plugin starts, it looks for the driver under `/sys/bus/platform/drivers/leds-sj201/`, then under `/sys/bus/i2c/drivers/leds-sj201-rev6/`. Without a driver, it logs a warning and does nothing until the next restart.
2. It leaves the boot stages to the systemd units ([Boot and shutdown](boot.md)). It writes nothing until a bus message arrives.
3. For each bus message in the table, it writes the brightness, the two colors, the period and the pattern of the state.

The plugin does not load when its configuration has `"enabled": false`.

## States

| State | Pattern | Color | Period ms |
| :--- | :--- | :--- | :--- |
| `idle` | `off` | `000000` | 3000 |
| `listening` | `spin` | `0040ff` | 1000 |
| `thinking` | `pulse` | `8000ff` | 1200 |
| `speaking` | `pulse` | `00c0c0` | 800 |
| `muted` | `solid` | `400000` | 3000 |

| Bus message | State |
| :--- | :--- |
| `recognizer_loop:wakeword`, `ovos.mic.listen`, `ovos.listener.record.started` | `listening` |
| `ovos.listener.record.ended` | `thinking` |
| `ovos.audio.output.started` | `speaking` |
| `ovos.audio.output.ended`, `ovos.utterance.handled`, `ovos.utterance.cancelled`, `complete_intent_failure` | `idle` |
| `mycroft.mic.mute` | `muted` |
| `mycroft.mic.unmute` | `idle` |

While the microphone is muted, the plugin shows `muted` in place of `idle`, so the dim red ring stays on.

## Volume

The volume plugin, for example `ovos-PHAL-plugin-alsa`, sends `mycroft.volume.get.response` with the volume in `percent`, from 0 to 1.

- **Meter.** After `mycroft.volume.set`, `mycroft.volume.increase` or `mycroft.volume.decrease`, the next volume report shows a `level` bar. 2 s later, the ring goes back to the current state.
- **Brightness.** Each volume report sets `pattern_brightness` to a value from 32 at volume 0 to 255 at full volume. All later states use this brightness. Before the first report, the brightness is 255.

A report with no request before it changes the brightness and shows no meter.

| Constant | Value | Effect |
| :--- | :--- | :--- |
| `MIN_BRIGHTNESS` | `32` | The brightness at volume 0 |
| `VOLUME_COLOR` | `00c0c0` | The color of the lit LEDs of the meter |
| `VOLUME_BACKGROUND` | `101010` | The color of the other LEDs of the meter |
| `VOLUME_SHOW_S` | `2.0` | The time that the meter stays, in seconds |

## Configuration

The plugin reads its section of `mycroft.conf`. The key `states` replaces a state with a list of pattern, color and period:

```json
{
  "PHAL": {
    "ovos-phal-plugin-sj201-leds": {
      "states": {
        "idle": ["breathe", "001020", 6000],
        "thinking": ["comet", "ff8000", 900]
      }
    }
  }
}
```

| Key | Default | Effect |
| :--- | :--- | :--- |
| `states` | the table above | Replaces the pattern, color and period of the states that you name |
| `enabled` | `true` | `false` stops `ovos-PHAL` from loading the plugin |

A state can use each pattern of the driver ([Patterns](patterns.md)). The second color of a state is always `000000`. The plugin sets `pattern_value` only for the volume meter. The states that you do not name keep their defaults.

## Known limits

- The ring stays on `thinking` after an empty transcription, until the next state change. The plugin does not handle `recognizer_loop:speech.recognition.unknown` ([issue 9](https://github.com/OpenVoiceOS/mycroft-sj201-dkms/issues/9)).
- `listener.fake_barge_in` is on by default in OVOS. The listener then lowers the volume when a recording starts and restores it when the recording ends, and the ring shows the meter for 2 s each time ([issue 10](https://github.com/OpenVoiceOS/mycroft-sj201-dkms/issues/10)). To stop this, set `listener.fake_barge_in` to `false`.

---
[← Boot and shutdown](boot.md) · [Home](index.md) · [Board audio, fan and buttons →](rev6-board.md)
