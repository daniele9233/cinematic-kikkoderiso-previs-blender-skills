"""Arc-length camera paths and baked Blender animation."""
from bisect import bisect_left
from math import cos, radians, sin, tau

import bpy
from mathutils import Quaternion, Vector
from mathutils.geometry import interpolate_bezier

from timing import channels


def create_bezier_spline(scene, name, points, tension=0.8):
    """Create an editable curve and sample its cubic Bezier segments."""
    points = [Vector(point) for point in points]
    if len(points) < 2 or any((a - b).length < 1e-6 for a, b in zip(points, points[1:])):
        raise ValueError(f"{name} requires at least two distinct consecutive points")
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, (node, point) in enumerate(zip(spline.bezier_points, points)):
        previous = points[i - 1] if i else point
        following = points[i + 1] if i + 1 < len(points) else point
        direction = (following - previous).normalized()
        node.co = point
        node.handle_left_type = node.handle_right_type = "FREE"
        node.handle_left = point - direction * (point - previous).length * tension / 3
        node.handle_right = point + direction * (following - point).length * tension / 3

    guide = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(guide)
    guide.hide_render = True
    guide["previs_note"] = "Source spline for the baked camera. Rebuild to apply edits."
    nodes = spline.bezier_points
    samples = [nodes[0].co.copy()]
    for a, b in zip(nodes, list(nodes)[1:]):
        samples.extend(interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, 65)[1:])
    return guide, samples


def arc_sampler(samples):
    distances = [0.0]
    for a, b in zip(samples, samples[1:]):
        distances.append(distances[-1] + (b - a).length)

    def evaluate(progress):
        distance = min(1.0, max(0.0, progress)) * distances[-1]
        i = max(1, bisect_left(distances, distance))
        segment_length = distances[i] - distances[i - 1]
        if segment_length <= 1e-9:
            return samples[i].copy()
        return samples[i - 1].lerp(samples[i], (distance - distances[i - 1]) / segment_length)

    return evaluate


def create_orbit_360(center, radius, elevation, start_degrees=0):
    """Return exact periodic orbit points via a normalized-time callable."""
    if radius <= 0:
        raise ValueError("Orbit radius must be positive")
    center = Vector(center)
    start = radians(start_degrees)

    def evaluate(progress):
        angle = start + (progress % 1.0) * tau
        return center + Vector((radius * cos(angle), radius * sin(angle), elevation))

    return evaluate


def linear_keys(owner):
    """Set baked samples to linear with Blender 4.5+ layered actions."""
    animation = owner.animation_data
    curves = animation.action.layers[0].strips[0].channelbag(animation.action_slot).fcurves
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def create_camera_path(scene, clock, spec):
    """Bake a single camera with independent aim, roll and lens channels."""
    if "orbit" in spec:
        orbit = spec["orbit"]
        position = create_orbit_360(orbit["center"], orbit["radius"],
                                    orbit["elevation"], orbit.get("start_degrees", 0))
        create_bezier_spline(scene, "Camera orbit guide",
                             [position(i / 16) for i in range(17)])
    else:
        _, points = create_bezier_spline(scene, "Camera position guide", spec["path"])
        position = arc_sampler(points)

    aim = [(time, Vector(point)) for time, point in spec["aim"]]
    banks = spec.get("bank", [(0, 0), (1, 0)])
    lens = spec.get("lens", 25)
    lenses = [(0, lens), (1, lens)] if isinstance(lens, (int, float)) else lens

    data = bpy.data.cameras.new("Previs lens")
    camera = bpy.data.objects.new("Previs camera", data)
    scene.collection.objects.link(camera)
    data.clip_start = spec.get("near_clip", 0.02)
    data.clip_end = spec.get("far_clip", 1200)
    data.sensor_width = 36
    data.sensor_fit = "HORIZONTAL"
    data.dof.use_dof = False
    camera.rotation_mode = "QUATERNION"
    scene.camera = camera

    previous = None
    for frame in range(scene.frame_start, scene.frame_end + 1):
        progress = clock(frame)
        camera.location = position(progress)
        direction = channels(aim, progress) - camera.location
        if direction.length <= 1e-6:
            raise ValueError(f"Camera and aim coincide on frame {frame}")
        orientation = direction.to_track_quat("-Z", "Y")
        orientation @= Quaternion((0, 0, 1), radians(channels(banks, progress)))
        if previous is not None:
            orientation.make_compatible(previous)
        camera.rotation_quaternion = orientation
        previous = orientation.copy()
        data.lens = channels(lenses, progress)
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        data.keyframe_insert(data_path="lens", frame=frame)

    linear_keys(camera)
    linear_keys(data)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
    return camera
