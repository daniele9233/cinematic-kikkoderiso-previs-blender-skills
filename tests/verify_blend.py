"""Validate integration invariants using a saved .blend, after reopening it."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

scene = bpy.context.scene
root = Path(bpy.data.filepath).parent
manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
assert manifest["qa_passed"]
assert len([obj for obj in scene.objects if obj.type == "CAMERA"]) == 1
assert scene.camera and scene.frame_end == manifest["frame_end"]
assert scene.render.fps == manifest["fps"]
assert (scene.render.resolution_x, scene.render.resolution_y) == tuple(manifest["resolution"])

scene.frame_set(scene.frame_start)
start = scene.camera.location.copy()
preset = manifest["preset"]
if preset == "mirrorless":
    obj = bpy.data.objects["Front retention ring"]
    home = obj.location.copy()
    scene.frame_set(manifest["markers_frame"]["Hold exploded"])
    assert (obj.location - home).length > 0.1
    scene.frame_set(scene.frame_end)
    assert (obj.location - home).length < 1e-6
    assert (scene.camera.location - start).length < 1e-6
else:
    scene.frame_set(scene.frame_end)
    assert (scene.camera.location - start).length > 1

if preset == "industrial":
    scene.frame_set(manifest["markers_frame"]["Carry"])
    wrist = bpy.data.objects["Joint 04 wrist"]
    part = bpy.data.objects["Workpiece"]
    assert (part.location - (wrist.matrix_world @ Vector((0, 0, -0.20)))).length < 1e-5

if preset == "custom":
    def pose_at(frame):
        scene.frame_set(frame)
        return scene.camera.location.copy(), bpy.data.objects["Carriage"].location.copy()

    earlier = pose_at(61)
    later = pose_at(71)
    assert all((a - b).length < 1e-6 for a, b in zip(earlier, later))
print("Verified", preset)
