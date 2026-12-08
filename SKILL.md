---
name: cinematic-kikkoderiso-previs-blender-skills
description: Build and verify editable Blender clay previs for continuous FPV and architectural fly-throughs, 360 product orbits, exploded views, mechanical assembly and synchronized robot motions. Use for camera routes, Bezier splines, speed ramps, a shared story clock, collision checks, and layout video inputs for LTX 2.5 Layout to Render or MiniMax H3.
---

# Cinematic Kikkoderiso Previs Blender

1. Choose a preset. Use `urban-fpv` for a narrow passage, banked orbit and skyline reveal. Use `mirrorless` for staged separation and reassembly. Use `industrial` for a synchronized pick-and-place cell. Use `villa` for a continuous doorway, stair and terrace shot. Use `custom` for box geometry and independent moving pieces.
2. Run `python scripts/previs.py --preset <preset> --print-spec` from the directory containing this file. For a tailored shot, write a JSON override and run it using `--spec <file>`. Read [the shot contract](references/shot.md) before changing geometry, aim or timing. Preserve separate paths for camera and aim, explicit scale in meters and a single monotonic clock for linked events.
3. Build in an empty output directory. Set `--blender <absolute-executable>` when Blender is outside PATH. Start with `--render stills` and inspect the first, middle and last clay frames alongside `qa.json`. Check the entry and exit, whether the important subjects stay in frame, and the timing around passages and handoffs. Revise any QA failures before export. Use `--render-failed` only for diagnosis.
4. Export the accepted shot to a new directory with `--render video`. Use `--profile ltx` by default, `ltx-hd` for 1920×1088, or `draft` for a low-resolution review. Deliver `shot.blend`, `layout.mp4`, `manifest.json`, `qa.json`, and the matching clay frames with exact paths. Report validation scope and any intentional contacts.
5. For video model handoff, read [Layout to Render and H3](references/handoff.md). Use the clay plate for layout and prepare an art-directed still with matching framing if the user requests downstream inputs. Review motion in the generated clip separately when a downstream run is requested.

Prefer edits to tested JSON presets. Extend the Blender Python scene builder only for geometry or rig behavior outside the presets. An agent with terminal access can run the commands directly. With only a chat interface, provide a valid JSON override and the command for its host to run. For examples, use [the prompt library](references/prompts.md).
