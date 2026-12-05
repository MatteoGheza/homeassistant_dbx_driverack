# dbx DriveRack PA2 for Home Assistant

[![Validate](https://github.com/MatteoGheza/homeassistant_dbx_driverack/actions/workflows/validate.yml/badge.svg)](https://github.com/MatteoGheza/homeassistant_dbx_driverack/actions/workflows/validate.yml)
[![Tests](https://github.com/MatteoGheza/homeassistant_dbx_driverack/actions/workflows/tests.yml/badge.svg)](https://github.com/MatteoGheza/homeassistant_dbx_driverack/actions/workflows/tests.yml)
[![HACS](https://img.shields.io/badge/HACS-custom-orange)](https://hacs.xyz)

Control a **dbx DriveRack PA2** loudspeaker processor from Home Assistant over
the network: recall presets, mute outputs, switch AFS on and off, and get an
event when feedback is detected.

The protocol is handled by [pydbxdriverack](https://github.com/MatteoGheza/pydbxdriverack).

## Requirements

- Home Assistant 2026.3 or newer
- A DriveRack PA2 connected to the same network as Home Assistant, with a fixed
  IP address (set a DHCP reservation on your router)
- TCP port 19272 reachable from Home Assistant
- The PA2 password (factory default: `administrator`)

Only the **PA2** has been tested. Other DriveRack models are not supported.

## Installation

### HACS

1. In HACS, open the menu in the top right and choose **Custom repositories**.
2. Add `https://github.com/MatteoGheza/homeassistant_dbx_driverack` with type **Integration**.
3. Search for **dbx DriveRack PA2**, download it and restart Home Assistant.

### Manual

Copy `custom_components/dbx_driverack` into the `custom_components` folder of
your Home Assistant configuration and restart.

## Setup

Switch the PA2 on, then go to **Settings → Devices & services → Add integration**
and pick **dbx DriveRack PA2**.

| Field | Description |
|---|---|
| Host | IP address or hostname of the PA2 |
| Password | Password of the `administrator` user. The factory default is `administrator` |

The connection is tested before the entry is created. The device is named after
the name stored in the PA2.

To change the address or password later, use **Reconfigure** on the entry. If
the password changes on the device, Home Assistant asks for the new one.

## What you get

All entities belong to one device.

| Entity | Type | Notes |
|---|---|---|
| Preset | Select | Lists the 36 preset slots. Picking one recalls it. Names used twice get the slot number, e.g. `M.2WaywST.Sub (#30)` |
| AFS | Switch | Advanced Feedback Suppression on/off |
| AFS mode | Select | Live or Fixed (configuration entity) |
| High/Mid/Low Left/Right mute | Switch | On means muted. Outputs not used by the current preset are unavailable |
| Mute all / Unmute all | Button | Acts on the outputs used by the current preset |
| Feedback | Event | `larsen_detected` when AFS places a filter, `larsen_cleared` when it releases one. Attributes: `band` (1–12), `frequency` |
| Input Left/Right clipping | Binary sensor | |
| High/Mid/Low limiter | Binary sensor | On when the limiter is at the knee or over threshold. The `state` attribute has the raw value (Under, Knee, Over) |
| Input Left/Right level | Sensor (dB) | **Disabled by default**, see below |

### How data is updated

- Preset, mutes, AFS and the crossover layout are **pushed** by the PA2 as soon
  as they change, including changes made on the front panel or in the PA2
  Control app.
- Input level, clip and limiter meters are **polled every second** while the
  PA2 is on.
- The input level sensors are disabled by default because they change every
  second while audio is playing. If you enable them, consider excluding them
  from the [recorder](https://www.home-assistant.io/integrations/recorder/).

### When the PA2 is switched off

The integration is meant for a PA2 that is only on for a few hours a week.

- If the PA2 is off when Home Assistant starts, the entry waits and retries in
  the background. One warning is logged, then nothing until it connects.
- If the PA2 is switched off while connected, its entities become unavailable
  within a few seconds. The integration retries after 15 s, 30 s, 60 s and
  then every 2 minutes. Each retry is one TCP connection attempt. The outage
  is logged once, and the recovery is logged once.
- When the PA2 comes back, the entities return within 2 minutes at most.

## Automation examples

Mute everything when the venue closes:

```yaml
automation:
  - alias: "PA: mute at closing time"
    triggers:
      - trigger: time
        at: "23:30:00"
    conditions:
      - condition: not
        conditions:
          - condition: state
            entity_id: button.my_driverack_mute_all
            state: unavailable
    actions:
      - action: button.press
        target:
          entity_id: button.my_driverack_mute_all
```

Get a notification when AFS catches feedback:

```yaml
automation:
  - alias: "PA: feedback detected"
    triggers:
      - trigger: state
        entity_id: event.my_driverack_feedback
    conditions:
      - condition: state
        entity_id: event.my_driverack_feedback
        attribute: event_type
        state: larsen_detected
    actions:
      - action: notify.notify
        data:
          message: >
            Feedback at {{ state_attr('event.my_driverack_feedback', 'frequency') }}
            (filter {{ state_attr('event.my_driverack_feedback', 'band') }})
```

Load a preset with a dashboard button or a script:

```yaml
action: select.select_option
target:
  entity_id: select.my_driverack_preset
data:
  option: "BASE"
```

Entity IDs depend on the device name, so check yours under
**Settings → Devices & services**.

## Known limitations

- The preset list is read when the integration connects. If you rename or
  save presets on the PA2, reload the integration to see the new names.
- Using the PA2 Control app while Home Assistant is connected has not been
  tested.
- Gains, EQ, delays, crossover settings and the RTA are not exposed.
- Discovery is not automatic. You have to enter the IP address.

## Troubleshooting

**"Failed to connect" during setup.** Check that the PA2 is on and that you can
reach it from the Home Assistant host (`nc -vz <ip> 19272`). The PA2 and Home
Assistant must be on the same network, or the firewall must allow TCP 19272.

**"Invalid authentication".** The password is the one set in the PA2 Control
app. If you never changed it, it is `administrator`.

**Entities stay unavailable after switching the PA2 on.** Wait up to 2 minutes
for the next retry, or reload the integration. Check that the IP address did
not change. A DHCP reservation avoids this.

**Mid outputs are unavailable.** They exist only when the current preset uses a
3-way crossover or a mono sub.

**Debug logs.** Add this to `configuration.yaml`, restart, and attach the log
and the diagnostics file (device page → **Download diagnostics**) to your
issue. The password is removed from the diagnostics.

```yaml
logger:
  logs:
    custom_components.dbx_driverack: debug
    pydbxdriverack: debug
```

## Removal

1. Go to **Settings → Devices & services**, open **dbx DriveRack PA2** and
   delete the entry.
2. If you installed it through HACS, remove it from HACS as well and restart.
   For a manual install, delete `custom_components/dbx_driverack` and restart.

Nothing is changed on the PA2 when you remove the integration.

## Development

The repository includes a dev container and these scripts:

- `scripts/setup`: install Home Assistant and the test dependencies
- `scripts/develop`: run Home Assistant with this integration loaded, using `config/`
- `scripts/lint`: format and lint with ruff

Run the tests with `pytest`. CI runs hassfest, the HACS action, ruff and the tests.

## Notes

AI tools were used to help convert the original library into this
integration. Testing on the real hardware was done by hand.

dbx and DriveRack are trademarks of HARMAN International. This project is not
affiliated with or endorsed by them. The brand images in
`custom_components/dbx_driverack/brand` are used only to identify the device.

Thanks to [integration_blueprint](https://github.com/ludeeus/integration_blueprint)
by ludeeus, which this repository started from.

## License

GPL-3.0. See [LICENSE](LICENSE).
