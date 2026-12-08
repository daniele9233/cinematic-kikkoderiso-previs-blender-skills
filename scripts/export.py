"""Workbench clay plate, matching keyframes and verified H.264 encode."""
import json
from pathlib import Path
import subprocess

import bpy


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def configure_clay(scene, width, height, style):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "SINGLE" if style == "neutral" else "OBJECT"
    shading.single_color = (0.66, 0.66, 0.66)
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.2
    shading.curvature_valley_factor = 1.1
    shading.show_object_outline = False
    shading.background_type = "WORLD"
    scene.world.color = (0.27, 0.27, 0.27)
    scene.display.render_aa = "8"


def render_clay_preview(scene, output, mode, ffmpeg=None, ffprobe=None):
    """Export stills and optionally a complete, verified CFR MP4 from PNGs."""
    first, last = scene.frame_start, scene.frame_end
    middle = (first + last) // 2
    labels = {"first": first, "middle": middle, "last": last}
    artifacts = {}
    if mode == "stills":
        cache = {}
        for label, frame in labels.items():
            path = output / f"clay_{label}.png"
            if frame in cache:
                path.write_bytes(cache[frame].read_bytes())
            else:
                scene.frame_set(frame)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                cache[frame] = path
            artifacts[label] = path.name
    elif mode == "video":
        frames = output / "frames"
        frames.mkdir()
        scene.render.filepath = str(frames / "clay_")
        bpy.ops.render.render(animation=True)
        for frame in range(first, last + 1):
            if not (frames / f"clay_{frame:04d}.png").is_file():
                raise RuntimeError(f"Missing rendered frame {frame}")
        for label, frame in labels.items():
            path = output / f"clay_{label}.png"
            path.write_bytes((frames / f"clay_{frame:04d}.png").read_bytes())
            artifacts[label] = path.name

        encoded = output / "layout.incomplete.mp4"
        ready = output / "layout.mp4"
        fps = scene.render.fps
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-n",
                        "-framerate", str(fps), "-start_number", str(first),
                        "-i", str(frames / "clay_%04d.png"), "-frames:v", str(last - first + 1),
                        "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                        "-c:v", "libx264", "-crf", "16", "-color_range", "tv",
                        "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "iec61966-2-1", "-movflags", "+faststart",
                        "-an", str(encoded)], check=True)
        raw = subprocess.check_output(
            [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames",
             "-of", "json", str(encoded)], text=True)
        stream = json.loads(raw)["streams"][0]
        expected = {"codec_name": "h264", "pix_fmt": "yuv420p",
                    "width": scene.render.resolution_x, "height": scene.render.resolution_y,
                    "r_frame_rate": f"{fps}/1", "nb_frames": str(last - first + 1)}
        if any(stream.get(key) != value for key, value in expected.items()):
            raise RuntimeError(f"Encoded layout failed ffprobe verification: {stream}")
        encoded.rename(ready)
        artifacts.update({"video": ready.name, "frames": frames.name, "encoded": stream})
    return artifacts
