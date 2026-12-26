from pathlib import Path

from dfsmount.models import LauncherConfig, TargetPaths


def target_paths(root: Path, target: str = "game") -> TargetPaths:
    launcher = LauncherConfig(
        name="lutris",
        archives_dir=root / "archives",
        working_dir=root / "work",
        target_mount_dir=root / "mnt",
    )
    return TargetPaths.for_target(launcher, target)
