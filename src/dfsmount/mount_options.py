"""Mount commands and options shared by the CLI and the systemd units."""

from __future__ import annotations

import os
from pathlib import Path

from .binaries import dwarfs_executable
from .models import TargetPaths

OVERLAY_EXECUTABLE = "fuse-overlayfs"
DWARFS_WORKERS = os.cpu_count() or 2
DWARFS_BLOCK_ALLOCATOR = "mmap"
DWARFS_READAHEAD = "32K"


def dwarfs_command(paths: TargetPaths, pack_file: Path) -> tuple[str, ...]:
    options = (
        f"workers={DWARFS_WORKERS}",
        f"uid={os.getuid()}",
        f"gid={os.getgid()}",
        f"block_allocator={DWARFS_BLOCK_ALLOCATOR}",
        f"readahead={DWARFS_READAHEAD}",
    )
    flags = (arg for option in options for arg in ("-o", option))
    return (dwarfs_executable("dwarfs"), *flags, str(pack_file), str(paths.ro_mount))


def overlay_options(paths: TargetPaths) -> str:
    return f"lowerdir={paths.ro_mount},upperdir={paths.upper},workdir={paths.work}"


def overlay_command(paths: TargetPaths) -> tuple[str, ...]:
    return (OVERLAY_EXECUTABLE, "-o", overlay_options(paths), str(paths.mount_dir))
