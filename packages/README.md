# House packages

The house configuration loads every YAML file here using
`homeassistant.packages: !include_dir_named packages`. Each package groups related
entities, helpers, scripts and automations by function. Do not include the same
files again from another configuration section.

| Package | Responsibility |
| --- | --- |
| `heating_boiler.yaml` | Boiler demand, relay control and safety watchdog |
| `heating_floor.yaml` | Floor heating thermostats |
| `heating_sensor_sync.yaml` | External temperature synchronization with radiator valves |
| `heating_schedule.yaml` | Daily 17:00-19:00 upstairs bathroom 23 C; restores prior mode/target |
| `house_diagnostics.yaml` | Read-only room eligibility, boiler explanation, attention list, daily relay statistics and bounded event snapshots |
| `heating_windows.yaml` | Window handling with persistent mode/target backup and acknowledged restoration |
| `washing_machine.yaml` | Running/done sensor, energy integration and status logging |
| `lighting.yaml` | Kids room dimmer and evening LED strip schedule |
| `lighting_living_room.yaml` | Front/rear Hue groups; three detached switches, top Rear / bottom Front |
| `lighting_profiles.yaml` | Day/evening Hue profiles and per-zone manual override |
| `shading_v1.yaml` | Disabled-by-default sunset, night-window and morning shutter logic |
| `shading_reliability.yaml` | Stop at the travel limits and record Zigbee pairing events for the five roller shutters |
| `garage.yaml` | Garage cover and position feedback |
| `goe_charger.yaml` | Charger/controller customizations and energy dashboard sensors |
| `ev_dynamic_load_balancing.yaml` | Existing EV load-balancing configuration |
| `homekit.yaml` | House Main bridge, entity filters and HomeKit names |
| `zigbee2mqtt_deployment.yaml` | Configuration copy and add-on restart on HA startup |
| `backup.yaml` | Persistent notification on backup failure |

Keep HomeKit in one package, preserving the bridge name, port, filters and entity
settings. Feature packages do not create additional bridges.

- Review PRs before merging into `ha-config-house`; Git Pull deploys that branch.
  Check affected entities, references and config, then verify in HA after merge.
- Use English names for HomeKit, automations and scripts. Give new Zigbee devices
  a room-and-function name and readable HA entity IDs before use. Record the name
  under its IEEE address in `zigbee2mqtt_configuration.yaml`.
- Keep IDs when changing display names. If an entity ID or Zigbee2MQTT name needs
  to change, update its MQTT and HA dependencies in the same PR.

The `house-debug` YAML dashboard is a quick diagnostic entry point, with heating,
attention, energy and concise events together. It does not replace HomeKit or
change boiler/charger control. It replaces the separate EV dashboard in navigation;
the legacy Overview is hidden through HA's dashboard settings after deployment.
The user's sidebar also hides Energy, History and Media without disabling their
integrations. Daily/year-to-date consumption and the monthly 365-day overview use
the existing Energy source `sensor.grid_energy_consumed` and its `change`
statistics, preserving existing history and native energy units.
The 100 most recent observed events survive HA restarts; unavailable/recovery and
measurement-only changes are excluded. Mode and target changes are included.
The scrolling native journal uses Recorder history (72 hours), not that buffer.
Reasons are snapshots, not proof of causality
or physical burner operation. Relay history and power graphs use existing Recorder
data; event explanations start when the diagnostics package is deployed.
Attention covers explicit installed inputs/battery sensors, active smoke/water
alarms, open contacts over 20 minutes, heating safety/enable, active HVAC targets
at or below 8 C with current window context, charger faults, load balancing and shaft temperature below 3 C.
This is a dashboard indication, not a new notification or safety control.
The dashboard has two tabs: overview and combined history/details. Both downstairs
bathroom emitters are adjacent; room graphs also include boiler command and zone
status timelines. Shaft daily min/mean/max statistics cover 30 days; temperature
alone does not establish produce-storage suitability or humidity.

The main configuration retains installation settings, frontend/dashboard setup,
Recorder, logging and includes. `automations.yaml` remains an empty list available
to the UI editor; repository-managed automation belongs in the relevant package.
Device naming inventory remains in `customize.yaml`.

Window protection retains the original mode/target throughout reopening and delayed
TRV replies. It observes OFF before restoration, restores the mode before its
mode-specific target, and releases the backup after five seconds of confirmed
matching state (checked on subsequent state events or the minute reconciliation).
Unavailable valves and unknown/open contacts cannot complete restoration.
Intentionally OFF zones stay OFF. Existing mode-only blocks migrate without
inventing a target from the device's frost setting.

Preserve automation IDs and entity unique IDs when moving existing definitions.
This split changes organization only, not thresholds, triggers or actions.
Future shading packages should follow the same pattern; shading is currently a
design in the repository's `design/` directory and is not loaded by HA.

The Home Assistant validation workflow runs on PRs to `ha-config-house`. It runs
the shutter tests and checks the full house configuration in an isolated Home
Assistant Core container with fixture values. To run the shutter tests locally,
install PyYAML and Jinja2 and run `python tests/check_shading.py` from the root of
this branch.
