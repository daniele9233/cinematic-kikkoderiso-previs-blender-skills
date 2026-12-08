"""Run a Blender previs from either a shipped preset or JSON overrides."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from shot_spec import PRESETS, PROFILES, resolve_spec, validate_spec


def executable(value, default):
    candidate = value or default
    found = shutil.which(candidate)
    if found:
        return str(Path(found).resolve())
    raise ValueError(f"{candidate} was not found. Set --{default} to its executable path.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=PRESETS)
    parser.add_argument("--spec", type=Path, help="JSON with a preset and optional overrides")
    parser.add_argument("--out", type=Path, help="New or empty output directory")
    parser.add_argument("--profile", choices=PROFILES, default="ltx")
    parser.add_argument("--frames", type=int)
    parser.add_argument("--style", choices=("neutral", "color"))
    parser.add_argument("--render", choices=("none", "stills", "video"), default="stills")
    parser.add_argument("--render-failed", action="store_true", help="Render QA failures for diagnosis")
    parser.add_argument("--print-spec", action="store_true", help="Print the resolved JSON without Blender")
    parser.add_argument("--blender")
    parser.add_argument("--ffmpeg")
    parser.add_argument("--ffprobe")
    args = parser.parse_args()

    try:
        shot = resolve_spec(args.preset, args.spec)
        if args.frames is not None:
            shot["frames"] = args.frames
        if args.style is not None:
            shot["style"] = args.style
        validate_spec(shot)
        if args.print_spec:
            print(json.dumps(shot, indent=2, ensure_ascii=False))
            return 0
        if args.out is None:
            raise ValueError("--out is required")
        if args.profile.startswith("ltx") and shot["frames"] % 8 != 1:
            raise ValueError("The LTX profile requires a frame count of 8n+1")
        blender = executable(args.blender, "blender")
        encode = args.render == "video"
        ffmpeg = executable(args.ffmpeg, "ffmpeg") if encode else None
        ffprobe = executable(args.ffprobe, "ffprobe") if encode else None
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise ValueError(f"Choose a new or empty output directory: {out}")
        job = {"shot": shot, "profile": args.profile, "resolution": PROFILES[args.profile],
               "render": args.render, "render_failed": args.render_failed,
               "ffmpeg": ffmpeg, "ffprobe": ffprobe}
        job_file = out / "job.json"
        with job_file.open("x", encoding="utf-8") as file:
            json.dump(job, file, indent=2, ensure_ascii=False, allow_nan=False)
            file.write("\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))

    script = Path(__file__).resolve().with_name("blender_job.py")
    with (out / "blender.log").open("w", encoding="utf-8") as log:
        process = subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec",
                                  "--python-exit-code", "2", "--python", str(script), "--", str(job_file)],
                                 stdout=log, stderr=subprocess.STDOUT)
    if process.returncode:
        print(f"Blender failed. Inspect {out / 'blender.log'} and qa.json if present.", file=sys.stderr)
        return process.returncode
    if not (out / "manifest.json").is_file():
        print(f"Missing output manifest. Inspect {out / 'blender.log'}.", file=sys.stderr)
        return 2
    print(f"Created {out / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
