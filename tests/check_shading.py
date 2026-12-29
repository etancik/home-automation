"""Exercise the shutter templates with simulated Home Assistant states and MQTT events."""

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

class ConfigLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            assert key not in result, f"Duplicate YAML key: {node.start_mark}: {key}"
            result[key] = self.construct_object(value_node, deep=deep)
        return result

ConfigLoader.add_multi_constructor("!", lambda loader, name, node: loader.construct_scalar(node))
def load(file):
    return yaml.load(Path(file).read_text(encoding="utf-8"), Loader=ConfigLoader)

package = load("packages/shading_reliability.yaml")
stop, journal = package["automation"]
sensor = package["template"][0]["sensor"][0]
dashboard = load("dashboards/house_debug.yaml")
inventory = load("zigbee2mqtt_configuration.yaml")["devices"]
for path in ("configuration.yaml", "packages/shading_v1.yaml"):
    load(path)
assert load("automations.yaml") == []
assert stop["mode"] == "parallel" and stop["max"] == 5
rooms = {item["id"] for item in stop["triggers"]}
assert rooms == {"bedroom", "kids_room", "kitchen", "living_room", "workshop"}
assert all(t["for"] == {"seconds": 10} for t in stop["triggers"])
assert journal["triggers"] == [{"trigger": "mqtt", "topic": "zigbee2mqtt/bridge/event"}]
assert {key for key, device in inventory.items() if "MINI-ZBRBS-E" in device.get("description", "")} == set(journal["variables"]["shutter_entities"])
assert sensor["default_entity_id"] == "sensor.shading_zigbee_events"

states, attributes = {}, {}
env = Environment(loader=FileSystemLoader("custom_templates"), undefined=StrictUndefined)
env.globals.update(states=lambda e: states.get(e, "unknown"),
                   is_state=lambda e, value: states.get(e) == value,
                   state_attr=lambda e, attr: attributes.get(e, {}).get(attr),
                   as_timestamp=lambda value: datetime.fromisoformat(value).timestamp(),
                   now=lambda: datetime(2026, 12, 29, 18, 0, tzinfo=timezone.utc))
env.filters["bool"] = lambda value: str(value).strip().lower() == "true"
env.filters["timestamp_custom"] = lambda value, fmt: datetime.fromtimestamp(value, tz=timezone.utc).strftime(fmt)
def render(template, **context):
    return env.from_string(template).render(**context).strip()
def native(template, **context):
    result = render(template, **context)
    if result.lower().startswith("0x"):
        return result
    try:
        return ast.literal_eval(result)
    except (ValueError, SyntaxError):
        return result

cases = [
    (100, "forward", "open", True), (0, "reverse", "closed", True),
    (65, "reverse", "closing", False), (100, "reverse", "open", False),
    (0, "forward", "closed", False), (0, "stop", "closed", False),
    (100, "forward", "opening", False), (0, "reverse", "unavailable", False),
    (None, "reverse", "closed", False), (100, "unavailable", "open", False),
]
for trigger in stop["triggers"]:
    room = trigger["id"]
    cover = f"cover.{room}_roller_shutter"
    movement = f"sensor.{room}_roller_shutter_moving"
    ctx = {"trigger": {"id": room}}
    assert render(stop["actions"][0]["target"]["entity_id"], **ctx) == cover
    for pos, moving, cover_state, expected in cases:
        attributes[cover] = {"current_position": pos}
        states[movement], states[cover] = moving, cover_state
        assert native(trigger["value_template"]) is expected, (room, pos, moving, cover_state)
        assert native(stop["conditions"][0]["value_template"], **ctx) is expected
    for legacy in ("on", "off", "unknown"):
        states["automation.dilnicka_stop_po_dojezdu_rolety"] = legacy
        assert native(stop["conditions"][1]["value_template"], **ctx) is not (room == "workshop" and legacy == "on")
assert native(stop["conditions"][0]["value_template"]) is False

def pairing(packet):
    ctx = {"trigger": {"payload_json": packet}}
    for key, value in journal["variables"].items():
        ctx[key] = native(value, **ctx) if isinstance(value, str) else value
    return ctx, native(journal["conditions"][0]["value_template"], **ctx)
events = []
for ieee in journal["variables"]["shutter_entities"]:
    for type_, status, expected in [
        ("device_leave", "", True), ("device_joined", "", True),
        ("device_interview", "failed", True), ("device_interview", "successful", True),
        ("device_interview", "started", False), ("device_announce", "", False),
    ]:
        context, accepted = pairing({"type": type_, "data": {"ieee_address": ieee.upper(), "status": status,
                   "friendly_name": inventory[ieee]["friendly_name"] if type_ != "device_joined" else None}})
        assert accepted is expected, (ieee, type_, status)
        if not accepted:
            continue
        for key, value in journal["actions"][0]["variables"].items():
            context[key] = native(value, **context)
        event = {key: native(value, **context) for key, value in journal["actions"][1]["event_data"].items()}
        assert event["ieee"] == ieee and event["message"]
        assert event["device_name"] == inventory[ieee]["friendly_name"]
        events.append(event)
        for legacy in ("on", "off"):
            states["automation.rolety_zaznam_odchodu_ze_zigbee"] = legacy
            create, clear = [native(b["conditions"], **context) for b in journal["actions"][2]["choose"]]
            assert create is (status == "failed" or (type_ == "device_leave" and legacy == "off"))
            assert clear is (status == "successful")
for invalid in (None, "not json", {}, {"data": []}, {"type": "device_leave", "data": {"ieee_address": "0x0"}}):
    assert pairing(invalid)[1] is False

ieee = "0x20a716fffe3ffa73"
for report, ha_label, expected in [
    ("Workshop Zigbee Name", "HA Label", "Workshop Zigbee Name"),
    ("0X20A716FFFE3FFA73", "HA Label", "HA Label"),
    (None, None, "Workshop Roller Shutter"),
]:
    attributes["cover.workshop_roller_shutter"] = {"friendly_name": ha_label}
    context, accepted = pairing({"type": "device_leave", "data": {"ieee_address": ieee, "friendly_name": report}})
    assert accepted
    for name, value in journal["actions"][0]["variables"].items():
        context[name] = native(value, **context)
    notification = journal["actions"][2]["choose"][0]["sequence"][0]["data"]
    assert native(notification["title"], **context).startswith(expected)
    assert f"IEEE address: `{ieee}`" in render(notification["message"], **context)
saved = [{"kind": "old"}] * 50
ctx = {"trigger": {"event": {"data": MappingProxyType(events[-1])}}, "this": SimpleNamespace(attributes={"events": saved})}
buffer = native(sensor["attributes"]["events"], **ctx)
assert len(buffer) == 50 and buffer[0] == events[-1]
card = next(card for section in dashboard["views"][0]["sections"]
            for card in section["cards"] if card.get("title") == "Shutters · Zigbee")
attributes["sensor.shading_zigbee_events"] = {"events": events}
assert render(card["content"]).count("** ·") == 12
attributes.clear()
assert "since deployment" in render(card["content"])

print("YAML and inventory OK; 50 travel cases for 5 shutters; 30 MQTT scenarios plus 5 malformed/unknown inputs; notification migration, event buffer and dashboard rendering OK.")
