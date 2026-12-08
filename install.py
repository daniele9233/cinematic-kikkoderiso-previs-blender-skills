"""Install the agent skill without external Python dependencies."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
from datetime import datetime, timezone

NAME = "cinematic-kikkoderiso-previs-blender-skills"
ROOT = Path(__file__).resolve().parent
PARTS = ("SKILL.md", "agents", "assets", "references", "scripts")
CLIENTS = ("claude", "codex", "antigravity", "opencode")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def locations(agents, project, home):
    selected = set(CLIENTS if "all" in agents else agents)
    root = project or home
    paths = set()
    if "claude" in selected:
        paths.add(root / ".claude/skills")
    if "codex" in selected or (project and "antigravity" in selected):
        paths.add(root / ".agents/skills")
    if "antigravity" in selected and not project:
        paths.add(home / ".gemini/config/skills")
    # OpenCode discovers both .agents and .claude. Avoid duplicate skill IDs.
    if "opencode" in selected and not (root / ".agents/skills" in paths or root / ".claude/skills" in paths):
        config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
        paths.add(project / ".opencode/skills" if project else config / "opencode/skills")
    return [p / NAME for p in sorted(paths)]


def digest(root):
    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file()}


def install(dest, update, dry):
    if dest.is_symlink() or (hasattr(dest, "is_junction") and dest.is_junction()):
        raise SystemExit(f"Refusing to overwrite a link: {dest}")
    if dest.resolve() == ROOT:
        print("Already installed at source:", dest)
        return
    if dry:
        print("Would install:", dest)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent.parent, prefix=".cinematic-") as tmp:
        stage = Path(tmp) / "kit"
        stage.mkdir()
        for part in PARTS:
            source = ROOT / part
            if source.is_dir():
                shutil.copytree(source, stage / part, ignore=IGNORE)
            else:
                shutil.copy2(source, stage / part)
        backup = None
        if dest.exists():
            if not dest.is_dir() or (dest / ".git").exists():
                raise SystemExit(f"Keep existing checkout or file intact: {dest}")
            if digest(stage) == digest(dest):
                print("Already current:", dest)
                return
            if not update:
                raise SystemExit(f"Different installation at {dest}. Use --update to keep a backup and replace it.")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            backup = dest.parent.parent / "skill-backups" / (NAME + "-" + stamp)
            backup.parent.mkdir(exist_ok=True, parents=True)
            dest.rename(backup)
            print("Backup:", backup)
        try:
            stage.rename(dest)
        except Exception:
            if backup is not None:
                backup.rename(dest)
            raise
        print("Installed:", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", nargs="+", choices=(*CLIENTS, "all"), default=["all"])
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project", type=Path, help="Existing workspace root")
    scope.add_argument("--global", dest="personal", action="store_true", help="Install for this user")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    project = args.project.expanduser().resolve() if args.project else None
    if project and not project.is_dir():
        parser.error("Choose an existing project directory")
    for target in locations(args.agent, project, Path.home()):
        install(target, args.update, args.dry_run)
