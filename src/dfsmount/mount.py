"""Mount dwarfs with a fuse-overlayfs writable layer on top."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path

from .binaries import dwarfs_executable
from .config import require_executable
from .models import TargetPaths
from .mount_options import OVERLAY_EXECUTABLE, dwarfs_command, overlay_command
from .pack import latest_pack


def is_mounted(path: Path) -> bool:
    return os.path.ismount(path)


def has_overlay_content(overlay_dir: Path) -> bool:
    return overlay_dir.is_dir() and any(overlay_dir.iterdir())


def run_command(command: Sequence[str]) -> None:
    message = (
        f"UID={os.getuid()} EUID={os.geteuid()} "
        f"GID={os.getgid()} EGID={os.getegid()}\n"
        f"Running: {shlex.join(command)}"
    )
    print(message, flush=True)
    subprocess.run(command, check=True)


def prepare_directories(paths: TargetPaths) -> None:
    """Create any missing mount directories, leaving live mounts untouched."""
    for directory in (paths.ro_mount, paths.upper, paths.work, paths.mount_dir):
        if is_mounted(directory):
            continue  # chmod fails on the read-only dwarfs mount
        directory.mkdir(parents=True, exist_ok=True)
        directory.chmod(0o755)


def mount(paths: TargetPaths) -> None:
    dwarfs_executable("dwarfs")  # fail fast, before touching the filesystem
    require_executable(OVERLAY_EXECUTABLE)

    if is_mounted(paths.mount_dir):
        return

    pack_file = latest_pack(paths)
    if pack_file is None:
        raise FileNotFoundError(
            f"no pack found for target {paths.target!r} in {paths.archives_dir}"
        )

    prepare_directories(paths)

    if not is_mounted(paths.ro_mount):
        run_command(dwarfs_command(paths, pack_file))

    if not is_mounted(paths.mount_dir):
        run_command(overlay_command(paths))


def unmount(paths: TargetPaths) -> None:
    require_executable("umount")

    if is_mounted(paths.mount_dir):
        subprocess.run(["umount", str(paths.mount_dir)], check=True)
    if is_mounted(paths.ro_mount):
        subprocess.run(["umount", str(paths.ro_mount)], check=True)

    cleanup_unmounted(paths)


def cleanup_unmounted(paths: TargetPaths) -> None:
    """Purge a target's empty mount point and overlay tree, once unmounted.

    Safe to call any time a target might be unmounted (e.g. after the
    service stops its systemd units) - each check confirms the relevant
    directory is both unmounted and empty before removing it.
    """
    _remove_empty_mount_dir(paths)
    _remove_overlay_tree_if_empty(paths)


def _remove_empty_mount_dir(paths: TargetPaths) -> None:
    """Drop the now-unused mount point dir, once confirmed unmounted and empty."""
    if is_mounted(paths.mount_dir) or not paths.mount_dir.is_dir():
        return
    with suppress(FileNotFoundError):  # the service may be cleaning up too
        if not any(paths.mount_dir.iterdir()):
            paths.mount_dir.rmdir()


def _remove_overlay_tree_if_empty(paths: TargetPaths) -> None:
    """Drop the overlay working tree (ro/upper/work) if it has no unsaved changes."""
    overlay_root = paths.upper.parent
    if is_mounted(paths.ro_mount):
        return
    if has_overlay_content(paths.upper) or not overlay_root.is_dir():
        return
    shutil.rmtree(overlay_root, ignore_errors=True)


def reset_overlay(paths: TargetPaths) -> None:
    """Discard the writable layer. Must be called while unmounted."""
    for directory in (paths.upper, paths.work):
        shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True, exist_ok=True)
