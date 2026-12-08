"""Geometry checks on evaluated Blender transforms at frames and subframes."""
from dataclasses import dataclass
from itertools import combinations
from math import ceil, degrees

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


@dataclass
class MeshBody:
    obj: object
    vertices: list
    faces: list
    tree: object
    minimum: object
    maximum: object


def evaluated_body(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    faces = [tuple(face.vertices) for face in mesh.polygons]
    low = Vector(tuple(min(point[i] for point in vertices) for i in range(3)))
    high = Vector(tuple(max(point[i] for point in vertices) for i in range(3)))
    return MeshBody(obj, vertices, faces, BVHTree.FromPolygons(vertices, faces), low, high)


def set_time(scene, sample):
    frame = int(sample)
    scene.frame_set(frame, subframe=sample - frame)
    return bpy.context.evaluated_depsgraph_get()


def distance_to_bounds(point, body):
    return sum(max(body.minimum[i] - point[i], point[i] - body.maximum[i], 0) ** 2
               for i in range(3)) ** 0.5


def signed_clearance(point, body):
    _, _, _, distance = body.tree.find_nearest(point)
    if distance <= 1e-8 or distance_to_bounds(point, body) > 0:
        return distance
    # An oblique parity ray avoids ambiguous nearest-face normals along edges
    # and correctly handles holes in closed meshes such as annuli.
    direction = Vector((1, 0.391741, 0.592619)).normalized()
    position = point.copy()
    crossings = 0
    epsilon = max(1e-7, (body.maximum - body.minimum).length * 1e-7)
    while True:
        hit, _, _, _ = body.tree.ray_cast(position, direction)
        if hit is None:
            break
        position = hit + direction * epsilon
        crossings += 1
    return -distance if crossings % 2 else distance


def animated(obj):
    while obj is not None:
        if obj.animation_data is not None or len(obj.constraints):
            return True
        obj = obj.parent
    return False


def validate_camera_path(scene, blockers, clearance, limits):
    """Check clearance of a spherical camera envelope and record motion peaks."""
    if clearance <= 0 or not blockers:
        raise ValueError("Camera QA needs geometry and a positive clearance")
    camera = scene.camera
    first, last = scene.frame_start, scene.frame_end
    depsgraph = set_time(scene, first)
    static = [evaluated_body(obj, depsgraph) for obj in blockers if not animated(obj)]
    moving = [obj for obj in blockers if animated(obj)]
    frames = []
    issues = []
    camera_cuts = [marker.name for marker in scene.timeline_markers
                   if marker.camera and first < marker.frame <= last and marker.camera != camera]
    if camera_cuts:
        issues.append({"reason": "camera cuts", "markers": camera_cuts})
    for frame in range(first, last + 1):
        depsgraph = set_time(scene, frame)
        evaluated = camera.evaluated_get(depsgraph)
        position = evaluated.matrix_world.translation.copy()
        orientation = evaluated.matrix_world.to_quaternion()
        frames.append((position, orientation))

    minimum = float("inf")
    speed_peak = (0.0, first)
    turn_peak = (0.0, first)
    fps = scene.render.fps / scene.render.fps_base
    samples = 0

    def inspect(sample):
        nonlocal samples, minimum
        samples += 1
        depsgraph = set_time(scene, sample)
        point = camera.evaluated_get(depsgraph).matrix_world.translation
        nearest, name = float("inf"), None
        for body in (*static, *(evaluated_body(obj, depsgraph) for obj in moving)):
            if distance_to_bounds(point, body) <= max(nearest, 0):
                distance = signed_clearance(point, body)
                if distance < nearest:
                    nearest, name = distance, body.obj.name
        minimum = min(minimum, nearest)
        if nearest < clearance and len(issues) < 40:
            issues.append({"frame": round(sample, 4), "object": name,
                           "clearance_m": round(nearest, 6), "reason": "camera clearance"})

    for i, ((a, qa), (b, qb)) in enumerate(zip(frames, frames[1:]), first):
        displacement = (b - a).length
        speed_peak = max(speed_peak, (displacement * fps, i))
        angle = degrees(qa.rotation_difference(qb).angle)
        turn_peak = max(turn_peak, (min(angle, 360 - angle), i))
        steps = max(4, ceil(displacement / (clearance * 0.5)))
        if steps > 128:
            issues.append({"frame": i, "reason": "camera exceeds subframe sampling limit"})
            break
        for step in range(steps):
            inspect(i + step / steps)
    inspect(last)
    if speed_peak[0] > limits.get("max_speed_m_s", float("inf")):
        issues.append({"frame": speed_peak[1], "reason": "camera speed limit"})
    if turn_peak[0] > limits.get("max_turn_deg_per_frame", 12):
        issues.append({"frame": turn_peak[1], "reason": "camera orientation step limit"})
    return {"passed": not issues, "samples": samples,
            "clearance_limit_m": clearance, "min_clearance_m": round(minimum, 6),
            "peak_speed_m_s": round(speed_peak[0], 4), "peak_speed_frame": speed_peak[1],
            "peak_turn_deg_per_frame": round(turn_peak[0], 4), "peak_turn_frame": turn_peak[1],
            "issues": issues}


def intersects(a, b):
    if any(a.maximum[i] <= b.minimum[i] + 1e-7 or b.maximum[i] <= a.minimum[i] + 1e-7
           for i in range(3)):
        return False
    return bool(a.tree.overlap(b.tree)) or (
        signed_clearance(a.vertices[0], b) < -1e-7
        or signed_clearance(b.vertices[0], a) < -1e-7)


def validate_collisions(scene, objects, substeps=4, ignore_pairs=(), against=()):
    """Test animated mesh pairs and optional fixed objects at sampled times.

    Supply closed, outward-oriented meshes. List only intentional contacts by name.
    """
    if substeps < 1:
        raise ValueError("substeps must be positive")
    first, last = scene.frame_start, scene.frame_end
    ignored = {frozenset(pair) for pair in ignore_pairs}
    issues = []
    samples = (last - first) * substeps + 1 if objects and len(objects) + len(against) > 1 else 0
    depsgraph = set_time(scene, first)
    fixed = [evaluated_body(obj, depsgraph) for obj in against]
    for step in range(samples):
        frame = first + step / substeps
        depsgraph = set_time(scene, frame)
        moving = [evaluated_body(obj, depsgraph) for obj in objects]
        pairs = combinations(moving, 2)
        for a, b in (*pairs, *((a, b) for a in moving for b in fixed)):
            if frozenset((a.obj.name, b.obj.name)) not in ignored and intersects(a, b):
                issues.append({"frame": frame, "objects": [a.obj.name, b.obj.name]})
                if len(issues) == 40:
                    return {"passed": False, "samples": step + 1, "issues": issues}
    return {"passed": not issues, "samples": samples, "issues": issues}
