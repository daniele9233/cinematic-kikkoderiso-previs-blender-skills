"""Original procedural blockouts, in meters."""
from dataclasses import dataclass, field
from math import cos, radians, sin, tau

import bpy
from mathutils import Vector

from camera import linear_keys
from timing import channels, ease_interval

DARK = (0.25, 0.27, 0.30)
MID = (0.49, 0.52, 0.55)
LIGHT = (0.74, 0.75, 0.76)
ACCENT = (0.88, 0.48, 0.24)


@dataclass
class Layout:
    blockers: list = field(default_factory=list)
    components: list = field(default_factory=list)
    fixtures: list = field(default_factory=list)
    payloads: list = field(default_factory=list)


@dataclass(frozen=True)
class Component:
    obj: object
    home: Vector
    offset: Vector
    window: tuple


def color(obj, value):
    obj.color = (*value, 1)
    return obj


def box(name, location, size, tint=MID):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    # Bake dimensions into vertices. Local scale remains one for parented rigs.
    for vertex in obj.data.vertices:
        for i in range(3):
            vertex.co[i] *= size[i]
    return color(obj, tint)


def cylinder(name, location, radius, depth, tint=MID, axis="Z"):
    rotation = (radians(90), 0, 0) if axis == "Y" else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth,
                                      location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    return color(obj, tint)


