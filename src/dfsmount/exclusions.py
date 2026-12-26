"""Track removed games, so their archives are no longer auto-mounted."""

from __future__ import annotations

from .models import LauncherConfig, TargetPaths
from .pack import discover_targets


def exclude(paths: TargetPaths) -> None:
    paths.removed_marker.parent.mkdir(parents=True, exist_ok=True)
    paths.removed_marker.touch()


def include(paths: TargetPaths) -> None:
    paths.removed_marker.unlink(missing_ok=True)


def active_targets(launcher: LauncherConfig) -> set[str]:
    return {
        target
        for target in discover_targets(launcher.archives_dir)
        if not TargetPaths.for_target(launcher, target).removed_marker.exists()
    }
