"""Validate and load the declarative input before starting Blender."""
import json
from math import isfinite
from pathlib import Path

from timing import apply_speed_ramp

ROOT = Path(__file__).resolve().parents[1]
PRESETS = ("urban-fpv", "mirrorless", "industrial", "villa", "custom")
PROFILES = {"draft": (640, 360), "ltx": (1024, 576), "ltx-hd": (1920, 1088)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and isfinite(value)


def vector(value):
    return isinstance(value, list) and len(value) == 3 and all(map(number, value))


def keys(values, check, label):
    require(isinstance(values, list) and len(values) >= 2, f"{label} needs keyed pairs")
    require(all(isinstance(pair, list) and len(pair) == 2 and number(pair[0]) and check(pair[1])
                for pair in values), f"{label} keys need [progress, value] pairs")
    times = [pair[0] for pair in values]
    require(times[0] == 0 and times[-1] == 1 and
            all(a < b for a, b in zip(times, times[1:])), f"{label} must run from 0 to 1 in order")


def fields(mapping, allowed, label):
    require(isinstance(mapping, dict), f"{label} must be an object")
    extra = set(mapping) - set(allowed.split())
    require(not extra, f"Unknown {label} keys: {', '.join(sorted(extra))}")


def window(value):
    return (isinstance(value, list) and len(value) == 2 and all(map(number, value))
            and 0 <= value[0] < value[1] <= 1)


def resolve_spec(preset=None, source=None):
    changes = json.loads(source.read_text(encoding="utf-8-sig")) if source is not None else {}
    fields(changes, "preset fps frames style clearance limits beats speed_ramp camera options boxes", "shot")
    name = changes.get("preset") or preset
    require(name in PRESETS, f"Choose a preset from {', '.join(PRESETS)}")
    require(preset is None or preset == name, "The CLI preset and JSON preset differ")
    base = json.loads((ROOT / "assets" / f"{name}.json").read_text(encoding="utf-8"))
    fields(changes.get("camera", {}), "path orbit aim bank lens near_clip far_clip", "camera")
    camera = {**base.get("camera", {}), **changes.get("camera", {})}
    if "orbit" in changes.get("camera", {}):
        camera.pop("path", None)
    if "path" in changes.get("camera", {}):
        camera.pop("orbit", None)
    require(not {"path", "orbit"}.issubset(changes.get("camera", {})),
            "Specify a camera path or an orbit")
    spec = {**base, **changes, "camera": camera}
    for key in ("options", "limits"):
        fields(changes.get(key, {}), "spread opening closing gear_turns" if key == "options" else
               "max_speed_m_s max_turn_deg_per_frame", key)
        spec[key] = {**base.get(key, {}), **changes.get(key, {})}
    validate_spec(spec)
    return spec


def validate_spec(spec):
    require(type(spec["fps"]) is int and 12 <= spec["fps"] <= 60, "fps must be an integer in [12, 60]")
    require(type(spec["frames"]) is int and 9 <= spec["frames"] <= 961, "frames must be in [9, 961]")
    require(spec["style"] in ("neutral", "color"), "style must be neutral or color")
    require(number(spec["clearance"]) and spec["clearance"] > 0, "clearance must be positive")
    require(all(number(value) and value > 0 for value in spec["limits"].values()),
            "Motion limits must be positive")
    keys(spec["speed_ramp"], number, "speed_ramp")
    apply_speed_ramp(spec["speed_ramp"])
    beats = spec.get("beats", {})
    require(isinstance(beats, dict) and all(name and number(p) and 0 <= p <= 1
                                           for name, p in beats.items()), "Invalid story beats")
    camera = spec["camera"]
    keys(camera["aim"], vector, "camera.aim")
    if "path" in camera:
        path = camera["path"]
        require(isinstance(path, list) and len(path) >= 2 and all(map(vector, path)),
                "camera.path needs at least two XYZ points")
    else:
        orbit = camera["orbit"]
        fields(orbit, "center radius elevation start_degrees", "orbit")
        require(vector(orbit.get("center")) and number(orbit.get("radius")) and orbit["radius"] > 0
                and number(orbit.get("elevation")) and number(orbit.get("start_degrees", 0)),
                "Orbit requires center, positive radius and elevation")
    if "bank" in camera:
        keys(camera["bank"], number, "camera.bank")
    lens = camera.get("lens", 25)

    def valid_lens(value):
        return number(value) and 1 <= value <= 250

    if isinstance(lens, list):
        keys(lens, valid_lens, "camera.lens")
    else:
        require(valid_lens(lens), "camera.lens must be in [1, 250] mm")
    near, far = camera.get("near_clip", 0.02), camera.get("far_clip", 1200)
    require(number(near) and number(far) and 0.001 <= near < far, "Invalid clip bounds")
    options = spec["options"]
    opening = options.get("opening", [0.12, 0.50])
    closing = options.get("closing", [0.66, 0.97])
    require(window(opening) and (closing is None or window(closing) and opening[1] <= closing[0]),
            "Invalid opening or closing: use ordered non-overlapping intervals")
    require(number(options.get("spread", 1)) and 0.75 <= options.get("spread", 1) <= 2,
            "spread must be in [0.75, 2]")
    require(number(options.get("gear_turns", 2)), "gear_turns must be numeric")
    names = set()
    boxes = spec.get("boxes", [])
    require(isinstance(boxes, list), "boxes must be a list")
    for item in boxes:
        fields(item, "name center size color offset window", "box")
        name, size = item.get("name"), item.get("size")
        require(isinstance(name, str) and name and name not in names and len(name.encode("utf-8")) <= 60,
                "Box names must be distinct, nonempty and at most 60 bytes")
        names.add(name)
        require(vector(item.get("center")) and vector(size) and min(size) > 0,
                f"{name} needs center and positive size XYZ")
        if "offset" in item:
            require(vector(item["offset"]) and window(item.get("window", [0, 1])),
                    f"{name} has invalid movement")
        if "color" in item:
            tint = item["color"]
            require(vector(tint) and all(0 <= channel <= 1 for channel in tint), f"Invalid color for {name}")
    require(spec["preset"] != "custom" or boxes, "custom needs collision geometry")
