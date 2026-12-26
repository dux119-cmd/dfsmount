"""Rewrite installed mount units to match what this version generates."""

from __future__ import annotations

from .exclusions import active_targets
from .models import ServiceConfig, TargetPaths
from .pack import latest_pack
from .systemd import (
    daemon_reload,
    owned_units,
    owner_tag,
    remove_units,
    render,
    write_units,
)


def _expected_units(config: ServiceConfig, owners: set[str]) -> dict[str, str]:
    units: dict[str, str] = {}
    for launcher in config.launchers:
        for target in active_targets(launcher):
            if owner_tag(launcher.name, target) not in owners:
                continue
            paths = TargetPaths.for_target(launcher, target)
            pack_file = latest_pack(paths)
            if pack_file is not None:
                units.update(render(paths, pack_file, launcher.name))
    return units


def regenerate_units(config: ServiceConfig) -> tuple[list[str], list[str]]:
    """Return (rewritten, removed) unit names. Live mounts are not remounted."""
    installed = owned_units()
    if not installed:
        return [], []

    expected = _expected_units(config, set(installed.values()))
    stale = sorted(set(installed) - set(expected))
    remove_units(stale)
    write_units(expected)
    daemon_reload()
    return sorted(expected), stale
