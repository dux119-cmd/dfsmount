"""Drop one target's systemd units."""

from __future__ import annotations

from .models import TargetPaths
from .systemd import UNIT_DIR, daemon_reload, remove_units, unit_names


def unregister(paths: TargetPaths) -> None:
    """Stop and delete the target's units, if any, then reload systemd."""
    names = unit_names(paths).all_names()
    remove_units([name for name in names if (UNIT_DIR / name).exists()])
    daemon_reload()
