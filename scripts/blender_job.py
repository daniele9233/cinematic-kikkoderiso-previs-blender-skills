"""Entry point executed by Blender in an isolated factory-startup process."""
import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from camera import create_camera_path
from export import configure_clay, render_clay_preview, write_json
from qa import validate_camera_path, validate_collisions
from scenes import build_layout
from timing import sync_animation_clock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    job = json.loads(args.job.read_text(encoding="utf-8"))
    output = args.job.parent
    spec = job["shot"]
    scene = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene.frame_start = 1
    scene.frame_end = spec["frames"]
    scene.render.fps = spec["fps"]
    scene.render.fps_base = 1
    scene.unit_settings.system = "METRIC"
    clock = sync_animation_clock(scene.frame_start, scene.frame_end, spec["speed_ramp"])
    layout = build_layout(scene, clock, spec)
    create_camera_path(scene, clock, spec["camera"])
    for label, p in spec.get("beats", {}).items():
        frame = min(range(1, spec["frames"] + 1), key=lambda frame: abs(clock(frame) - p))
        scene.timeline_markers.new(label, frame=frame)

    configure_clay(scene, *job["resolution"], spec["style"])
    camera = validate_camera_path(scene, layout.blockers, spec["clearance"], spec["limits"])
    collision_against = []
    if spec["preset"] == "custom":
        moving = {item.obj for item in layout.components}
        collision_against = [blocker for blocker in layout.blockers if blocker not in moving]
    components = validate_collisions(scene, [item.obj for item in layout.components],
                                     against=collision_against)
    components["scope"] = ("moving parts and fixed custom boxes" if collision_against
                           else "pairs of animated separation components")
    payload = validate_collisions(scene, layout.payloads, against=layout.fixtures)
    payload["scope"] = "workpieces against cell fixtures"
    passed = camera["passed"] and components["passed"] and payload["passed"]
    write_json(output / "qa.json", {"passed": passed, "camera": camera,
                                   "components": components, "payload": payload})

    scene.frame_set(scene.frame_start)
    scene.render.filepath = "//frames/clay_"
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "shot.blend"))
    artifacts = {}
    if passed or job["render_failed"]:
        artifacts = render_clay_preview(scene, output, job["render"], job["ffmpeg"], job["ffprobe"])

    fps, frames = spec["fps"], spec["frames"]
    write_json(output / "manifest.json", {
        "preset": spec["preset"], "profile": job["profile"], "clay_style": spec["style"],
        "qa_passed": passed, "fps": fps, "frame_start": 1, "frame_end": frames,
        "duration_s": frames / fps, "last_frame_time_s": (frames - 1) / fps,
        "resolution": list(job["resolution"]),
        "ltx_geometry_compatible": frames % 8 == 1 and all(n % 64 == 0 for n in job["resolution"]),
        "markers_frame": {marker.name: marker.frame for marker in scene.timeline_markers},
        "blender": bpy.app.version_string, "blend": "shot.blend", "qa": "qa.json", **artifacts,
    })
    if not passed:
        raise RuntimeError("Previs QA failed. Review qa.json and revise the shot.")


if __name__ == "__main__":
    main()