def round_mesh(name, location, outer_radii, inner, depth, tint, axis="Z"):
    """Build a watertight annulus, optionally with a toothed outside profile."""
    count = len(outer_radii)
    vertices = []
    for z, radii in [(-depth / 2, outer_radii), (depth / 2, outer_radii),
                     (-depth / 2, [inner] * count), (depth / 2, [inner] * count)]:
        for i, radius in enumerate(radii):
            angle = tau * i / count
            vertices.append((radius * cos(angle), radius * sin(angle), z))
    faces = []
    for i in range(count):
        j = (i + 1) % count
        faces.extend([(i, j, count + j, count + i),
                      (count + i, count + j, 3 * count + j, 3 * count + i),
                      (2 * count + i, 3 * count + i, 3 * count + j, 2 * count + j),
                      (i, 2 * count + i, 2 * count + j, j)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if axis == "Y":
        obj.rotation_euler.x = radians(90)
    return color(obj, tint)


def ring(name, location, radius, inner, depth, tint=MID):
    return round_mesh(name, location, [radius] * 40, inner, depth, tint, "Y")


def add_box(layout, name, location, size, tint=MID):
    obj = box(name, location, size, tint)
    layout.blockers.append(obj)
    return obj


def urban_fpv(layout, options):
    add_box(layout, "Terrain", (0, 0, -0.5), (170, 170, 1), DARK)
    add_box(layout, "Threshold left pier", (-3.5, -12, 3), (3, 5, 6), LIGHT)
    add_box(layout, "Threshold right pier", (3.5, -12, 3), (3, 5, 6), LIGHT)
    add_box(layout, "Threshold lintel", (0, -12, 6.3), (10, 5, 0.65), LIGHT)
    for x in (-1.6, 1.6):
        add_box(layout, f"Bollard {x}", (x, -8, 0.65), (0.35, 0.35, 1.3), ACCENT)
    add_box(layout, "Canyon left", (-9, -15, 11), (8, 18, 22), MID)
    add_box(layout, "Canyon right", (10, -16, 15), (9, 20, 30), MID)
    add_box(layout, "Landmark tower", (7, 9, 12), (9, 10, 24), LIGHT)
    add_box(layout, "Tower crown", (7, 9, 25.3), (6.6, 7.6, 2.6), LIGHT)
    for z in range(3, 24, 3):
        add_box(layout, f"Tower floor band {z}", (7, 9, z), (9.2, 10.2, 0.28), DARK)
    for index, (x, y, height) in enumerate(
            [(-18, 5, 16), (-16, 19, 34), (-2, 30, 29), (14, 31, 39),
             (27, 12, 37), (25, -11, 23), (38, 23, 31), (-30, -10, 28)]):
        add_box(layout, f"Skyline {index}", (x, y, height / 2), (7, 8, height), MID)
    for y in range(-28, 29, 4):
        box(f"Lane marking {y}", (0, y, 0.014), (0.12, 1.9, 0.018), LIGHT)


def bake_components(scene, clock, components, opening, closing=None):
    if closing is not None and closing[0] < opening[1]:
        raise ValueError("Closing must start after separation")
    for item in components:
        delay, finish = item.window
        if not 0 <= delay < finish <= 1:
            raise ValueError(f"{item.obj.name} has an invalid explosion window")
        for frame in range(scene.frame_start, scene.frame_end + 1):
            progress = clock(frame)
            expanded = ease_interval(progress, *opening)
            if closing is not None and progress >= closing[0]:
                expanded = 1 - ease_interval(progress, *closing)
            item.obj.location = item.home + item.offset * ease_interval(expanded, delay, finish)
            item.obj.keyframe_insert(data_path="location", frame=frame)
        linear_keys(item.obj)


def create_exploded_view(scene, clock, components, opening=(0.12, 0.60)):
    """Separate components using local-axis offsets and staggered windows."""
    bake_components(scene, clock, components, opening)


def assemble_components(scene, clock, components, opening=(0.12, 0.52), closing=(0.66, 0.97)):
    """Bake separation, hold and reverse order reassembly, preserving home transforms."""
    bake_components(scene, clock, components, opening, closing)


def mirrorless(layout, options):
    # Front is -Y. Gaps in the chassis are physical openings.
    box("Chassis top", (0, 0.003, 0.034), (0.138, 0.052, 0.012), DARK)
    box("Chassis base", (0, 0.003, -0.035), (0.138, 0.052, 0.012), DARK)
    box("Left chassis rail", (-0.059, 0.003, 0), (0.020, 0.052, 0.058), DARK)
    box("Right grip", (0.069, -0.004, 0), (0.030, 0.070, 0.076), DARK)
    box("Viewfinder housing", (0, 0.005, 0.046), (0.044, 0.044, 0.016), DARK)
    cylinder("Shutter dial", (0.063, -0.004, 0.041), 0.010, 0.007, LIGHT)
    ring("Fixed mount", (0, -0.036, 0), 0.039, 0.033, 0.010, LIGHT)

    def component(obj, offset, window):
        layout.components.append(Component(obj, obj.location.copy(), Vector(offset), window))

    spread = options.get("spread", 1.0)
    if not 0.75 <= spread <= 2:
        raise ValueError("mirrorless spread must be in [0.75, 2]")
    component(ring("Front retention ring", (0, -0.147, 0), 0.038, 0.032, 0.008, MID),
              (0, -0.138 * spread, 0), (0, 0.62))
    component(cylinder("Front optical group", (0, -0.133, 0), 0.030, 0.010, ACCENT, "Y"),
              (0, -0.109 * spread, 0), (0.12, 0.72))
    component(ring("Lens barrel", (0, -0.090, 0), 0.046, 0.031, 0.056, DARK),
              (0, -0.074 * spread, 0), (0.23, 0.81))
    component(box("Mechanical shutter", (0, -0.025, 0), (0.051, 0.005, 0.040), MID),
              (0, -0.092 * spread, 0), (0.44, 0.94))
    component(box("Full-frame sensor", (0, -0.014, 0), (0.036, 0.005, 0.024), ACCENT),
              (0, -0.056 * spread, 0), (0.57, 1))
    component(box("Main PCB", (0, 0.013, 0), (0.087, 0.004, 0.050), MID),
              (0, 0.056 * spread, 0), (0.22, 0.84))
    component(box("Rear panel and display", (0, 0.033, 0), (0.137, 0.009, 0.069), LIGHT),
              (0, 0.114 * spread, 0), (0.09, 0.70))
    for x in (-0.046, 0.046):
        for z in (-0.027, 0.027):
            component(cylinder(f"Mount screw {x:+.3f} {z:+.3f}", (x, -0.033, z),
                               0.0028, 0.009, LIGHT, "Y"),
                      (x * 0.65 * spread, -0.055 * spread, z * 0.65 * spread), (0.05, 0.76))
    layout.blockers.extend(item.obj for item in layout.components)
    layout.blockers.extend(obj for obj in bpy.context.scene.objects
                           if obj.type == "MESH" and obj not in layout.blockers)
    add_box(layout, "Studio floor", (0, 0, -0.09), (4, 4, 0.01), MID)


def villa(layout, options):
    add_box(layout, "Terrain", (0, 0, -0.25), (65, 65, 0.5), MID)
    add_box(layout, "Ground slab", (0, 1, 0.07), (9, 12, 0.14), LIGHT)
    for x in (-2.85, 2.85):
        add_box(layout, f"Front wall {x}", (x, -5, 1.55), (3.3, 0.26, 3), LIGHT)
    add_box(layout, "Entrance header", (0, -5, 2.85), (2.4, 0.26, 0.4), LIGHT)
    add_box(layout, "West wall", (-4.5, 1, 1.55), (0.26, 12, 3), LIGHT)
    for y in (-3.7, 0.2, 4.1, 6.2):
        add_box(layout, f"East pier {y}", (4.5, y, 1.57), (0.26, 0.43, 3.02), LIGHT)
    add_box(layout, "East header", (4.5, 1, 2.9), (0.28, 12, 0.35), LIGHT)
    add_box(layout, "Living bench", (-2.7, -1.6, 0.46), (1.4, 2.5, 0.65), DARK)
    add_box(layout, "Kitchen island", (2.8, 0.0, 0.62), (1.2, 2.1, 1.0), MID)
    add_box(layout, "Ground floor rear wall", (0, 7, 1.55), (9, 0.23, 3), LIGHT)
    add_box(layout, "Mezzanine west", (-3.03, 1, 3.01), (2.94, 12, 0.18), LIGHT)
    add_box(layout, "Mezzanine east", (3.03, 1, 3.01), (2.94, 12, 0.18), LIGHT)
    for i in range(15):
        top = 0.14 + (i + 1) * 0.197
        y = 0.34 + i * 0.36
        add_box(layout, f"Stair tread {i + 1:02d}", (0, y, top / 2), (2.24, 0.36, top), LIGHT)
    add_box(layout, "Upper landing", (0, 6.38, 3.01), (3.25, 1.72, 0.18), LIGHT)
    for x in (-2.85, 2.85):
        add_box(layout, f"Terrace jamb wall {x}", (x, 7.08, 4.4), (3.3, 0.21, 2.7), LIGHT)
    add_box(layout, "Terrace door header", (0, 7.08, 5.57), (2.4, 0.21, 0.37), LIGHT)
    add_box(layout, "Terrace deck", (0, 9.18, 3.01), (9, 4.2, 0.18), LIGHT)
    add_box(layout, "Terrace parapet", (0, 11.32, 3.55), (9, 0.22, 0.90), MID)
    for x in (-4.4, 4.4):
        add_box(layout, f"Side terrace parapet {x}", (x, 9.18, 3.55), (0.22, 4.2, 0.90), MID)
    add_box(layout, "Main flat roof", (0, 1, 6.05), (9.5, 12.45, 0.23), LIGHT)
    for x in (-3.82, 0, 3.82):
        add_box(layout, f"Upper front pier {x}", (x, -5, 4.46), (1.34, 0.26, 2.92), LIGHT)
    add_box(layout, "Upper front sill", (0, -5, 3.23), (9, 0.26, 0.45), LIGHT)
    add_box(layout, "Upper front header", (0, -5, 5.73), (9, 0.28, 0.46), LIGHT)
    add_box(layout, "Upper west wall", (-4.5, 1, 4.49), (0.26, 12, 2.94), LIGHT)
    for y in (-3.7, 0.2, 4.1, 6.2):
        add_box(layout, f"Upper east pier {y}", (4.5, y, 4.49), (0.26, 0.43, 2.94), LIGHT)
    for y in range(-11, -5):
        box(f"Entry paver {y}", (0, y, 0.035), (2.65, 0.91, 0.07), LIGHT)
    add_box(layout, "Low pool edge", (2.5, 15, 0.14), (8.5, 3.8, 0.28), LIGHT)
    box("Pool surface", (2.5, 15, 0.285), (8.1, 3.42, 0.012), DARK)
    for i, (x, y, height) in enumerate([(-7, 10, 4), (7.2, 12, 4.8), (-9, 18, 5), (8, 21, 6.0), (0, 23, 4.8)]):
        layout.blockers.append(cylinder(f"Garden trunk {i}", (x, y, height / 2), 0.16, height, DARK))
        layout.blockers.append(cylinder(f"Tree canopy {i}", (x, y, height - 0.55), 0.8, 1.5, MID))


def empty(name, local, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = local
    obj.empty_display_size = 0.18
    return obj


def industrial(layout, options):
    add_box(layout, "Cell floor", (0, 0, -0.13), (28, 24, 0.26), MID)
    add_box(layout, "Rear wall", (0, 5.2, 2.3), (15, 0.25, 4.6), LIGHT)
    add_box(layout, "Machine pedestal", (0, 0, 0.34), (1.35, 1.35, 0.68), DARK)
    add_box(layout, "Infeed table", (2.24, 0, 0.45), (1.25, 1.05, 0.20), DARK)
    add_box(layout, "Outfeed table", (0, 2.24, 0.45), (1.05, 1.25, 0.20), DARK)
    for direction in (0, 1):
        for index in range(6):
            offset = 1.75 + index * 0.18
            center = (offset, 0, 0.60) if not direction else (0, offset, 0.60)
            size = (0.12, 0.92, 0.06) if not direction else (0.92, 0.12, 0.06)
            add_box(layout, f"Conveyor roller {direction}-{index}", center, size, MID)
    add_box(layout, "Gearbox plinth", (-1.88, 1.72, 0.39), (1.7, 1.10, 0.78), DARK)
    add_box(layout, "Gearbox cover plate", (-1.88, 1.72, 0.805), (1.75, 1.15, 0.065), LIGHT)
    for number, (x, y) in enumerate([(2.83,-0.43),(1.68,-0.43),(2.83,0.43),(1.68,0.43),
                                    (-0.43,2.83),(-0.43,1.68),(0.43,2.83),(0.43,1.68)]):
        add_box(layout, f"Conveyor leg {number}", (x, y, 0.2), (0.09, 0.09, 0.4), DARK)
    layout.fixtures.extend(layout.blockers)
    base = empty("Joint 01 yaw", (0, 0, 0.75))
    shoulder = empty("Joint 02 shoulder", (0, 0, 0.30), base)
    elbow = empty("Joint 03 elbow", (1.45, 0, 0), shoulder)
    wrist = empty("Joint 04 wrist", (1.13, 0, 0), elbow)
    for parent, name, center, size, tint in [
        (base, "Turret", (0, 0, 0), (0.86, 0.86, 0.28), DARK),
        (shoulder, "Upper arm", (0.68, 0, 0), (1.52, 0.32, 0.3), ACCENT),
        (elbow, "Forearm", (0.54, 0, 0), (1.19, 0.24, 0.22), ACCENT),
        (wrist, "Gripper body", (0, 0, -0.09), (0.27, 0.36, 0.18), DARK),
    ]:
        add_box(layout, name, center, size, tint).parent = parent
    jaws = []
    for side in (-1, 1):
        jaw = add_box(layout, f"Gripper finger {side:+}", (0, side * 0.16, -0.23),
                      (0.12, 0.07, 0.18), LIGHT)
        jaw.parent = wrist
        jaws.append(jaw)
    part = add_box(layout, "Workpiece", (0, 0, 0), (0.30, 0.25, 0.22), ACCENT)
    layout.payloads.append(part)
    gear_a = round_mesh("Drive gear 16T", (-2.2, 1.72, 0.90),
                        [0.38, 0.44, 0.44, 0.38] * 16, 0.10, 0.12, DARK)
    gear_b = round_mesh("Driven gear 12T", (-1.51, 1.72, 0.90),
                        [0.30, 0.35, 0.35, 0.30] * 12, 0.08, 0.12, LIGHT)
    layout.blockers.extend((gear_a, gear_b))

    def pose(p):
        lift = channels([(0, 0), (0.22, 0), (0.43, 1), (0.58, 1), (0.77, 0), (0.88, 0), (1, 0.65)], p)
        yaw = channels([(0, 0), (0.36, 0), (0.69, 90), (1, 90)], p)
        shoulder_pitch = -26 - 18 * lift
        elbow_pitch = 65 - 12 * lift
        base.rotation_euler.z = radians(yaw)
        shoulder.rotation_euler.y = radians(shoulder_pitch)
        elbow.rotation_euler.y = radians(elbow_pitch)
        wrist.rotation_euler.y = radians(-shoulder_pitch - elbow_pitch)
        gap = channels([(0, 0.205), (0.12, 0.205), (0.22, 0.16),
                        (0.77, 0.16), (0.88, 0.205), (1, 0.205)], p)
        for side, jaw in zip((-1, 1), jaws):
            jaw.location.y = side * gap

    def animate(scene, clock):
        def workpiece_position(p):
            pose(p)
            bpy.context.view_layer.update()
            return wrist.matrix_world @ Vector((0, 0, -0.20))

        pickup, release = 0.22, 0.77
        start = workpiece_position(pickup)
        end = workpiece_position(release)
        turns = options.get("gear_turns", 2)
        for frame in range(scene.frame_start, scene.frame_end + 1):
            p = clock(frame)
            if p < pickup:
                part.location = start
            elif p > release:
                part.location = end
            else:
                part.location = workpiece_position(p)
            pose(p)
            part.rotation_euler.z = base.rotation_euler.z if pickup <= p <= release else (
                0 if p < pickup else radians(90))
            gear_a.rotation_euler.z = p * turns * tau
            gear_b.rotation_euler.z = radians(15) - p * turns * tau * 16 / 12
            for obj in (base, shoulder, elbow, wrist, part, gear_a, gear_b):
                obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            for obj in (part, *jaws):
                obj.keyframe_insert(data_path="location", frame=frame)
        for obj in (base, shoulder, elbow, wrist, part, gear_a, gear_b, *jaws):
            linear_keys(obj)

    return animate


BUILDERS = {"urban-fpv": urban_fpv, "mirrorless": mirrorless,
            "industrial": industrial, "villa": villa}


def build_layout(scene, clock, spec):
    layout = Layout()
    preset = spec["preset"]
    options = spec.get("options", {})
    if preset != "custom":
        animate = BUILDERS[preset](layout, options)
        if animate is not None:
            animate(scene, clock)
    extra_motion = []
    for item in spec.get("boxes", []):
        obj = add_box(layout, item["name"], item["center"], item["size"], item.get("color", MID))
        if "offset" in item:
            component = Component(obj, obj.location.copy(), Vector(item["offset"]),
                                  tuple(item.get("window", [0, 1])))
            extra_motion.append(component)
    layout.components.extend(extra_motion)
    if layout.components:
        opening = options.get("opening", [0.12, 0.50])
        closing = options.get("closing", [0.66, 0.97])
        if closing is None:
            create_exploded_view(scene, clock, layout.components, opening)
        else:
            assemble_components(scene, clock, layout.components, opening, closing)
    return layout
