---
name: home-assistant-gitops
description: Change, validate, review, and deploy house Home Assistant configuration in etancik/home-automation.
---

# House Home Assistant GitOps

Read [AGENTS.md](../../../AGENTS.md) for the branch and authorization rules and [README.md](../../../README.md) for the commands and deployment checklist. Use the actual checkout path and current GitHub refs. Review the relevant YAML and recent PRs before changing behavior. If a separate local copy of this skill exists, use these repository instructions for this checkout's branch layout and validation.

Prefer packages for house behavior. Use the HA or Zigbee2MQTT UI for integration-owned settings and pairing. Before migrating an automation from the UI to Git, identify the legacy entity IDs and provide a handover that prevents duplicate actions. For entity renames, review the entity registry, dashboard and automation references, and HomeKit exports.

- HA startup copies the versioned Zigbee2MQTT configuration into the add-on. Keep the corresponding file in sync with authorized live Zigbee changes and preserve existing settings and calibration.
- Identify Zigbee devices by IEEE address and model. Verify the device's current exposes and read settings back after an authorized change. Keep Hue powered and use detached switch actions to control the light entities.
- Keep user-facing HomeKit accessories on the explicit whitelist. Use HA for internal groups and helpers. Preserve HomeKit pairing during migrations.
- HA cover position 0 is closed and 100 is open. For shutter changes, verify endpoint behavior and consider brief endpoint reports and intermediate positions.
- For history queries, pass an explicit end time and report in Europe/Prague. Distinguish recorded states, inferences, automation actions, and observed delivery.

## Live diagnostics

Use the configured [1Password service account](../../../README.md#read-live-home-assistant-from-windows) for live HA reads. Run `tools/ha-read.ps1` without `-Setup` on an initialized PC. Use `-Setup` for first-time provisioning or service-account token rotation. Keep the service-account token in the per-user credential store and fetch the HA token from the dedicated vault when needed. Keep both tokens out of chat, Git, commands and reports.

- Use entity states and the Recorder history for reported position and movement. Use Logbook or automation traces to establish when HA triggered an automation and which entity it targeted.
- For shutter OTA investigations, record the installed and target versions per shutter. Compare completion and Zigbee interview times with later movement, endpoint STOP and availability records. Use `sensor.shading_zigbee_events` and the Zigbee2MQTT add-on log to distinguish a successful interview from a failed interview or a device leaving the network.
- A successful update and interview establish communication after OTA. Report whether a later endpoint and opposite-direction press have actually been observed.

Local validation needs Git, Python, Docker and access to the dependency registries.
